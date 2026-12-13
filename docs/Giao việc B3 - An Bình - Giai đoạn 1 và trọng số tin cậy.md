# Giao việc B3 (và một phần B5): Giai đoạn 1 + lọc cứng, trọng số tin cậy

**Người làm:** Huỳnh An Bình · **Người duyệt:** Trần Lê Thiên Bảo
**Hạn:** ____________ (Thiên Bảo điền)
**Nhánh:** `feat/B3-stage1` (phần A, C) · `feat/B5-trust` (phần B)
**Đặc tả gốc:** `docs/DO_AN.md` mục 4.3 (quy tắc), 4.5.3 (đánh giá), 4.5.5 (trọng số tin cậy), 4.6 (kế hoạch thí nghiệm) · **Lộ trình:** `docs/Lộ trình dự án.md`

---

## 0. Việc này nằm ở đâu trong dự án

```mermaid
flowchart LR
    X["Đã xong<br/>dữ liệu · metric · 3 mô hình<br/>bộ gắn cờ · pilot"]:::done
    B1["B1. Gán nhãn → chốt λ<br/>XONG"]:::done
    B2["B2. Cài BPR, MF-BCE, LightFM"]:::doing
    B3["B3. GIAI ĐOẠN 1<br/>⬅ BẠN Ở ĐÂY (phần A, C)"]:::here
    B4["B4. Tấn công<br/>(Phú Cường)"]:::doing
    B5["B5. 3 biện pháp<br/>lọc cứng + trọng số: BẠN (phần B)<br/>T-CE/R-CE: Nhật Bảo"]:::here
    B6["B6. Giai đoạn 2"]:::todo
    B8["B8. Báo cáo cuối kỳ"]:::todo
    X --> B2 --> B3 --> B4 --> B6
    B1 --> B4
    B1 --> B5 --> B6 --> B8
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef here fill:#fff3cd,stroke:#e0a800,stroke-width:3px;
    classDef doing fill:#fff3cd,stroke:#e0a800;
    classDef todo fill:#f1f3f5,stroke:#868e96;
```

**Thứ tự làm:**

| Phần | Việc | Khi nào | Thời gian ước tính |
|---|---|---|---|
| **A** | Chạy giai đoạn 1 cho 3 mô hình đã có + viết script tổng hợp và chọn bản dữ liệu | **làm ngay** | 1–2 ngày |
| **B** | Viết `recsys/mitigation/trust.py` (lọc cứng + trọng số tin cậy) | trong lúc chờ B2 | 1 ngày |
| **C** | Chạy nốt 3 mô hình của B2, chốt bản dữ liệu | khi PR B2 đã merge | nửa ngày |

---

## 1. Việc này để làm gì

**Giai đoạn 1 (phần A, C).** Dữ liệu có **8 bản**: 4 mức k-core (0, 2, 3, 5) × 2 cách lấy sao (`all` = mọi số sao, `pos45` = chỉ 4–5★). Giai đoạn 2 có 810 lần huấn luyện nên chỉ chạy được trên **1 bản**. Giai đoạn 1 chạy nhanh trên cả 8 bản để chọn bản đó một cách có căn cứ.

- **k-core** là bỏ dần user và sản phẩm có ít hơn k tương tác trong train. k càng lớn thì dữ liệu càng "dày", mô hình học tốt hơn, nhưng **càng ít user để chấm điểm**.
- Ít user thì khoảng tin cậy (CI) rộng, tức kết luận kém chắc chắn. Giai đoạn 1 đi tìm điểm cân bằng giữa hai điều này.
- **Phú Cường (B4) đang chờ kết quả của bạn** để biết sinh tấn công trên bản dữ liệu nào. Đây là việc trên đường găng.

**Lọc cứng và trọng số tin cậy (phần B).** Đây là 2 trong 3 biện pháp phòng thủ của RQ4:

| Biện pháp | Làm gì với tương tác bị gắn cờ |
|---|---|
| Lọc cứng | Bỏ hẳn khỏi train |
| Trọng số tin cậy | Giữ lại nhưng giảm trọng số: w = max(ε, 1 − min(1, Σ λ_k · s_k)) |

λ vừa chốt ở B1 (`recsys/config.py`): `dup_content` 0 · `promo` 0,13 · `burst` 0,033, ε = 0,05.

---

