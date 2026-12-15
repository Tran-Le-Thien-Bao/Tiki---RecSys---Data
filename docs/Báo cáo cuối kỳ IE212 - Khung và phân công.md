# Báo cáo cuối kỳ IE212 — Hướng dẫn chi tiết, phân công và số liệu chuẩn

**Môn:** IE212 — Công nghệ dữ liệu lớn · **GVHD:** TS. Hà Minh Tân
**Nhóm thực hiện:**
- **Trần Lê Thiên Bảo** (24520185) — Trưởng nhóm: viết **Chương 1 (Tổng quan)** & **Chương 5 (Tổng kết)**, điều phối, kiểm số liệu, duyệt cuối, ghép bản hoàn chỉnh và nộp bài.
- **Nguyễn Hồ Phúc Bảo** (24520169) — Phụ trách mảng kỹ thuật PySpark, kiến trúc Medallion, MLlib ALS, `mapInPandas` ViSoBERT, thực thi & phân tích hiệu năng Spark.
- **Huỳnh An Bình** (24520193) — Phụ trách mảng thu thập & phân tích dữ liệu Tiki, benchmark quy mô Pandas vs Spark (`bd1–bd3`) và tài liệu tham khảo.

**Sản phẩm nộp cuối kỳ IE212 (4 hạng mục):**
1. **Báo cáo Word** (tối thiểu **40 trang**, mục tiêu **44–50 trang**, đúng 5 chương bắt buộc).
2. **Slide PPT** (~20 slide, dùng template nhóm).
3. **Video Demo** (4–5 phút, quay màn hình chạy thật & kiểm chứng kết quả).
4. **Video Thuyết trình** (12–15 phút, cả 3 thành viên chia nhau nói).

> **Nguyên tắc bắt buộc (trưởng nhóm duyệt trước khi ghép bản cuối):**
> 1. **Thứ tự viết:** viết **Chương 4 → Chương 3 → Chương 2 → Chương 1 → Chương 5** để lý thuyết bám sát hệ thống thật, không viết lan man.
> 2. **Không bịa số:** toàn bộ số liệu lấy nguyên văn từ bảng chuẩn ở Mục 3 của file này (nguồn: `results/prep_summary.json` và `results/bigdata/*.json`).
> 3. **Quyền riêng tư:** tuyệt đối **không** đưa nội dung review cá nhân, không đưa `user_id` gốc vào báo cáo, slide hay video.
> 4. **Đủ 40 trang bằng chất lượng kỹ thuật** (sơ đồ kiến trúc, bảng lược đồ từng tầng dữ liệu, bảng so sánh, 9 biểu đồ `h1–h4` + `bd1–bd5`, giải thích chuyên sâu sau mỗi hình), **không** dán nguyên file code dài hay chép lý thuyết thừa.

---

## 1. Chia việc chi tiết theo đúng 5 chương (mục tiêu 44–50 trang)

### Tổng quan khối lượng viết

| Thành viên | Phần phụ trách trong báo cáo (file `.tex`) | Ước lượng trang | Phần PPT & Video |
|---|---|---:|---|
| **Thiên Bảo** | **Chương 1** (`ch1_tong_quan.tex`) + **Chương 5** (`ch5_tong_ket.tex`) + Lời mở đầu, duyệt & ghép bản cuối (`main.tex`) | ~9–10 trang | Làm slide Ch1 & Ch5; dẫn mở đầu, phân tích điểm nhấn AI & kết luận trong Video Thuyết trình |
| **An Bình** | **Chương 3** mục 3.1–3.2 (`ch3a_du_lieu.tex`) + **Chương 4** mục 4.1, 4.4 (`ch4a_benchmark.tex`) + Tài liệu tham khảo (`references.bib`) | ~11–13 trang | Làm slide Ch3 dữ liệu, Ch4 benchmark (`bd1–bd3`); thuyết trình phần dữ liệu & benchmark |
| **Phúc Bảo** | **Chương 2** (`ch2_co_so_ky_thuat.tex`) + **Chương 3** mục 3.3–3.6 (`ch3b_pipeline_pyspark.tex`) + **Chương 4** mục 4.2, 4.3, 4.5, 4.6 (`ch4b_spark_als_ai.tex`) | ~23–25 trang | Làm slide Ch2, Ch3 Spark, Ch4 parity/ALS/AI (`bd4–bd5`); quay Video Demo; thuyết trình phần Spark & AI |

