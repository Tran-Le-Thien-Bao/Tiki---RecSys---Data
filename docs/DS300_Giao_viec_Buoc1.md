# DS300 – GIAO VIỆC BƯỚC 1 (Ngày 1–2): làm nền trước B4.5

**Người giao:** Thiên Bảo (trưởng nhóm) · **Ngày giao:** 18/12/2026 · **Hạn:** hết ngày 2 (20/12/2026)
**Mục tiêu:** đưa code và kết quả về trạng thái **hợp lệ** trước khi đo B4.5 và chạy Stage 2.
**Không làm trong bước này:** không viết code ESAR, không mở tập **test**, không đổi λ hay ngưỡng cờ.

---

## 0. Đọc trước khi làm (bắt buộc với cả nhóm)

1. **Mỗi việc làm trên một nhánh riêng, mở PR.** Không ai tự merge vào `main`; trưởng nhóm duyệt.
2. **Quyền riêng tư:** không in hay commit `user_id` kèm nội dung review. Không đưa `data/` lên Git. Không dán nội dung review vào ChatGPT hay các dịch vụ AI khác.
3. **Không bịa số.** Mọi số ghi vào báo cáo hay PR phải lấy từ lần chạy thật, kèm đường dẫn file kết quả.
4. **Không đổi** `recsys/config.py` phần λ, ngưỡng cờ, seed. Việc gì cần đổi thì hỏi trưởng nhóm trước.
5. **Chạy `pytest -q` trước khi mở PR.** Hiện tại: 116 passed, 3 skipped.
6. Gặp vướng thì báo trong nhóm ngay, **không tự đổi kế hoạch**.

## 1. Thứ tự phụ thuộc

```
Ngày 1 sáng: [TB] sửa runner (A1) ──► Ngày 1 chiều – Ngày 2: [AB] chạy Stage 1 (B1–B3)
Ngày 1:      [TB] cửa sổ thời gian cho cờ (A2) ──┐
Ngày 1:      [PC] nhánh tích hợp #4 + #5 (C1) ────┼──► Ngày 2: [PC, TB] sửa đánh giá (C2, A3) trên nhánh tích hợp
Ngày 1:      [NB] xác minh R-CE/T-CE (D1) ─────────┘
Ngày 1–2:    [PB] đếm nhãn B1 theo thời gian + mẫu bảng B4.5 (E1, E2)
```

⚠️ **Quan trọng:**
- Stage 1 (việc của An Bình) chạy bằng **bộ lấy mẫu âm HIỆN TẠI**.
- Phần sửa `sample_negatives` (A3) **chỉ được merge sau khi Stage 1 chạy xong**, để mọi lượt Stage 1 cùng một giao thức.

---

## 2. Giao việc theo người

### 🔵 Thiên Bảo (TB): runner, cờ theo thời gian, lấy mẫu âm

**A1. Sửa runner để ghi lại tham số thật.** Hạn: **sáng ngày 1**, vì An Bình chờ việc này. Nhánh: `fix/B3-runner-params`.
- **File:** `bigdata/runner.py`.
- **`summary.json` của mỗi lượt phải có thêm:**
  - `effective_params`: tham số **sau khi** đã áp mặc định từ `config.MF_BCE_PARAMS`, `BPR_PARAMS`, `LIGHTFM_PARAMS`;
  - `git_commit`: mã commit đang chạy.
- **Sửa `skip_existing`:** chỉ bỏ qua một lượt khi có **đủ** ba điều kiện:
  - có `summary.json`;
  - có `per_user.parquet`;
  - `effective_params` khớp.

  Thiếu điều kiện nào thì chạy lại.
- **Nghiệm thu:**
  - có test giả lập 2 trường hợp: thiếu `per_user.parquet` thì chạy lại; tham số khác thì chạy lại;
  - `pytest` qua.

**A2. Cửa sổ thời gian cho cờ.** Hạn: hết ngày 1. Nhánh: `fix/flags-time-window`.
- **File:** `recsys/mitigation/flags.py`, `recsys/mitigation/trust.py`.
- **Thêm hàm** `train_window(reviews, t_val)`: chỉ giữ review có `created_at < t_val`.
- **Thứ tự gọi bắt buộc:**
  1. `train_window` trên review **thật**;
  2. gộp review **giả**, kèm `assert` mọi review giả có `created_at < t_val`;
  3. rồi mới gọi `flag_reviews`.
