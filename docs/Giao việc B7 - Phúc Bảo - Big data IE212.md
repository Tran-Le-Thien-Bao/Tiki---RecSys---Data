# Giao việc B7: Big data IE212 (chạy ra kết quả thật) + sửa Chương 4

**Người làm:** Nguyễn Hồ Phúc Bảo · **Người duyệt:** Trần Lê Thiên Bảo
**Hạn:** ____________ (Thiên Bảo điền) · **Nhánh:** `feat/B7-bigdata-results`
**Đặc tả gốc:** `docs/DO_AN.md` mục 4 · `bigdata/README.md` · **Lộ trình:** `docs/Lộ trình dự án.md`

---

## 0. Việc này nằm ở đâu trong dự án

```mermaid
flowchart LR
    X["Đã xong<br/>dữ liệu · 3 mô hình · pilot<br/>code bigdata (Phúc Bảo, 26/11)"]:::done
    B1["B1. Gán nhãn → chốt λ<br/>XONG"]:::done
    B3["B3. Giai đoạn 1<br/>(An Bình)"]:::doing
    B6["B6. Giai đoạn 2<br/>810 lần huấn luyện"]:::todo
    B7["B7. BIG DATA IE212<br/>⬅ BẠN Ở ĐÂY"]:::here
    B8["B8. Báo cáo cuối kỳ<br/>DS300 + IE212"]:::todo
    X --> B7
    B3 --> B6
    B7 -- "runner chạy song song" --> B6
    B7 --> B8
    B6 --> B8
    B1 -. "số liệu cho Chương 4" .-> B8
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef here fill:#fff3cd,stroke:#e0a800,stroke-width:3px;
    classDef doing fill:#fff3cd,stroke:#e0a800;
    classDef todo fill:#f1f3f5,stroke:#868e96;
```

**Thứ tự làm:**

| Phần | Việc | Khi nào | Thời gian ước tính |
|---|---|---|---|
| **A** | Đưa dữ liệu lên Drive, mở notebook trên Colab hoặc Kaggle | làm ngay | 30 phút |
| **B** | Chạy notebook, kiểm tra từng kết quả theo tiêu chí | làm ngay | nửa ngày |
| **C** | Đo tăng tốc khi chạy giai đoạn 1 bằng Spark | sau khi An Bình chạy xong phần A của B3 | nửa ngày |
| **D** | Đưa kết quả về repo (chỉ file tổng hợp) | sau B, C | 1 giờ |
| **E** | Sửa Chương 4 và đoạn kappa trong báo cáo | song song | nửa ngày |

---

## 1. Việc này để làm gì

- `results/bigdata/` hiện **vẫn trống**, tức phần IE212 chưa có con số thật nào để đưa vào báo cáo.
- GV IE212 sẽ hỏi "dữ liệu có lớn không?". Câu trả lời thật là:
  - dữ liệu thô nhỏ (prep bằng pandas mất khoảng 20 giây);
  - phần nặng là **khoảng 950 lần huấn luyện độc lập**, nên Spark dùng để chạy song song chúng;
  - nhân bản dữ liệu 1×/5×/10× để thử khi dữ liệu lớn lên.

  Phần C của việc này tạo ra con số đo được cho câu trả lời đó.
- Code đã có từ 26/11 (do bạn viết). Việc lần này là **chạy, kiểm tra và ghi lại kết quả**, không viết thêm tính năng.

---

## 2. Quy tắc bắt buộc

1. **Không đưa dữ liệu lên chỗ công khai.**
   - File thô chỉ để trên Drive **chỉ chia sẻ cho 4 thành viên**, hoặc Kaggle Dataset ở chế độ **Private**.
   - Không tạo Kaggle Dataset công khai. Không chia sẻ link Drive ở chế độ "ai có link cũng xem được".
2. Không commit `data/`, `*.parquet`, `per_user.parquet` hay notebook còn output. Trước khi commit notebook: **Edit → Clear all outputs**.
3. Không in nội dung review hay `user_id` trong notebook. Chỉ in số tổng hợp.
4. Không đổi `recsys/config.py`: λ, từ khóa và ngưỡng cờ đã chốt ở B1.
5. **Không bịa số:** con số nào trong báo cáo IE212 cũng phải có trong một file JSON ở `results/bigdata/`.

---

## 3. Phần A: chuẩn bị Colab hoặc Kaggle

### 3.1 Dữ liệu