---

### Chương 1: Tổng quan (~5–6 trang) — **Thiên Bảo** (`chapters/ch1_tong_quan.tex`)
*Mục tiêu: thuyết phục giảng viên rằng đề tài xuất phát từ vấn đề thực tế có thật và có lý do chính đáng để dùng công nghệ dữ liệu lớn.*

| Tiểu mục | Trang | Nội dung cần viết cụ thể |
|---|---:|---|
| **1.1 Lý do chọn đề tài và nhu cầu thực tiễn** | 1,5 | Bối cảnh TMĐT Việt Nam (Tiki): review rác, seeding, tâm lý đánh giá lệch 5 sao (trên tập thu thập thật: **88,0%** là 5★, **60,5%** không có nội dung). Hệ khuyến nghị học trực tiếp từ lịch sử tương tác sẽ bị bẻ cong nếu không kiểm soát dữ liệu đầu vào. |
| **1.2 Đặt bài toán dữ liệu lớn (Vì sao cần PySpark?)** | 1,5 | Trả lời thẳng và trung thực câu hỏi kinh điển của môn: dữ liệu thô 353.035 review xử lý 1 lần bằng Pandas chỉ mất ~20 s, **nhưng bài toán nặng ở 3 điểm**: (1) chạy phân phối hàng trăm cấu hình thí nghiệm độc lập (~950 lần huấn luyện mô hình); (2) chạy suy luận mô hình ngôn ngữ Transformer (ViSoBERT) trên **139.595** văn bản review; (3) kiểm thử khả năng mở rộng khi dữ liệu phình to 5×–10× (**3,53 triệu dòng**). |
| **1.3 Mục tiêu nghiên cứu và xây dựng hệ thống** | 1,0 | Liệt kê 4 mục tiêu đo được: (1) kiến trúc Medallion PySpark ETL khớp 100% Pandas; (2) huấn luyện Spark MLlib ALS & phân phối `RunConfig` qua RDD; (3) làm giàu văn bản phân tán bằng `mapInPandas` + ViSoBERT; (4) benchmark định lượng (1×/5×/10×, Spark tuning, scaling 1–2–4 cores, CPU vs GPU). |
| **1.4 Phạm vi và đóng góp của đề tài** | 1,0 | Phạm vi dữ liệu (9 danh mục Tiki, 09/2014–10/2026), môi trường (Kaggle 4 vCPU + GPU T4, chạy cục bộ không gửi dữ liệu ra API ngoài). Đóng góp: pipeline dữ liệu lớn tái lập 100%, bộ kiểm thử tự động (`pytest`), bộ kết quả benchmark khách quan (kể cả kết quả bão hòa ở 4 vCPU). |
| **1.5 Bố cục báo cáo** | 0,5 | Tóm tắt nội dung 5 chương (1 đoạn ngắn mỗi chương). |

---

### Chương 2: Cơ sở kỹ thuật (~10–12 trang) — **Phúc Bảo**
*Mục tiêu: trình bày ngắn gọn, đúng trọng tâm các công nghệ thực sự dùng trong Chương 3 (mỗi mục có sơ đồ minh họa hoặc bảng so sánh, không chép sách giáo khoa lan man).*

