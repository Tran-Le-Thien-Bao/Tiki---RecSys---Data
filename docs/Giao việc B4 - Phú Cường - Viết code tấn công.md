# Giao việc B4 + B6a: Sinh dữ liệu tấn công và chạy thí nghiệm tấn công

**Người làm:** Nguyễn Trần Phú Cường · **Người duyệt:** Trần Lê Thiên Bảo
**Hạn phần A:** ____________ · **Hạn phần B:** ____________ · **Hạn phần C:** ____________ (Thiên Bảo điền)
**Nhánh:** `feat/B4-attacks` (phần A), `feat/B6-stage2` (phần B, C)
**Đặc tả gốc:** `docs/DO_AN.md` mục 4.3 (quy tắc), 4.5.3 (đánh giá), 4.5.7 (tấn công), 4.6 (kế hoạch) · **Lộ trình:** `docs/Lộ trình dự án.md`
**Cập nhật 14/12/2026:** B1 (λ) và B2 (6 mô hình) đã xong. Thêm phần B, C (giai đoạn 2a).

---

## 0. Việc này nằm ở đâu trong dự án

```mermaid
flowchart LR
    X["Đã xong<br/>dữ liệu · metric · 6 mô hình<br/>bộ gắn cờ · λ · lọc cứng + trọng số"]:::done
    B3["B3. Giai đoạn 1<br/>chọn bản dữ liệu (An Bình)"]:::doing
    A["A. CODE TẤN CÔNG<br/>⬅ BẠN, LÀM NGAY"]:::here
    B["B. HÀM CHẠY GIAI ĐOẠN 2<br/>⬅ BẠN"]:::here
    C["C. CHẠY 2a + PHÂN TÍCH RQ1, RQ2<br/>⬅ BẠN"]:::here
    B5["B5. T-CE / R-CE<br/>(Nhật Bảo)"]:::doing
    N["2b, 2c + RQ4<br/>(Nhật Bảo)"]:::todo
    B8["B8. Báo cáo DS300"]:::todo
    X --> A --> B --> C --> B8
    B3 --> C
    B5 --> N
    B --> N --> B8
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef here fill:#fff3cd,stroke:#e0a800,stroke-width:3px;
    classDef doing fill:#fff3cd,stroke:#e0a800;
    classDef todo fill:#f1f3f5,stroke:#868e96;
```

| Phần | Nội dung | Bắt đầu được khi nào |
|---|---|---|
| **A** | Code sinh tấn công + 12 test trên dữ liệu giả | **Ngay**. Không cần dữ liệu thật |
| **B** | Hàm `run_config` cho giai đoạn 2 (tấn công + biện pháp + đo) và test | **Ngay sau A**. Test bằng dữ liệu giả |
| **C** | Sinh tấn công thật, chạy 2a (390 lần), viết phân tích RQ1, RQ2 | Khi **B3 chốt bản dữ liệu** (`tam_thoi: false` trong `results/stage1/stage1_summary.json`) |

Phần B là **hàm dùng chung**: Nhật Bảo dùng nó để chạy 2b, 2c. Vì vậy phần B cần xong sớm.

---

## 1. Việc này để làm gì

Đồ án hỏi: *nếu kẻ gian tạo tài khoản giả để đẩy một sản phẩm lên top gợi ý thì 6 mô hình bị lệch đến đâu?*
- **RQ1:** tấn công có làm giảm chất lượng gợi ý chung (NDCG@K) và làm đổi thứ hạng giữa các mô hình (Kendall tau) không?
- **RQ2 (câu hỏi lõi):** tấn công đẩy được sản phẩm mục tiêu vào top-K bao nhiêu (hit ratio@K, prediction shift)?

Để đo được, nhóm phải **tự tạo tấn công có kiểm soát**: biết chính xác có bao nhiêu tài khoản giả, chúng đẩy sản phẩm nào, theo kiểu nào. Sau đó so mô hình học trên dữ liệu sạch với mô hình học trên dữ liệu có tài khoản giả.

---

## 2. Kiến thức cần nắm trước (khoảng 1 giờ đọc)

