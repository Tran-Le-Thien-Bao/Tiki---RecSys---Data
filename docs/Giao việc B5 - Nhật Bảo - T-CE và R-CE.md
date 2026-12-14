# Giao việc B5 + B6b/2c: Khử nhiễu T-CE, R-CE và thí nghiệm biện pháp phòng thủ

**Người làm:** Trần Nguyễn Nhật Bảo · **Người duyệt:** Trần Lê Thiên Bảo
**Hạn đợt 1:** ____________ · **Hạn đợt 2:** ____________ · **Hạn đợt 3:** ____________ · **Hạn đợt 4:** ____________ (Thiên Bảo điền)
**Nhánh:** `feat/B5-denoise` (đợt 1–3), `feat/B6-stage2` (đợt 4, dùng chung với Phú Cường)
**Đặc tả gốc:** `docs/DO_AN.md` mục 4.5.5 (trọng số tin cậy), 4.5.6 (khử nhiễu), 4.6 (kế hoạch), 4.8 (công thức) · **Lộ trình:** `docs/Lộ trình dự án.md`
**Cập nhật 14/12/2026:** MF-BCE đã cài xong và đã có sẵn chỗ gọi T-CE/R-CE; lọc cứng và trọng số tin cậy đã xong (An Bình, `recsys/mitigation/trust.py`). Thêm đợt 4 (giai đoạn 2b, 2c và RQ4).

---

## 0. Việc này nằm ở đâu trong dự án

```mermaid
flowchart LR
    X["Đã xong<br/>MF-BCE (có chỗ gọi tce/rce)<br/>lọc cứng + trọng số tin cậy · λ"]:::done
    D1["Đợt 1. Đọc bài + mã gốc<br/>⬅ BẠN, LÀM NGAY"]:::here
    D2["Đợt 2. Hàm loss + test<br/>⬅ BẠN"]:::here
    D3["Đợt 3. Chọn siêu tham số<br/>trên validation ⬅ BẠN"]:::here
    B3["B3. Chốt bản dữ liệu<br/>(An Bình)"]:::doing
    P["Hàm chạy giai đoạn 2<br/>(Phú Cường, phần B)"]:::doing
    D4["Đợt 4. Chạy 2b, 2c<br/>phân tích RQ4 ⬅ BẠN"]:::here
    B8["B8. Báo cáo DS300"]:::todo
    X --> D1 --> D2 --> D3 --> D4 --> B8
    B3 --> D3
    P --> D4
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef here fill:#fff3cd,stroke:#e0a800,stroke-width:3px;
    classDef doing fill:#fff3cd,stroke:#e0a800;
    classDef todo fill:#f1f3f5,stroke:#868e96;
```

| Đợt | Nội dung | Bắt đầu được khi nào |
|---|---|---|
| 1 | Đọc bài và mã gốc, viết ghi chú | **Ngay** |
| 2 | Viết `denoise.py` + 8 test | Sau khi Thiên Bảo duyệt ghi chú đợt 1 |
| 3 | Chọn siêu tham số T-CE/R-CE trên validation | Sau đợt 2 **và** khi B3 chốt bản dữ liệu |
| 4 | Chạy giai đoạn 2b (240 lần), 2c (180 lần); phân tích RQ4 | Sau đợt 3 **và** khi hàm chạy giai đoạn 2 của Phú Cường xong |

---

## 1. Việc này để làm gì

**Câu hỏi RQ4:** khi dữ liệu có tài khoản giả, 3 biện pháp có sẵn cứu lại được bao nhiêu?

| Biện pháp | Ý tưởng | Dùng bộ gắn cờ? | Trạng thái |
|---|---|---|---|
| **Lọc cứng** (`filter`) | Bỏ hẳn tương tác có ≥ 1 cờ khỏi train | Có | ✅ `trust.hard_filter` |
| **Trọng số tin cậy** (`trust`) | Giảm trọng số: w = max(0,05; 1 − min(1, Σ λ·cờ)) | Có | ✅ `trust.trust_weight` |
| **T-CE** | Khi học, **bỏ qua** một tỉ lệ ε(t) mẫu có loss lớn nhất; ε(t) tăng dần | **Không**, mô hình tự phát hiện | ⬜ **bạn làm** |
| **R-CE** | Khi học, **giảm trọng số** mẫu theo điểm dự đoán mũ β | **Không** | ⬜ **bạn làm** |

