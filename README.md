# ĐỒ ÁN CUỐI KHÓA - MÔN HỌC BIG DATA

Chào mừng các bạn đến với Đồ án cuối khóa! Đây không chỉ là một bài tập trên lớp, mà là cơ hội để các bạn xây dựng một **Data Pipeline chuẩn Production**, sẵn sàng đưa vào CV ứng tuyển các vị trí Data Engineer / Data Analyst.

Để đảm bảo hệ thống chấm điểm tự động (CI/CD) hoạt động chính xác và công bằng, toàn bộ các nhóm **BẮT BUỘC** phải tuân thủ nghiêm ngặt các quy định dưới đây.

---

## 🎯 1. YÊU CẦU CỐT LÕI (THE BIG DATA PIPELINE)

Để đồ án đạt điểm cao, hệ thống của các bạn phải chứng minh được luồng xử lý qua 4 bước chuẩn mực:

1. **Ingestion (Thu thập):** Bắt buộc phải chứng minh dữ liệu được lấy tự động (qua API, Web Crawling, Kafka hoặc Script). Tuyệt đối KHÔNG "copy paste" file thủ công bằng tay.
2. **Storage (Lưu trữ):** Dữ liệu phải được lưu xuống hệ thống (HDFS, MinIO) hoặc lưu ở Local dưới định dạng `Parquet`. (Đây là điểm cộng lớn thể hiện sự chuyên nghiệp).
3. **Processing (Xử lý):** Code xử lý nghiệp vụ phải sử dụng `Spark DataFrame` (PySpark). Hạn chế tối đa việc dùng Pandas vì Pandas không phải là công cụ xử lý dữ liệu phân tán (Big Data).
4. **Visualization (Hiển thị):** Không chỉ in kết quả ra màn hình console.Hãy kết nối kết quả cuối cùng với Google Looker Studio, PowerBI, hoặc trực quan hóa bằng Python (Seaborn/Matplotlib).

---

## 📂 2. CẤU TRÚC THƯ MỤC CHUẨN

Repository của nhóm phải giữ nguyên cấu trúc dưới đây. **Tuyệt đối không xóa đổi tên các thư mục có sẵn:**

```text
📦 DO_AN_BIGDATA
 ┣ 📂 .teacher_tests/      # (GIỮ NGUYÊN) Chứa bộ test tự động của Giảng viên
 ┣ 📂 data/                # (KHÔNG PUSH LÊN GIT) Nơi lưu dữ liệu (Theo chuẩn Bronze-Silver-Gold)
 ┣ 📂 docs/                # Nơi nộp file báo cáo (.pdf), slide thuyết trình
 ┣ 📂 notebooks/           # Nơi chứa các file .ipynb dùng để nháp, vẽ biểu đồ (EDA)
 ┣ 📂 src/                 # Nơi chứa MÃ NGUỒN CHÍNH (các file .py như ingestion.py, processing.py)
 ┣ 📂 tests_nghiep_vu/     # Nơi sinh viên TỰ VIẾT các Unit Test để bảo vệ code của mình
 ┣ 📜 .gitignore           # File cấu hình chặn đẩy dữ liệu rác lên Git
 ┣ 📜 README.md            # File này
 ┗ 📜 requirements.txt     # Khai báo các thư viện cần cài đặt (ví dụ: pyspark, kafka-python...)
```

## 🚫 3. NHỮNG "ĐIỀU CẤM KỴ" (SẼ BỊ TRỪ ĐIỂM NẶNG)CẤM PUSH DỮ LIỆU LÊN GITHUB:

- Thư mục data/ đã được chặn trong file .gitignore. Các bạn chỉ chạy và lưu dữ liệu trên máy tính cá nhân/Colab. Nếu cố tình đẩy file .csv, .parquet nặng lên làm phình/treo Repository, nhóm sẽ bị trừ điểm sàn ngay lập tức.
- CẤM HARDCODE API KEY / MẬT KHẨU: Tuyệt đối không viết thẳng mật khẩu hoặc API Key vào file code .py. Hãy dùng file .env (được cấu hình ẩn) và thư viện python-dotenv để load key.
- KHÔNG VIẾT CODE CHÍNH TRONG NOTEBOOK: Thư mục src/ chỉ nhận file .py. File .ipynb chỉ được phép nằm trong thư mục notebooks/ để phân tích dữ liệu (EDA).

