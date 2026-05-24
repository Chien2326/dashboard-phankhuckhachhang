## 📚 TÀI LIỆU ĐỒ ÁN

Phần này mô tả toàn bộ cấu trúc code, các bước thực hiện chính và hướng dẫn chạy để xem kết quả/biểu đồ.

### 1. Cấu trúc code chính

- `src/main_pipeline.py`

  - Entry point của pipeline.
  - Khởi tạo `SparkSession`, cấu hình Spark và gọi lần lượt `ingest_data(spark)` và `process_data(spark)`.
  - Chạy pipeline bằng lệnh:

    ```powershell
    python src/main_pipeline.py
    ```

- `src/ingestion.py`

  - Định nghĩa bước Ingestion.
  - Dự kiến tải dữ liệu từ Kaggle khi có `KAGGLE_USERNAME` và `KAGGLE_KEY`.
  - Nếu không tải được, fallback sang file CSV cục bộ qua `INGESTION_FALLBACK_CSV`.

- `src/processing.py`

  - Định nghĩa bước Processing bằng Spark DataFrame.
  - Xử lý nghiệp vụ, làm sạch, tính KPI và xuất kết quả vào thư mục `data/3_curated/`.

- `src/storage.py`

  - Chứa logic lưu trữ dữ liệu (local hoặc storage phân tán).
  - Dùng để chuẩn hóa đường dẫn `STORAGE_BASE_URI` nếu cần ghi dữ liệu vào HDFS/S3.

- `src/dashboard_streamlit.py`

  - Dự kiến chứa phần Visualisation bằng Streamlit, Plotly/Matplotlib hoặc chart Python khác.
  - Khi chạy, sẽ mở giao diện web để xem các biểu đồ và dashboard.

- `scripts/clean_data.py`
  - Script dọn sạch dữ liệu cấm trước khi nộp.
  - Xóa các file `.csv`, `.parquet`, `.avro` trong thư mục `data/`.

### 2. Các bước thực hiện chính

1. Cài đặt thư viện:

   ```powershell
   pip install -r requirements.txt
   ```

2. Chuẩn bị biến môi trường:

   - `JAVA_HOME` trỏ tới JDK 17+.
   - `HADOOP_HOME` (tùy chọn trên Windows khi cần winutils).
   - `STORAGE_BASE_URI` (nếu dùng HDFS/S3), nếu không thì dùng local `data/`.
   - `INGESTION_FALLBACK_CSV` đường dẫn CSV cục bộ khi không tải từ Kaggle.
   - `KAGGLE_USERNAME` và `KAGGLE_KEY` nếu muốn chạy ingest tự động từ Kaggle.

3. Dọn data trước khi chạy hoặc trước khi nộp:

   ```powershell
   python scripts/clean_data.py
   ```

4. Chạy pipeline dữ liệu:

   ```powershell
   python src/main_pipeline.py
   ```

5. Mở dashboard/visualisation:

   ```powershell
   streamlit run src/dashboard_streamlit.py
   ```

### 3. Hướng dẫn xem biểu đồ

- Nếu `src/dashboard_streamlit.py` đã được triển khai, mở trình duyệt theo URL mà Streamlit hiển thị (thường là `http://localhost:8501`).
- Nếu dùng notebooks để EDA, mở `notebooks/01_visualization.ipynb` trong Jupyter hoặc VS Code để xem các biểu đồ đã tạo.
- Các biểu đồ có thể bao gồm:
  - Doanh thu theo tháng
  - KPI churn
  - Phân khúc khách hàng
  - Top sản phẩm

### 4. Ghi chú quan trọng

- Phần `src/ingestion.py`, `src/processing.py`, `src/storage.py` và `src/dashboard_streamlit.py` là các module chính cần triển khai đầy đủ.
- `src/main_pipeline.py` chỉ chạy khi các module trên có định nghĩa hàm `ingest_data()` và `process_data()` hợp lệ.
- Dữ liệu cuối cùng nên xuất ra `data/3_curated/` ở định dạng phù hợp để phục vụ visualisation hoặc nộp báo cáo.