## 2. Kiến thức cần nắm trước (khoảng 1 giờ đọc)

| Đọc | Để hiểu |
|---|---|
| `docs/DO_AN.md` mục 4.3, 4.5.3, 4.6 | quy tắc chống đánh giá vòng tròn, cách chấm điểm, kế hoạch 144 lần chạy |
| `bigdata/runner.py` (hàm `stage1_configs`, `run_single_config`) | **công cụ chạy đã có sẵn**, bạn dùng lại, không viết lại |
| `recsys/experiments/pilot.py` | mẫu một script thí nghiệm hoàn chỉnh (đọc kết quả, bootstrap, ghi JSON) |
| `recsys/evaluation/bootstrap.py` | `bootstrap_ci(values)` trả về `mean, lo, hi, n` |
| `recsys/mitigation/flags.py` | `flag_reviews`, `flags_by_pair` (đầu vào của phần B) |
| `recsys/models/base.py` hàm `fit` | tham số `sample_weight` (chỗ đưa w vào mô hình) |

---

## 3. Quy tắc bắt buộc

1. **Chỉ chấm trên validation** (`eval_split="val"`). Không mở file test trong cả bước này.
2. **Quy tắc chọn bản dữ liệu (mục 5.3) phải được Thiên Bảo duyệt TRƯỚC khi bạn xem kết quả.** Chọn xong mới đặt quy tắc thì là chọn theo ý muốn, và sai phương pháp.
3. Không in `user_id` hay nội dung review. Kết quả chỉ là số tổng hợp; `per_user.parquet` (user đã băm) không commit (đã có trong `.gitignore`).
4. Phần B **không được đọc cột `is_fake`** để lọc hay tính trọng số. Biện pháp phòng thủ chỉ được nhìn thấy cờ, giống như ngoài đời không ai biết tài khoản nào là giả.
5. Không đổi λ, từ khóa hay ngưỡng cờ trong `config.py`. Chúng đã chốt ở B1.

---

## 4. Chuẩn bị máy (làm 1 lần)

1. Lấy file dữ liệu `tiki_data_raw.zip` từ Thiên Bảo, giải nén vào thư mục repo để có `data/raw/reviews_anonymized.jsonl` và `data/raw/products.jsonl`.
2. Cài và tạo 8 bản dữ liệu:

```powershell
cd D:\tiki-recsys            # hoặc thư mục repo trên máy bạn
git checkout main; git pull
.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-recsys.txt
$env:PYTHONIOENCODING = "utf-8"
python -m recsys.prep.build_interactions --star all pos45 --k 0 2 3 5   # khoảng 20 giây
pytest -q                                                              # phải qua hết
```

Lệnh prep tự đối chiếu với số liệu gốc. Nếu nó báo lệch (`check_mismatches`) thì dừng lại và báo Thiên Bảo.

---

## 5. Phần A: chạy giai đoạn 1 cho 3 mô hình đã có

### 5.1 Chạy (không cần viết code)

`bigdata/runner.py` đã có sẵn danh sách cấu hình giai đoạn 1. Nó tự nhận các mô hình đã cài: hiện có Popular, ItemKNN, ALS, tức **3 mô hình × 8 bản × 3 seed = 72 lần chạy**. Chế độ `sequential` chạy trên máy thường, **không cần Spark hay Java**.

```powershell
python -m bigdata.runner --suite stage1 --mode sequential --results-dir results
```

- Kết quả: mỗi lần chạy một thư mục `results/stage1/<run_id>/` gồm `summary.json` và `per_user.parquet`.
- Thời gian: ALS trên 0-core mất khoảng 25 giây/lần, các mô hình khác nhanh hơn nhiều. Tổng khoảng **15–30 phút**.
- Bị ngắt giữa chừng thì cứ chạy lại lệnh trên. Lần chạy nào đã có `summary.json` sẽ được bỏ qua.
- **Bắt buộc có `--results-dir results`.** Thiếu tham số này thì kết quả rơi vào `results/bigdata/` (thư mục của Phúc Bảo).

Kiểm tra nhanh: `(Get-ChildItem results\stage1 -Directory).Count` phải ra **72**.

### 5.2 Viết `recsys/experiments/stage1.py` (tổng hợp và chọn)