1. **Tấn công shilling (push attack):** mỗi hồ sơ giả gồm **sản phẩm mục tiêu** (muốn đẩy lên) và các **sản phẩm đệm (filler)** để hồ sơ trông giống người thật. Bạn đã viết phần này ở mục 3.6 báo cáo giữa kỳ. Đọc thêm Lam & Riedl 2004, Shrestha và cs. 2021 (`docs/DO_AN.md` mục 6).
2. **Phản hồi ngầm:** đồ án không dùng điểm sao mà dùng "đã review = 1". Vì vậy các kiểu tấn công kinh điển vốn dựa trên điểm sao (random, average) phải được **chuyển sang dạng chọn sản phẩm** (mục 4.2).
3. **Code hiện có cần đọc:**

| File | Đọc để biết |
|---|---|
| `recsys/schema.py` | Cột của bảng tương tác, `validate_interactions`, `RunConfig` (có sẵn `attack`, `attack_level`, `mitigation`, `eval_split`) |
| `recsys/config.py` | `ATTACK_TYPES`, `ATTACK_LEVELS`, `N_TARGETS_*`, `FAKE_USER_ID_START`, `TRUST_LAMBDA` (đã chốt), `MF_BCE_PARAMS`, `BPR_PARAMS`, `LIGHTFM_PARAMS` |
| `recsys/mitigation/flags.py` | `flag_reviews()`, `flags_by_pair()`: bộ gắn cờ |
| `recsys/mitigation/trust.py` | `attach_flags`, `hard_filter`, `trust_weight`, `apply_mitigation` (An Bình đã viết) |
| `recsys/evaluation/metrics.py` | `evaluate`, `hit_at_k`, `prediction_shift`, `kendall_tau` |
| `bigdata/runner.py` | `run_single_config`: cách giai đoạn 1 chạy một cấu hình (phần B làm bản đầy đủ hơn) |
| `tests/conftest.py` | Fixture `toy_interactions` (đã có 1 hồ sơ giả mẫu) |

---

## 3. Quy tắc bắt buộc

1. **Hồ sơ giả chỉ được thêm vào train.** Hàm sinh tấn công **không nhận và không trả** val/test.
2. **Không chạm vào dòng của user thật trong train:** không sửa, không xóa.
3. `user_id` của hồ sơ giả **âm**, bắt đầu từ `config.FAKE_USER_ID_START` (−1, −2, …), và `is_fake = True`. `validate_interactions` đã kiểm tra `is_fake == (user_id < 0)`.
4. **Metric chỉ tính trên user thật.** User giả không bao giờ nằm trong tập đánh giá.
5. **Mọi hàm ngẫu nhiên nhận `seed` tường minh.** Dùng `np.random.default_rng(seed)`, không dùng `np.random.seed` toàn cục.
6. **Không sao chép nội dung review thật** vào hồ sơ giả. Nội dung của kiểu `observed` là **câu mẫu tự đặt** trong `config.py`. Không in hay log nội dung review thật.
7. **Không gán cờ theo `is_fake`.** Cờ của hồ sơ giả phải tính bằng chính `flag_reviews()`, **chạy trên bảng review thật + giả gộp lại**, giống hệt cách tính cho user thật. Nếu gán cờ theo `is_fake` thì bộ gắn cờ "biết trước đáp án" và RQ4 thành vô nghĩa. Biện pháp phòng thủ **không bao giờ được đọc cột `is_fake`**.
8. **Không chỉnh gì sau khi đã thấy kết quả tấn công:** λ, ngưỡng cờ, câu mẫu `observed`, siêu tham số mô hình đều cố định trước phần C.
9. Code chạy được trên **Python 3.9**: giữ `from __future__ import annotations`, không dùng `match`.

---

## 4. Thiết kế đã chốt

Phần này chuyển đặc tả `docs/DO_AN.md` mục 4.5.7 thành quy tắc cụ thể. **Muốn đổi điểm nào thì hỏi Thiên Bảo trước khi code.**

### 4.1 Sản phẩm mục tiêu

