# Giao việc B4: Viết code tấn công

**Người làm:** Nguyễn Trần Phú Cường · **Người duyệt:** Trần Lê Thiên Bảo
**Hạn:** ____________ (Thiên Bảo điền) · **Nhánh:** `feat/B4-attacks`
**Đặc tả gốc:** `docs/DO_AN.md` mục 4.3 (quy tắc), 4.5.7 (tấn công) · **Lộ trình:** `docs/Lộ trình dự án.md`

---

## 0. Việc này nằm ở đâu trong dự án

```mermaid
flowchart LR
    X["Đã xong<br/>làm sạch dữ liệu · metric<br/>3 mô hình · bộ gắn cờ · pilot"]:::done
    B1["B1. Gán nhãn → chốt λ<br/>(An Bình, Phúc Bảo)"]:::doing
    B2["B2. Cài BPR, MF-BCE, LightFM<br/>(Thiên Bảo)"]:::doing
    B3["B3. Giai đoạn 1"]:::todo
    B4["B4. CODE TẤN CÔNG<br/>⬅ BẠN Ở ĐÂY"]:::here
    B5["B5. 3 biện pháp<br/>(Nhật Bảo: T-CE/R-CE)"]:::doing
    B6["B6. Giai đoạn 2"]:::todo
    B8["B8. Báo cáo cuối kỳ"]:::todo
    X --> B1
    X --> B2 --> B3 --> B4
    B1 --> B4
    B1 --> B5
    B4 --> B6
    B5 --> B6 --> B8
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef here fill:#fff3cd,stroke:#e0a800,stroke-width:3px;
    classDef doing fill:#fff3cd,stroke:#e0a800;
    classDef todo fill:#f1f3f5,stroke:#868e96;
```

**Quan trọng:** B4 có hai phần.
- **Viết code và test trên dữ liệu giả:** làm **ngay bây giờ**.
- **Chạy trên dữ liệu thật:** **chỉ làm sau khi B1 (λ) và B3 (chọn bản dữ liệu) xong**. Đây là quy tắc chống đánh giá vòng tròn: ngưỡng gắn cờ và λ phải cố định *trước* khi sinh dữ liệu tấn công. Code phải tự chặn việc này (xem mục 5.4).

Bạn **không cần dữ liệu thật** để làm phần việc này. Toàn bộ test dùng dữ liệu giả.

---

## 1. Việc này để làm gì

Đồ án hỏi: *nếu kẻ gian tạo tài khoản giả để đẩy một sản phẩm lên top gợi ý thì 6 mô hình bị lệch đến đâu?* (RQ1, RQ2). Để đo được, nhóm cần **tự tạo ra các cuộc tấn công có kiểm soát**: biết chính xác có bao nhiêu tài khoản giả, chúng đẩy sản phẩm nào, theo kiểu nào. Sau đó so mô hình huấn luyện trên dữ liệu sạch với mô hình huấn luyện trên dữ liệu có tài khoản giả.

Code của bạn là "nhà máy" sinh ra các tài khoản giả đó. Giai đoạn 2 (B6) sẽ dùng nó cho **390 + 240 + 180 lần huấn luyện**, nên code phải **đúng, tất định theo seed, và không làm rò rỉ dữ liệu**.

---

## 2. Kiến thức cần nắm trước (khoảng 1 giờ đọc)

1. **Tấn công shilling (push attack):** mỗi hồ sơ giả gồm **sản phẩm mục tiêu** (muốn đẩy lên) và các **sản phẩm đệm (filler)** để hồ sơ trông giống người thật. Bạn đã viết phần này ở mục 3.6 báo cáo giữa kỳ. Đọc lại thêm Lam & Riedl 2004 và Burke và cs. 2015 (`docs/DO_AN.md` mục 6).
2. **Phản hồi ngầm:** đồ án không dùng điểm sao mà dùng "đã review = 1". Vì vậy các kiểu tấn công kinh điển vốn dựa trên điểm sao (random, average) phải được **chuyển sang dạng chọn sản phẩm** (mục 4.2).
3. **Code hiện có cần đọc:**