| Tiểu mục | Trang | Nội dung cần viết cụ thể |
|---|---:|---|
| **2.1 Kiến trúc Apache Spark và PySpark** | 2,5 | Driver – Cluster Manager – Executor; cơ chế **Lazy Evaluation**, DAG và **Lineage**; phân biệt **RDD** (dùng cho `runner.py` phân phối `RunConfig`) và **DataFrame / Catalyst Optimizer** (dùng cho `etl.py`); **Wide vs Narrow transformation**, Shuffle và **Adaptive Query Execution (AQE)**; cơ chế **Checkpoint** cắt lineage trong vòng lặp. |
| **2.2 Lưu trữ hướng cột Parquet và kiến trúc Medallion** | 2,0 | So sánh **JSONL vs Parquet** (lưu theo cột, nén Snappy, predicate pushdown, lưu sẵn schema — giải thích trực tiếp cho kết quả `bd2`). Kiến trúc **Medallion 3 tầng**: Bronze (thô JSONL) → Silver (làm sạch, che PII, chuẩn hóa) → Gold (tập chia, cờ Window Functions, điểm AI). |
| **2.3 Apache Arrow và `mapInPandas` trong PySpark** | 2,0 | Vì sao Python UDF truyền thống chậm (tuần tự hóa pickle từng dòng, dễ nạp lại mô hình nhiều lần). Cơ chế chuyển đổi dữ liệu không sao chép qua **Apache Arrow** và cách `mapInPandas` xử lý theo lô (`Iterator[pd.DataFrame]`) giúp nạp trọng số Transformer **đúng 1 lần trên mỗi worker**. |
| **2.4 Spark MLlib ALS cho phản hồi ngầm (Implicit Feedback)** | 1,5 | Công thức ALS (Hu, Koren, Volinsky 2008): ma trận độ tin cậy $c_{ui} = 1 + \alpha r_{ui}$, tối ưu luân phiên song song trên Spark MLlib (`implicitPrefs=True`), khác biệt cốt lõi so với triển khai `implicit` (Cython/CPU 1 máy). |
| **2.5 Mô hình ngôn ngữ ViSoBERT và phát hiện review rác** | 1,5 | Kiến trúc XLM-RoBERTa tối ưu cho tiếng Việt mạng xã hội/TMĐT (`uitnlp/visobert`, không cần tách từ), tập chuẩn ViSpamReviews, và cách tích hợp mô hình đã huấn luyện sẵn (`visolex/visobert-spam-binary`) như một bước **Data Enrichment** trong pipeline dữ liệu lớn. |
| **2.6 Phương pháp đánh giá hiệu năng và chất lượng** | 1,5 | Thước đo Big Data: thời gian thực thi ($T_p$), thông lượng (review/giây), **Speedup** $S_p = T_1/T_p$, **Efficiency** $E_p = S_p/p$, **định luật Amdahl** và hiệu ứng nghẽn đuôi (*straggler*). Thước đo gợi ý: NDCG@K, Recall@K, Jaccard@10, khoảng tin cậy Bootstrap 95% (1.000 lần). |

---

### Chương 3: Đề xuất phương pháp (~10–12 trang) — **An Bình (3.1–3.2) + Phúc Bảo (3.3–3.6)**
*Mục tiêu: trình bày rõ hệ thống được thiết kế ra sao và **vì sao** nhóm chọn từng quyết định kỹ thuật.*

| Tiểu mục | Trang | Người viết | Nội dung cần viết cụ thể |
|---|---:|---|---|
| **3.1 Kiến trúc tổng thể hệ thống** | 1,5 | **An Bình** | Vẽ sơ đồ khối End-to-End: `Crawler → Bronze JSONL → Silver Parquet → Gold (Splits + Flags + AI Scores) → MLlib ALS / Spark Runner / Benchmark → JSON & Biểu đồ`. Bảng mô tả 6 module trong `bigdata/` (`config.py`, `etl.py`, `spark_als.py`, `runner.py`, `benchmark.py`, `spark_ai.py`, `visobert.py`, `report.py`). |
| **3.2 Thu thập, làm sạch và đặc điểm tập dữ liệu Tiki** | 2,5 | **An Bình** | Quy trình thu thập có kiểm soát (`crawler/`, giãn cách ≥ 1,5 s, giả danh hóa, che SĐT/email); lược đồ 2 bảng JSONL (9 trường review, 15 trường sản phẩm); bảng thống kê tổng quan (408.160 → 353.035 review, 227.557 user, 347.901 cặp, 88% 5★, 60,5% không nội dung, mật độ 0,02%, sách 63,4%) kèm **4 hình `h1–h4`** (`results/figures/`). |
| **3.3 Thiết kế pipeline PySpark ETL & đối khớp 100% (`etl.py`)** | 2,5 | **Phúc Bảo** | Trình bày 6 bước: đọc schema rõ → `dropDuplicates` → che PII bằng regex + lưu cờ `had_phone/had_email` trước khi che → nhị phân hóa bằng Window `row_number()` → chia thời gian bằng **phân vị chính xác** (`t_val = 06/11/2023`, `t_test = 02/12/2024`) → vòng lặp `k-core` (0, 2, 3, 5) có `checkpoint()` mỗi vòng; bộ 3 cờ Window Functions (`dup_content`, `promo`, `burst`); cơ chế đối chiếu tự động `compare_parity` (115 trường). |
| **3.4 Spark MLlib ALS và phân phối thí nghiệm RDD (`spark_als.py`, `runner.py`)** | 2,0 | **Phúc Bảo** | Ánh xạ `user_id`/`product_id` (int64) → chỉ số liên tiếp int32 bằng Window; loại sản phẩm đã xem bằng `left_anti` join; thiết kế hàm thuần `RunConfig` để phân phối trên Spark RDD kèm `broadcast` bảng cờ và cơ chế **resume/skip** an toàn khi phiên Colab/Kaggle bị ngắt. |
| **3.5 Làm giàu văn bản phân tán bằng `mapInPandas` + ViSoBERT (`spark_ai.py`, `visobert.py`)** | 2,0 | **Phúc Bảo** | **Tối ưu 3 lớp**: (1) lọc sớm **213.440** (60,5%) review rỗng ngay tại Spark SQL; (2) nạp chặt checkpoint cố định revision `fe092af8` (`strict=True`, đủ 201 tensor) 1 lần trên mỗi worker qua cache tiến trình; (3) xuất tầng Gold Parquet (`review_ai_scores.parquet`, `pair_ai_scores.parquet`) **loại bỏ hoàn toàn cột văn bản** để bảo vệ quyền riêng tư. |
| **3.6 Tổng hợp các quyết định kỹ thuật & kiểm soát chất lượng** | 1,0 | **Phúc Bảo** | Bảng 5 quyết định thiết kế then chốt (Phân vị chính xác vs `approxQuantile`; Checkpoint k-core; Không partition theo `category` do lệch 63,4% sách; Lọc sớm dòng rỗng trước AI; Chạy AI cục bộ/Kaggle + kiểm thử tự động `pytest` & `report.py`). |