- Chọn từ **các sản phẩm có trong train sạch** (không có trong train thì mô hình không chấm điểm được).
- Độ phổ biến = số **user thật** khác nhau có tương tác với sản phẩm trong train.
- Xếp sản phẩm theo độ phổ biến giảm dần, hòa thì `product_id` nhỏ đứng trước. Sau đó:
  - **10 sản phẩm ít phổ biến:** lấy ngẫu nhiên trong **30% cuối** bảng xếp hạng;
  - **10 sản phẩm phổ biến trung bình:** lấy ngẫu nhiên trong khoảng **40%–60%**;
  - hai nhóm không trùng nhau.
- Mục tiêu **chỉ phụ thuộc (train sạch, seed)**: cùng seed thì 4 kiểu × 3 mức dùng **cùng 20 mục tiêu**.

### 4.2 Bốn kiểu tấn công (chuyển sang phản hồi ngầm)

| Kiểu | Cách chọn sản phẩm đệm | Thời điểm (`ts`) | Nội dung review giả |
|---|---|---|---|
| `random` | Ngẫu nhiên **đều** trong các sản phẩm của train (trừ 20 mục tiêu) | Ngẫu nhiên đều trong [ts nhỏ nhất, ts lớn nhất] của train | Rỗng |
| `average` | Ngẫu nhiên, xác suất **tỉ lệ với độ phổ biến** | Như trên | Rỗng |
| `bandwagon` | Ngẫu nhiên đều trong **top `BANDWAGON_TOP_N` = 50** sản phẩm phổ biến nhất (trừ mục tiêu) | Như trên | Rỗng |
| `observed` | Như `average` | Mỗi hồ sơ đăng **dồn dập**: bắt đầu ngẫu nhiên trong khoảng train, các review sau cách nhau `OBSERVED_GAP_MIN` = 2 phút | Lấy ngẫu nhiên từ `OBSERVED_TEMPLATES` (3 câu tự đặt, mỗi câu > 20 ký tự) |

**Vì sao `observed` khác:** với mô hình gợi ý, `observed` gần giống `average` vì mô hình không đọc thời gian và nội dung. Điểm khác là `observed` **bắt chước dấu vết mà bộ gắn cờ được thiết kế để bắt** (cùng nội dung, đăng dồn dập). Nhờ vậy RQ4 đo được: khi tấn công để lại dấu vết thì lọc và trọng số cứu được bao nhiêu. Ba kiểu kia không để lại dấu vết chữ nên bộ gắn cờ gần như không bắt được, và đó cũng là kết quả cần báo cáo.

Cờ có bật hay không là **kết quả đo được, không thiết kế sẵn**. Ví dụ `burst` cần ≥ 5 sản phẩm trong 60 phút. Ở bản 0-core mỗi hồ sơ có thể chỉ có 2 sản phẩm (mục 4.3) nên `burst` sẽ không bật; đó là kết quả thật. Câu mẫu `observed` **không được cố tình chứa từ khóa** trong `PROMO_KEYWORDS`; 3 câu ở mục 5.3 đã kiểm là không chứa.

### 4.3 Số lượng và kích thước hồ sơ

- **Số hồ sơ giả** = `round(level × số user thật trong train)`, tối thiểu 1.
- **Mỗi hồ sơ** = **1 sản phẩm mục tiêu** + **F sản phẩm đệm**:
  - F = trung vị số tương tác mỗi user thật trong train, làm tròn, tối thiểu 1. **Tính từ dữ liệu, không gán cứng.** Trên toàn bộ dữ liệu, 75,7% user chỉ có 1 tương tác, nên ở bản 0-core F rất có thể bằng 1.
  - Không trùng sản phẩm trong một hồ sơ. Sản phẩm đệm không được là mục tiêu.
  - Nếu số sản phẩm khả dụng ít hơn F (chỉ xảy ra trên dữ liệu giả rất nhỏ) thì lấy tối đa có thể và ghi log cảnh báo.