**Ý tưởng của Wang và cs. 2021** (bạn đã viết ở mục 2.5 báo cáo giữa kỳ): tương tác bẩn thường **khó học**, nên trong lúc huấn luyện loss của chúng lớn hơn bình thường. Hình dung: thầy chấm bài bỏ qua (T-CE) hoặc tính ít điểm hơn (R-CE) cho mấy câu trả lời "lạ nhất".

Điểm đáng đo của đồ án: T-CE/R-CE **không cần luật gắn cờ**. Giai đoạn 2b so 4 biện pháp trên cùng nền MF-BCE để xem cách "tự phát hiện" có bằng cách "dùng luật" không.

**Điều cần biết trước về λ đã chốt** (B1: `dup_content` 0, `promo` 0,13, `burst` 0,033): trọng số tin cậy chỉ nhận các giá trị 1; 0,967; 0,87; 0,837. Tức là ngay cả tương tác bị cả 3 cờ cũng chỉ giảm 16%, và cờ `dup_content` (dấu vết chính của kiểu tấn công `observed`) **không làm giảm trọng số chút nào**. Vì vậy rất có thể `trust` gần như không đổi kết quả so với không phòng thủ. **Đó là kết quả đo được, phải báo cáo trung thực, không được chỉnh λ.** λ thấp là vì nhãn tay cho thấy các luật bắt nhầm nhiều.

---

## 2. Quy tắc bắt buộc

1. **Bám bài gốc và mã gốc.** Đồ án là nghiên cứu đo lường, không đề xuất mô hình mới, nên không tự "cải tiến" T-CE/R-CE. Chỗ nào buộc phải khác mã gốc thì ghi rõ lý do.
2. **Siêu tham số chọn trên validation của dữ liệu sạch**, cố định trước giai đoạn 2. Không chọn trên test. Không chọn lại sau khi đã thấy kết quả tấn công.
3. **Không đọc cột `is_fake`** trong bất kỳ biện pháp nào. Cột này chỉ để kiểm tra và phân tích sau cùng.
4. Mọi hàm ngẫu nhiên nhận `seed` tường minh.
5. Code chạy được trên **Python 3.9 + torch 2.8 CPU**: giữ `from __future__ import annotations`, không dùng `match`.
6. Mọi ý lấy từ bài báo phải có trích dẫn. Không bịa số siêu tham số: số nào cũng phải chỉ ra được nằm ở đâu trong bài hoặc trong mã.

---

## 3. Đợt 1: Đọc và viết ghi chú (bắt đầu ngay, không cần code)

### 3.1 Tài liệu cần đọc
- **Bài gốc:** Wang, Feng, He, Nie, Chua. *Denoising Implicit Feedback for Recommendation*. WSDM 2021. [arXiv:2006.04153](https://arxiv.org/abs/2006.04153). Tập trung phần phương pháp (T-CE, R-CE) và thực nghiệm (siêu tham số).
- **Mã gốc:** [github.com/WenjieWWJ/DenoisingRec](https://github.com/WenjieWWJ/DenoisingRec). Đọc file định nghĩa hàm loss và file huấn luyện (vòng lặp, lịch tăng drop rate, tham số dòng lệnh).
- Đọc thêm để viết tổng quan (không bắt buộc cho code): Gao và cs. 2022, He và cs. 2024 (`docs/DO_AN.md` mục 6).

### 3.2 Sản phẩm: file `docs/Ghi chú T-CE R-CE.md`

**a) Mô tả thuật toán dạng giả mã**, đủ để người khác cài lại mà không cần đọc bài.

**b) Trả lời các câu hỏi sau.** Mỗi câu ghi rõ nguồn: trang/mục của bài, hoặc tên file và tên hàm trong mã. Bài và mã có thể khác nhau; nếu khác thì ghi cả hai.