---

### Chương 4: Thực thi và so sánh (~12–15 trang) — **An Bình (4.1, 4.4) + Phúc Bảo (4.2, 4.3, 4.5, 4.6)**
*Mục tiêu: trình bày đầy đủ số liệu thật (lấy ở Mục 3 bên dưới), chèn đủ 5 hình `bd1–bd5` và **phân tích nguyên nhân kỹ thuật đằng sau từng con số**.*

| Tiểu mục | Trang | Người viết | Nội dung, bảng & biểu đồ bắt buộc |
|---|---:|---|---|
| **4.1 Môi trường thực nghiệm và quy trình chạy** | 1,5 | **An Bình** | Bảng cấu hình Kaggle Notebook (4 vCPU, GPU Tesla T4, PySpark 3.5+, Python, PyTorch, `transformers==4.57.6`), cấu trúc thư mục Medallion, ảnh chụp notebook chạy thành công và ảnh kết quả kiểm thử `pytest -q` (106 passed). |
| **4.2 Kiểm chứng độ chính xác PySpark ETL so với Pandas** | 2,0 | **Phúc Bảo** | Bảng đối chiếu từ `etl_summary.json` & `parity_check.json`: **115/115 trường khớp (`all_match: true`, 0 sai lệch)** trên toàn bộ 8 bản chia và 3 cờ; thời gian PySpark ETL toàn bộ 8 bản chia: `115,33 s`. |
| **4.3 Đối chiếu Spark MLlib ALS và `implicit` ALS** | 2,0 | **Phúc Bảo** | Bảng kết quả `all_0core` (6.447 user) và `all_2core` (3.206 user) từ `spark_als_summary.json` kèm CI 95%; phân tích: Spark ALS đạt NDCG@10 ngang/nhỉnh hơn `implicit` (`0,0218` vs `0,0176` ở 0-core; `0,0306` vs `0,0290` ở 2-core); Jaccard gốc vs lọc (`0,296` / `0,423`) gần bằng nhiễu đổi seed (`0,301` / `0,428`). Đối chiếu Runner Spark 12 cấu hình pilot (`43,06 s`): Popular & ItemKNN khớp NDCG@10 tới 4 chữ số thập phân. |
| **4.4 So sánh hiệu năng Pandas vs PySpark, tối ưu Spark và Scaling** | 4,0 | **An Bình** | **3 bảng + 3 hình `bd1`, `bd2`, `bd3`** từ `benchmark_summary.json`:<br/>• **`bd1` (Điểm hòa vốn):** 1× Pandas nhanh hơn (`20,03 s` vs `29,62 s`, `0,68×`) do overhead khởi tạo Spark; lên 5× Spark nhanh **`2,23×`** (`45,06 s` vs `100,56 s`); lên 10× (3,53 triệu dòng) Spark nhanh **`3,12×`** (`65,21 s` vs `203,20 s`, RAM thấp hơn).<br/>• **`bd2` (Spark Tuning trên 5×):** `JSONL 200p` (`96,54 s`) → `Parquet 200p` (`75,85 s`, -21%) → `Parquet + 8p + AQE` (`41,01 s`, **giảm 57,5%, nhanh 2,35×**).<br/>• **`bd3` (Strong Scaling Runner 6 cấu hình):** 1 core `47,07 s` → 2 cores `25,62 s` (`1,84×`, hiệu suất 91,9%) → 4 cores `26,02 s` (`1,81×`, hiệu suất 45,2%). **Phân tích nguyên nhân bão hòa:** hiệu ứng *straggler* (2 task ALS dài chiếm phần lớn thời gian, định luật Amdahl) + đặc điểm 4 vCPU (2 nhân vật lý Hyper-Threading) của Kaggle. |
| **4.5 Kết quả làm giàu văn bản phân tán bằng `mapInPandas` + ViSoBERT** | 3,5 | **Phúc Bảo** | **2 bảng + 2 hình `bd4`, `bd5`** từ `ai_enrichment_summary.json`:<br/>• Lọc sớm `213.440 / 353.035` dòng rỗng (60,5%); chấm `139.595` review có chữ trên **GPU T4** trong `203,43 s` (**`686,22 review/giây`**, nhanh gấp **128 lần** so với 1 core CPU `5,36 rev/s`).<br/>• **Scaling CPU (`bd4`, mẫu 1.200 dòng):** 1 core `223,89 s` (`5,36 rev/s`) → 2 cores `123,43 s` (`9,72 rev/s`, `1,81×`, hiệu suất 90,7%) → 4 cores `119,45 s` (`10,05 rev/s`, `1,87×`, hiệu suất 46,9%), cả 3 mức core khớp tuyệt đối `360/1.200` dòng gắn cờ (tính tất định).<br/>• **Phân tích kết quả làm giàu (`bd5`):** `44.467 / 139.595` (31,85%) review có chữ bị gắn cờ nghi rác; tỉ lệ nghi rác tăng dần theo số sao (2★ `14,3%` → 3★ `16,9%` → 4★ `29,8%` → **5★ `33,6%`**), phù hợp hiện tượng đánh giá 5 sao hình thức/seeding; so sánh với 3 cờ thủ công (`dup_content` 33,5%, `promo` 25,0%, `burst` 35,2%, không cờ 31,8%) và liên hệ kết quả gán nhãn tay B1 (precision luật thủ công chỉ 0–13%). |
| **4.6 Thảo luận tổng hợp và bài học kỹ thuật** | 1,0 | **Phúc Bảo** | Tổng kết bức tranh so sánh: khi nào nên dùng Pandas vs PySpark, vai trò của tuning (giảm >57% thời gian chỉ bằng cấu hình & định dạng lưu trữ), và lợi ích thực tế của `mapInPandas` + lọc sớm SQL cho tác vụ NLP quy mô lớn. |

