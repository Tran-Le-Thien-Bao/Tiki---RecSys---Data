# Giao việc B5: Khử nhiễu T-CE và R-CE

**Người làm:** Trần Nguyễn Nhật Bảo · **Người duyệt:** Trần Lê Thiên Bảo
**Hạn đợt 1:** ____________ · **Hạn đợt 2:** ____________ (Thiên Bảo điền)
**Nhánh:** `feat/B5-denoise`
**Đặc tả gốc:** `docs/DO_AN.md` mục 4.5.6 (khử nhiễu), 4.6 (kế hoạch), 4.8 (công thức) · **Lộ trình:** `docs/Lộ trình dự án.md`

---

## 0. Việc này nằm ở đâu trong dự án

```mermaid
flowchart LR
    X["Đã xong<br/>làm sạch dữ liệu · metric<br/>3 mô hình · bộ gắn cờ · pilot"]:::done
    B1["B1. Gán nhãn → chốt λ<br/>(An Bình, Phúc Bảo)"]:::doing
    B2["B2. Cài BPR, MF-BCE, LightFM<br/>(Thiên Bảo)"]:::doing
    B3["B3. Giai đoạn 1"]:::todo
    B4["B4. Code tấn công<br/>(Phú Cường)"]:::doing
    B5["B5. T-CE / R-CE<br/>⬅ BẠN Ở ĐÂY"]:::here
    B6["B6. Giai đoạn 2"]:::todo
    B8["B8. Báo cáo cuối kỳ"]:::todo
    X --> B1
    X --> B2 --> B3 --> B4
    B1 --> B4
    B1 --> B5
    B2 -. "MF-BCE" .-> B5
    B4 --> B6
    B5 --> B6 --> B8
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef here fill:#fff3cd,stroke:#e0a800,stroke-width:3px;
    classDef doing fill:#fff3cd,stroke:#e0a800;
    classDef todo fill:#f1f3f5,stroke:#868e96;
```

B5 gồm 3 biện pháp: lọc cứng, trọng số tin cậy, T-CE/R-CE. **Phần của bạn là T-CE và R-CE.** Lọc cứng và trọng số tin cậy do Thiên Bảo làm.

Việc chia làm **3 đợt**:
- **Đợt 1** (đọc và viết ghi chú) và **đợt 2** (viết hàm loss và test) bắt đầu được ngay, không phải chờ ai.
- **Đợt 3** (gắn vào MF-BCE và chọn siêu tham số) cần MF-BCE của Thiên Bảo xong trước.

---

## 1. Việc này để làm gì

**Vấn đề:** dữ liệu Tiki có tương tác "bẩn" (review rác, tài khoản giả). Mô hình học cả những tương tác đó như thể là thật.

**Ý tưởng của Wang và cs. 2021** (bạn đã viết ở mục 2.5 báo cáo giữa kỳ): tương tác bẩn thường **khó học**, nên trong quá trình huấn luyện loss của chúng lớn hơn bình thường. Từ đó có hai cách xử lý:

| Cách | Ý tưởng | Hình dung |
|---|---|---|
| **T-CE** (Truncated Cross-Entropy) | Ở mỗi bước, **bỏ qua** một tỉ lệ ε(t) các mẫu dương có loss lớn nhất. ε(t) tăng dần từ 0 đến mức tối đa, vì lúc đầu mô hình chưa học gì nên loss nào cũng lớn. | Thầy chấm bài bỏ qua mấy câu trả lời "lạ nhất" |
| **R-CE** (Reweighted Cross-Entropy) | Không bỏ, mà **giảm trọng số** mẫu theo điểm dự đoán mũ β: mẫu mô hình thấy khó tin thì bị nhân trọng số nhỏ. | Câu "lạ" vẫn chấm nhưng tính ít điểm hơn |

**Trong đồ án:** đây là biện pháp thứ 3 của RQ4. Điểm đặc biệt là T-CE/R-CE **không dùng bộ gắn cờ**, mô hình tự phát hiện. Giai đoạn 2b sẽ so 4 biện pháp trên cùng nền MF-BCE (240 lần huấn luyện), để xem cách "tự phát hiện" này có bằng cách "dùng luật gắn cờ" không.

---

## 2. Quy tắc bắt buộc