| # | Câu hỏi | Vì sao cần biết |
|---|---|---|
| 1 | T-CE bỏ mẫu theo tỉ lệ trên **toàn batch** hay **chỉ mẫu dương**? Mẫu âm có bị bỏ không? | Quyết định cách cài `tce_loss` |
| 2 | ε(t) tăng theo **bước (batch)** hay **epoch**? Công thức chính xác? Đạt mức tối đa thì giữ nguyên hay đổi? | Lịch drop rate |
| 3 | Giá trị ε_max và số bước tăng dần (`num_gradual` hoặc tên tương đương) bài và mã dùng, cho từng bộ dữ liệu? | Lưới siêu tham số |
| 4 | Batch size trong mã gốc? Mấy mẫu âm / 1 dương? | MF-BCE của nhóm dùng **batch 1.024 mẫu dương, 4 âm / 1 dương** (tức 5.120 mẫu/batch) và đếm `step` theo batch. Nếu ε(t) tính theo bước thì phải quy đổi `num_gradual` |
| 5 | R-CE: trọng số = điểm dự đoán **sau sigmoid** mũ β? Có áp cho **mẫu âm** không (ví dụ (1 − điểm)^β)? Trọng số có **tách khỏi gradient** (detach) không? | Đặc tả hiện ghi "trọng số mẫu dương = điểm^β". Cần kiểm mã gốc có làm thêm gì với mẫu âm không |
| 6 | Các giá trị β đã thử? | Lưới siêu tham số |
| 7 | Bài dùng mô hình nền nào (GMF, NeuMF, CDAE…)? MF-BCE của nhóm gần với mô hình nào nhất? | Viết phần phương pháp |
| 8 | Bài báo cáo T-CE/R-CE cải thiện bao nhiêu (Recall@K, NDCG@K), trên bộ dữ liệu nào? | So với kết quả của nhóm ở phần thảo luận |
| 9 | Bài định nghĩa "tương tác nhiễu" thế nào khi đánh giá (ví dụ: click nhưng điểm thấp)? Khác "tài khoản giả" của nhóm ở đâu? | Viết phần hạn chế: T-CE được thiết kế cho nhiễu tự nhiên, không phải tấn công |

**c) Đề xuất cho nhóm:**
- cách cài: theo đúng mã gốc, hoặc nếu khác thì ghi lý do;
- **lưới siêu tham số** cho validation, giữ nhỏ: khoảng 3 giá trị ε_max × 2 giá trị `num_gradual` (6 lần), và khoảng 3 giá trị β (3 lần);
- ước tính số lần huấn luyện và thời gian (MF-BCE đo ở B2 trên `all_2core`: khoảng 148 s mỗi lần, `results/stage1/b2_tuning_summary.json`).

**d)** Nếu câu 1 hoặc câu 5 khác `docs/DO_AN.md` mục 4.5.6: ghi rõ và đề xuất sửa đặc tả. **Thiên Bảo duyệt rồi mới code đợt 2.**

**Xong đợt 1 khi:** ghi chú đủ a–d, mọi câu trả lời có nguồn, Thiên Bảo đã duyệt.

---

## 4. Đợt 2: Viết hàm loss và test (sau khi đợt 1 được duyệt)

### 4.1 MF-BCE đã gọi sẵn hàm của bạn

`recsys/models/mf_bce.py` (đã merge) gọi đúng như sau, nên **tên hàm và tên tham số phải khớp**:

```python
# trong MFBCE._fit, mỗi batch:
if self.loss == "tce":
    rate = drop_rate_schedule(step, **self.loss_params)   # loss_params = {"max_drop": ..., "num_gradual": ...}
    loss_val = tce_loss(logits, y_t, rate)
elif self.loss == "rce":
    loss_val = rce_loss(logits, y_t, **self.loss_params)  # loss_params = {"beta": ...}
```

- `step` bắt đầu từ 0, tăng 1 sau **mỗi batch**, không reset theo epoch.
- `logits` gồm **cả mẫu dương và âm** của batch (1 dương : 4 âm), `y_t` là nhãn 0/1.
- Khi `loss` là `tce`/`rce`, MF-BCE **không dùng trọng số tin cậy w**. Mỗi biện pháp chạy riêng, không chồng nhau.