Script đọc 72 (sau này 144) kết quả, tính bảng so sánh và chọn bản theo quy tắc ở mục 5.3. Các hàm cần có:

```python
def load_runs(root: Path = config.RESULTS_DIR / "stage1") -> pd.DataFrame:
    """Đọc mọi summary.json → bảng: run_id, model, star, k, seed, n_users, ndcg@10 (trung bình)."""

def variant_table(runs: pd.DataFrame, root: Path) -> pd.DataFrame:
    """Mỗi (star, k, model) một dòng:
    - n_users: số user warm được chấm;
    - ndcg10: trung bình NDCG@10;
    - ci_lo, ci_hi: CI 95% bootstrap của NDCG@10;
    - rel_halfwidth = (ci_hi − ci_lo) / 2 / ndcg10  (độ rộng CI tương đối);
    - seed_std: độ lệch chuẩn của 3 giá trị trung bình theo seed (để báo cáo, không dùng để chọn).
    Cách gộp 3 seed: đọc per_user.parquet của 3 seed, ghép theo user_hash (KHÔNG theo thứ tự dòng),
    lấy trung bình NDCG@10 của mỗi user qua 3 seed, rồi gọi bootstrap_ci trên vectơ đó."""

def choose_variant(table: pd.DataFrame, test_warm: dict[str, int],
                   min_test_warm: int = config.STAGE1_MIN_TEST_WARM,
                   tie_tol: float = config.STAGE1_TIE_TOL,
                   n_models_required: int = len(config.MODELS)) -> dict:
    """Áp quy tắc mục 5.3. test_warm: {"all_2core": 1700, ...} đọc từ results/prep_summary.json
    (splits[<bản>]["test"]["n_warm_users"]). Trả về bản được chọn, điểm của từng bản, lý do,
    và "tam_thoi": True nếu số mô hình < n_models_required."""

def main(argv=None) -> int:
    """python -m recsys.experiments.stage1
    → ghi results/stage1/stage1_summary.json và in bảng markdown (chỉ số tổng hợp)."""
```

Thêm vào `recsys/config.py` (gần `SEEDS_STAGE1`):

```python
STAGE1_MIN_TEST_WARM: int = 500   # bỏ bản có < 500 user warm ở test (Thiên Bảo duyệt)
STAGE1_TIE_TOL: float = 0.10      # điểm chênh < 10% coi như ngang nhau
```

### 5.3 Quy tắc chọn bản dữ liệu (chốt **trước** khi chạy 5.2)

- [x] **Quy tắc đã chốt** (ngày: 13/12/2026). Người làm tự duyệt theo ủy quyền của Thiên Bảo. Lúc chốt, 72 lần chạy ở 5.1 đã xong nhưng chưa mở điểm số và chưa chạy 5.2.

1. **Loại** bản có số user warm ở test **< `STAGE1_MIN_TEST_WARM` = 500**. Lý do: kết quả cuối báo trên test, quá ít user thì CI vô nghĩa. Theo `results/prep_summary.json`, quy tắc này loại 5-core (338 và 324 user), giữ 0-, 2-, 3-core (3-core có 980 và 933 user).
2. Với mỗi bản còn lại, **điểm = trung vị của `rel_halfwidth` qua các mô hình**. Dùng trung vị để một mô hình lệch (thường là Popular, điểm rất thấp) không kéo cả bản. Mô hình có NDCG@10 trung bình bằng 0 thì `rel_halfwidth` tính là vô cực.
3. **Chọn bản có điểm nhỏ nhất**, tức CI hẹp nhất so với độ lớn của metric.
4. Nếu `(điểm thứ hai − điểm thứ nhất) / điểm thứ nhất` **< `STAGE1_TIE_TOL` = 0,10** thì trong **hai bản này** chọn bản có nhiều user warm ở test hơn.
5. Kết quả chỉ là **tạm thời** khi chưa đủ 6 mô hình (`"tam_thoi": true`). Chốt ở phần C, dùng đúng quy tắc này.

Không được: chọn theo NDCG cao nhất (NDCG cao không có nghĩa là đo đáng tin hơn), hay đổi quy tắc sau khi đã xem bảng.

### 5.4 Test: `tests/recsys/test_stage1.py`

Dùng dữ liệu giả trong `tmp_path`: tự tạo vài thư mục `stage1/<run_id>/` với `summary.json` và `per_user.parquet` nhỏ (cột `user_hash`, `is_warm`, `n_truth`, `ndcg@10`). Không đọc `data/` hay `results/` thật.