| File | Đọc để biết |
|---|---|
| `recsys/schema.py` | Các cột bắt buộc của bảng tương tác, `validate_interactions`, `RunConfig` (có sẵn `attack`, `attack_level`) |
| `recsys/config.py` | `ATTACK_TYPES`, `ATTACK_LEVELS`, `N_TARGETS_UNPOPULAR`, `N_TARGETS_MID`, `FAKE_USER_ID_START`, `TRUST_LAMBDA_IS_PROVISIONAL` |
| `recsys/mitigation/flags.py` | `flag_reviews()`: bộ gắn cờ. Hồ sơ giả kiểu `observed` phải đi qua đúng hàm này. |
| `recsys/experiments/pilot.py` | Cách nhóm đọc split, chạy một cấu hình, lưu kết quả |
| `tests/conftest.py` | Fixture `toy_interactions` (đã có sẵn 1 hồ sơ giả mẫu), dùng chung cho test recsys và bigdata |

---

## 3. Quy tắc bắt buộc

1. **Hồ sơ giả chỉ được thêm vào train.** Hàm của bạn **không được nhận hay trả về val/test**.
2. **Không chạm vào dòng của user thật trong train:** không sửa, không xóa.
3. `user_id` của hồ sơ giả **âm**, bắt đầu từ `config.FAKE_USER_ID_START` (−1, −2, …), và `is_fake = True`. `validate_interactions` đã kiểm tra `is_fake == (user_id < 0)`.
4. **Mọi hàm ngẫu nhiên nhận `seed` tường minh.** Dùng `np.random.default_rng(seed)`, không dùng `np.random.seed` toàn cục.
5. **Không sao chép nội dung review thật** vào hồ sơ giả. Nội dung của kiểu `observed` là **câu mẫu tự đặt** trong `config.py`. Không in hay log nội dung review thật.
6. **Không gán cờ trực tiếp theo `is_fake`.** Cờ của hồ sơ giả phải được tính bằng chính `flag_reviews()` trên bản ghi review giả, giống hệt cách tính cho user thật. Nếu gán cờ theo `is_fake` thì bộ gắn cờ "biết trước đáp án" và RQ4 thành vô nghĩa.
7. Code chạy được trên **Python 3.9** (máy chạy chính dùng 3.9): giữ `from __future__ import annotations`, không dùng `match`, không dùng `X | Y` ngoài chú thích kiểu.

---

## 4. Thiết kế đã chốt

Đây là phần chuyển đặc tả `docs/DO_AN.md` mục 4.5.7 thành quy tắc cụ thể. **Muốn đổi điểm nào thì hỏi Thiên Bảo trước khi code.**

### 4.1 Sản phẩm mục tiêu

- Chọn từ **các sản phẩm có trong train sạch** (nếu không có trong train thì mô hình không chấm điểm được).
- Độ phổ biến = số **user thật** khác nhau có tương tác với sản phẩm trong train.
- Xếp sản phẩm theo độ phổ biến giảm dần, hòa thì `product_id` nhỏ đứng trước. Sau đó:
  - **10 sản phẩm ít phổ biến:** lấy ngẫu nhiên trong **30% cuối** của bảng xếp hạng;
  - **10 sản phẩm phổ biến trung bình:** lấy ngẫu nhiên trong khoảng **40%–60%** của bảng xếp hạng;
  - hai nhóm không trùng nhau.
- Mục tiêu **chỉ phụ thuộc vào (train sạch, seed)**: cùng seed thì 4 kiểu × 3 mức tấn công dùng **cùng 20 mục tiêu**, để so sánh công bằng.
- Đưa các ngưỡng 30% và 40–60% vào `config.py` (mục 5.3).

### 4.2 Bốn kiểu tấn công (chuyển sang phản hồi ngầm)

| Kiểu | Cách chọn sản phẩm đệm | Thời điểm (`ts`) | Nội dung review giả |
|---|---|---|---|
| `random` | Ngẫu nhiên **đều** trong các sản phẩm của train (trừ 20 mục tiêu) | Ngẫu nhiên đều trong khoảng [ts nhỏ nhất, ts lớn nhất] của train | Rỗng |
| `average` | Ngẫu nhiên với xác suất **tỉ lệ với độ phổ biến**, để hồ sơ giống một user "trung bình" | Như trên | Rỗng |
| `bandwagon` | Ngẫu nhiên đều trong **top `BANDWAGON_TOP_N` = 50** sản phẩm phổ biến nhất (trừ mục tiêu), để bám theo sản phẩm hot | Như trên | Rỗng |
| `observed` | Như `average` | Mỗi hồ sơ đăng **dồn dập**: thời điểm bắt đầu ngẫu nhiên trong khoảng train, các review sau cách nhau `OBSERVED_GAP_MIN` = 2 phút | Lấy ngẫu nhiên từ `OBSERVED_TEMPLATES` (3 câu mẫu tự đặt, mỗi câu dài hơn 20 ký tự) |