Hiện chưa có `denoise.py` nên gọi `MFBCE(loss="tce")` sẽ báo lỗi. Đó là chỗ bạn lấp vào. Nếu đợt 1 kết luận cách gọi trên sai so với mã gốc (ví dụ ε(t) phải tính theo epoch), ghi vào PR để Thiên Bảo sửa `mf_bce.py`; **bạn không tự sửa file mô hình**.

### 4.2 File `recsys/mitigation/denoise.py`

```python
"""T-CE và R-CE (Wang và cs. 2021), docs/DO_AN.md mục 4.5.6."""
from __future__ import annotations
import torch

def drop_rate_schedule(step: int, max_drop: float, num_gradual: int) -> float:
    """ε(t): tăng từ 0 đến max_drop trong num_gradual bước, sau đó giữ max_drop
    (chỉnh cho đúng mã gốc theo đợt 1)."""

def tce_loss(logits: torch.Tensor, labels: torch.Tensor, drop_rate: float) -> torch.Tensor:
    """BCE trung bình sau khi bỏ tỉ lệ drop_rate mẫu có loss lớn nhất
    (phạm vi bỏ theo câu 1 của đợt 1)."""

def rce_loss(logits: torch.Tensor, labels: torch.Tensor, beta: float) -> torch.Tensor:
    """BCE có trọng số theo điểm dự đoán mũ beta (theo câu 5 của đợt 1)."""
```

- `logits` là điểm **trước sigmoid**, shape `(n,)`; `labels` là 0/1 dạng float, shape `(n,)`.
- Dùng `torch.nn.functional.binary_cross_entropy_with_logits(..., reduction="none")` để có loss từng mẫu.
- Thêm vào `recsys/config.py` (tạm, chốt ở đợt 3):
  ```python
  TCE_PARAMS: dict = {"max_drop": ..., "num_gradual": ...}   # theo mã gốc
  RCE_PARAMS: dict = {"beta": ...}                           # theo mã gốc
  DENOISE_PARAMS_IS_PROVISIONAL: bool = True
  ```
  Tên khóa trong dict phải trùng tên tham số của hàm, vì MF-BCE truyền bằng `**loss_params`.

### 4.3 Test: `tests/recsys/test_denoise.py`

Tensor nhỏ tự tạo, **không đọc `data/`**, không thêm `__init__.py`.

| # | Test | Kiểm tra gì |
|---|---|---|
| 1 | Lịch drop rate | `step = 0` cho 0; tăng đơn điệu; đạt đúng `max_drop` tại `num_gradual` và giữ nguyên sau đó |
| 2 | T-CE suy biến | `drop_rate = 0` thì bằng BCE trung bình thường (`torch.allclose`) |
| 3 | T-CE bỏ đúng mẫu | 10 mẫu có loss biết trước, `drop_rate = 0.2`: đúng các mẫu loss lớn nhất bị bỏ, đúng số lượng, đúng phạm vi (theo đợt 1) |
| 4 | Phạm vi bỏ | Đúng kết luận câu 1 của đợt 1 (ví dụ nếu chỉ bỏ mẫu dương: mẫu âm loss rất lớn vẫn được giữ) |
| 5 | R-CE suy biến | `beta = 0` thì bằng BCE thường |
| 6 | R-CE giảm trọng số | Mẫu dương có điểm thấp đóng góp ít hơn khi `beta > 0` |
| 7 | Gradient | Nếu mã gốc detach trọng số: gradient = gradient BCE nhân trọng số, không có số hạng từ trọng số |
| 8 | Đầu vào sai | `drop_rate` ngoài [0, 1) hoặc `beta < 0` thì báo `ValueError` |
| 9 | Gắn vào MF-BCE | `MFBCE(loss="tce", loss_params=config.TCE_PARAMS)` và `loss="rce"` chạy được trên `toy_interactions`; cùng seed ra cùng kết quả |

**Xong đợt 2 khi:** 9 test qua, `pytest -q` cả repo qua, PR `feat/B5-denoise` đã duyệt.