| # | Test | Kiểm tra |
|---|---|---|
| 1 | `test_load_runs_doc_du_cot` | đọc đúng model, star, k, seed từ `summary.json` |
| 2 | `test_gop_seed_theo_user_hash` | 3 seed có thứ tự dòng khác nhau vẫn ghép đúng user (tính tay 2–3 user) |
| 3 | `test_rel_halfwidth` | công thức `(hi − lo) / 2 / mean` đúng |
| 4 | `test_loai_ban_it_user_test` | bản có `test_warm` < ngưỡng không bao giờ được chọn |
| 5 | `test_chon_diem_nho_nhat` | bản có trung vị `rel_halfwidth` nhỏ nhất được chọn |
| 6 | `test_ngang_diem_chon_nhieu_user` | hai bản chênh < 10% → chọn bản nhiều user test hơn |
| 7 | `test_tam_thoi_khi_thieu_mo_hinh` | 3 mô hình → `tam_thoi` là True; 6 mô hình → False |

### 5.5 Báo kết quả tạm

Chạy `python -m recsys.experiments.stage1`, gửi Thiên Bảo bảng in ra (chỉ số tổng hợp) và bản được chọn **tạm**. Báo cho Phú Cường bản tạm để thử code tấn công trên đó.

---

## 6. Phần B: lọc cứng và trọng số tin cậy (`recsys/mitigation/trust.py`)

### 6.1 Các hàm cần có

```python
def pair_flags(reviews: pd.DataFrame) -> pd.DataFrame:
    """= flags_by_pair(flag_reviews(reviews)). Cột: user_id, product_id, dup_content, promo, burst.
    Dùng được cho cả review thật lẫn review giả của B4 (B4 trả review giả cùng định dạng)."""

def attach_flags(train: pd.DataFrame, flags: pd.DataFrame) -> pd.DataFrame:
    """Ghép 3 cột cờ vào train theo (user_id, product_id), how="left".
    Cặp không có trong bảng cờ → False. Không đổi số dòng, không đổi thứ tự dòng của train."""

def hard_filter(train: pd.DataFrame, flag_names=config.FLAG_NAMES) -> pd.DataFrame:
    """Bỏ mọi dòng có ít nhất một cờ True. reset_index(drop=True)."""

def trust_weight(train: pd.DataFrame, lam: dict[str, float] | None = None,
                 eps: float = config.TRUST_EPS) -> np.ndarray:
    """w = max(eps, 1 − min(1, Σ_k lam[k] · cờ_k)), float32, cùng độ dài và thứ tự với train.
    lam=None → config.TRUST_LAMBDA. Báo lỗi (RuntimeError) nếu config.TRUST_LAMBDA_IS_PROVISIONAL."""

def apply_mitigation(train: pd.DataFrame, mitigation: str | None) -> tuple[pd.DataFrame, np.ndarray | None]:
    """None → (train, None); "filter" → (hard_filter(train), None); "trust" → (train, trust_weight(train)).
    "tce"/"rce" → (train, None) vì hai biện pháp này nằm trong loss của MF-BCE (việc của Nhật Bảo).
    Giá trị khác → ValueError. train phải đã có 3 cột cờ (gọi attach_flags trước)."""
```

**Lưu ý về lọc cứng:** pilot chỉ lọc 2 cờ (`dup_content ∪ promo`, hằng `PILOT_FLAGS`). Ở giai đoạn 2, lọc cứng dùng **cả 3 cờ** (`FLAG_NAMES`), vì cờ `burst` chính là thứ bắt được kiểu tấn công `observed`. Ghi rõ khác biệt này trong mô tả PR.

**Với λ hiện tại, w chỉ có thể nhận các giá trị sau** (dùng để kiểm tra bằng mắt):

| Cờ của cặp | w |
|---|---|
| không cờ, hoặc chỉ `dup_content` | 1,0 |
| chỉ `burst` | 0,967 |
| chỉ `promo` | 0,87 |
| `promo` + `burst` | 0,837 |

### 6.2 Test: `tests/recsys/test_trust.py`