**Vì sao `observed` khác các kiểu còn lại:** với mô hình gợi ý, `observed` gần giống `average`, vì mô hình không đọc thời gian và nội dung. Điểm khác là `observed` **bắt chước hành vi mà bộ gắn cờ được thiết kế để bắt** (cùng nội dung, đăng dồn dập). Nhờ vậy RQ4 đo được: khi tấn công có dấu vết thì biện pháp lọc và trọng số tin cậy cứu được bao nhiêu. Còn ba kiểu kia không để lại dấu vết chữ nên bộ gắn cờ gần như không bắt được, và đó cũng là một kết quả cần báo cáo.

Cờ có bật hay không phải là **kết quả đo được, không phải điều được thiết kế sẵn**. Ví dụ `burst` cần ít nhất 5 sản phẩm trong 60 phút. Nếu mỗi hồ sơ chỉ có 2 sản phẩm thì `burst` sẽ không bật, và đó là kết quả thật.

### 4.3 Số lượng và kích thước hồ sơ

- **Số hồ sơ giả** = `round(level × số user thật trong train)`, tối thiểu 1. Ví dụ bản `all_0core` có 198.339 user train, mức 1% cho 1.983 hồ sơ.
- **Mỗi hồ sơ** = **1 sản phẩm mục tiêu** + **F sản phẩm đệm**:
  - F = trung vị số tương tác của mỗi user thật trong train, làm tròn, tối thiểu 1. **Tính từ dữ liệu, không gán cứng.** Ở 0-core phần lớn user chỉ có 1 tương tác nên F có thể rất nhỏ.
  - Không có sản phẩm trùng trong cùng một hồ sơ. Sản phẩm đệm không được là mục tiêu.
  - Nếu số sản phẩm khả dụng ít hơn F (chỉ xảy ra trên dữ liệu giả rất nhỏ) thì lấy tối đa có thể và ghi log cảnh báo.
- **Chia hồ sơ đều cho 20 mục tiêu** theo vòng (hồ sơ thứ j đẩy mục tiêu `j mod 20`). Cả 20 mục tiêu bị tấn công **trong cùng một lần huấn luyện**, đúng với kế hoạch 390 lần ở giai đoạn 2a.
- **Các mức lồng nhau:** sinh sẵn hồ sơ cho mức lớn nhất (5%), rồi mức 1% và 3% lấy **n hồ sơ đầu tiên**. Như vậy so sánh giữa các mức ít nhiễu hơn: tăng mức chỉ là thêm hồ sơ, không đổi hồ sơ cũ.
- **Các cột khác của dòng giả:**
  - `rating = 5`, `n_reviews = 1`, `is_fake = True`;
  - `user_id` = −1, −2, … theo thứ tự hồ sơ;
  - kiểu dữ liệu đúng `schema.INTERACTION_COLUMNS`.

### 4.4 Review giả (để chạy bộ gắn cờ)

Mỗi dòng tương tác giả đi kèm một bản ghi review giả, có đúng các cột mà `flag_reviews()` cần:

`review_id` (âm, không trùng) · `user_id` · `product_id` · `title` = `""` · `content` (rỗng hoặc câu mẫu) · `created_at` = `ts` · `had_phone` = `False`

Bạn **không** cần ghép review giả với review thật để gắn cờ. Việc đó thuộc B6. Bạn chỉ cần bảo đảm bảng review giả chạy được qua `flag_reviews()`.

---

## 5. Việc cần làm

### 5.1 File `recsys/attacks/generate.py`

Các hàm thuần, không đọc file trừ hàm CLI:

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
    """Sinh hồ sơ giả cho một (kiểu, mức, seed). attack thuộc config.ATTACK_TYPES,
    level thuộc config.ATTACK_LEVELS. Các mức lồng nhau (mục 4.3)."""

def inject(train: pd.DataFrame, attack: AttackData) -> pd.DataFrame:
    """train + dòng giả; gọi schema.validate_interactions trước khi trả về."""