1. Xin Thiên Bảo file `tiki_data_raw.zip` (khoảng 19 MB).
2. Giải nén vào Drive sao cho có đúng 2 đường dẫn sau (notebook đọc ở đây):
   ```
   MyDrive/tiki-recsys/data/raw/reviews_anonymized.jsonl
   MyDrive/tiki-recsys/data/raw/products.jsonl
   ```
   File zip đã chứa sẵn thư mục `data/raw/`, nên chỉ cần giải nén vào `MyDrive/tiki-recsys/`.

### 3.2 Chọn Colab hay Kaggle

| | Colab miễn phí | Kaggle Notebook (CPU) |
|---|---|---|
| Số CPU | thường 2 | **4** |
| Phù hợp | phần B | **phần C** (đo tăng tốc 1–2–4 core cần 4 core) |

Kaggle: tạo Dataset **Private** tên `tiki-recsys-raw` chứa thư mục `raw/`, rồi thêm Dataset đó vào notebook (notebook đã có sẵn đường dẫn `/kaggle/input/tiki-recsys-raw`).

### 3.3 Nếu repo đã chuyển sang Private

Cell 3 của notebook `git clone` repo. Repo riêng tư thì cần token:

1. Tạo token trên GitHub: Settings → Developer settings → Fine-grained token, chỉ quyền **Read** cho repo này.
2. Colab: biểu tượng chìa khóa (Secrets) ở thanh trái → thêm `GH_TOKEN`. Kaggle: Add-ons → Secrets.
3. Sửa dòng clone thành:
   ```python
   from google.colab import userdata          # Kaggle: from kaggle_secrets import UserSecretsClient
   TOKEN = userdata.get("GH_TOKEN")
   !git clone -b {BRANCH} https://{TOKEN}@github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data.git {REPO_DIR}
   ```
**Không** dán token thẳng vào notebook, và không commit token.

---

## 4. Phần B: chạy notebook và kiểm tra kết quả

Mở `bigdata/notebooks/ie212_colab.ipynb`, chạy lần lượt từ cell 1 đến cell 16. Sau mỗi bước, đối chiếu với tiêu chí dưới đây. **Bước nào không đạt thì dừng lại, ghi lỗi và báo Thiên Bảo**, không chạy tiếp rồi lấy số.

| Bước | Lệnh (trong notebook) | File kết quả | Tiêu chí đạt |
|---|---|---|---|
| 1. ETL + parity | `bigdata.etl --star all pos45 --k 0 2 3 5` | `etl_summary.json`, `parity_check.json` | `"all_match": true`, `mismatches` rỗng. Tức là Spark ra **đúng từng số** như pandas: số review, số sao, mốc thời gian, 8 bản chia, số cờ. |
| 2. ALS Spark vs implicit | `bigdata.spark_als --k 0 2 --seeds 0 1` | `spark_als_summary.json` | Chạy hết, có NDCG@10 cho cả hai thư viện. Hai thư viện **không cần ra bằng nhau** (cách tối ưu khác nhau), nhưng phải cùng bậc độ lớn. Nếu Spark ALS thấp hơn 10 lần thì báo lại. |
| 3. Runner pilot | `bigdata.runner --suite pilot --mode spark` | `runner_summary.json` | Popular và ItemKNN (không ngẫu nhiên) phải ra **NDCG@10 trùng 4 chữ số thập phân** với `results/pilot/pilot_summary.json`. ALS được phép lệch nhẹ. |
| 4. Benchmark | `bigdata.benchmark --scales 1 5 10` | `benchmark_summary.json`, `figures/bd1–bd3.png` | Có đủ 3 hình; số ở 1× khớp số dòng thật. |
| 5. AI trên Spark (Mục 7 notebook) | `bigdata.spark_ai --device auto --bench-cores 1 2 4 --bench-sample 1200` | `ai_enrichment_summary.json`, `figures/bd4_ai_spark_scaling.png`, `figures/bd5_ai_enrichment_overview.png` | Chấm đủ ~139k review có nội dung (lọc bỏ ~60,5% review rỗng ở Spark SQL); có đủ số liệu scaling & 2 hình `bd4–bd5`; tuyệt đối không in/ghi nội dung review. Nếu có đặt `mau_gan_nhan.csv` ở `DATA_DIR/labels/` riêng tư thì tự ra thêm bảng đối chiếu B1. |

**Bảng so sánh bước 3** (bạn tự điền, dán vào mô tả PR):