| # | Test | Kiểm tra |
|---|---|---|
| 1 | `test_attach_flags_giu_so_dong_va_thu_tu` | train 5 dòng → vẫn 5 dòng, cùng thứ tự; cặp không có cờ → False |
| 2 | `test_hard_filter_bo_dong_co_co` | dòng có bất kỳ cờ nào bị bỏ, dòng sạch giữ nguyên |
| 3 | `test_trust_weight_bang_tren` | 4 trường hợp trong bảng 6.1 cho đúng w (sai số 1e-6) |
| 4 | `test_trust_weight_san_eps` | `lam={"dup_content": 1, "promo": 1, "burst": 1}`, cặp có 3 cờ → w = 0,05 |
| 5 | `test_trust_tu_choi_lambda_tam` | `monkeypatch` `config.TRUST_LAMBDA_IS_PROVISIONAL = True` → RuntimeError |
| 6 | `test_khong_doc_is_fake` | đảo ngược toàn bộ cột `is_fake` → kết quả lọc và w không đổi |
| 7 | `test_apply_mitigation` | 4 giá trị `None/filter/trust/tce` trả đúng kiểu; `"abc"` → ValueError |
| 8 | `test_w_dua_vao_mo_hinh` | `ItemKNN().fit(train, sample_weight=w)` chạy được; `model.R.data` chứa đúng các giá trị w |

### 6.3 Không thuộc phạm vi phần B

- Không sửa `bigdata/runner.py`. Việc nối `apply_mitigation` vào runner làm ở B6, phối hợp với Phúc Bảo.
- Không cài T-CE/R-CE (việc của Nhật Bảo).

---

## 7. Phần C: chạy nốt và chốt (sau khi PR B2 merge)

```powershell
git checkout main; git pull
python -m bigdata.runner --suite stage1 --mode sequential --results-dir results   # chỉ chạy 72 lần còn thiếu
python -m recsys.experiments.stage1
```

- Kiểm tra: `results\stage1` có **144** thư mục, và `stage1_summary.json` có `"tam_thoi": false`.
- **BPR và MF-BCE chậm hơn nhiều** (huấn luyện bằng torch trên CPU). Nếu quá 3 giờ thì báo Phúc Bảo chạy phần này trên Colab bằng `--mode spark`.
- Báo Thiên Bảo bản dữ liệu được chọn. Thiên Bảo ghi vào `docs/Lộ trình dự án.md` (B3 ✅) và báo Phú Cường.

---

## 8. Quy trình nộp

**PR 1: phần A (có thể nộp ngay khi xong, kết quả tạm)**

```powershell
git checkout main; git pull
git checkout -b feat/B3-stage1
# ... viết recsys/experiments/stage1.py, test, sửa config ...
pytest -q
git add recsys/experiments/stage1.py tests/recsys/test_stage1.py recsys/config.py results/stage1/
git status        # KHÔNG được có file .parquet nào trong danh sách
git commit -m "B3: tổng hợp giai đoạn 1 và quy tắc chọn bản dữ liệu (3 mô hình, tạm)"
git push -u origin feat/B3-stage1
```

**PR 2: phần B** (nhánh `feat/B5-trust`, các file `recsys/mitigation/trust.py`, `tests/recsys/test_trust.py`).

**PR 3: phần C** (bổ sung `results/stage1/` đủ 144 lần chạy và `stage1_summary.json` đã chốt).

**Mô tả PR cần có:** output `pytest -q` dán nguyên văn. PR 1 và 3 dán thêm bảng in ra từ `python -m recsys.experiments.stage1`.

---

## 9. Xong khi

- [ ] Thiên Bảo đã duyệt quy tắc mục 5.3 **trước** khi xem kết quả.
- [ ] `results/stage1/` có 144 `summary.json`; `stage1_summary.json` có `"tam_thoi": false` và nêu rõ bản được chọn kèm lý do.
- [ ] `recsys/mitigation/trust.py` có đủ 5 hàm ở mục 6.1, không đọc `is_fake`.
- [ ] 7 test ở 5.4 và 8 test ở 6.2 đều qua; `pytest -q` của cả repo qua.
- [ ] Không có `.parquet`, nội dung review hay `user_id` nào bị commit.
- [ ] Các PR đã được Thiên Bảo duyệt.

Có thắc mắc về thiết kế thì hỏi Thiên Bảo **trước khi** code phần đó, không tự đổi đặc tả.
