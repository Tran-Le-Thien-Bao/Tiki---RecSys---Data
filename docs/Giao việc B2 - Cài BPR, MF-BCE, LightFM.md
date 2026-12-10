# Giao việc B2: Cài 3 mô hình còn thiếu (MF-BCE, BPR, LightFM)

**Người làm:** ____________ · **Người duyệt:** Nguyễn Trần Phú Cường (review code), Trần Lê Thiên Bảo (duyệt cuối)
**Hạn:** ____________ (Thiên Bảo điền) · **Nhánh:** `feat/B2-models`
**Đặc tả gốc:** `docs/DO_AN.md` mục 4.5.2 (mô hình), 4.7 (quy ước code), 4.8 (công thức) · **Lộ trình:** `docs/Lộ trình dự án.md`

---

## 0. Việc này nằm ở đâu trong dự án

```mermaid
flowchart LR
    X["Đã xong<br/>làm sạch dữ liệu · metric<br/>3 mô hình · bộ gắn cờ · pilot"]:::done
    B0["B0. Dọn nền"]:::done
    B1["B1. Gán nhãn → chốt λ<br/>(An Bình, Phúc Bảo)"]:::doing
    B2["B2. CÀI MF-BCE, BPR, LightFM<br/>⬅ BẠN Ở ĐÂY"]:::here
    B3["B3. Giai đoạn 1"]:::todo
    B4["B4. Code tấn công<br/>(Phú Cường)"]:::doing
    B5["B5. T-CE / R-CE<br/>(Nhật Bảo)"]:::doing
    B6["B6. Giai đoạn 2"]:::todo
    B8["B8. Báo cáo cuối kỳ"]:::todo
    X --> B1
    X --> B2 --> B3 --> B4
    B0 -.-> B2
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

**B2 không phải chờ ai và đang chặn 2 việc khác:**
- **B3 (giai đoạn 1):** cần đủ 6 mô hình mới chạy được.
- **Đợt 3 của Nhật Bảo (T-CE/R-CE):** cần MF-BCE. Vì vậy **làm MF-BCE trước tiên**.

---

## 1. Việc này để làm gì

Đồ án so sánh **6 mô hình** gợi ý. Đã có 3 mô hình: Popular, ItemKNN, ALS. Việc này cài 3 mô hình còn lại:

| Mô hình | Ý tưởng | Dùng trọng số tin cậy `w` thế nào | Vai trò trong đồ án |
|---|---|---|---|
| **MF-BCE** | Phân rã ma trận, loss BCE, mỗi mẫu dương kèm 4 mẫu âm | Nhân `w` vào số hạng **dương** | **Quan trọng nhất:** nền chung của 4 biện pháp ở RQ4 (240 lần huấn luyện ở giai đoạn 2b) |
| **BPR** | Học cách xếp sản phẩm đã mua lên trên sản phẩm chưa mua | Nhân `w` vào loss của cặp (u, i, j) | Mô hình xếp hạng kinh điển |
| **LightFM** | Dùng thêm đặc trưng sản phẩm (danh mục, thương hiệu) | Không dùng `w` | Gợi ý được cho người dùng mới (cold) |

---

## 2. Quy tắc bắt buộc

1. **Mọi hàm ngẫu nhiên nhận `seed` tường minh**, và cùng seed phải ra cùng kết quả. Giai đoạn 1 và 2 chạy nhiều seed để đo nhiễu, nên nếu không tất định thì không tách được nhiễu với hiệu ứng.
2. **Chọn siêu tham số trên validation**, không bao giờ nhìn test.
3. Không `print` dữ liệu; dùng `logging`.
4. Code chạy được trên **Python 3.9** (máy chạy chính): giữ `from __future__ import annotations`, không dùng `match`.
5. Test dùng dữ liệu giả, **không đọc `data/`**, không thêm `__init__.py` vào thư mục test con.

---

## 3. Chuẩn bị

```powershell
.venv\Scripts\Activate.ps1
git checkout main; git pull
git checkout -b feat/B2-models
pytest -q        # phải ra "73 passed, 2 skipped" (2 test bỏ qua vì máy không cài PySpark)
```

**Code cần đọc trước:**

| File | Đọc để biết |
|---|---|
| `recsys/models/base.py` | Lớp `Recommender`: đã lo ánh xạ id, dựng ma trận `R` (giá trị = `w`), loại sản phẩm đã xem, lấy top-K. Mô hình con chỉ cài `_fit` và `_score`. |
| `recsys/models/als.py`, `popular.py` | Ví dụ mô hình có sẵn (ngắn, khoảng 30 dòng) |
| `bigdata/runner.py` (`_MODEL_SPECS`) | Tên file và tên lớp mà runner Spark mong đợi |
| `recsys/experiments/pilot.py` | Cách nhóm chạy một cấu hình và đánh giá |
| `tests/conftest.py`, `tests/recsys/test_eval_models.py` | Fixture `toy_interactions` và cách test mô hình hiện có |

---

## 4. Đặt tên đúng (quan trọng)

`bigdata/runner.py` đã đăng ký sẵn tên. Đặt sai tên thì runner Spark không tìm thấy mô hình.

| Mô hình | File | Tên lớp | Thuộc tính `name` |
|---|---|---|---|
| MF-BCE | `recsys/models/mf_bce.py` | `MFBCE` | `"mf_bce"` |
| BPR | `recsys/models/bpr.py` | `BPR` | `"bpr"` |
| LightFM | `recsys/models/lightfm_model.py` | `LightFMModel` | `"lightfm"` |

File LightFM **không** đặt tên `lightfm.py`, vì sẽ trùng tên thư viện `lightfm` và gây lỗi import.

---

## 5. Phần dùng chung cho MF-BCE và BPR: `recsys/models/_torch_mf.py`

- **Lấy mẫu dương:** từ `R.tocoo()`: `u = row`, `i = col`, `w = data`. `w` chính là trọng số tin cậy, bằng 1 khi không dùng biện pháp nào.
- **Lấy mẫu âm:** chọn `j` ngẫu nhiên đều trong `[0, n_items)` bằng `rng = np.random.default_rng(seed)`. Nếu `j` trùng sản phẩm user đã xem thì lấy lại 1 lần; có thể dùng tập các cặp đã có, hoặc tra `R[u, j]`.
- **Thiết lập tất định ở đầu `_fit`:** gọi `torch.manual_seed(seed)` và `torch.set_num_threads(1)`.
- **Embedding:** `P` (user × factors), `Q` (item × factors), bias sản phẩm `b`. Khởi tạo `normal(0, 0.01)`.

**Không dùng BPR của thư viện `implicit`:** đặc tả yêu cầu nhân `w` vào loss của từng cặp, nhưng BPR của `implicit` chỉ xem ô nào khác 0 là "có tương tác" và bỏ qua giá trị trọng số. Tự viết bằng torch vừa đúng đặc tả, vừa dùng chung code với MF-BCE.

---

## 6. MF-BCE (làm đầu tiên)

```python
class MFBCE(Recommender):
    name = "mf_bce"

    def __init__(self, factors: int = 64, lr: float = 1e-3, weight_decay: float = 0.0,
                 epochs: int = 20, batch_size: int = 1024,
                 neg_per_pos: int = config.MF_BCE_NEG_PER_POS,
                 loss: str = "bce", loss_params: dict | None = None) -> None: ...