---

## 5. Đợt 3: Chọn siêu tham số trên validation (sau đợt 2 và khi B3 chốt)

- **Dữ liệu:** bản dữ liệu giai đoạn 1 đã chọn (`chosen` trong `results/stage1/stage1_summary.json`, khi `tam_thoi: false`), **sạch** (không tấn công), `eval_split = "val"`, user warm, seed 0.
- **Lưới:** theo đề xuất đợt 1 đã duyệt. Các tham số MF-BCE khác giữ đúng `MF_BCE_PARAMS` (đã chốt ở B2).
- **Mốc so sánh:** chạy thêm 1 lần MF-BCE thường (`loss="bce"`) cùng điều kiện.
- **Cách chọn:** giá trị cho NDCG@10 cao nhất trên validation. Nếu CI 95% chồng nhau nhiều, ưu tiên giá trị gần mặc định của mã gốc và ghi rõ.
- **Ghi kết quả:** `save_run(stage="stage1", ...)` với `RunConfig(model="mf_bce", mitigation="tce"/"rce", params={...})`, và file `results/stage1/denoise_tuning_summary.json` (giống cách B2 ghi `b2_tuning_summary.json`).
- **Chốt:** ghi giá trị đã chọn vào `TCE_PARAMS`, `RCE_PARAMS`, đặt `DENOISE_PARAMS_IS_PROVISIONAL = False`, ghi ngày chốt. **Phải xong trước đợt 4.**

**Xong đợt 3 khi:** có bảng lưới (số từ lần chạy thật), giá trị đã chốt trong `config.py`, PR đã duyệt.

---

## 6. Đợt 4: Chạy 2b, 2c và phân tích RQ4

Dùng hàm `recsys.experiments.stage2.run_config` do Phú Cường viết (phần B trong file giao việc B4). **Đọc giao diện hàm đó và đồng ý trước khi Phú Cường merge**, vì bạn là người dùng chính cho 2b, 2c. Kiểm tra 3 điểm:
1. Cờ tính trên **review thật + giả gộp lại**, rồi mới `attach_flags`.
2. `mitigation="tce"/"rce"` tạo `MFBCE(loss=..., loss_params=config.TCE_PARAMS / RCE_PARAMS)`.
3. `filter` dùng `trust.hard_filter` (cả 3 cờ), **không** dùng tập cặp 2 cờ của pilot trong `bigdata/runner.py`.

### 6.1 Chạy

| Phần | Nội dung | Số lần |
|---|---|---|
| 2b | MF-BCE × {`filter`, `trust`, `tce`, `rce`} × 12 bộ tấn công × 5 seed | 240 |
| 2c | `trust` trên ALS, BPR, ItemKNN × 12 × 5 | 180 |

Bản "không phòng thủ" (MF-BCE, ALS, BPR, ItemKNN trên 12 bộ tấn công và bản sạch) đã có trong 2a của Phú Cường, **dùng lại, không chạy lại**. Trước khi chạy hết, đo thời gian 1 lần mỗi biện pháp và báo Thiên Bảo nếu tổng vượt hạn (giảm còn 3 seed hoặc chạy phân tán trên Kaggle).

```powershell
python -m recsys.experiments.stage2 --part 2b
python -m recsys.experiments.stage2 --part 2c
```

### 6.2 Tổng hợp → `results/stage2/stage2bc_summary.json` + bảng Markdown

**Định nghĩa "phục hồi"** (ghi rõ trong báo cáo): với mỗi kiểu × mức tấn công,
- mức hại = hit ratio@10 (tấn công, không phòng thủ) − hit ratio@10 (sạch);
- phục hồi = hit ratio@10 (tấn công, không phòng thủ) − hit ratio@10 (tấn công, có biện pháp);
- **tỉ lệ phục hồi** = phục hồi / mức hại. Chỉ báo khi CI 95% của mức hại không chứa 0; nếu chứa 0 thì ghi "tấn công không gây hại đo được".