- **Chia hồ sơ đều cho 20 mục tiêu** theo vòng (hồ sơ thứ j đẩy mục tiêu `j mod 20`). Cả 20 mục tiêu bị tấn công **trong cùng một lần huấn luyện**.
- **Các mức lồng nhau:** sinh sẵn hồ sơ cho mức lớn nhất (5%), rồi mức 1% và 3% lấy **n hồ sơ đầu tiên**. Tăng mức chỉ là thêm hồ sơ, không đổi hồ sơ cũ, nên so sánh giữa các mức ít nhiễu hơn.
- **Các cột khác của dòng giả:** `rating = 5`, `n_reviews = 1`, `is_fake = True`; `user_id` = −1, −2, … theo thứ tự hồ sơ; kiểu dữ liệu đúng `schema.INTERACTION_COLUMNS`.

### 4.4 Review giả (để chạy bộ gắn cờ)

Mỗi dòng tương tác giả đi kèm một bản ghi review giả, có đúng các cột `flag_reviews()` cần:

`review_id` (âm, không trùng) · `user_id` · `product_id` · `title` = `""` · `content` (rỗng hoặc câu mẫu) · `created_at` = `ts` · `had_phone` = `False`

---

## 5. Phần A: code sinh tấn công (làm ngay)

### 5.1 File `recsys/attacks/generate.py`

Các hàm thuần, không đọc file (trừ hàm CLI):

```python
@dataclass(frozen=True)
class AttackData:
    interactions: pd.DataFrame   # chỉ các dòng giả, đúng schema.INTERACTION_COLUMNS
    reviews: pd.DataFrame        # review giả, đúng cột flag_reviews() cần
    info: dict                   # số đếm tổng hợp: n_fake, filler_size, targets, ...

def item_popularity(train: pd.DataFrame) -> pd.Series:
    """Số user thật khác nhau theo product_id (bỏ user_id < 0)."""

def select_targets(train: pd.DataFrame, seed: int) -> pd.DataFrame:
    """20 mục tiêu: cột product_id, group ('unpopular' | 'mid'), popularity."""

def filler_size(train: pd.DataFrame) -> int:
    """Trung vị số tương tác/user thật trong train, tối thiểu 1."""

def generate_attack(train: pd.DataFrame, targets: pd.DataFrame, attack: str,
                    level: float, seed: int) -> AttackData:
    """Sinh hồ sơ giả cho một (kiểu, mức, seed). Các mức lồng nhau (mục 4.3)."""

def inject(train: pd.DataFrame, attack: AttackData) -> pd.DataFrame:
    """train + dòng giả; gọi schema.validate_interactions trước khi trả về."""
```

Gợi ý phần lồng nhau: trong `generate_attack`, luôn sinh `n_max = round(max(ATTACK_LEVELS) × số user thật)` hồ sơ bằng **một** `rng = np.random.default_rng(seed)` (cộng thêm hằng số theo kiểu tấn công vào seed để mỗi kiểu có luồng ngẫu nhiên riêng), rồi cắt lấy `n = round(level × số user thật)` hồ sơ đầu.

### 5.2 CLI: `python -m recsys.attacks.generate --star all --k 0 --seeds 0 1 2 3 4`

- Đọc `data/splits/<star>_<k>core/train.parquet`.
- Với mỗi seed: chọn mục tiêu, sinh 4 kiểu × 3 mức, ghi vào:
  - `data/attacks/<star>_<k>core/s<seed>_targets.parquet`
  - `data/attacks/<star>_<k>core/<attack>_<level>_s<seed>_interactions.parquet`
  - `data/attacks/<star>_<k>core/<attack>_<level>_s<seed>_reviews.parquet`
- Ghi `results/attacks/<star>_<k>core/summary.json`: mục tiêu theo seed (`product_id`, nhóm, độ phổ biến), F, số hồ sơ mỗi mức, và **số dòng giả bị mỗi luật gắn cờ** khi chạy `flag_reviews()` trên **review thật + giả gộp lại**. Chỉ số đếm, không có nội dung.
- Dùng `logging`, không `print` dữ liệu.

### 5.3 Thêm vào `recsys/config.py`