## 🤖 4. QUY TRÌNH CHẤM ĐIỂM TỰ ĐỘNG (AUTOGRADING) Đồ án này áp dụng quy trình kiểm thử liên tục (CI/CD).

Mỗi khi bạn nộp code (Push lên GitHub nhánh main), hệ thống GitHub Actions sẽ tự động chạy 2 vòng kiểm tra:

- Vòng 1 (Test Giảng Viên): Quét xem nhóm có nộp đủ báo cáo không, code có sai chuẩn không, có lỡ push file data lên không. (Bắt buộc Pass để lấy điểm sàn).
- Vòng 2 (Test Sinh Viên): Tự động chạy tất cả các file test do chính các bạn viết trong thư mục tests_nghiep_vu/.👉 Hãy theo dõi tab "Actions" trên GitHub để xem code của mình có được Tích Xanh (Passed) hay không nhé!

## 📋 5. DANH SÁCH ĐỀ TÀI ĐỊNH HƯỚNG

Tùy thuộc vào nhóm đăng ký, các bạn sẽ thực hiện 1 trong 5 hướng đề tài sau:

- Nhóm 1: Thương mại điện tử & Bán lẻ (Market Basket Analysis, RFM).
- Nhóm 2: Tài chính & Ngân hàng (Fraud Detection, Stock Trend Prediction).
- Nhóm 3: Mạng xã hội & NLP (Real-time Sentiment Analysis, Fake News Detection).
- Nhóm 4: IoT & Thành phố thông minh (Air Quality, DDoS Detection).
- Nhóm 5: Hệ thống gợi ý (Movie/Music, Job Recommendation).
  Chúc các nhóm phân công công việc hiệu quả và hoàn thành xuất sắc đồ án!

## ⚙️ 6. CẤU HÌNH CHẠY PORTABLE (KHÔNG HARDCODE)

Code hiện tại đọc cấu hình từ biến môi trường, không hardcode đường dẫn máy cá nhân:

- **Python**: khuyến nghị **3.10+** (trùng với GitHub Actions).
- **JDK**: khuyến nghị **17** (Temurin/Corretto/Zulu). GitHub Classroom workflow đã cài **Temurin 17**. PySpark trong `requirements.txt` (**4.1.x**) tương thích JDK mới hơn tốt hơn bản 3.5.x (tránh lỗi JVM kiểu `getSubject is not supported` trên JDK rất mới).
- `JAVA_HOME`: trỏ tới thư mục JDK (Windows/Linux). Pipeline tự gán `PYSPARK_PYTHON`/`PYSPARK_DRIVER_PYTHON` bằng đúng interpreter đang chạy — không cần cài thêm `python3` trên Windows.
- `HADOOP_HOME`: tùy chọn (Windows, khi cần `winutils`).
- `STORAGE_BASE_URI`: tùy chọn để ghi/đọc dữ liệu trên storage phân tán.
  - Ví dụ: `hdfs://namenode:9000/project-bigdata`
  - Ví dụ: `s3a://bucket-name/project-bigdata`
  - Nếu không set thì hệ thống dùng local `data/`.
- `INGESTION_FALLBACK_CSV`: tùy chọn đường dẫn CSV local khi không tải được từ Kaggle.

Ví dụ PowerShell:

```powershell
$env:JAVA_HOME="C:\Program Files\Java\jdk-17"
$env:HADOOP_HOME="C:\hadoop"
$env:STORAGE_BASE_URI="hdfs://namenode:9000/project-bigdata"
$env:INGESTION_FALLBACK_CSV="data/1_raw/online_retail_II.csv"
```

## 📥 7. INGESTION VỚI KAGGLE + FALLBACK

- Ingestion ưu tiên tải từ Kaggle khi có `KAGGLE_USERNAME` và `KAGGLE_KEY`.
- Nếu thiếu API key hoặc tải lỗi, pipeline sẽ tự thử file fallback (`INGESTION_FALLBACK_CSV`) nếu bạn đã cung cấp.

## 🧹 8. DỌN DATA TRƯỚC KHI NỘP

Để tránh fail teacher test về "không được push data", chạy script:

```powershell
python scripts/clean_data.py
```

Script sẽ xóa toàn bộ file `.csv`, `.parquet`, `.avro` trong `data/`.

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