```

**Vòng huấn luyện, mỗi epoch:**
1. Trộn thứ tự các mẫu dương bằng `rng`.
2. Với mỗi batch mẫu dương, lấy thêm `neg_per_pos` (= 4) mẫu âm cho mỗi mẫu dương.
3. Tính `logits = (P[u] * Q[i]).sum(1) + b[i]`; nhãn là 1 cho mẫu dương, 0 cho mẫu âm.
4. Tính loss theo tham số `loss`:
   - `"bce"`: `F.binary_cross_entropy_with_logits(logits, labels, reduction="none")`. **Nhân `w` vào số hạng của mẫu dương**, mẫu âm giữ trọng số 1, rồi lấy trung bình. Tách phần này thành một hàm nhỏ, ví dụ `weighted_bce(logits, labels, weights)`, để test riêng.
   - `"tce"` hoặc `"rce"`: gọi `tce_loss` hoặc `rce_loss` trong `recsys/mitigation/denoise.py` của Nhật Bảo (giao diện ở `docs/Giao việc B5 - Nhật Bảo - T-CE và R-CE.md` mục 4.1 và 5.1). Trước khi file đó có, báo `NotImplementedError`.
5. Đếm `step` = số batch đã chạy. T-CE cần biến này để tăng dần tỉ lệ bỏ mẫu.
6. Optimizer: `torch.optim.Adam(lr=lr, weight_decay=weight_decay)`.

**`_score(user_idx, item_idx)`:** `P[user_idx] @ Q[item_idx].T + b[item_idx]`, chuyển về `numpy float32`, chạy trong `torch.no_grad()`.

**Ước lượng khối lượng:** bản `all_0core` có 278.320 mẫu dương, nhân 5 (1 dương + 4 âm) thành khoảng 1,4 triệu mẫu mỗi epoch. Đo thời gian thật rồi ghi vào PR.

---

## 7. BPR

- Dùng chung phần ở mục 5.
- Mỗi mẫu dương `(u, i, w)` lấy **1** mẫu âm `j`.
- **Loss** (`docs/DO_AN.md` mục 4.8): `-(w * F.logsigmoid(ŷ_ui − ŷ_uj)).mean()`, regularization qua `weight_decay`.
- `_score` giống MF-BCE.

---

## 8. LightFM

- Thuộc tính lớp: `supports_cold = True`, `uses_weight = False`.
- **Đặc trưng sản phẩm** lấy từ `data/processed/products.parquet` (được truyền vào qua tham số `item_features` của `fit`):
  - `category`: 9 danh mục;
  - `brand_name`: 1.173 thương hiệu, 13,1% bị thiếu nên gán `"unknown"`;
  - thêm đặc trưng định danh cho từng sản phẩm (ma trận đơn vị);
  - dựng ma trận `scipy.sparse` **theo đúng thứ tự `self.item_ids`**. Sản phẩm không có trong bảng sản phẩm chỉ có đặc trưng định danh.
- **Huấn luyện:** `LightFM(no_components=64, loss="warp", random_state=seed)` và `.fit((R > 0).tocoo(), item_features=F, epochs=20, num_threads=1)`.
- **`_score`:** lấy `get_item_representations(F)` và `get_user_representations()`, rồi tính `user_emb[u] @ item_emb[i].T + item_bias[i]`. Nhân ma trận như vậy nhanh hơn gọi `predict` từng cặp.
- **`_score_cold`:** người dùng mới không có biểu diễn, nên chỉ dùng `item_bias`, lặp lại cho mọi người dùng.
- **Lưu ý:**
  - `run_config` của pilot hiện **không truyền `item_features`**. Runner giai đoạn 1 (B3) phải đọc `products.parquet` và truyền vào.
  - Thư viện báo cảnh báo "compiled without OpenMP" là bình thường: chỉ chạy 1 luồng, phù hợp yêu cầu tất định.

---

## 9. Test: `tests/recsys/test_models_torch.py`

Dùng fixture `toy_interactions` (trong `tests/conftest.py`) và `epochs=2` để test chạy nhanh.

| # | Test | Áp dụng | Kiểm tra gì |
|---|---|---|---|
| 1 | Chạy được | cả 3 | Huấn luyện xong không lỗi; `score` ra đúng shape `(số user, số item)` |
| 2 | Tất định | cả 3 | Cùng seed thì điểm giống hệt (`np.testing.assert_array_equal`); khác seed thì khác |
| 3 | Loại sản phẩm đã xem | cả 3 | `recommend` không trả lại sản phẩm user đã tương tác trong train |
| 4 | Dùng đúng `w` | MF-BCE, BPR | Test **trực tiếp hàm loss**: `w = 0` cho một mẫu dương thì mẫu đó đóng góp 0; `w = 1` cho mọi mẫu thì kết quả bằng BCE (hoặc BPR) thường. Không test qua chất lượng gợi ý vì trên dữ liệu nhỏ kết quả dao động. |
| 5 | Mẫu âm | MF-BCE, BPR | Đúng `neg_per_pos` mẫu âm cho mỗi mẫu dương; cùng seed thì ra cùng mẫu |
| 6 | Người dùng mới | LightFM | `score` cho user không có trong train trả điểm hữu hạn (không phải NaN); `uses_weight` là `False` |
| 7 | Đăng ký runner | cả 3 | `bigdata.runner.available_models()` có đủ `"bpr"`, `"mf_bce"`, `"lightfm"` |
| 8 | Loss chưa có | MF-BCE | `loss="tce"` báo `NotImplementedError` khi chưa có `denoise.py` (bỏ test này khi Nhật Bảo xong) |

Chạy `pytest -q` cho **cả repo**, không chỉ file mới.

---

## 10. Chọn siêu tham số trên validation (chạy trên dữ liệu thật)

- **Dữ liệu:** `all_2core` (đủ người dùng, chạy nhanh hơn 0-core), seed 0, đánh giá trên **val**, user warm, đo **NDCG@10**.
- **Lưới nhỏ:**

| Mô hình | Lưới |
|---|---|
| MF-BCE | factors {32, 64} × lr {1e-3, 5e-3} × epochs {10, 20, 40} |
| BPR | như MF-BCE |
| LightFM | no_components {32, 64} × epochs {10, 30} × loss {`warp`, `bpr`} |

- **Lưu kết quả** bằng `recsys.evaluation.results.save_run` với `stage="stage1"` và `RunConfig(stage="stage1", model=..., k=2, params={...})`. `run_id` tự sinh theo tham số.
- **Chốt** tham số tốt nhất vào `recsys/config.py`: `MF_BCE_PARAMS`, `BPR_PARAMS`, `LIGHTFM_PARAMS`. Ghi ngày chốt.
- **Không nhìn tập test.**
- Ghi chú cho báo cáo: tham số chỉ chọn trên `all_2core` rồi dùng cho mọi bản dữ liệu. Đây là một đơn giản hóa và phải nêu trong phần hạn chế.

---

## 11. Mở PR

```powershell
pytest -q
git add recsys/models/ recsys/config.py tests/recsys/test_models_torch.py
git commit -m "B2: MF-BCE, BPR (torch), LightFM kèm test, chọn tham số trên validation"
git push -u origin feat/B2-models
# mở PR vào main
```

**Mô tả PR cần có:**
- tóm tắt cách cài; nếu khác hướng dẫn này thì nêu lý do;
- **output `pytest -q` dán nguyên văn**;
- bảng kết quả lưới siêu tham số (NDCG@10 trên val, số từ lần chạy thật) và thời gian huấn luyện một lần của từng mô hình.

**Sau khi mở PR:**
- Nhờ **Phú Cường review** (checklist ở mục 7 file giao việc B4).
- Báo **Nhật Bảo** khi MF-BCE đã có tham số `loss`, để bạn ấy làm đợt 3.

---

## 12. Xong khi

- [ ] 3 file mô hình đúng tên ở mục 4; `bigdata.runner.available_models()` liệt kê đủ 6 mô hình.
- [ ] MF-BCE có tham số `loss` ∈ {`bce`, `tce`, `rce`} sẵn chỗ để gọi hàm của Nhật Bảo.
- [ ] 8 test ở mục 9 đều qua; `pytest -q` của cả repo qua.
- [ ] Đã chọn tham số trên validation, đã chốt vào `config.py`, có bảng kết quả trong PR.
- [ ] Không có `print` dữ liệu, không commit file trong `data/` hay `per_user.parquet`.
- [ ] PR đã được Phú Cường review và Thiên Bảo duyệt.

**Bước tiếp theo sau B2:** viết runner giai đoạn 1 `recsys/experiments/stage1.py` (B3): 6 mô hình × 4 k-core × 2 cách lấy sao × 3 seed, theo khung của `pilot.py`, chạy trên val.