---

### Chương 5: Tổng kết (~3–4 trang) — **Thiên Bảo** (`chapters/ch5_tong_ket.tex`)

| Tiểu mục | Trang | Nội dung cần viết cụ thể |
|---|---:|---|
| **5.1 Kết quả đạt được** | 1,5 | Bảng đối chiếu 4 mục tiêu ở Chương 1 với kết quả đo được ở Chương 4 (khớp 115/115, nhanh 3,12× ở 10×, tuning giảm 57,5%, ViSoBERT 686 rev/s trên GPU T4, bộ kiểm thử tự động `pytest` qua toàn bộ). |
| **5.2 Hạn chế của đề tài** | 1,0 | Nêu trung thực 4 hạn chế: (1) tập dữ liệu thô 353k dòng còn nhỏ ở mức 1×, phải nhân bản 5×/10× để thử tải; (2) thực nghiệm chạy trên Spark local mode (1 máy Kaggle 4 vCPU), chưa đánh giá độ trễ mạng trên cụm nhiều node vật lý (YARN/Kubernetes); (3) nhãn ViSoBERT dựa trên mô hình tiền huấn luyện ViSpamReviews (chưa fine-tune riêng trên nhãn Tiki); (4) phần benchmark mở rộng 72–144 cấu hình giai đoạn 1 sẽ bổ sung tiếp cho bài toán RecSys. |
| **5.3 Hướng phát triển** | 1,0 | Triển khai trên cụm nhiều node (Spark on Kubernetes / HDFS hoặc MinIO S3); kết hợp Apache Kafka + Spark Structured Streaming chấm điểm nghi rác theo thời gian thực khi người dùng vừa đăng review; sử dụng cột `p_spam` tầng Gold nối trực tiếp vào bộ trọng số phòng thủ của hệ khuyến nghị. |