```python
ATTACKS_DIR: Path = DATA_DIR / "attacks"
TARGET_UNPOPULAR_BAND: tuple[float, float] = (0.70, 1.00)   # 30% cuối bảng xếp hạng độ phổ biến
TARGET_MID_BAND: tuple[float, float] = (0.40, 0.60)
BANDWAGON_TOP_N: int = 50
OBSERVED_GAP_MIN: int = 2
OBSERVED_TEMPLATES: tuple[str, ...] = (   # câu tự đặt, KHÔNG lấy từ dữ liệu, không chứa PROMO_KEYWORDS
    "Sản phẩm quá tuyệt vời, mọi người nên mua ngay nhé",
    "Hàng chất lượng, giá rẻ bất ngờ, mình rất hài lòng",
    "Shop uy tín, giao siêu nhanh, đáng đồng tiền bát gạo",
)
```

Đổi `config.py` là đổi quy ước chung: ghi rõ trong mô tả PR và báo cả nhóm.

### 5.4 Chốt chặn chống đánh giá vòng tròn

Ở **đầu CLI** (không đặt trong hàm thuần, để test vẫn chạy được), dừng với mã 1 và không ghi file nếu một trong các điều sau đúng:

```python
if config.TRUST_LAMBDA_IS_PROVISIONAL:            # hiện đã là False (B1 xong)
    log.error("λ còn TẠM — không sinh dữ liệu tấn công thật."); return 1
s1 = json.loads((config.RESULTS_DIR / "stage1" / "stage1_summary.json").read_text(encoding="utf-8"))
if s1.get("tam_thoi", True):
    log.error("Giai đoạn 1 chưa chốt bản dữ liệu (tam_thoi = true)."); return 1
if f"{args.star}_{args.k}core" != s1["chosen"]:
    log.error("Bản dữ liệu khác bản giai đoạn 1 đã chọn: %s", s1["chosen"]); return 1
```

Không thêm cờ để bỏ qua chốt chặn.

### 5.5 Test: `tests/recsys/test_attacks.py`

Tạo trong file test một fixture **dữ liệu giả lớn hơn** `toy_interactions`, ví dụ 300 user × 60 sản phẩm, sinh bằng `default_rng(0)`, có vài sản phẩm rất phổ biến. **Không đọc `data/`.** Không thêm `__init__.py` vào `tests/recsys/`.

| # | Test | Kiểm tra gì |
|---|---|---|
| 1 | Tất định | Cùng seed thì kết quả giống hệt (`pd.testing.assert_frame_equal`); khác seed thì khác |
| 2 | Định danh | Mọi dòng giả có `user_id < 0`, `is_fake = True`; `inject()` qua `validate_interactions` |
| 3 | User thật nguyên vẹn | Sau `inject`, các dòng của user thật giống hệt train ban đầu |
| 4 | Số lượng | Số hồ sơ = `round(level × số user thật)`; mỗi hồ sơ có đúng 1 + F sản phẩm (hoặc ít hơn kèm cảnh báo) |
| 5 | Mục tiêu trong hồ sơ | Mỗi hồ sơ đúng 1 mục tiêu; 20 mục tiêu chia đều (chênh tối đa 1); sản phẩm đệm không phải mục tiêu; không trùng (user, product) |
| 6 | Chọn mục tiêu | 10 + 10, không trùng, nằm đúng dải xếp hạng; giống nhau cho mọi kiểu và mức khi cùng seed |
| 7 | Lồng nhau | Hồ sơ mức 1% là n hồ sơ đầu của mức 3%, mức 3% là n hồ sơ đầu của mức 5% |
| 8 | Sản phẩm đệm hợp lệ | Mọi sản phẩm đệm có trong train sạch; `bandwagon` chỉ lấy từ top-N |
| 9 | Thời điểm | Mọi `ts` nằm trong [min, max] của train; với `observed`, mỗi hồ sơ trải dài < 60 phút |
| 10 | Gắn cờ | `flag_reviews()` chạy không lỗi; `observed` đủ hồ sơ thì có dòng bị `dup_content`; `random` không có dòng nào bị `dup_content` hay `promo`; không câu mẫu nào chứa `PROMO_KEYWORDS` |
| 11 | Chốt chặn | `monkeypatch` cho `tam_thoi = True` hoặc sai bản dữ liệu: CLI trả mã 1 và không ghi file |
| 12 | Đầu vào sai | `attack` ngoài `ATTACK_TYPES` hoặc `level` ngoài `ATTACK_LEVELS` thì báo `ValueError` |

