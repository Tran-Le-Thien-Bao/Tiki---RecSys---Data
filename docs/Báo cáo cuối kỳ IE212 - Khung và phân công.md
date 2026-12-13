# Báo cáo cuối kỳ IE212 — Khung nội dung và phân công

**Môn:** IE212 — Công nghệ dữ liệu lớn · **GVHD:** TS. Hà Minh Tân
**Nhóm thực hiện:** Trần Lê Thiên Bảo (24520185, trưởng nhóm — duyệt cuối, không viết), Nguyễn Hồ Phúc Bảo (24520169), Huỳnh An Bình (24520193)
**Đề tài:** *Xây dựng pipeline xử lý dữ liệu lớn bằng PySpark đánh giá độ bền vững của hệ khuyến nghị trước review rác và độ lệch đánh giá trên dữ liệu Tiki*

> **Nguyên tắc viết báo cáo:**
> 1. Trọng tâm là **kỹ thuật xử lý dữ liệu lớn** (kiến trúc Medallion Bronze–Silver–Gold, PySpark ETL + Window Functions + checkpoint k-core, Spark MLlib ALS, phân phối thí nghiệm bằng Spark RDD, làm giàu dữ liệu văn bản phân tán bằng `mapInPandas` + ViSoBERT, và benchmark hiệu năng).
> 2. **Không bịa số:** mọi con số phải lấy từ `results/prep_summary.json` và các file JSON thật trong `results/bigdata/`.
> 3. **Quyền riêng tư:** tuyệt đối không đưa nội dung review cá nhân hoặc `user_id` vào báo cáo và slide; chỉ dùng số liệu tổng hợp.

---

## 1. Bảng phân công

| Chương / mục | Nội dung chính | Nguồn số liệu & hình | Người viết |
|---|---|---|---|
| **Chương 1. Giới thiệu** | Bối cảnh review rác & lệch 5★ trên Tiki; bài toán Big Data (vì sao cần Spark: ~950 lần huấn luyện độc lập + suy luận văn bản ~139k review + thử quy mô 1×/5×/10×); mục tiêu & đóng góp | `docs/DO_AN.md` mục 3.1, 4.1 | **An Bình** |
| **Chương 2. Cơ sở công nghệ** | Kiến trúc Apache Spark (RDD, DataFrame, Catalyst, Arrow `mapInPandas`); định dạng Parquet & mô hình Medallion (Bronze → Silver → Gold); Spark MLlib ALS (implicit feedback) | Tài liệu Spark, Zaharia và cs., Hu và cs. 2008 | **Phúc Bảo** |
| **Chương 3. Dữ liệu và thu thập** | Quy trình thu thập có kiểm soát (`crawler/`, giãn cách ≥ 1,5 s, giả danh hóa); lược đồ 2 file JSONL; thống kê & 2 thách thức lớn (cực thưa 0,02%, 88% 5★, 60,5% không nội dung) | `results/prep_summary.json`, hình `h1–h4` | **An Bình** |
| **Chương 4. Thiết kế pipeline PySpark** | 4.1 Kiến trúc Medallion (`bigdata/config.py`)<br/>4.2 PySpark ETL, che PII, nhị phân hóa & 3 cờ Window Functions, chia thời gian phân vị chính xác, k-core + checkpoint (`bigdata/etl.py`)<br/>4.3 Spark MLlib ALS (`bigdata/spark_als.py`)<br/>4.4 Phân phối chạy `RunConfig` trên Spark RDD có broadcast & resume (`bigdata/runner.py`)<br/>4.5 Làm giàu văn bản phân tán bằng `mapInPandas` + ViSoBERT (`bigdata/spark_ai.py`): lọc sớm ~60,5% dòng rỗng ở Spark SQL, nạp model 1 lần/worker, ghi Gold Parquet không lưu text | `bigdata/*.py`, `bigdata/README.md` | **Phúc Bảo** |
| **Chương 5. Thực nghiệm và đánh giá hiệu năng** | 5.1 Môi trường chạy (Kaggle/Colab: CPU, RAM, GPU, phiên bản Spark/Python)<br/>5.2 Kiểm tra đối khớp 100% PySpark vs Pandas (`parity_check.json`)<br/>5.3 Đối chiếu Spark MLlib ALS vs `implicit` ALS (`spark_als_summary.json`)<br/>5.4 Benchmark quy mô 1×/5×/10×, tối ưu Parquet/partition và Strong Scaling 1–2–4 cores (`benchmark_summary.json`, `runner_speedup.json`)<br/>5.5 Kết quả làm giàu văn bản phân tán `mapInPandas` + ViSoBERT: throughput, speedup 1–2–4 cores, đối chiếu 3 cờ thủ công & nhãn tay B1 (`ai_enrichment_summary.json`) | `results/bigdata/*.json`, hình `bd1–bd6` | **Phúc Bảo** (5.1–5.3, 5.5) & **An Bình** (5.4) |
| **Chương 6. Kết luận và hướng phát triển** | Kết quả đạt được; trả lời trung thực câu hỏi về quy mô dữ liệu & điểm nghẽn (I/O, overhead khởi động Spark, bộ nhớ); hạn chế; hướng mở rộng cụm phân tán thực tế (YARN/Kubernetes, Kafka streaming) | Tổng hợp từ Chương 4–5 | **An Bình** |
| **Slide bảo vệ cuối kỳ** | Dùng lại template nhóm từ báo cáo tiến độ, thay phần "kế hoạch" bằng kết quả & hình thật `bd1–bd6` | Báo cáo cuối kỳ | **Phúc Bảo + An Bình** |
| **Duyệt cuối, kiểm số & nộp** | Kiểm tra khớp số JSON, kiểm quyền riêng tư, thống nhất thuật ngữ & hình | Checklist mục 3 | **Thiên Bảo** |