- **Tham số `t_val`:** để tùy chọn (`None`) ở đường chạy IE212 (`bigdata/runner.py`, `tests/bigdata/`) để không vỡ code cũ; **bắt buộc** ở B4 và B6 (Phú Cường gọi trong C1/C2).
- **Không sửa pilot cũ**, chỉ ghi vào hạn chế rằng pilot tính cờ trên toàn bộ kỳ.
- **Nghiệm thu:** có test "thêm review sau `t_val` thì cờ và trọng số của train **không đổi**"; `pytest` qua.

**A3. Bộ lấy mẫu âm và Top-K theo lịch sử gốc.** Hạn: ngày 2. Làm trên nhánh tích hợp của Phú Cường.
- **File:** `recsys/models/_torch_mf.py`, `recsys/models/base.py`.
- **`sample_negatives`:** viết lại dạng **vector hóa**, lặp tối đa `max_tries = 10` vòng cho tới khi hết trùng mẫu dương. Không dùng vòng lặp Python theo từng người dùng.
- **`Recommender.recommend(...)`:** thêm tham số `exclude_history: dict[int, set[int]] | None = None`, là lịch sử train **gốc** (trước khi lọc) theo `user_id`.
  - Khi có tham số này: loại sản phẩm đã xem **kể cả khi người dùng không còn trong ma trận sau lọc**. Hiện Popular và LightFM đang sai ở trường hợp này.
  - Khi để `None`: giữ hành vi cũ.
- **Nghiệm thu:**
  - test người dùng mất hết lịch sử vẫn bị loại sản phẩm đã xem;
  - test người dùng đã xem hết mọi sản phẩm thì không bị treo;
  - đo thời gian 1 epoch MF-BCE trước và sau khi sửa (ghi số vào PR);
  - **chưa merge** trước khi An Bình xong Stage 1.

---

### 🟢 An Bình (AB): chốt Stage 1

**B1. Chạy lại Stage 1.** Ngày 1 chiều đến ngày 2. Chờ A1 xong.
- **Chạy lại 72 lượt nền** (Popular, ItemKNN, ALS × 8 bản dữ liệu × 3 seed). Lý do: máy hiện **không có** `per_user.parquet` của các lượt này, nên không tổng hợp được.
- **Chạy 49 lượt B2 còn thiếu** (MF-BCE, BPR, LightFM) bằng runner đã sửa.
- **Chạy lại cả 23 lượt B2 đang có trên `main`** để 144 lượt cùng có `effective_params` và `git_commit`. *(Mặc định là chạy lại; trưởng nhóm có thể quyết giữ.)*
- **Lệnh** (chạy trên Colab hoặc Kaggle, ALS để 1 luồng):
  ```
  python -m bigdata.runner --suite stage1 --mode sequential
  ```
- **Tuyệt đối không dùng kết quả B2 của PR #6** (`fc36006`). Runner ở đó thiếu commit `b52311b`, nên các lượt đã chạy bằng tham số mặc định, sai so với tham số đã chốt ở B2.

**B2. Tổng hợp và chọn bản dữ liệu.** Hạn: ngày 2.
- **Lệnh:**
  ```
  python -m recsys.experiments.stage1
  ```
  Lệnh này đọc đủ 144 file `per_user.parquet`.
- **Giữ nguyên quy tắc chọn** đã chốt ở commit `273ff09`.
- **Nếu bản được chọn khác `all_0core`:** báo trưởng nhóm ngay, vì các số liệu và mục tiêu tấn công phụ thuộc vào bản này.
- **Nghiệm thu:** `stage1_summary.json` có `tam_thoi = false`, đủ 144 lượt, và ghi rõ bản được chọn.

**B3. Đo thời gian.** Hạn: ngày 2.
- Đo **1 lượt MF-BCE** trên bản dữ liệu vừa chốt.
- Ghi rõ chạy trên **CPU hay GPU**, và máy gì (Colab hay Kaggle).
- Số này dùng để chọn chạy **72 lượt (tối thiểu)** hay **291 lượt (mục tiêu)** ở Stage 2.

---

### 🟠 Phú Cường (PC): tích hợp B4 và B6