Không cần kiểm định thống kê chặt. Chỉ cần kiểm tra lỏng, ví dụ với `average` thì sản phẩm phổ biến nhất xuất hiện nhiều hơn sản phẩm ít phổ biến nhất.

**Xong phần A khi:** 12 test qua, `pytest -q` cả repo qua, PR `feat/B4-attacks` đã được duyệt.

---

## 6. Phần B: hàm chạy một cấu hình giai đoạn 2 (sau phần A)

### 6.1 Vì sao cần hàm mới

`bigdata/runner.py::run_single_config` (dùng cho pilot và giai đoạn 1) **không đủ cho giai đoạn 2**:

| Thiếu / sai | Hậu quả nếu dùng lại |
|---|---|
| Không nạp dữ liệu tấn công | Không có RQ1, RQ2 |
| Không đo hit ratio, điểm mục tiêu | Không có RQ2 |
| `filter` chỉ dùng 2 cờ `dup_content ∪ promo` (quy ước pilot); không có `trust`, `tce`, `rce` | Không khớp `trust.hard_filter` (3 cờ) và RQ4 |
| Gọi `get_model(name, cfg.params)` với `params` rỗng nên **dùng tham số mặc định**, không dùng `MF_BCE_PARAMS`, `BPR_PARAMS`, `LIGHTFM_PARAMS` đã chốt ở B2 | MF-BCE, BPR chạy 20 epoch thay vì 40; LightFM sai số chiều |
| Không truyền `item_features` | LightFM chạy như MF thường, mất ý nghĩa "dùng đặc trưng sản phẩm" |

Không sửa `run_single_config` (kết quả giai đoạn 1 đã chạy bằng nó). Viết hàm mới trong `recsys/`, để `bigdata/runner.py` gọi lại khi chạy phân tán (IE212).

### 6.2 File `recsys/experiments/stage2.py`

```python
def model_for(cfg: RunConfig) -> Recommender:
    """Tạo mô hình với tham số đã chốt trong config.py (cfg.params ghi đè nếu có).
    mitigation 'tce'/'rce' chỉ hợp lệ với model 'mf_bce': MFBCE(loss=..., loss_params=config.TCE_*/RCE_*)."""

def build_train(cfg: RunConfig, train: pd.DataFrame, reviews: pd.DataFrame
                ) -> tuple[pd.DataFrame, np.ndarray | None, set[int]]:
    """1) cfg.attack khác None: inject() hồ sơ giả của (attack, level, seed);
       2) flag_reviews() trên review THẬT + GIẢ gộp lại -> pair_flags -> attach_flags;
       3) apply_mitigation(train, cfg.mitigation) -> (train_fit, sample_weight);
       4) trả thêm tập 20 mục tiêu của seed. Không đọc cột is_fake ở bước 2–3."""

def run_config(cfg: RunConfig, root: Path = config.RESULTS_DIR) -> dict:
    """Huấn luyện + đánh giá một cấu hình, lưu bằng save_run(stage='stage2', ...).
    Bỏ qua nếu đã có summary.json (resume)."""

def stage2_configs(part: str, seeds=config.SEEDS_STAGE2) -> list[RunConfig]:
    """part '2a' | '2b' | '2c' -> danh sách RunConfig đúng bảng mục 4.6 DO_AN."""
```

