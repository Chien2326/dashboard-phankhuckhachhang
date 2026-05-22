import os
import subprocess

from dotenv import load_dotenv


def _load_env_file():
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_path = os.path.join(project_root, ".env")
    load_dotenv(dotenv_path=env_path, override=False)


def _build_storage_path(base_uri, relative_path):
    if not base_uri:
        return relative_path
    return base_uri.rstrip("/") + "/" + relative_path.replace("\\", "/")


def _download_from_kaggle(dataset, raw_data_dir):
    _load_env_file()
    if not os.environ.get("KAGGLE_USERNAME") or not os.environ.get("KAGGLE_KEY"):
        print("ℹ️ Không thấy KAGGLE_USERNAME/KAGGLE_KEY trong môi trường, bỏ qua bước tải Kaggle.")
        return False

    print("Đang tải dữ liệu từ Kaggle...")
    cmd = ["kaggle", "datasets", "download", "-d", dataset, "-p", raw_data_dir, "--unzip"]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        print("⚠️ Tải từ Kaggle không thành công, sẽ dùng file CSV local nếu có.")
        if result.stderr:
            print(result.stderr.strip())
        return False
    return True

def ingest_data(spark):
    print("--- Bắt đầu bước Ingestion ---")
    
    # 1. Tải dữ liệu tự động từ Kaggle
    dataset = "mashlyn/online-retail-ii-uci"
    raw_data_dir = "data/1_raw"
    fallback_csv = os.environ.get("INGESTION_FALLBACK_CSV", "").strip()
    storage_base_uri = os.environ.get("STORAGE_BASE_URI", "").strip()
    
    if not os.path.exists(raw_data_dir):
        os.makedirs(raw_data_dir)

    # Lệnh này yêu cầu đã cấu hình Kaggle API.
    _download_from_kaggle(dataset, raw_data_dir)

    # 2. Đọc file CSV và lưu sang Parquet 
    csv_file = os.path.join(raw_data_dir, "online_retail_II.csv")
    if not os.path.exists(csv_file) and fallback_csv and os.path.exists(fallback_csv):
        csv_file = fallback_csv
        print(f"ℹ️ Dùng dữ liệu fallback từ: {csv_file}")
    
    if os.path.exists(csv_file):
        # Sử dụng đối tượng spark được truyền từ main_pipeline
        df = spark.read.csv(csv_file, header=True, inferSchema=True)
        
        # Lưu xuống định dạng Parquet (Stage: Bronze/Raw)
        local_parquet_output = os.path.join(raw_data_dir, "online_retail_raw.parquet")
        df.write.mode("overwrite").parquet(local_parquet_output)
        
        print(f"✅ Ingestion thành công! Dữ liệu local đã lưu tại: {local_parquet_output}")

        distributed_parquet_output = _build_storage_path(storage_base_uri, "data/1_raw/online_retail_raw.parquet")
        if storage_base_uri:
            df.write.mode("overwrite").parquet(distributed_parquet_output)
            print(f"✅ Đã đồng bộ thêm lên storage phân tán: {distributed_parquet_output}")
    else:
        print(
            "❌ Lỗi: Không tìm thấy file CSV đầu vào. "
            "Hãy kiểm tra Kaggle API hoặc set INGESTION_FALLBACK_CSV trỏ tới file CSV local."
        )
