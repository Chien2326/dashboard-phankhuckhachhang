import os
import sys
from pyspark.sql import functions as F
from pyspark.sql.window import Window  
from pyspark.ml.feature import VectorAssembler, StandardScaler
from pyspark.ml.clustering import KMeans


def _build_storage_path(base_uri, relative_path):
    if not base_uri:
        return relative_path
    return base_uri.rstrip("/") + "/" + relative_path.replace("\\", "/")


def process_data(spark):
    print("\n" + "="*40)
    print("--- BẮT ĐẦU BƯỚC PROCESSING (RFM) ---")
    print("="*40)

    # 1. ĐỌC DỮ LIỆU TỪ LỚP RAW (BRONZE)
    # Đọc định dạng Parquet đã được tạo ra từ bước Ingestion
    storage_base_uri = os.environ.get("STORAGE_BASE_URI", "").strip()
    input_path = _build_storage_path(storage_base_uri, "data/1_raw/online_retail_raw.parquet")
    local_input_path = "data/1_raw/online_retail_raw.parquet"

    # Với đường dẫn local thì kiểm tra existence bằng os.path.
    if not storage_base_uri and not os.path.exists(local_input_path):
        print(f"❌ Lỗi: Không tìm thấy dữ liệu thô tại {local_input_path}")
        return

    df = spark.read.parquet(input_path)

    # 2. LÀM SẠCH DỮ LIỆU (DATA CLEANING)
    # Loại bỏ khách hàng không có ID và các đơn hàng có số lượng/giá lỗi (<=0)
    df_clean = df.filter(
        (F.col("Customer ID").isNotNull()) & 
        (F.col("Quantity") > 0) & 
        (F.col("Price") > 0)
    )

    # 3. TÍNH TOÁN CÁC CHỈ SỐ RFM CƠ BẢN (SILVER STAGE)
    # Tạo cột doanh thu cho mỗi dòng
    df_clean = df_clean.withColumn("TotalSales", F.col("Quantity") * F.col("Price"))

    # Tìm ngày cuối cùng trong dữ liệu để tính khoảng cách ngày (Recency)
    max_date = df_clean.select(F.max("InvoiceDate")).collect()[0][0]
    
    # Gom nhóm theo từng khách hàng
    rfm_df = df_clean.groupBy("Customer ID").agg(
        F.datediff(F.lit(max_date), F.max("InvoiceDate")).alias("Recency"),
        F.countDistinct("Invoice").alias("Frequency"),
        F.sum("TotalSales").alias("Monetary")
    )

    # 4. PHÂN HẠNG ĐIỂM SỐ (RFM SCORING) 
    # Chia dữ liệu thành 5 nhóm (ntile 5) - thang điểm từ 1 đến 5
    # R_Score: Ngày mua gần nhất càng nhỏ thì điểm càng cao (nên phải sắp xếp desc)
    rfm_scored = rfm_df \
        .withColumn("R_Score", F.ntile(5).over(Window.orderBy(F.col("Recency").desc()))) \
        .withColumn("F_Score", F.ntile(5).over(Window.orderBy(F.col("Frequency").asc()))) \
        .withColumn("M_Score", F.ntile(5).over(Window.orderBy(F.col("Monetary").asc())))

    # Tính tổng điểm để làm căn cứ phân nhóm
    rfm_scored = rfm_scored.withColumn("Total_Score", F.col("R_Score") + F.col("F_Score") + F.col("M_Score"))

    # 5. CHUẨN HÓA + KMEANS CLUSTERING (đúng theo FR2)
    # Chuẩn hóa theo thứ tự [Recency, Frequency, Monetary] để tránh lệch thang đo.
    assembler = VectorAssembler(
        inputCols=["Recency", "Frequency", "Monetary"],
        outputCol="features_raw"
    )
    featured_df = assembler.transform(rfm_scored)

    scaler = StandardScaler(
        inputCol="features_raw",
        outputCol="features",
        withStd=True,
        withMean=True
    )
    scaler_model = scaler.fit(featured_df)
    scaled_df = scaler_model.transform(featured_df)

    # Số cụm động để tránh lỗi khi dữ liệu quá ít.
    customer_count = scaled_df.count()
    if customer_count <= 1:
        rfm_clustered = scaled_df.withColumn("prediction", F.lit(0))
    else:
        k = min(4, customer_count)
        kmeans = KMeans(
            k=k,
            seed=42,
            featuresCol="features",
            predictionCol="prediction"
        )
        kmeans_model = kmeans.fit(scaled_df)
        rfm_clustered = kmeans_model.transform(scaled_df)

    # 6. GÁN NHÃN CỤM (FR3) dựa trên Total_Score trung bình của từng cụm.
    # Cụm có score cao hơn được gắn nhãn "tốt" hơn.
    cluster_rank = (
        rfm_clustered.groupBy("prediction")
        .agg(F.avg("Total_Score").alias("avg_total_score"))
        .withColumn("cluster_rank", F.dense_rank().over(Window.orderBy(F.col("avg_total_score").desc())))
    )

    rfm_final = (
        rfm_clustered.join(cluster_rank.select("prediction", "cluster_rank"), on="prediction", how="left")
        .withColumn(
            "Segment",
            F.when(F.col("cluster_rank") == 1, "VIP/Champions")
            .when(F.col("cluster_rank") == 2, "Loyal Customers")
            .when(F.col("cluster_rank") == 3, "At Risk")
            .otherwise("Lost Customers")
        )
    )

    # Làm tròn cột Monetary 
    rfm_final = rfm_final.withColumn("Monetary", F.round(F.col("Monetary"), 2))

    # Làm giàu dữ liệu với các chỉ số hành vi và phân tích sản phẩm để có thêm insight cho đội sale/marketing (FR4)

    # === ENRICHMENT: CUSTOMER BEHAVIOR FEATURES ===
    customer_behavior = df_clean.groupBy("Customer ID").agg(
        F.sum("Quantity").alias("Total_Products"),
        F.avg("Quantity").alias("Avg_Basket_Size"),
        F.min("InvoiceDate").alias("First_Purchase_Date"),
        F.max("InvoiceDate").alias("Last_Purchase_Date"),
        F.countDistinct("InvoiceDate").alias("Unique_Purchase_Days")
    )
    rfm_final = rfm_final.join(customer_behavior, on="Customer ID", how="left")

    # === ENRICHMENT: PRODUCT INSIGHTS ===
    top_product_per_customer = (
        df_clean.groupBy("Customer ID", "Description")
        .agg(F.sum("Quantity").alias("product_qty"))
        .withColumn("rank", F.row_number().over(
            Window.partitionBy("Customer ID").orderBy(F.col("product_qty").desc())
        ))
        .filter(F.col("rank") == 1)
        .select("Customer ID", F.col("Description").alias("Top_Product"))
    )
    rfm_final = rfm_final.join(top_product_per_customer, on="Customer ID", how="left")

    category_per_customer = df_clean.groupBy("Customer ID").agg(
        F.countDistinct("Description").alias("Unique_Products")
    )
    rfm_final = rfm_final.join(category_per_customer, on="Customer ID", how="left")

    # === ENRICHMENT: RISK/VALUE SCORING ===
    min_date = df_clean.select(F.min("InvoiceDate")).collect()[0][0]
    max_date_val = df_clean.select(F.max("InvoiceDate")).collect()[0][0]
    customer_lifespan_days = F.datediff(F.lit(max_date_val), F.lit(min_date))

    rfm_final = rfm_final.withColumn(
        "Customer_Lifetime_Days",
        F.datediff(F.col("Last_Purchase_Date"), F.col("First_Purchase_Date")) + 1
    )
    rfm_final = rfm_final.withColumn(
        "CLV", F.round(F.col("Monetary") / F.col("Customer_Lifetime_Days") * 365, 2)
    )
    rfm_final = rfm_final.withColumn(
        "Churn_Risk",
        F.when(F.col("Recency") > 365, "High")
        .when(F.col("Recency") > 180, "Medium")
        .otherwise("Low")
    )

    # === ENRICHMENT: ACTIONABLE BUSINESS METRICS ===
    # Average Order Value: doanh thu trung bình trên mỗi hóa đơn.
    rfm_final = rfm_final.withColumn(
        "AOV",
        F.round(
            F.when(F.col("Frequency") > 0, F.col("Monetary") / F.col("Frequency")).otherwise(F.lit(0.0)),
            2
        )
    )

    # Purchase interval: trung bình số ngày giữa các lần mua.
    rfm_final = rfm_final.withColumn(
        "Purchase_Interval_Days",
        F.round(
            F.when(F.col("Frequency") > 1, F.col("Customer_Lifetime_Days") / (F.col("Frequency") - 1))
            .otherwise(F.lit(0.0)),
            2
        )
    )

    # Giá trị trung bình trên từng sản phẩm đã mua.
    rfm_final = rfm_final.withColumn(
        "Monetary_per_Product",
        F.round(
            F.when(F.col("Total_Products") > 0, F.col("Monetary") / F.col("Total_Products")).otherwise(F.lit(0.0)),
            2
        )
    )

    # Phân hạng giá trị khách hàng để đội sale/marketing dùng trực tiếp.
    rfm_final = rfm_final.withColumn(
        "Value_Tier",
        F.when(F.col("Monetary") >= 1000, "Platinum")
        .when(F.col("Monetary") >= 500, "Gold")
        .when(F.col("Monetary") >= 100, "Silver")
        .otherwise("Bronze")
    )

    # Gợi ý hành động dựa trên segment và churn risk.
    rfm_final = rfm_final.withColumn(
        "Next_Action",
        F.when(
            (F.col("Segment") == "VIP/Champions") & (F.col("Churn_Risk") == "Low"),
            "Upsell premium products"
        )
        .when(F.col("Segment") == "Loyal Customers", "Cross-sell related products")
        .when(F.col("Churn_Risk") == "High", "Run win-back campaign")
        .otherwise("Send personalized promotion")
    )

    # 7. LƯU TRỮ KẾT QUẢ CUỐI CÙNG (GOLD STAGE)
    # Lưu vào thư mục data/3_curated 
    output_path = _build_storage_path(storage_base_uri, "data/3_curated/customer_segments.parquet")
    segment_kpi_path = _build_storage_path(storage_base_uri, "data/3_curated/segment_kpi.parquet")
    churn_kpi_path = _build_storage_path(storage_base_uri, "data/3_curated/churn_kpi.parquet")
    monthly_revenue_path = _build_storage_path(storage_base_uri, "data/3_curated/monthly_revenue.parquet")
    segment_monthly_trend_path = _build_storage_path(storage_base_uri, "data/3_curated/segment_monthly_trend.parquet")
    top_product_path = _build_storage_path(storage_base_uri, "data/3_curated/top_products.parquet")

    if not storage_base_uri:
        output_dir = "data/3_curated"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    # KPI 1: Tổng quan theo Segment cho dashboard.
    segment_kpi = (
        rfm_final.groupBy("Segment")
        .agg(
            F.count("*").alias("Customer_Count"),
            F.round(F.sum("Monetary"), 2).alias("Total_Revenue"),
            F.round(F.avg("Monetary"), 2).alias("Avg_Revenue_per_Customer"),
            F.round(F.avg("CLV"), 2).alias("Avg_CLV"),
            F.round(F.avg("Recency"), 2).alias("Avg_Recency"),
            F.round(F.avg("Frequency"), 2).alias("Avg_Frequency"),
            F.round(F.avg("AOV"), 2).alias("Avg_AOV")
        )
        .withColumn("Revenue_Share_Pct", F.round(F.col("Total_Revenue") / F.sum("Total_Revenue").over(Window.partitionBy()) * 100, 2))
    )

    # KPI 2: Rủi ro churn để phân bổ chiến dịch chăm sóc.
    churn_kpi = (
        rfm_final.groupBy("Churn_Risk")
        .agg(
            F.count("*").alias("Customer_Count"),
            F.round(F.sum("Monetary"), 2).alias("Total_Revenue"),
            F.round(F.avg("CLV"), 2).alias("Avg_CLV"),
            F.round(F.avg("AOV"), 2).alias("Avg_AOV")
        )
        .withColumn("Customer_Share_Pct", F.round(F.col("Customer_Count") / F.sum("Customer_Count").over(Window.partitionBy()) * 100, 2))
    )

    # KPI 3: Xu hướng doanh thu theo tháng.
    monthly_revenue = (
        df_clean.withColumn("Invoice_Month", F.date_format(F.col("InvoiceDate"), "yyyy-MM"))
        .groupBy("Invoice_Month")
        .agg(
            F.round(F.sum("TotalSales"), 2).alias("Monthly_Revenue"),
            F.countDistinct("Invoice").alias("Order_Count"),
            F.countDistinct("Customer ID").alias("Active_Customers"),
            F.round(F.avg("TotalSales"), 2).alias("Avg_Line_Revenue")
        )
        .orderBy("Invoice_Month")
    )

    # KPI 4: Trend theo segment theo từng tháng.
    segment_monthly_trend = (
        df_clean.join(
            rfm_final.select("Customer ID", "Segment"),
            on="Customer ID",
            how="inner"
        )
        .withColumn("Invoice_Month", F.date_format(F.col("InvoiceDate"), "yyyy-MM"))
        .groupBy("Invoice_Month", "Segment")
        .agg(
            F.round(F.sum("TotalSales"), 2).alias("Revenue"),
            F.countDistinct("Invoice").alias("Orders"),
            F.countDistinct("Customer ID").alias("Customers")
        )
        .orderBy("Invoice_Month", "Segment")
    )

    # KPI 5: Sản phẩm bán chạy để vẽ bar chart Top N.
    top_products = (
        df_clean.groupBy("Description")
        .agg(
            F.sum("Quantity").alias("Total_Quantity"),
            F.round(F.sum("TotalSales"), 2).alias("Total_Revenue"),
            F.countDistinct("Invoice").alias("Order_Count"),
            F.countDistinct("Customer ID").alias("Customer_Count")
        )
        .orderBy(F.col("Total_Revenue").desc())
    )

    rfm_final.write.mode("overwrite").parquet(output_path)
    segment_kpi.write.mode("overwrite").parquet(segment_kpi_path)
    churn_kpi.write.mode("overwrite").parquet(churn_kpi_path)
    monthly_revenue.write.mode("overwrite").parquet(monthly_revenue_path)
    segment_monthly_trend.write.mode("overwrite").parquet(segment_monthly_trend_path)
    top_products.write.mode("overwrite").parquet(top_product_path)

    # 8. HIỂN THỊ KẾT QUẢ KIỂM TRA
    print(f"✅ Xử lý hoàn tất! Tổng số khách hàng: {rfm_final.count()}")
    print(f"✅ Kết quả cuối cùng đã lưu tại: {output_path}")
    print(f"✅ Segment KPI đã lưu tại: {segment_kpi_path}")
    print(f"✅ Churn KPI đã lưu tại: {churn_kpi_path}")
    print(f"✅ Monthly Revenue đã lưu tại: {monthly_revenue_path}")
    print(f"✅ Segment Monthly Trend đã lưu tại: {segment_monthly_trend_path}")
    print(f"✅ Top Products đã lưu tại: {top_product_path}")
    print("\nBảng phân nhóm khách hàng mẫu (10 dòng đầu):")
    rfm_final.select(
        "Customer ID", "Recency", "Frequency", "Monetary", "Total_Score", "Segment",
        "Total_Products", "Avg_Basket_Size", "Top_Product", "CLV", "Churn_Risk",
        "AOV", "Purchase_Interval_Days", "Monetary_per_Product", "Value_Tier", "Next_Action"
    ).show(10, truncate=False)

    print("\nKPI theo Segment:")
    segment_kpi.orderBy(F.col("Total_Revenue").desc()).show(10, truncate=False)


if __name__ == "__main__":
    print(
        "Module này được gọi từ pipeline. Chạy đầy đủ: python src/main_pipeline.py",
        file=sys.stderr,
    )
    sys.exit(2)