1. **Bám theo bài gốc và mã gốc.** Đồ án là nghiên cứu đo lường, không đề xuất mô hình mới, nên không tự "cải tiến" T-CE/R-CE. Chỗ nào buộc phải khác mã gốc thì ghi rõ lý do.
2. **Siêu tham số chọn trên validation của dữ liệu sạch** và **cố định trước giai đoạn 2**. Không chọn trên test. Không chọn lại sau khi đã thấy kết quả tấn công.
3. Mọi hàm ngẫu nhiên nhận `seed` tường minh.
4. Code chạy được trên **Python 3.9 + torch 2.8 CPU** (máy chạy chính): giữ `from __future__ import annotations`, không dùng `match`.
5. Mọi ý lấy từ bài báo phải có trích dẫn. Không bịa số siêu tham số: số nào cũng phải chỉ ra được nằm ở đâu trong bài hoặc trong mã.

---

## 3. Đợt 1: Đọc và viết ghi chú (bắt đầu ngay, không cần code)

### 3.1 Tài liệu cần đọc
- **Bài gốc:** Wang, Feng, He, Nie, Chua. *Denoising Implicit Feedback for Recommendation*. WSDM 2021. [arXiv:2006.04153](https://arxiv.org/abs/2006.04153). Tập trung vào phần phương pháp (T-CE, R-CE) và phần thực nghiệm (siêu tham số).
- **Mã gốc:** [github.com/WenjieWWJ/DenoisingRec](https://github.com/WenjieWWJ/DenoisingRec). Đọc file định nghĩa hàm loss và file huấn luyện (vòng lặp, lịch tăng drop rate, các tham số dòng lệnh).
- Đọc thêm để viết tổng quan (không bắt buộc cho code): Gao và cs. 2022, He và cs. 2024 (`docs/DO_AN.md` mục 6).

### 3.2 Sản phẩm: file `docs/Ghi chú T-CE R-CE.md`

Viết bằng tiếng Việt, gồm các phần:

**a) Mô tả thuật toán dạng giả mã**, đủ để người khác cài lại mà không cần đọc bài.

**b) Trả lời các câu hỏi sau.** Mỗi câu ghi rõ nguồn: trang hoặc mục của bài, hoặc tên file và tên hàm trong mã. Bài và mã có thể khác nhau, nên đọc cả hai; nếu khác thì ghi cả hai.

| # | Câu hỏi | Vì sao cần biết |
|---|---|---|
| 1 | T-CE bỏ mẫu theo tỉ lệ trên **toàn batch** hay **chỉ trên mẫu dương**? Mẫu âm có bao giờ bị bỏ không? | Quyết định cách cài `tce_loss` |
| 2 | ε(t) tăng theo **bước (batch)** hay theo **epoch**? Công thức chính xác? Sau khi đạt mức tối đa thì giữ nguyên hay thay đổi? | Lịch drop rate |
| 3 | Các giá trị ε_max và số bước tăng dần (`num_gradual` hoặc tên tương đương) mà bài và mã dùng là gì, cho từng bộ dữ liệu? | Lưới siêu tham số |
| 4 | Batch size trong mã gốc là bao nhiêu? | Nếu ε(t) tính theo bước thì đổi batch size sẽ đổi tốc độ tăng, phải quy đổi |
| 5 | R-CE: trọng số tính bằng điểm dự đoán **sau sigmoid** mũ β? Có áp cho **mẫu âm** không (ví dụ (1 − điểm)^β)? Trọng số có được **tách khỏi gradient** (detach) không? | Đặc tả hiện ghi "trọng số loss mẫu dương = điểm dự đoán^β". Cần kiểm xem mã gốc có làm thêm gì với mẫu âm không |
| 6 | Các giá trị β đã thử? | Lưới siêu tham số |
| 7 | Mã gốc dùng mấy mẫu âm cho một mẫu dương? Lấy mẫu âm thế nào? | So với MF-BCE của nhóm (4 âm / 1 dương) |
| 8 | Bài dùng những mô hình nền nào (GMF, NeuMF, CDAE…)? MF-BCE của nhóm gần với mô hình nào nhất? | Viết phần phương pháp |
| 9 | Bài báo cáo T-CE/R-CE cải thiện bao nhiêu (Recall@K, NDCG@K) trên bộ dữ liệu nào? | Viết phần thảo luận, so với kết quả của nhóm |