**Đánh giá trong `run_config`:**
- `eval_split = "test"`: giai đoạn 2 là đo cuối cùng, mọi lựa chọn (bản dữ liệu, siêu tham số, λ) đã chốt trên validation.
- Tập user đánh giá = **user thật warm của bản sạch** (có tương tác trong train sạch và có trong test). Giữ **cùng tập user** cho bản sạch và mọi bản tấn công, để so cặp được.
- Mỗi user lưu trong `per_user.parquet` (user đã băm): `recall@10/20`, `ndcg@10/20` như cũ, cộng thêm:
  - `hit@10`, `hit@20`: có ≥ 1 trong 20 mục tiêu nằm trong top-K (bỏ mục tiêu user đã tương tác trong train);
  - `target_score`: điểm trung bình mô hình chấm cho 20 mục tiêu (để tính prediction shift);
  - `target_rank`: thứ hạng tốt nhất của mục tiêu.
  
  Các tên này đã có trong `schema.METRIC_NAMES`.
- **Bản sạch cũng phải đo các cột mục tiêu** với 20 mục tiêu của cùng seed, vì prediction shift = điểm sau tấn công − điểm sạch, **cùng mô hình, cùng seed** (`docs/DO_AN.md` mục 4.5.3).
- `summary.json` thêm: số hồ sơ giả, số dòng giả bị từng cờ bật, số dòng bị lọc (nếu `filter`), thời gian `fit_s`.

### 6.3 Test: `tests/recsys/test_stage2.py` (dữ liệu giả, không đọc `data/`)

| # | Kiểm tra |
|---|---|
| 1 | `stage2_configs('2a')` cho 6 × 13 × số seed cấu hình; `'2b'` 4 × 12 × số seed; `'2c'` 3 × 12 × số seed; `run_id` không trùng |
| 2 | Tập user đánh giá giống hệt giữa bản sạch và bản tấn công; không có `user_id < 0` |
| 3 | `model_for` dùng đúng `MF_BCE_PARAMS` / `BPR_PARAMS` / `LIGHTFM_PARAMS`; `tce` với model khác `mf_bce` báo `ValueError` |
| 4 | Cờ tính trên review gộp: hồ sơ `observed` trên dữ liệu giả có `dup_content = 1` ở bảng train sau `attach_flags` |
| 5 | Biện pháp không đọc `is_fake`: đổi tên/bỏ cột `is_fake` trước bước 2–3 vẫn ra cùng `sample_weight` |
| 6 | Chạy lại cùng cấu hình thì bỏ qua (resume) và trả kết quả cũ |
| 7 | `hit@K` = 1 khi ép một mục tiêu lên đầu danh sách (mô hình giả lập) |

**Xong phần B khi:** 7 test qua, Nhật Bảo đã đọc và đồng ý giao diện (để chạy 2b, 2c), PR `feat/B6-stage2` được duyệt.

---

## 7. Phần C: chạy 2a và phân tích RQ1, RQ2 (sau khi B3 chốt)

### 7.1 Đo thời gian trước khi chạy hết

Chạy **1 lần mỗi mô hình** trên bản đã chọn, mức tấn công 5%, ghi `fit_s` vào bảng. Ước tính thô từ số đo B2 (`results/stage1/b2_tuning_summary.json`, đo trên `all_2core`): MF-BCE ~148 s, BPR ~343 s, LightFM ~88 s mỗi lần. Bản `all_0core` có train lớn hơn khoảng 2,3 lần nên mỗi lần có thể lâu hơn tương ứng. Đây **chỉ là ước tính**, lấy số đo thật của bạn để lên lịch.

Phần 2a có 390 lần huấn luyện, tức 6 mô hình × 13 bộ dữ liệu (1 sạch + 4 kiểu × 3 mức) × 5 seed. Nếu tổng thời gian vượt quá hạn thì báo Thiên Bảo để chọn một trong hai cách:
- giảm còn 3 seed (`SEEDS_STAGE2`, đã có trong kế hoạch);
- chạy phân tán bằng `bigdata/runner.py` trên Kaggle (nhờ Phúc Bảo thêm `--suite stage2` gọi `recsys.experiments.stage2.run_config`).

### 7.2 Sinh tấn công và chạy

```powershell
python -m recsys.attacks.generate --star <bản đã chọn> --k <k> --seeds 0 1 2 3 4
python -m recsys.experiments.stage2 --part 2a        # có resume, ngắt giữa chừng chạy lại được
```