| Cấu hình | NDCG@10 pilot gốc (pandas) | NDCG@10 runner Spark | Trùng? |
|---|---|---|---|
| Popular 0-core gốc | lấy từ `pilot_summary.json` | | |
| ItemKNN 0-core gốc | | | |
| Popular 2-core gốc | | | |
| ItemKNN 2-core gốc | | | |

Hết phiên Colab giữa chừng thì chạy lại cell 1–5 rồi chạy tiếp bước đang dở. Runner tự bỏ qua các lần chạy đã có `summary.json` trên Drive.

---

## 5. Phần C: đo tăng tốc trên giai đoạn 1 (điểm nhấn của IE212)

**Ý tưởng:** chạy **cùng một danh sách 72 cấu hình giai đoạn 1** theo 2 cách (tuần tự và Spark) trên **cùng một máy**, rồi so sánh thời gian. Kết quả metric hai bên phải giống nhau.

Làm trên **Kaggle (4 CPU)**, sau khi An Bình báo đã chạy xong phần A của B3:

```python
R = Path("/kaggle/working/results_c")
!python -m bigdata.runner --suite stage1 --mode sequential --no-resume --data-dir "{DATA_DIR}" --results-dir "{R}/seq"
!python -m bigdata.runner --suite stage1 --mode spark --master "local[1]" --no-resume --data-dir "{DATA_DIR}" --results-dir "{R}/spark1"
!python -m bigdata.runner --suite stage1 --mode spark --master "local[2]" --no-resume --data-dir "{DATA_DIR}" --results-dir "{R}/spark2"
!python -m bigdata.runner --suite stage1 --mode spark --master "local[4]" --no-resume --data-dir "{DATA_DIR}" --results-dir "{R}/spark4"
```

- **Bắt buộc `--no-resume`.** Không có cờ này thì runner bỏ qua các lần đã chạy, và thời gian đo được là sai.
- Mỗi thư mục có `runner_summary.json` với `elapsed_s` (tổng thời gian) và `n_configs`.
- Tính **tốc độ tăng = elapsed_s(seq) / elapsed_s(spark k core)**, rồi vẽ hình `bd6_runner_speedup.png` cùng phong cách với `bd1–bd5` (tránh trùng số với `bd4_ai_spark_scaling.png`).
- **Kiểm tra đúng:** với Popular và ItemKNN, NDCG@10 trung bình của từng `run_id` phải trùng giữa `seq` và `spark4`. Cũng phải trùng với kết quả An Bình chạy trên máy (`results/stage1/` trong repo).
- Ghi tất cả vào `results/bigdata/runner_speedup.json`:
  ```json
  {"n_configs": 72, "machine": "Kaggle CPU 4 core",
   "elapsed_s": {"sequential": ..., "spark_1": ..., "spark_2": ..., "spark_4": ...},
   "speedup": {"spark_1": ..., "spark_2": ..., "spark_4": ...},
   "metrics_identical_popular_itemknn": true}
  ```
- **Viết trung thực:** nếu tốc độ tăng thấp (ví dụ chỉ 1,5 lần trên 4 core) thì ghi đúng như vậy và giải thích. Lý do có thể là ALS chiếm phần lớn thời gian, hoặc Spark tốn thời gian khởi động. Kết quả âm vẫn là kết quả.

Khi B2 merge (đủ 6 mô hình, 144 cấu hình), chạy lại phần C nếu còn thời gian. Nếu An Bình thấy chạy trên máy quá lâu thì bạn chạy hộ phần C của B3 bằng `--mode spark` vào `--results-dir` riêng, rồi gửi lại thư mục `stage1/`.

---

## 6. Phần D: đưa kết quả về repo

1. Tải từ Drive hoặc Kaggle về, chép vào `results/bigdata/` **chỉ các file sau**:
   ```
   etl_summary.json  parity_check.json  spark_als_summary.json
   runner_summary.json  benchmark_summary.json  ai_enrichment_summary.json
   runner_speedup.json  (sau phần C)
   figures/bd1_pandas_vs_spark.png       figures/bd2_spark_tuning.png
   figures/bd3_core_scaling.png          figures/bd4_ai_spark_scaling.png
   figures/bd5_ai_enrichment_overview.png
   figures/bd6_runner_speedup.png        (sau phần C)
   ```
2. Không chép các thư mục `pilot/`, `stage1/`, `bronze/`, `silver/`, `gold/` hay file `.parquet` nào.
3. Nộp PR:

