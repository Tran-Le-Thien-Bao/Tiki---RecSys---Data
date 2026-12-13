# bigdata: Phần Dữ liệu lớn (IE212 — PySpark)

Triển khai pipeline dữ liệu lớn bằng **PySpark + Medallion Parquet (Bronze → Silver → Gold)** chạy trực tiếp trên **Google Colab / Kaggle** (không cần cài Docker/HDFS về máy), dùng chung quy ước với `recsys/` ([docs/DO_AN.md](../docs/DO_AN.md)).

## Kiến trúc & các module

| File | Vai trò |
|---|---|
| `bigdata/config.py` | Chuẩn hóa đường dẫn Medallion (`resolve_paths`) và khởi tạo `SparkSession` tối ưu (`build_spark`) |
| `bigdata/etl.py` | PySpark ETL (lọc trùng, scrub PII, tương tác, chia thời gian, k-core), bộ gắn 3 cờ bằng Window Functions (`dup_content`, `promo`, `burst`) và `compare_parity` đối chiếu 100% với Pandas |
| `bigdata/spark_als.py` | Huấn luyện `pyspark.ml.recommendation.ALS(implicitPrefs=True)` và đối chiếu với `implicit` ALS của DS300 |
| `bigdata/runner.py` | Chạy phân tán danh sách `recsys.schema.RunConfig` qua Spark RDD (`broadcast` bảng cờ, hỗ trợ resume/skip khi Colab ngắt) |
| `bigdata/benchmark.py` | Benchmark Pandas vs PySpark (1×, 5×, 10×), tối ưu Spark (`JSONL 200p` → `Parquet 200p` → `Parquet Tuned`), đo Strong Scaling (1–2–4 cores) và xuất 3 hình `bd1–bd3` |
| `bigdata/spark_ai.py` | Làm giàu dữ liệu văn bản phân tán bằng PySpark `mapInPandas` + ViSoBERT (`visolex/visobert-spam-binary`), lọc sớm review rỗng ở Spark SQL, ghi Gold Parquet, đo throughput/scaling theo core và xuất `bd4–bd5` |
| `bigdata/notebooks/ie212_colab.ipynb` | Notebook bấm chạy trọn gói trên Google Colab hoặc Kaggle |
| `bigdata/visobert.py` | Nạp checkpoint ViSoLex theo đúng kiến trúc |
| `bigdata/report.py` | Đối chiếu số liệu và xuất ZIP theo danh sách cho phép |

## Chạy notebook trên Kaggle hoặc Google Colab

Mở [ie212_colab.ipynb](notebooks/ie212_colab.ipynb), bật Internet, chọn GPU T4 nếu có và ưu tiên máy 4 CPU. Giữ notebook ở chế độ riêng tư. Chọn **Run All** để thực hiện các bước 1–7. Hãy giữ phiên đang mở nếu cần chạy lại một ô. Các thư mục tạm sẽ mất khi kết thúc phiên.

- **Mã nguồn.** Khi chạy từ một bản clone trên máy, notebook dùng mã trong repo. Trên Kaggle/Colab, đặt `REF` thành nhánh hoặc commit muốn kiểm tra. Mặc định là `main`. Cần cả các module Python đi kèm phiên bản notebook.
- **Dữ liệu.** Notebook chỉ giải nén hai JSONL từ `tiki_data_raw.zip`. Có thể đặt `RAW_DIR` thành thư mục chứa hai tệp này. Máy chủ Spark dùng Java 17 hoặc 11. Bước thử Arrow chạy trước ETL.
- **ViSoBERT.** [Mã mô hình của ViSoLex](https://huggingface.co/visolex/visobert-spam-binary/blob/fe092af8120ce1070a4730cd05a1e4f4f3f5af75/models.py) dùng vector đầu tiên của XLM-R và một lớp tuyến tính. `bigdata/visobert.py` cố định phiên bản và nạp toàn bộ trọng số bằng `strict=True`. Chỉ báo cáo tỉ lệ nghi spam trên review có văn bản. Đánh giá độ chính xác cần nhãn độc lập.
- **Kiểm tra CPU.** Sắp theo `review_id` trước khi lấy mẫu với seed 2026. Kết quả gắn cờ của từng review phải trùng giữa các mức lõi đo được. Nếu máy ít hơn 4 CPU, cần ghi rõ số lõi thực đo. Thời gian GPU trên toàn bộ dữ liệu và thời gian CPU trên mẫu có phạm vi khác nhau.
- **Kết quả.** Tải `ie212_results_*.zip` ở bước 7. Gói có 6 JSON, 5 PNG và sẵn cấu trúc `results/bigdata/`. Không đưa bảng Parquet, dữ liệu gốc hay output notebook lên Git.
- **B7 phần C.** Khi có kết quả B3, bật `RUN_STAGE1` ở bước 8 trên máy 4 CPU. `B3_DIR` trỏ tới thư mục có `<run_id>/summary.json`. Mặc định dùng `results/stage1/` trong repo. Khi tất cả lượt đo mới khớp, tải gói `ie212_with_stage1_*.zip` có thêm `runner_speedup.json` và `figures/bd4_runner_speedup.png`. Biểu đồ này đo Runner, còn `bd4_ai_spark_scaling.png` đo suy luận AI.

## Chạy qua CLI

Dùng Python 3.11 với Java 17 và thư mục `data/raw/` đã chuẩn bị. Trên Linux, đặt các tùy chọn JVM cho Arrow trước khi khởi động Spark.

```bash
pip install -r requirements.txt -r requirements-recsys.txt -r requirements-bigdata.txt
export JAVA_TOOL_OPTIONS="$JAVA_TOOL_OPTIONS --add-opens=java.base/java.nio=ALL-UNNAMED -Dio.netty.tryReflectionSetAccessible=true"
python -m bigdata.etl --star all pos45 --k 0 2 3 5
python -m bigdata.spark_als --k 0 2 --seeds 0 1
python -m bigdata.runner --suite pilot --mode spark
python -m bigdata.benchmark --scales 1 5 10
python -m bigdata.spark_ai --device auto --bench-cores 1 2 4 --bench-sample 1200
```

## Nối với Giai đoạn 1–2 của DS300

Khi Giai đoạn 1–2 bên `recsys/` bổ sung các mô hình `bpr`, `mf_bce`, `lightfm`, `bigdata/runner.py` sẽ tự động nhận diện qua `available_models()` để chạy phân tán danh sách `RunConfig` qua Spark.

## Kiểm thử

```bash
pytest -q
```

Các unit test không phụ thuộc Spark trong `tests/bigdata/test_bigdata.py` luôn chạy trên mọi máy; các test PySpark dùng `pytest.importorskip("pyspark")` nên tự bỏ qua an toàn ở máy local chưa cài Spark/Java.