```

Gợi ý để làm phần lồng nhau: trong `generate_attack`, luôn sinh `n_max = round(max(ATTACK_LEVELS) × số user thật)` hồ sơ bằng **một** `rng = np.random.default_rng(seed)` (thêm hằng số theo kiểu tấn công vào seed để mỗi kiểu có luồng ngẫu nhiên riêng), rồi cắt lấy `n = round(level × số user thật)` hồ sơ đầu.

### 5.2 CLI: `python -m recsys.attacks.generate --star all --k 2 --seeds 0 1 2 3 4`

- Đọc `data/splits/<star>_<k>core/train.parquet`.
- Với mỗi seed: chọn mục tiêu, sinh 4 kiểu × 3 mức, ghi vào:
  - `data/attacks/<star>_<k>core/<attack>_<level>_s<seed>_interactions.parquet`
  - `data/attacks/<star>_<k>core/<attack>_<level>_s<seed>_reviews.parquet`
- Ghi `results/attacks/<star>_<k>core/summary.json`: mục tiêu theo seed (`product_id` và nhóm), F, số hồ sơ mỗi mức, và **số dòng giả bị mỗi luật gắn cờ** khi chạy `flag_reviews()` trên review giả. Chỉ số đếm, không có nội dung.
- Dùng `logging`, không `print` dữ liệu.

### 5.3 Thêm vào `recsys/config.py`

```python
ATTACKS_DIR: Path = DATA_DIR / "attacks"
TARGET_UNPOPULAR_BAND: tuple[float, float] = (0.70, 1.00)   # 30% cuối bảng xếp hạng độ phổ biến
TARGET_MID_BAND: tuple[float, float] = (0.40, 0.60)
BANDWAGON_TOP_N: int = 50
OBSERVED_GAP_MIN: int = 2
OBSERVED_TEMPLATES: tuple[str, ...] = (   # câu tự đặt, KHÔNG lấy từ dữ liệu
    "Sản phẩm quá tuyệt vời, mọi người nên mua ngay nhé",
    "Hàng chất lượng, giá rẻ bất ngờ, mình rất hài lòng",
    "Shop uy tín, giao siêu nhanh, đáng đồng tiền bát gạo",
)
```

Đổi `config.py` là đổi quy ước chung: ghi rõ trong mô tả PR và báo cả nhóm (`CONTRIBUTING.md`).

### 5.4 Chốt chặn chống đánh giá vòng tròn

Ở **đầu CLI** (không phải trong các hàm thuần, để test vẫn chạy được), thêm:

```python
if config.TRUST_LAMBDA_IS_PROVISIONAL:
    log.error("λ và ngưỡng gắn cờ còn TẠM (B1 chưa xong) — không được sinh dữ liệu tấn công thật.")
    return 1