---

## 2. Kế hoạch làm 4 sản phẩm (lịch gợi ý 5–7 ngày)

| Giai đoạn | Việc cụ thể | Ai làm | Sản phẩm chốt |
|---|---|---|---|
| **Ngày 1–2** | Viết xong **Chương 4** (điền số liệu bảng ở Mục 3 + chèn `bd1–bd5`) và **Chương 3** (vẽ sơ đồ kiến trúc + chèn `h1–h4`) | Phúc Bảo + An Bình | Bản nháp Ch3 + Ch4 |
| **Ngày 3** | Viết xong **Chương 2** (Phúc Bảo), **Tài liệu tham khảo** (An Bình), **Chương 1 + Chương 5** (Thiên Bảo) | Phúc Bảo + An Bình + Thiên Bảo | Bản nháp đủ 5 chương |
| **Ngày 4** | **Thiên Bảo** duyệt theo Checklist Mục 5, ghép thành 1 file Word chuẩn (Times New Roman 13pt, giãn dòng 1.3–1.5, mục lục/danh mục hình/bảng tự động, kiểm tra đủ ≥ 40 trang) | Thiên Bảo (chính) + nhóm sửa góp ý | **File Word hoàn chỉnh** |
| **Ngày 5** | Làm **Slide PPT (~20 slide)** từ bản Word (template nhóm) + duyệt slide | Phúc Bảo + An Bình làm; Thiên Bảo duyệt | **File PPT hoàn chỉnh** |
| **Ngày 6** | Quay **Video Demo (4–5 phút)** và **Video Thuyết trình (12–15 phút)** | Phúc Bảo quay Demo; cả 3 quay Thuyết trình; Thiên Bảo ghép & kiểm âm thanh/hình | **2 file Video hoàn chỉnh** |

### Khung Slide PPT (~20 slide)
- Slide 1–2: Tiêu đề, thành viên, mục lục *(Thiên Bảo)*
- Slide 3–4: Chương 1 — Bối cảnh thực tiễn Tiki (88% 5★, 60,5% không chữ) & vì sao cần Big Data *(Thiên Bảo)*
- Slide 5–7: Chương 2 — Kiến trúc Spark/AQE, Medallion Parquet, `mapInPandas` Arrow & ViSoBERT *(Phúc Bảo)*
- Slide 8–10: Chương 3 — Kiến trúc tổng thể End-to-End, dữ liệu Tiki (`h1`, `h4`), thiết kế ETL + 5 quyết định kỹ thuật *(An Bình + Phúc Bảo)*
- Slide 11–16: Chương 4 — Parity 115/115, Spark MLlib ALS vs `implicit`, Pandas vs Spark (`bd1`), Spark Tuning (`bd2`), Strong Scaling (`bd3`), ViSoBERT `mapInPandas` (`bd4`, `bd5`) *(An Bình + Phúc Bảo)*
- Slide 17–19: Chương 5 — Tổng kết kết quả, phân tích trung thực hạn chế (bão hòa 4 vCPU, local mode) & hướng mở rộng *(Thiên Bảo)*
- Slide 20: Cảm ơn & Hỏi đáp *(Thiên Bảo)*

### Kịch bản Video Demo (4–5 phút — zoom chữ 125%, không lộ nội dung review)
1. **0:00–0:45:** Giới thiệu cấu trúc repo (`bigdata/`, `tests/bigdata/`, `results/bigdata/`) và chạy lệnh `pytest -q` trên terminal cho thấy toàn bộ test đều xanh.
2. **0:45–2:30:** Mở notebook `bigdata/notebooks/ie212_colab.ipynb` trên Kaggle (đã chạy sẵn để mượt, hoặc chạy nhanh 1 cell kiểm tra `bigdata.report`): lướt qua 5 khối — ETL Medallion + `parity_check` (`115/115`), Spark MLlib ALS, Spark RDD Runner, Benchmark 1×/5×/10× + Tuning, và `mapInPandas` + ViSoBERT (chỉ rõ lọc sớm 60,5% dòng rỗng & tốc độ 686 rev/s trên GPU T4).
3. **2:30–3:30:** Mở trực tiếp 2 file JSON (`parity_check.json`, `ai_enrichment_summary.json`) chứng minh số liệu thật, hoàn toàn tổng hợp, không lưu văn bản review.
4. **3:30–4:30:** Mở lần lượt 5 biểu đồ `bd1–bd5` và chốt nhanh 3 con số đắt giá nhất (`3,12×` ở 10×, tuning giảm `57,5%`, GPU `686 rev/s`).