---

## 2. Khung bảng kết quả cần điền (khi `results/bigdata/` chạy xong)

### Bảng 5.1 — Đối khớp PySpark ETL vs Pandas (`parity_check.json`, `etl_summary.json`)
- Tổng dòng thô → sau lọc trùng: `408.160 → 353.035`
- Số cặp `(user, product)`: `347.901`
- Mốc cắt thời gian `t_val`, `t_test`: khớp tuyệt đối (phân vị chính xác, không dùng `approxQuantile`)
- 8 bộ chia (`all`/`pos45` × `0/2/3/5-core`) và 3 cờ (`dup_content`, `promo`, `burst`): `"all_match": ____`, thời gian chạy PySpark ETL: `____ giây`.

### Bảng 5.2 — Benchmark Pandas vs PySpark & Tối ưu lưu trữ (`benchmark_summary.json`)
| Quy mô | Số dòng review | Pandas (giây / RAM MB) | PySpark (giây / RSS MB) | Ghi chú |
|---|---:|---:|---:|---|
| 1× | 353.035 | ____ | ____ | |
| 5× | 1.765.175 | ____ | ____ | |
| 10× | 3.530.350 | ____ | ____ | |

- Tối ưu Spark (`bd2_spark_tuning.png`): `naive_jsonl_200p` (____ s) → `parquet_200p` (____ s) → `parquet_tuned` (____ s).
- Strong Scaling 1–2–4 cores (`bd3_core_scaling.png`, `bd6_runner_speedup.png`): điền `elapsed_s`, `speedup`, `efficiency`.

### Bảng 5.3 — Làm giàu dữ liệu văn bản phân tán bằng `mapInPandas` + ViSoBERT (`ai_enrichment_summary.json`)
- Số review lọc sớm ở Spark SQL (không có nội dung): `____ / 353.035` (~60,5%).
- Số review suy luận qua `mapInPandas`: `____`, thiết bị: `____`, tổng thời gian: `____ giây`, thông lượng: `____ review/giây`.
- Scaling theo CPU cores trên mẫu cố định (`bd4_ai_spark_scaling.png`): 1 core `____ rev/s` → 2 cores `____ rev/s` (`____×`) → 4 cores `____ rev/s` (`____×`).
- Đối chiếu cờ thủ công & phân bố theo sao (`bd5_ai_enrichment_overview.png`) và đối chiếu 300 nhãn tay B1 (nếu chạy kèm `mau_gan_nhan.csv`): Precision / Recall / F1 / ROC-AUC = `____`.

---

## 3. Checklist duyệt cuối (Thiên Bảo)

- [ ] Toàn bộ số liệu trong Chương 5 khớp 100% với các file JSON trong `results/bigdata/`.
- [ ] Có đủ 5–6 hình (`bd1`–`bd5`, và `bd6` nếu xong Phần C của B7) rõ nét, font nhất quán, không bị cắt chữ.
- [ ] Không có bất kỳ nội dung review cá nhân hay `user_id` nào trong báo cáo, slide, hay PR.
- [ ] Trả lời rõ góp ý báo cáo tiến độ của GV (điểm nhấn AI chạy phân tán trên PySpark + giải thích trung thực quy mô dữ liệu và điểm cắt Pandas vs Spark).
- [ ] Không có câu "đề xuất mô hình mới"; trích dẫn đầy đủ các thư viện & bài báo sử dụng.
