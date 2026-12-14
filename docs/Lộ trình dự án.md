# Lộ trình dự án

**Cập nhật:** 14/12/2026 · Mỗi khi xong một bước, cập nhật bảng ở mục 1 và sơ đồ ở mục 2.
**Đặc tả kỹ thuật:** `docs/DO_AN.md` mục 4 · **Giao việc B1:** `docs/Giao việc B1 - An Bình, Phúc Bảo - Gán nhãn tay.md`

---

## 1. Dự án đang ở đâu

| Bước | Nội dung | Trạng thái | Người phụ trách |
|---|---|---|---|
| — | Làm sạch, chia dữ liệu · metric, bootstrap · Popular, ItemKNN, ALS · bộ gắn cờ · pilot · hình h1–h5 | ✅ Xong | — |
| B0 | Dọn nền (sửa `pytest`, cập nhật tài liệu, chốt hướng AI) | ✅ **Xong** (12/2026): đã sửa `pytest`, cập nhật `DO_AN.md`, chốt IE212 làm giàu văn bản phân tán bằng `PySpark mapInPandas + ViSoBERT` (`bigdata/spark_ai.py`) | Thiên Bảo |
| **B1** | **Gán nhãn tay → chốt λ** | ✅ **Xong** (12/2026): λ dup_content 0 · promo 0,13 · burst 0,033; kappa 0,626 (68 dòng) · `docs/Giao việc B1 - An Bình, Phúc Bảo - Gán nhãn tay.md` | An Bình, Phúc Bảo |
| B2 | Cài BPR, MF-BCE, LightFM | ✅ **Xong** (13/12/2026): đã cài `mf_bce`, `bpr`, `lightfm` (PyTorch), 93 test qua, chốt siêu tham số trên val `all_2core` vào `recsys/config.py` | Thiên Bảo |
| B3 | Giai đoạn 1: chọn bản dữ liệu (144 lần huấn luyện) | 🟨 Đã merge phần 3 mô hình nền (72/144 lần, tạm chọn `all_0core`); chờ chạy nốt 3 mô hình B2 · `results/stage1/stage1_summary.json` | An Bình |
| B4 | Sinh dữ liệu tấn công | 🟨 Đã giao (cập nhật 14/12): viết code + test làm ngay; chạy thật **chờ B3 chốt** · `docs/Giao việc B4 - Phú Cường - Viết code tấn công.md` | Phú Cường |
| B5 | Cài 3 biện pháp | 🟨 Lọc cứng + trọng số tin cậy ✅ (PR #3); T-CE/R-CE đã giao (cập nhật 14/12, MF-BCE đã có chỗ gọi) · `docs/Giao việc B5 - Nhật Bảo - T-CE và R-CE.md` | An Bình (lọc cứng, trọng số), Nhật Bảo (T-CE/R-CE) |
| B6 | Giai đoạn 2: thí nghiệm chính (810 lần huấn luyện) | ⬜ Đã giao (14/12): hàm chạy `recsys/experiments/stage2.py` + 2a (390 lần, RQ1–RQ2) trong file B4; 2b + 2c (420 lần, RQ4) trong file B5 | Phú Cường (2a), Nhật Bảo (2b, 2c) |
| B7 | Big data IE212 | 🟨 Đã merge kết quả Kaggle (6 JSON + `bd1–bd5`, parity 115/115, ViSoBERT 686 rev/s); còn Phần C `runner_speedup` · `results/bigdata/` | Phúc Bảo |
| B8 | Báo cáo và slide cuối kỳ (DS300 + IE212) | ⬜ Chưa làm | chưa phân công |

**Tóm tắt:** phần chuẩn bị, pilot, B0, B1 (chốt λ) và B2 (đủ 6 mô hình) đã xong. Việc gấp nhất bây giờ là **B3** (chạy đủ 6 mô hình để chọn bản dữ liệu cho B4) và **B7** (Phúc Bảo đang chạy notebook IE212 ra số thật). **B4, B5** làm song song.

---

## 2. Sơ đồ các bước

```mermaid
flowchart LR
    X["Đã xong<br/>làm sạch dữ liệu · metric<br/>3 mô hình · bộ gắn cờ · pilot"]:::done
    B0["B0. Dọn nền<br/>XONG"]:::done
    B1["B1. Gán nhãn tay → chốt λ<br/>XONG"]:::done
    B2["B2. Cài BPR, MF-BCE, LightFM<br/>XONG"]:::done
    B3["B3. Giai đoạn 1<br/>chọn bản dữ liệu<br/>⬅ ĐANG Ở ĐÂY"]:::here
    B4["B4. Sinh dữ liệu tấn công"]:::doing
    B5["B5. Cài 3 biện pháp"]:::doing
    B6["B6. Giai đoạn 2<br/>thí nghiệm chính"]:::todo
    B7["B7. Big data IE212"]:::doing
    B8["B8. Báo cáo cuối kỳ"]:::todo
    X --> B1
    X --> B2 --> B3 --> B4
    B1 --> B4
    B1 --> B5
    B4 --> B6
    B5 --> B6
    B7 -.-> B6
    B6 --> B8
    B0 -.-> B2
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef here fill:#fff3cd,stroke:#e0a800,stroke-width:3px;
    classDef doing fill:#fff3cd,stroke:#e0a800;
    classDef todo fill:#f1f3f5,stroke:#868e96;
```

**Cách đọc:** mũi tên liền nghĩa là bước trước phải xong thì bước sau mới làm được. Mũi tên đứt nghĩa là nên có trước nhưng không bắt buộc. Các bước không nối với nhau thì làm song song được.

**Hai ràng buộc quan trọng nhất:**
1. **B1 phải xong trước B4 và B5.** Quy tắc chống đánh giá vòng tròn (`docs/DO_AN.md` mục 4.3) yêu cầu λ và ngưỡng gắn cờ phải được cố định *trước* khi sinh dữ liệu tấn công. Nếu chỉnh λ sau khi đã thấy kết quả tấn công thì coi như gian lận kết quả.
2. **B3 phải xong trước B4.** Dữ liệu tấn công được sinh trên bản dữ liệu mà giai đoạn 1 chọn ra.

---

## 3. Chi tiết từng bước

### B0. Dọn nền (khoảng 1 ngày, làm ngay)

**Mục đích:** sửa những chỗ hỏng hoặc lỗi thời để cả nhóm làm tiếp không bị vướng.

**Việc cụ thể:**
1. **Sửa lỗi `pytest`.** File `tests/bigdata/__init__.py` biến thư mục test thành một package trùng tên với thư mục code `bigdata/` thật, nên Python tìm nhầm chỗ và toàn bộ test không chạy được. Cách sửa: xóa file đó (thư mục `tests/recsys/` cũng không có file này vì cùng lý do). Đây là code của Phúc Bảo nên cần báo bạn ấy trước.
2. **Cập nhật `docs/DO_AN.md`:**
   - bỏ hướng dẫn `git checkout feat/pilot` (nhánh đã gộp vào `main` và đã xóa);
   - thêm phần big data vào bảng tình trạng;
   - mục 5 đang được nhắc tới nhưng **không có trong file**: trỏ mục này sang file lộ trình này.
3. **Chốt có dùng model AI cho IE212 hay không.** Giảng viên IE212 góp ý đề tài "đơn giản quá, cần điểm nhấn". Các hướng:
   - (a) PhoBERT nhận diện review rác, chạy suy luận phân tán bằng Spark;
   - (b) mô hình cảm xúc để đo độ lệch giữa số sao và nội dung (chỉ để đo, **không** dùng làm cờ rác);
   - (c) thêm mô hình LightGCN;
   - (d) không làm.

   Phải chốt **trước B4**, vì nếu thêm một dấu hiệu AI vào bộ gắn cờ thì bộ gắn cờ thay đổi. Nếu làm thì mô hình chạy trên máy hoặc Colab, không gửi nội dung review ra dịch vụ bên ngoài.

**Xong khi:** `pytest -q` chạy hết mà không lỗi; `DO_AN.md` đúng với hiện trạng; đã chọn một hướng AI (hoặc quyết định không làm).

---

### B1. Gán nhãn tay → chốt λ (đang làm, chặn B4 và B5)

**Mục đích:** bộ gắn cờ là 3 luật tự động nên có thể bắt nhầm. Người đọc một mẫu review bị gắn cờ để biết mỗi luật đúng bao nhiêu phần trăm. Con số đó là **λ**, cho biết nên tin luật đó tới mức nào khi giảm trọng số tương tác.

**Việc cụ thể:**
1. An Bình gán 300 dòng (100 dòng mỗi luật), Phúc Bảo gán **độc lập** 90 dòng trùng với file của An Bình. Chi tiết trong `docs/Giao việc B1 - An Bình, Phúc Bảo - Gán nhãn tay.md`.
2. Chạy `python -m recsys.mitigation.label_sample lambda` để ra precision từng luật, tức λ.
3. Chạy `python -m recsys.mitigation.label_sample kappa` để đo độ đồng thuận của hai người. Cần ≥ 0,6.
4. Chốt cùng lúc các giá trị đang **tạm** trong `recsys/config.py`:
   - λ của 3 luật (`TRUST_LAMBDA`, hiện đều là 0,5);
   - danh sách từ khóa quảng cáo (`PROMO_KEYWORDS`);
   - ngưỡng "đăng dồn dập" (`BURST_N_PRODUCTS` = 5 sản phẩm, `BURST_WINDOW_MIN` = 60 phút).
5. Đặt `TRUST_LAMBDA_IS_PROVISIONAL = False`.

**Lưu ý:** 70/100 dòng `burst` không có nội dung nên không gán được (để trống). λ_burst sẽ tính trên khoảng 30 dòng, và phải ghi điều này vào phần hạn chế.

**Xong khi:** có kết quả `lambda` và `kappa`, kappa ≥ 0,6, và `config.py` đã cập nhật.

---

### B2. Cài 3 mô hình còn thiếu (làm song song với B1)

**Mục đích:** đồ án so sánh 6 mô hình. Hiện mới có 3 (Popular, ItemKNN, ALS).

| Mô hình | Ý tưởng | Dùng trọng số tin cậy w thế nào | Vai trò |
|---|---|---|---|
| **BPR** | Học cách xếp sản phẩm đã mua lên trên sản phẩm chưa mua | Nhân w vào loss của từng cặp | Mô hình xếp hạng kinh điển |
| **MF-BCE** | Phân rã ma trận, loss BCE, mỗi mẫu dương đi kèm 4 mẫu âm | Nhân w vào số hạng dương | **Quan trọng nhất**: 3 biện pháp ở RQ4 đều chạy trên nó |
| **LightFM** | Dùng thêm thông tin sản phẩm (danh mục, thương hiệu) | Không dùng w | Gợi ý được cho cả người dùng mới |

**Việc cụ thể:** mỗi mô hình kế thừa `recsys.models.base.Recommender`, chỉ cài `_fit` và `_score` (`docs/DO_AN.md` mục 4.5.2). Mỗi mô hình có test trên dữ liệu giả trong `tests/recsys/`. Siêu tham số chọn theo validation, không theo test.

**Xong khi:** 3 mô hình chạy được trên dữ liệu thật, có test và test đều qua, PR đã được duyệt.

---

### B3. Giai đoạn 1: chọn bản dữ liệu (144 lần huấn luyện)

**Mục đích:** dữ liệu có 8 phiên bản (4 mức k-core × 2 cách lấy sao). Giai đoạn 2 rất nặng nên chỉ chạy trên **1 phiên bản**. Giai đoạn 1 chọn ra phiên bản đó.

**Việc cụ thể:**
- Chạy 6 mô hình × 4 mức k-core (0, 2, 3, 5) × 2 cách lấy sao (tất cả, chỉ 4–5★) × 3 seed, chấm điểm trên **validation**.
- Chọn 1 mức k-core và 1 cách lấy sao theo hai tiêu chí: đủ người dùng để chấm (nhóm warm đủ lớn) và khoảng tin cậy không quá rộng.
- Kết quả lưu vào `results/stage1/`.

**Vì sao cần 3 seed:** pilot cho thấy ALS dao động mạnh theo seed. Chỉ đổi seed mà Jaccard@10 đã còn 0,36–0,41, nên chạy 1 seed thì không tin được.

**Xong khi:** có bảng kết quả 8 phiên bản và quyết định chọn phiên bản nào, ghi rõ lý do.

---

### B4. Sinh dữ liệu tấn công (chỉ làm sau B1 và B3)

**Mục đích:** mô phỏng việc kẻ gian tạo tài khoản giả để đẩy một sản phẩm lên top gợi ý, rồi đo mô hình bị lệch đến đâu. Đây là phần trả lời RQ1 và RQ2.

**Việc cụ thể** (`docs/DO_AN.md` mục 4.5.7):
- **4 kiểu tấn công:**
  - `random`: chọn sản phẩm đệm ngẫu nhiên;
  - `average`: chọn sản phẩm đệm theo mức phổ biến trung bình;
  - `bandwagon`: bám theo sản phẩm hot;
  - `observed`: bắt chước nhóm săn sale (cùng nội dung, đăng dồn dập).
- **3 mức:** số tài khoản giả bằng 1%, 3%, 5% số người dùng train.
- Mỗi tài khoản giả = sản phẩm mục tiêu + các sản phẩm "đệm" để trông giống người thật.
- Mỗi seed có 20 sản phẩm mục tiêu: 10 ít phổ biến + 10 phổ biến trung bình. Có 5 seed.
- Code đặt ở `recsys/attacks/` (thư mục đã có, chưa có code).

**Ràng buộc:** tài khoản giả chỉ có trong train (`user_id` âm, `is_fake = True`); điểm chỉ chấm trên người dùng thật.

**Xong khi:** sinh được 12 bộ dữ liệu tấn công (4 kiểu × 3 mức) cho mỗi seed, có test kiểm tra các ràng buộc.

---

### B5. Cài 3 biện pháp (làm song song với B4, cần λ từ B1)

**Mục đích:** đo các cách phòng thủ có sẵn cứu lại được bao nhiêu (RQ4).

| Biện pháp | Ý tưởng |
|---|---|
| **Lọc cứng** | Bỏ hẳn các tương tác bị gắn cờ khỏi train |
| **Trọng số tin cậy** | Không bỏ, chỉ giảm trọng số: w = max(0,05; 1 − min(1, Σ λ·cờ)) (`docs/DO_AN.md` mục 4.5.5) |
| **T-CE / R-CE** | Trong lúc học, mô hình tự bỏ qua (T-CE) hoặc giảm trọng số (R-CE) những mẫu có loss lớn bất thường (Wang và cs. 2021). Siêu tham số đối chiếu với mã gốc DenoisingRec. |

**Xong khi:** 3 biện pháp chạy được trên MF-BCE, có test, PR đã duyệt.

---

### B6. Giai đoạn 2: thí nghiệm chính (810 lần huấn luyện)

**Mục đích:** ra các con số chính để trả lời RQ1, RQ2 và RQ4.

| Phần | Nội dung | Số lần | Trả lời |
|---|---|---|---|
| 2a | 6 mô hình × (sạch + 4 kiểu × 3 mức) × 5 seed | 390 | RQ1, RQ2: mô hình bị lệch đến đâu |
| 2b | MF-BCE × 4 biện pháp × 12 × 5 seed | 240 | RQ4: biện pháp cứu được bao nhiêu |
| 2c | Trọng số tin cậy trên ALS, BPR, ItemKNN × 12 × 5 seed | 180 | Biện pháp có tác dụng trên mô hình khác không |

**Thời gian:** ALS mất khoảng 23–28 giây mỗi lần (1 luồng), nên nên chạy phân tán bằng Spark (nối với B7). Nếu thiếu thời gian thì giảm từ 5 xuống 3 seed (đã có trong kế hoạch).

**Xong khi:** `results/stage2/` có đủ kết quả; mỗi so sánh có khoảng tin cậy bootstrap.

---

### B7. Big data IE212 (song song, bắt đầu ngay)

**Mục đích:** phần nộp cho môn IE212, đồng thời là công cụ chạy B6.

**Việc cụ thể:**
1. Chạy notebook `bigdata/notebooks/ie212_colab.ipynb` để có kết quả thật trong `results/bigdata/`:
   - kiểm tra Spark và pandas ra cùng kết quả (`bigdata.etl`);
   - so sánh ALS của Spark MLlib với thư viện implicit (`bigdata.spark_als`);
   - đo tốc độ khi nhân dữ liệu 1×/5×/10× và khi dùng 1/2/4 core (`bigdata.benchmark`);
   - làm giàu dữ liệu văn bản phân tán bằng PySpark `mapInPandas` + ViSoBERT (`bigdata.spark_ai`), đo thông lượng/scaling và đối chiếu với 3 cờ thủ công + nhãn tay B1.
2. Dùng `bigdata.runner` để chạy các lần huấn luyện của B6 song song.
3. Khung và phân công báo cáo cuối kỳ IE212 ở `docs/Báo cáo cuối kỳ IE212 - Khung và phân công.md`.

**Câu trả lời cho câu hỏi "dữ liệu có lớn không":** dữ liệu thô nhỏ (làm sạch bằng pandas mất khoảng 20 giây). Phần nặng là khoảng 950 lần huấn luyện độc lập (pilot 12 + giai đoạn 1 là 144 + giai đoạn 2 là 810), nên dùng Spark để phân phối và đo mức tăng tốc. Phần nhân bản dữ liệu dùng để thử quy mô.

**Xong khi:** `results/bigdata/` có kết quả parity, so sánh ALS và benchmark; runner chạy được ít nhất một phần của B6.

---

### B8. Báo cáo và slide cuối kỳ

**Việc cụ thể:**
- Vẽ hình, điền bảng số từ `results/stage1/`, `results/stage2/`, `results/bigdata/`.
- Viết chương kết quả, thảo luận, kết luận cho DS300. Viết báo cáo riêng cho IE212.
- Làm slide theo template của nhóm.
- Thiên Bảo duyệt cuối theo checklist trong `docs/DO_AN.md` mục 2.

**Xong khi:** mọi số trong báo cáo đều có nguồn từ lần chạy thật; đã nộp.

---

## 4. Quyết định đang chờ

| # | Quyết định | Ảnh hưởng | Cần chốt trước |
|---|---|---|---|
| 1 | ~~Hướng AI cho IE212~~ — **Đã chốt:** PySpark `mapInPandas` + ViSoBERT (`bigdata/spark_ai.py`, tách biệt với 3 cờ DS300) | Thêm bước xử lý văn bản phân tán cho B7 | Đã xong |
| 2 | Hạn nộp cuối kỳ DS300 và IE212 | Đặt hạn cho từng bước; quyết định chạy 5 hay 3 seed | B6 |
| 3 | ~~Người phụ trách B6~~ — **Đã giao:** Phú Cường (2a), Nhật Bảo (2b, 2c). Còn B8 (ghép báo cáo DS300) | | B8 |

---

## 5. Quy tắc áp dụng cho mọi bước

Tóm tắt, chi tiết ở `docs/DO_AN.md` mục 4.3:
1. Không in hay ghi nội dung review của từng người, không ghi `user_id` kèm nội dung. Chỉ dùng số tổng hợp.
2. Không công bố dữ liệu thô ra ngoài nhóm (repo giữ chế độ Private; chỉ chia sẻ nội bộ qua `tiki_data_raw.zip`/Drive riêng; không commit `data/`, `*.parquet`, `mau_gan_nhan*.csv`). Không gửi nội dung review cho dịch vụ AI bên ngoài.
3. Không bịa số: mọi số trong báo cáo hay slide đều từ lần chạy thật.
4. Test không bao giờ bị lọc bằng bộ gắn cờ. λ và ngưỡng cố định trước khi sinh dữ liệu tấn công. Tài khoản giả chỉ có trong train.
5. Chọn tham số theo validation, không theo test. Mọi hàm ngẫu nhiên nhận `seed` tường minh.