| Bảng / hình | Nội dung |
|---|---|
| T6 | Hit ratio@10 của MF-BCE: không phòng thủ và 4 biện pháp × 4 kiểu × 3 mức, CI 95% |
| T7 | Tỉ lệ phục hồi theo biện pháp × kiểu tấn công |
| T8 | **Cái giá của phòng thủ:** ΔNDCG@10 trên user thật so với MF-BCE không phòng thủ (biện pháp có làm gợi ý cho người thật tệ đi không) |
| T9 | Cờ bắt được bao nhiêu hồ sơ giả: tỉ lệ dòng giả bị ≥ 1 cờ, tỉ lệ dòng thật bị ≥ 1 cờ, theo kiểu tấn công. **Chỉ ở bước phân tích này mới được dùng `is_fake`** |
| T10 | 2c: `trust` trên ALS, BPR, ItemKNN: hit ratio@10 và ΔNDCG@10 so với không phòng thủ |
| H7 | Hình tỉ lệ phục hồi: 4 biện pháp × 4 kiểu, mức 5% |

---

## 7. Phần báo cáo DS300 (B8)

- **Phương pháp:** 4 biện pháp (lọc cứng, trọng số tin cậy kèm λ từ nhãn tay, T-CE, R-CE) với công thức, cách cài, chỗ khác mã gốc.
- **Kết quả RQ4:** bảng T6–T10, hình H7, phân tích. Nói rõ lý do `trust` yếu (λ thấp vì luật bắt nhầm nhiều, nhãn tay B1) nếu kết quả cho thấy vậy.
- **Liên hệ IE212 (1 đoạn):** nhóm còn có điểm nghi rác `p_spam` của ViSoBERT (báo cáo IE212). Điểm này **không dùng** làm biện pháp ở giai đoạn 2 vì chưa được kiểm trên nhãn Tiki và phải chốt trước khi sinh tấn công. Nêu như hướng phát triển.
- Cập nhật mục 2.5 (khử nhiễu) với Gao 2022, He 2024 nếu có thời gian.

---

## 8. Quy trình nộp

```powershell
git checkout main; git pull
git checkout -b feat/B5-denoise
.venv\Scripts\Activate.ps1
# đợt 1: chỉ thêm docs/Ghi chú T-CE R-CE.md → commit, push, mở PR để Thiên Bảo duyệt
# đợt 2: recsys/mitigation/denoise.py + tests/recsys/test_denoise.py + config.py
pytest -q
git add docs/ recsys/mitigation/denoise.py recsys/config.py tests/recsys/test_denoise.py
git commit -m "B5: T-CE, R-CE theo Wang và cs. 2021, kèm test"
git push -u origin feat/B5-denoise
```

Đợt 3, 4 chỉ commit `summary.json`, file tổng hợp và hình. **Không commit `data/`, `*.parquet`.**

**Mô tả PR cần có:** đường dẫn ghi chú đợt 1, các điểm khác mã gốc (nếu có), **output `pytest -q` dán nguyên văn**.

**Nếu chưa quen torch:** đợt 1 không cần code. Đợt 2 chỉ cần vài phép tính tensor (`sort`/`topk`, `sigmoid`, `pow`, `mean`). Bị vướng thì báo Thiên Bảo sớm để chia lại việc.

---

## 9. Xong khi

- [ ] **Đợt 1:** `docs/Ghi chú T-CE R-CE.md` trả lời đủ 9 câu, có nguồn, có đề xuất lưới, đã duyệt.
- [ ] **Đợt 2:** `recsys/mitigation/denoise.py`, 9 test qua, `pytest -q` cả repo qua, PR đã duyệt.
- [ ] **Đợt 3:** siêu tham số chọn trên validation, chốt trong `config.py` (`DENOISE_PARAMS_IS_PROVISIONAL = False`).
- [ ] **Đợt 4:** đủ 240 + 180 lần (hoặc số đã thống nhất nếu giảm seed), bảng T6–T10, hình H7.
- [ ] Không có số nào trong ghi chú, PR hay báo cáo mà không có nguồn hoặc không đến từ lần chạy thật.
- [ ] Phần báo cáo mục 7 đã gửi Thiên Bảo.