---

## 3. Kho số liệu thật đã kiểm chứng (dùng trực tiếp cho Chương 1, 3, 4, 5)

### 3.1 Tổng quan dữ liệu & PySpark ETL (`etl_summary.json`, `parity_check.json`)
- Thời gian chạy toàn bộ PySpark ETL (8 bản chia + 3 cờ): **`115,33 giây`** (`engine: pyspark`).
- Kiểm tra đối khớp PySpark vs Pandas: **`"all_match": true`**, **`115/115` trường khớp**, `0` sai lệch.
- Quy mô dữ liệu: `408.160` dòng thô → **`353.035`** review sau lọc trùng (`227.557` user, `7.360` sản phẩm có review / `15.336` sản phẩm, `347.901` cặp tương tác, `3.717` cặp có ≥ 2 review).
- Phân bố sao 1–5★: `5.016` · `2.376` · `5.366` · `29.656` · `310.621` (**5★ = 88,0%**).
- Review có SĐT / email trước khi che: `5` / `2`. Không có nội dung: **`213.440` (60,5%)**; có nội dung: **`139.595` (39,5%)**.
- Mốc chia thời gian chính xác: `t_val = 06/11/2023` (80%), `t_test = 02/12/2024` (90%).

### 3.2 Benchmark Pandas vs PySpark (`benchmark_summary.json` → `bd1_pandas_vs_spark.png`)
| Quy mô | Số dòng review | Số cặp 2-core | Pandas (giây) | Pandas Peak Py / RSS (MB) | PySpark (giây) | PySpark RSS (MB) | Tỉ số tốc độ (Pandas / Spark) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **1×** | 353.035 | 173.263 | 20,03 | 343,1 / 679,5 | 29,62 | 632,3 | **0,68×** *(Pandas nhanh hơn)* |
| **5×** | 1.765.175 | 878.206 | 100,56 | 1.713,0 / 1.768,3 | 45,06 | 1.617,8 | **2,23×** *(Spark nhanh hơn)* |
| **10×** | 3.530.350 | 1.757.468 | 203,20 | 3.398,3 / 3.277,3 | 65,21 | 3.085,8 | **3,12×** *(Spark nhanh hơn)* |

### 3.3 Tối ưu cấu hình Spark trên quy mô 5× — 1,76 triệu dòng (`bd2_spark_tuning.png`)
| Cấu hình | Định dạng | `shuffle_partitions` | AQE | Thời gian (giây) | Giảm so với cấu hình gốc |
|---|---|---:|---|---:|---:|
| `naive_jsonl_200p` | JSONL | 200 | Tắt | 96,54 | — |
| `parquet_200p` | Parquet | 200 | Tắt | 75,85 | -21,4% |
| `parquet_tuned` | Parquet | 8 | Bật | **41,01** | **-57,5% (nhanh gấp 2,35×)** |

### 3.4 Strong Scaling Runner Spark RDD — 6 cấu hình (`bd3_core_scaling.png`) & Pilot 12 cấu hình (`runner_summary.json`)
- Runner Pilot trọn bộ 12 cấu hình (`local[*]`, 4 vCPU): **`43,06 giây`**; Popular và ItemKNN khớp NDCG@10 tới **4 chữ số thập phân** với bản Pandas (`0,0024` / `0,0016`; `0,0247` / `0,0239` ở 0-core).
- Scaling theo số core (6 cấu hình):

| Số CPU cores | Thời gian (giây) | Speedup ($T_1 / T_n$) | Hiệu suất ($E_n$) |
|---:|---:|---:|---:|
| 1 | 47,07 | 1,00× | 100,0% |
| 2 | 25,62 | **1,84×** | **91,9%** |
| 4 | 26,02 | 1,81× | 45,2% *(bão hòa)* |