```powershell
git checkout main; git pull
git checkout -b feat/B7-bigdata-results
# chép file vào results/bigdata/ như trên
git add results/bigdata/*.json results/bigdata/figures/*.png
git status        # kiểm tra: không có .parquet, không có data/
git commit -m "B7: kết quả IE212 (parity, ALS Spark, runner, benchmark, speedup)"
git push -u origin feat/B7-bigdata-results
# mở PR vào main, người duyệt: Thiên Bảo
```

**Mô tả PR cần có:** bảng so sánh ở mục 4, bảng tốc độ tăng ở mục 5, và ghi chú máy đã chạy (Colab/Kaggle, số CPU).

---

## 7. Phần E: sửa phần báo cáo của bạn (DS300)

### 7.1 Chương 4: đoạn "NDCG giảm nhẹ khi lọc"

Bản cũ viết "chưa kết luận vì bộ gắn cờ chưa được kiểm bằng nhãn tay". Giờ đã có nhãn (B1), sửa lại như sau:

- Pilot lọc 2 cờ `dup_content ∪ promo`. Theo nhãn tay, độ chính xác của `dup_content` là **0/100** và của `promo` là **13/100**.
- Vậy **phần lớn tương tác bị lọc trong pilot là review thật**. Điều này **khớp với giả thuyết** NDCG giảm nhẹ vì mô hình mất dữ liệu thật.
- Viết là "khớp với giả thuyết", **không viết "đã chứng minh"**: pilot không đo trực tiếp nguyên nhân.

### 7.2 Đoạn gán nhãn chéo (thuộc phần của bạn theo `docs/DO_AN.md`)

Dán nguyên văn output 2 lệnh dưới đây và diễn giải:

```powershell
python -m recsys.mitigation.label_sample lambda
python -m recsys.mitigation.label_sample kappa
```

Kết quả hiện có:
- λ: `dup_content` 0 (100 dòng), `promo` 0,13 (100 dòng), `burst` 0,033 (30 dòng).
- Kappa **0,626** trên 68 dòng chung, tỉ lệ đồng ý 92,6%.
- Kappa ≥ 0,6 nên tiêu chí gán nhãn đủ nhất quán để dùng.

Diễn giải cần nêu:
- **λ thấp nghĩa là cả 3 luật gắn cờ bắt nhầm nhiều.** Vì vậy trọng số tin cậy sẽ chỉ giảm nhẹ (w thấp nhất khoảng 0,84).
- **λ của burst chỉ dựa trên 30 dòng**, vì 70/100 review bị gắn cờ burst không có nội dung để đọc. Khoảng tin cậy 95% (Wilson) của nó khoảng **0,6%–17%**.
- Hai người lệch nhau ở 5/68 dòng. Ghi số dòng lệch theo từng dấu hiệu (burst 1, dup_content 1, promo 3), **không trích nội dung review**.

---

## 8. Phần xử lý văn bản phân tán bằng AI (đã chốt & ghép vào notebook)

Thiên Bảo đã chốt hướng **PySpark `mapInPandas` + ViSoBERT có sẵn** (`bigdata/spark_ai.py`, Mục 7 trong `bigdata/notebooks/ie212_colab.ipynb`). Trọng tâm vẫn là kỹ thuật Big Data (lọc sớm ở Spark SQL, nạp model 1 lần/worker, đo throughput và speedup theo 1–2–4 cores, ghi Gold Parquet không chứa văn bản), không sửa bộ gắn cờ của DS300. Khuyên bật **GPU T4** khi chạy Mục 7 để chấm toàn bộ ~139k review trong ~2–4 phút.

---

## 9. Xong khi

- [ ] `parity_check.json` có `"all_match": true`.
- [ ] Bảng so sánh mục 4 cho thấy Popular và ItemKNN trùng với pilot.
- [ ] `ai_enrichment_summary.json` và 2 hình `bd4_ai_spark_scaling.png`, `bd5_ai_enrichment_overview.png` có số thật, không lộ nội dung review.
- [ ] `runner_speedup.json` và hình `bd6_runner_speedup.png` (sau phần C) có số thật, metric hai cách chạy trùng nhau.
- [ ] `results/bigdata/` trong repo có đủ file ở mục 6, không có `.parquet`.
- [ ] Notebook (nếu sửa) đã xóa output trước khi commit; không có token trong notebook.
- [ ] Chương 4 và đoạn kappa đã sửa theo mục 7.
- [ ] PR đã được Thiên Bảo duyệt.

Có thắc mắc thì hỏi Thiên Bảo trước khi đổi code trong `bigdata/`.