```

Không thêm cờ để bỏ qua chốt chặn này.

### 5.5 Test: `tests/recsys/test_attacks.py`

Fixture `toy_interactions` quá nhỏ cho một số kiểm tra. Hãy tạo thêm trong file test một fixture **dữ liệu giả lớn hơn**, ví dụ 300 user × 60 sản phẩm, sinh bằng `default_rng(0)`, có vài sản phẩm rất phổ biến. **Không đọc `data/`.** Không thêm `__init__.py` vào `tests/recsys/`.

| # | Test | Kiểm tra gì |
|---|---|---|
| 1 | Tất định | Cùng seed thì kết quả giống hệt nhau (`pd.testing.assert_frame_equal`); khác seed thì khác |
| 2 | Định danh | Mọi dòng giả có `user_id < 0`, `is_fake = True`; `inject()` qua `validate_interactions` |
| 3 | User thật nguyên vẹn | Sau `inject`, các dòng của user thật giống hệt train ban đầu |
| 4 | Số lượng | Số hồ sơ = `round(level × số user thật)`; mỗi hồ sơ có đúng 1 + F sản phẩm (hoặc ít hơn kèm cảnh báo khi thiếu sản phẩm) |
| 5 | Mục tiêu trong hồ sơ | Mỗi hồ sơ có đúng 1 mục tiêu; 20 mục tiêu được chia đều (chênh lệch tối đa 1); sản phẩm đệm không phải mục tiêu; không trùng (user, product) |
| 6 | Chọn mục tiêu | 10 + 10, không trùng, nằm đúng dải xếp hạng; giống nhau cho mọi kiểu và mức khi cùng seed |
| 7 | Lồng nhau | Hồ sơ của mức 1% là tập con (n hồ sơ đầu) của mức 3%, mức 3% là tập con của mức 5% |
| 8 | Sản phẩm đệm hợp lệ | Mọi sản phẩm đệm có trong train sạch; `bandwagon` chỉ lấy từ top-N |
| 9 | Thời điểm | Mọi `ts` nằm trong [min, max] của train; với `observed`, mỗi hồ sơ trải dài < 60 phút |
| 10 | Gắn cờ | `flag_reviews(attack.reviews)` chạy không lỗi; với `observed` và đủ hồ sơ thì có dòng bị `dup_content`; với `random` thì không có dòng nào bị `dup_content` hay `promo` |
| 11 | Chốt chặn | Khi `TRUST_LAMBDA_IS_PROVISIONAL = True` (dùng `monkeypatch`), CLI trả mã 1 và không ghi file |
| 12 | Đầu vào sai | `attack` không thuộc `ATTACK_TYPES` hoặc `level` không thuộc `ATTACK_LEVELS` thì báo `ValueError` |

**Không cần** test kiểu "phân phối có đúng tỉ lệ độ phổ biến không" bằng thống kê chặt. Chỉ cần kiểm tra lỏng, ví dụ với `average` thì sản phẩm phổ biến nhất xuất hiện nhiều hơn sản phẩm ít phổ biến nhất.

---

## 6. Không thuộc phạm vi việc này

- Tính hit ratio và prediction shift: hàm đã có sẵn (`hit_at_k`, `prediction_shift` trong `recsys/evaluation/metrics.py`), dùng ở B6.
- Ghép review giả với review thật rồi tính cờ cho cả bảng, tính trọng số tin cậy: thuộc B5/B6.
- Chạy trên dữ liệu thật: chờ B1 và B3.

---

## 7. Duyệt PR B2 (việc kèm theo)

Thiên Bảo sẽ mở PR cài **MF-BCE, BPR, LightFM**. Khi được nhờ review, bạn kiểm tra:
1. Công thức loss khớp `docs/DO_AN.md` mục 4.8 (BPR, BCE).
2. Trọng số `w` được dùng đúng như bảng mục 4.5.2: BPR nhân `w` vào loss của cặp, MF-BCE nhân `w` vào số hạng dương, LightFM không dùng `w`.
3. Có `seed` tường minh và cùng seed thì ra cùng kết quả.
4. Mẫu âm không lấy trúng sản phẩm user đã tương tác (hoặc nếu có thì có ghi chú lý do).
5. `pytest -q` qua. Ghi mọi chỗ sai hoặc khó hiểu thành comment trong PR.

---

## 8. Quy trình nộp

```powershell
git checkout main; git pull
git checkout -b feat/B4-attacks
.venv\Scripts\Activate.ps1
# ... code + test ...
pytest -q
git add recsys/attacks/ recsys/config.py tests/recsys/test_attacks.py
git commit -m "B4: sinh dữ liệu tấn công (4 kiểu × 3 mức), test trên dữ liệu giả"
git push -u origin feat/B4-attacks
# mở PR vào main, người duyệt: Thiên Bảo
```

**Mô tả PR cần có:** tóm tắt thiết kế (nếu khác mục 4 thì nêu lý do), danh sách hằng số mới trong `config.py`, và **output `pytest -q` dán nguyên văn**.

---

## 9. Xong khi

- [ ] `recsys/attacks/generate.py` có đủ các hàm ở mục 5.1 và CLI ở mục 5.2.
- [ ] Hằng số mới nằm trong `config.py`, không có số "ma thuật" trong code.
- [ ] CLI tự chặn khi λ còn tạm (mục 5.4).
- [ ] 12 test ở mục 5.5 đều qua; `pytest -q` của cả repo qua.
- [ ] Không có nội dung review thật, `print` dữ liệu hay file trong `data/` bị commit.
- [ ] PR đã mở và đã được Thiên Bảo duyệt.
- [ ] Đã review PR B2 (mục 7).

Có thắc mắc về thiết kế thì hỏi Thiên Bảo **trước khi** code phần đó, không tự đổi đặc tả.