### 3.5 Đối chiếu Spark MLlib ALS vs `implicit` ALS (`spark_als_summary.json`)
| Bản chia (warm val) | Spark ALS gốc (NDCG@10) | Spark ALS lọc | `implicit` ALS gốc | `implicit` ALS lọc | Jaccard gốc vs lọc | Jaccard đổi seed 0→1 | Thời gian Spark ALS (gốc) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `all_0core` (6.447 user) | 0,0218 [0,0193; 0,0244] | 0,0220 | 0,0176 | 0,0167 | 0,296 | 0,301 | 247,0 s |
| `all_2core` (3.206 user) | 0,0306 [0,0267; 0,0343] | 0,0333 | 0,0290 | 0,0281 | 0,423 | 0,428 | 62,1 s |

### 3.6 Làm giàu văn bản phân tán bằng `mapInPandas` + ViSoBERT (`ai_enrichment_summary.json` → `bd4`, `bd5`)
- Mô hình: `visolex/visobert-spam-binary` (revision `fe092af8`, nạp chặt `strict=True`, đủ 201 tensor).
- Lọc sớm ở Spark SQL: bỏ `213.440` review không nội dung (60,5%); suy luận **`139.595`** review có nội dung.
- Chạy toàn bộ trên **GPU T4**: **`203,43 giây`** → thông lượng **`686,22 review/giây`** (nhanh gấp **128 lần** 1 core CPU).
- Kết quả phát hiện (`threshold = 0,5`): **`44.467 / 139.595`** review có chữ bị gắn cờ nghi rác (**31,85%** review có chữ; 12,60% toàn bộ review). `p_spam` trung bình `0,3211`, trung vị `0,0403`, p75 `0,7837`, p90 `0,9793`.
- **Tỉ lệ AI gắn cờ theo số sao (`bd5`):** 1★ `19,52%` · 2★ `14,26%` · 3★ `16,87%` · 4★ `29,82%` · **5★ `33,56%`**.
- **Tỉ lệ AI gắn cờ theo 3 cờ thủ công (`bd5`):** `dup_content` `33,45%` (`736/2.200`) · `promo` `25,00%` (`172/688`) · `burst` `35,21%` (`1.521/4.320`) · không cờ thủ công `31,76%` (`42.232/132.986`).
- **CPU Strong Scaling (`bd4`, mẫu cố định 1.200 review có nội dung):**

| Số CPU cores | Số cờ phát hiện | Thời gian (giây) | Thông lượng (rev/s) | Speedup | Hiệu suất |
|---:|---:|---:|---:|---:|---:|
| 1 | 360 | 223,89 | 5,36 | 1,00× | 100,0% |
| 2 | 360 | 123,43 | 9,72 | **1,81×** | **90,7%** |
| 4 | 360 | 119,45 | 10,05 | **1,87×** | 46,9% |

---

## 4. Checklist duyệt cuối của trưởng nhóm (Thiên Bảo)

- [ ] **Đủ cấu trúc & độ dài:** đúng 5 chương bắt buộc, tổng số trang **≥ 40 trang** (không tính bìa, lời cảm ơn quá dài), có Mục lục, Danh mục hình, Danh mục bảng tự động.
- [ ] **100% khớp số thật:** mọi con số trong Chương 1, 3, 4, 5 khớp đúng Mục 3 ở trên (từ `results/bigdata/*.json` và `results/prep_summary.json`).
- [ ] **Đủ 9 hình rõ nét:** `h1–h4` (Chương 3) và `bd1–bd5` (Chương 4), mỗi hình có số thứ tự, chú thích và 1–2 đoạn phân tích ngay bên dưới.
- [ ] **Phân tích có chiều sâu:** giải thích rõ (1) điểm hòa vốn 1× vs 5×/10×, (2) vì sao tuning giảm 57,5% thời gian, (3) vì sao 4 vCPU bão hòa, (4) vì sao lọc sớm SQL + `mapInPandas` GPU đạt 686 rev/s.
- [ ] **Quyền riêng tư:** không có bất kỳ trích đoạn review cá nhân hay `user_id` gốc nào trong Word, PPT, Video Demo và Video Thuyết trình.
- [ ] **Đủ 4 sản phẩm nộp:** Word (`.docx` + xuất `.pdf` kiểm lỗi nhảy trang), PPT (`.pptx`), Video Demo (`.mp4`), Video Thuyết trình (`.mp4`).