**c) Đề xuất cho nhóm:**
- cách cài trong đồ án: theo đúng mã gốc, hoặc nếu khác thì ghi lý do;
- **lưới siêu tham số** cần thử trên validation, giữ nhỏ (khoảng 3 giá trị ε_max × 2 giá trị num_gradual, và khoảng 3 giá trị β);
- ước tính số lần huấn luyện cho việc chọn tham số.

**d)** Nếu câu trả lời câu 1 hoặc câu 5 khác với `docs/DO_AN.md` mục 4.5.6: ghi rõ và đề xuất sửa đặc tả. **Thiên Bảo duyệt trước rồi mới code đợt 2.**

**Xong đợt 1 khi:** ghi chú có đủ a–d, mọi câu trả lời có nguồn, Thiên Bảo đã duyệt.

---

## 4. Đợt 2: Viết hàm loss và test (sau khi đợt 1 được duyệt, không cần chờ MF-BCE)

Các hàm loss được viết **độc lập với mô hình**: nhận vào điểm (logits) và nhãn, trả về loss. Nhờ vậy bạn viết và test được ngay, rồi MF-BCE chỉ việc gọi.

### 4.1 File `recsys/mitigation/denoise.py`

```python
"""T-CE và R-CE (Wang và cs. 2021), docs/DO_AN.md mục 4.5.6."""
from __future__ import annotations
import torch

def drop_rate_schedule(step: int, max_drop: float, num_gradual: int) -> float:
    """ε(t): tăng từ 0 đến max_drop trong num_gradual bước, sau đó giữ max_drop
    (chỉnh lại cho đúng mã gốc theo đợt 1)."""

def tce_loss(logits: torch.Tensor, labels: torch.Tensor, drop_rate: float) -> torch.Tensor:
    """BCE trung bình sau khi bỏ tỉ lệ drop_rate mẫu có loss lớn nhất
    (phạm vi bỏ: theo câu trả lời câu 1 của đợt 1)."""

def rce_loss(logits: torch.Tensor, labels: torch.Tensor, beta: float) -> torch.Tensor:
    """BCE có trọng số theo điểm dự đoán mũ beta (theo câu trả lời câu 5 của đợt 1)."""
```

- `logits` là điểm **trước sigmoid**, shape `(n,)`. `labels` là 0/1 dạng float, shape `(n,)`.
- Dùng `torch.nn.functional.binary_cross_entropy_with_logits(..., reduction="none")` để có loss từng mẫu, ổn định số học hơn tự tính log.
- Thêm vào `recsys/config.py` các giá trị mặc định (tạm, sẽ chốt ở đợt 3):
  ```python
  TCE_MAX_DROP: float = ...      # theo mã gốc
  TCE_NUM_GRADUAL: int = ...     # theo mã gốc
  RCE_BETA: float = ...          # theo mã gốc
  DENOISE_PARAMS_IS_PROVISIONAL: bool = True
  ```

### 4.2 Test: `tests/recsys/test_denoise.py`

Dùng tensor nhỏ tự tạo, **không đọc `data/`**, không thêm `__init__.py`.

| # | Test | Kiểm tra gì |
|---|---|---|
| 1 | Lịch drop rate | `step = 0` cho 0; tăng đơn điệu; đạt đúng `max_drop` tại `num_gradual` và giữ nguyên sau đó |
| 2 | T-CE suy biến | `drop_rate = 0` thì kết quả bằng BCE trung bình thường (`torch.allclose`) |
| 3 | T-CE bỏ đúng mẫu | Với 10 mẫu có loss biết trước và `drop_rate = 0.2`: đúng các mẫu loss lớn nhất bị bỏ, đúng số lượng, đúng phạm vi (chỉ dương hay toàn batch, theo đợt 1) |
| 4 | T-CE không bỏ mẫu âm | (Nếu đợt 1 kết luận mã gốc chỉ bỏ mẫu dương) mẫu âm loss rất lớn vẫn được giữ |
| 5 | R-CE suy biến | `beta = 0` thì kết quả bằng BCE thường |
| 6 | R-CE giảm trọng số | Mẫu dương có điểm thấp đóng góp ít hơn khi `beta > 0` |
| 7 | Gradient | Trọng số R-CE được detach (nếu đúng mã gốc): gradient bằng gradient của BCE nhân trọng số, không có thêm số hạng từ trọng số |
| 8 | Đầu vào sai | `drop_rate` ngoài [0, 1) hoặc `beta < 0` thì báo `ValueError` |