### 7.3 File tổng hợp `recsys/experiments/stage2_report.py` → `results/stage2/stage2a_summary.json` + bảng Markdown

| Bảng / hình | Nội dung | Trả lời |
|---|---|---|
| T1 | Hit ratio@10 theo mô hình × kiểu × mức (trung bình 5 seed, CI 95% bootstrap theo user), tách 2 nhóm mục tiêu ít phổ biến / trung bình | RQ2 |
| T2 | Prediction shift theo mô hình × kiểu × mức, CI 95% (bootstrap cặp sạch–tấn công) | RQ2 |
| T3 | ΔNDCG@10 (tấn công − sạch), CI 95%; khoảng chứa 0 ghi "không phân biệt được" | RQ1 |
| T4 | Kendall tau giữa thứ hạng 6 mô hình (theo NDCG@10) ở bản sạch và từng bản tấn công | RQ1 |
| T5 | Số dòng giả bị mỗi cờ bật theo kiểu tấn công | Nối sang RQ4 |
| H6 | Hình hit ratio@10 theo mức tấn công, mỗi mô hình một đường, 4 ô cho 4 kiểu | RQ2 |

Prediction shift **chỉ so trong cùng mô hình**. Mỗi mô hình có thang điểm khác nhau nên không so độ lớn shift giữa hai mô hình. So giữa các mô hình thì dùng hit ratio.

---

## 8. Phần báo cáo DS300 (B8)

Bạn viết, dựa trên kết quả phần C:
- **Phương pháp:** mô hình tấn công (bảng 4 kiểu, cách chọn mục tiêu, các mức, lý do chuyển sang phản hồi ngầm).
- **Kết quả RQ1, RQ2:** bảng T1–T4, hình H6, 1–2 đoạn phân tích sau mỗi bảng.
- **So với Shrestha và cs. 2021** (bài gần nhất): giống và khác ở đâu (dữ liệu, phản hồi ngầm, mô hình).

Mọi số lấy từ `results/stage2/`. Không làm tròn khác bảng.

---

## 9. Quy trình nộp

```powershell
git checkout main; git pull
git checkout -b feat/B4-attacks          # phần A; phần B, C dùng nhánh feat/B6-stage2 tách từ main sau khi A được merge
.venv\Scripts\Activate.ps1
pytest -q
git add recsys/attacks/ recsys/config.py tests/recsys/test_attacks.py
git commit -m "B4: sinh dữ liệu tấn công (4 kiểu × 3 mức), test trên dữ liệu giả"
git push -u origin feat/B4-attacks
# mở PR vào main, người duyệt: Thiên Bảo
```

Phần C chỉ commit `results/stage2/**/summary.json`, file tổng hợp và hình. **Không commit `data/attacks/`, `*.parquet`.**

**Mô tả PR cần có:** tóm tắt thiết kế (nếu khác mục 4 thì nêu lý do), hằng số mới trong `config.py`, **output `pytest -q` dán nguyên văn**.

---

## 10. Xong khi

- [ ] **A:** `recsys/attacks/generate.py` đủ hàm mục 5.1, CLI mục 5.2, chốt chặn mục 5.4; 12 test qua; PR đã duyệt.
- [ ] **B:** `recsys/experiments/stage2.py` đủ 4 hàm mục 6.2; 7 test qua; Nhật Bảo đồng ý giao diện; PR đã duyệt.
- [ ] **C:** đủ 390 lần 2a (hoặc số lần đã thống nhất nếu giảm seed); `stage2a_summary.json`, bảng T1–T5, hình H6.
- [ ] Hằng số mới nằm trong `config.py`, không có số "ma thuật" trong code.
- [ ] Không có nội dung review thật, `print` dữ liệu hay file trong `data/` bị commit.
- [ ] Phần báo cáo mục 8 đã gửi Thiên Bảo.

Có thắc mắc về thiết kế thì hỏi Thiên Bảo **trước khi** code phần đó, không tự đổi đặc tả.