**C1. Nhánh tích hợp.** Hạn: hết ngày 1. Nhánh: `integ/B4-B6`.
- **Merge theo đúng thứ tự:** `main`, rồi PR #4 (`feat/B4-attacks`), rồi PR #5 (`feat/B6-stage2`). Phải có #4 trước vì #5 cần `attacks.generate`.
- Kéo A2 của Thiên Bảo vào nhánh này.
- **Gọi cờ có `t_val`** ở B4 (`recsys/attacks/generate.py`, chỗ đọc review) và B6 (`recsys/experiments/stage2.py`, chỗ gộp review), theo đúng thứ tự ở A2.
- **Nghiệm thu:** `pytest` toàn bộ qua trên nhánh tích hợp.

**C2. Sửa phần đánh giá Stage 2.** Hạn: ngày 2. Làm trên `integ/B4-B6`.
- **Top-K và `target_rank`** dùng `exclude_history` (lịch sử train gốc) từ A3. Người mất hết lịch sử **vẫn giữ trong mẫu số**.
- **Lưu hit theo từng sản phẩm mục tiêu** (tử số và mẫu số), để tính trung bình đều theo sản phẩm.
- **Thêm lựa chọn chạy trên validation** cho Stage 2. Test chỉ mở sau khi đã khóa cấu hình.
- **Nghiệm thu:** test cho người dùng mất hết lịch sử và sản phẩm biến mất khỏi train; `pytest` qua.

---

### 🟣 Nhật Bảo (NB): R-CE / T-CE

**D1. Xác minh trạng thái.** Hạn: **cuối ngày 1**.
- Báo trong nhóm: `recsys/mitigation/denoise.py` (R-CE, T-CE) **đã có ở nhánh nào, commit nào**.
- Hiện repo chưa thấy file này ở nhánh nào. `mf_bce.py` đang gọi tới nó.

**D2. Cài R-CE trước.** Ngày 2, nếu D1 cho thấy chưa có.
- Cài **R-CE trước**; T-CE để sau.
- **Nghiệm thu:** test loss và gradient hữu hạn trên dữ liệu giả; kiểm tra giao diện gọi từ `mf_bce.py`; `pytest` qua.
- Cùng Phú Cường kiểm tra giao diện gọi R-CE/T-CE trong `stage2.py` (PR #5).

---

### 🔴 Phúc Bảo (PB): nhãn và chuẩn bị B4.5

**E1. Đếm nhãn B1 theo thời gian.** Hạn: ngày 1.
- Với từng cờ (trùng nội dung, quảng bá, dồn dập), đếm:
  - số nhãn nằm **trước** `t_val`, và **sau** `t_val`;
  - số nhãn hợp lệ, và số ô trống.
- **Chỉ ghi số tổng hợp**, không chép nội dung review.
- **Không gán lại nhãn, không đổi λ.** Kết quả đưa vào phần hạn chế của báo cáo.

**E2. Mẫu bảng B4.5.** Hạn: ngày 2.
- Lập sẵn mẫu bảng theo đề cương mục 4.4: số hồ sơ, số cặp, tỉ lệ `s > 0`, tỉ lệ `w < 1`, phân bố theo nhóm lịch sử 1–2, 3–5 và trên 5 cặp.
- Mẫu này dùng ngay khi Bước 1 xong.

---

## 3. Điều kiện xong Bước 1 (trưởng nhóm kiểm)

- [ ] **A1** merged: `summary.json` có `effective_params` và `git_commit`; `skip_existing` mới.
- [ ] **B1–B2:** `stage1_summary.json` có đủ 144 lượt, `tam_thoi = false`, ghi rõ bản dữ liệu được chọn.
- [ ] **A2:** test rò rỉ thời gian qua; cờ của train chỉ tính từ review trước `t_val`.
- [ ] **C1–C2, A3:** nhánh `integ/B4-B6` chạy `pytest` qua; A3 chỉ merge **sau khi** Stage 1 xong.
- [ ] **D1–D2:** trạng thái R-CE/T-CE rõ ràng (có code kèm test, hoặc ghi rõ chưa có).
- [ ] **B3:** có số thời gian 1 lượt MF-BCE (ghi rõ CPU hay GPU), đủ để chọn 72 hay 291 lượt.
- [ ] **E1–E2:** có bảng đếm nhãn theo thời gian và mẫu bảng B4.5.

Đạt đủ các mục trên thì chuyển sang **B4.5** (đo độ phủ cờ và quyết định nhánh A, B hay C).

## 4. Báo cáo tiến độ

Cuối mỗi ngày, mỗi người nhắn trong nhóm 3 dòng:
1. Đã xong gì, kèm link PR hoặc commit.
2. Đang vướng gì.
3. Ngày mai làm gì.