**Xong đợt 2 khi:** `pytest -q` qua, PR (`feat/B5-denoise`) đã mở và Thiên Bảo đã duyệt.

---

## 5. Đợt 3: Gắn vào MF-BCE và chọn siêu tham số (sau khi MF-BCE xong)

### 5.1 Gắn vào mô hình
Thiên Bảo cài MF-BCE (`recsys/models/mf_bce.py`, lớp `MFBCE`) với tham số `loss` ∈ {`"bce"`, `"tce"`, `"rce"`} và `loss_params`. Vòng huấn luyện của MF-BCE sẽ gọi hàm của bạn:

```python
if self.loss == "tce":
    rate = drop_rate_schedule(step, **tce_params)
    loss = tce_loss(logits, labels, rate)
elif self.loss == "rce":
    loss = rce_loss(logits, labels, **rce_params)
```

Việc của bạn: kiểm tra phần gắn này đúng với ghi chú đợt 1, đặc biệt `step` có đếm theo batch hay không, và nếu khác thì góp ý trong PR. Thêm 1 test: MF-BCE với `loss="tce"` và `loss="rce"` chạy được trên `toy_interactions`, và cùng seed thì ra cùng kết quả.

### 5.2 Chọn siêu tham số trên validation
- **Dữ liệu:** bản dữ liệu mà giai đoạn 1 (B3) chọn, **sạch** (không có tấn công), đánh giá trên **validation**, user warm.
- **Lưới:** theo đề xuất ở đợt 1 đã được duyệt. Các tham số MF-BCE khác giữ cố định như B2 đã chọn.
- **Cách chọn:** giá trị cho NDCG@10 trung bình cao nhất trên validation. Nếu khoảng tin cậy chồng nhau nhiều thì ưu tiên giá trị gần mặc định của mã gốc, và ghi rõ trong báo cáo.
- **Ghi kết quả:** dùng `recsys.evaluation.results.save_run` với `stage="stage1"` và `RunConfig(..., mitigation="tce"/"rce", params={...})`.
- **Chốt:** ghi giá trị đã chọn vào `config.py`, đặt `DENOISE_PARAMS_IS_PROVISIONAL = False`, ghi ngày chốt. **Phải xong trước khi B6 bắt đầu.**

**Xong đợt 3 khi:** có bảng kết quả lưới siêu tham số (số từ lần chạy thật), giá trị đã chốt trong `config.py`, PR đã duyệt.

---

## 6. Phần báo cáo cuối kỳ (B8)

Phần bạn sẽ viết, dựa trên ghi chú đợt 1:
- Mục phương pháp: T-CE, R-CE kèm công thức, cách cài trong đồ án, chỗ khác mã gốc (nếu có).
- Cập nhật mục 2.5 (rò rỉ dữ liệu và khử nhiễu) với Gao 2022, He 2024 nếu có thời gian.
- Bảng chọn siêu tham số (đợt 3).

---

## 7. Quy trình nộp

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

**Mô tả PR cần có:** đường dẫn đến ghi chú đợt 1, các điểm khác mã gốc (nếu có), **output `pytest -q` dán nguyên văn**.

**Nếu chưa quen torch:** đợt 1 không cần code. Đợt 2 chỉ cần vài phép tính tensor (`sort`/`topk`, `sigmoid`, `pow`, `mean`). Nếu bị vướng thì báo Thiên Bảo sớm để chia lại việc, đừng để đến sát hạn.

---

## 8. Xong khi

- [ ] **Đợt 1:** `docs/Ghi chú T-CE R-CE.md` trả lời đủ 9 câu, có nguồn, có đề xuất lưới siêu tham số, đã được duyệt.
- [ ] **Đợt 2:** `recsys/mitigation/denoise.py` và 8 test đều qua; `pytest -q` của cả repo qua; PR đã duyệt.
- [ ] **Đợt 3:** T-CE/R-CE chạy trong MF-BCE; siêu tham số chọn trên validation và chốt trong `config.py` trước B6.
- [ ] Không có số nào trong ghi chú hay PR mà không có nguồn hoặc không đến từ lần chạy thật.
