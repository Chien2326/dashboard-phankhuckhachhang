import os
from pathlib import Path


FORBIDDEN_EXTENSIONS = {".csv", ".parquet", ".avro"}
DATA_DIR = Path("data")


def clean_data():
    if not DATA_DIR.exists():
        print("ℹ️ Không có thư mục data/, không cần dọn.")
        return 0

    deleted_count = 0
    for file_path in DATA_DIR.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in FORBIDDEN_EXTENSIONS:
            file_path.unlink()
            deleted_count += 1
            print(f"🗑️  Đã xóa: {file_path}")

    print(f"✅ Hoàn tất dọn dữ liệu. Tổng file đã xóa: {deleted_count}")
    return deleted_count


if __name__ == "__main__":
    clean_data()
