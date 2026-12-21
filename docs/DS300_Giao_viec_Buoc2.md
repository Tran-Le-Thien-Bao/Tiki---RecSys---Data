# DS300 – GIAO VIỆC BƯỚC 2 (Ngày 3–4): B4.5, GPU, R-CE/T-CE và khóa Stage 2

**Người giao:** Thiên Bảo (trưởng nhóm) · **Ngày giao:** 20/12/2026 *(cập nhật 21/12/2026)* · **Hạn:** hết ngày 4 (22/12/2026) · **Căn cứ:** `origin/main` = `e566102`
**Mốc ngày:** Ngày 3 = **21/12/2026** · Ngày 4 = **22/12/2026**.
**Mục tiêu:** đo B4.5 và chốt hướng A/B/C; hoàn tất A3 + hỗ trợ GPU; cài và chốt tham số R-CE/T-CE; vá đủ lỗi chặn của `stage2.py`; đo thời gian cả 6 mô hình rồi **khóa danh sách lượt Stage 2** trước khi chạy hàng loạt.
**Không làm trong bước này:** không mở tập **test**, không đổi λ hay ngưỡng gắn cờ, không đổi thuật toán tối ưu của MF-BCE/BPR (không dùng sparse hay SparseAdam), không cài M4–M6 trước khi B4.5 chốt Hướng A.

> **Tình trạng cập nhật (tối 21/12/2026):**
> - Bước 1 đã merge A1 (#7), A2 (#8), B1–B3 (#9: đủ 144 lượt Stage 1, chốt bản dữ liệu **`all_0core`**), E1 (#12: 64/230 nhãn hợp lệ = 27,83% thuộc review từ `t_val` trở đi — ghi vào hạn chế, giữ nguyên λ), E2 (#13: mẫu phiếu B4.5, chưa đo), C1–C2 (#14). Hiện 1 lượt MF-BCE trên `all_0core` mất **1703,6 s** (~28 phút) trên CPU 1 luồng (`results/stage1/b3_thoi_gian.json`).
> - Bước 2 đã merge **PR #15 (`feat/B5-rce-denoise`, Nhật Bảo — phần R-CE + unit test)** vào `main` (`e566102`); nhánh **2.2 (`feat/A3-sampler-gpu`, Thiên Bảo)** đã xong code & `pytest` (`184 passed, 5 skipped`), chờ đo 1 lượt MF-BCE trên GPU T4 Colab để merge.

---

## 0. Đọc trước khi làm (bắt buộc với cả nhóm)

1. **Mỗi việc làm trên một nhánh riêng, mở PR từ `origin/main` mới nhất.** Không ai tự merge vào `main`; trưởng nhóm duyệt.
2. **Quyền riêng tư:** không in hay commit `user_id` kèm nội dung review. Không đưa `data/` lên Git. Không gửi nội dung review ra dịch vụ bên ngoài.
3. **Không bịa số.** Mọi số ghi vào phiếu, tài liệu hay PR phải lấy từ lần chạy thật, kèm đường dẫn file kết quả hoặc mã commit.
4. **Không mở tập `test`.** Toàn bộ bước đo B4.5, `--timing-check` và chọn tham số R-CE/T-CE chỉ chạy trên dữ liệu train/validation (`--eval-split val`).
5. **Không đổi** λ, ngưỡng gắn cờ, hay tham số `MF_BCE_PARAMS`/`BPR_PARAMS`/`LIGHTFM_PARAMS` đã chốt trong `recsys/config.py`. Chỉ cập nhật `RCE_PARAMS`/`TCE_PARAMS` sau khi chọn xong trên validation sạch.
6. **Tránh xung đột file dùng chung:** ai cần sửa `recsys/models/mf_bce.py` phải **báo trong nhóm trước** (Thiên Bảo vừa sửa file này trong 2.2 trên nhánh `feat/A3-sampler-gpu`).
7. **Đồng nhất thiết bị:** toàn bộ Stage 2 sẽ chạy trên **một loại thiết bị duy nhất** và ghi rõ `device` vào `summary.json`. Không so trực tiếp số tuyệt đối giữa Stage 1 (CPU) với Stage 2 (M0 sẽ chạy lại bằng sampler mới).
8. **Chạy `pytest -q` trước khi mở PR**, toàn bộ kiểm thử phải qua. Gặp vướng báo nhóm ngay, không tự đổi kế hoạch.

---

## 1. Thứ tự phụ thuộc và phạm vi theo kết quả B4.5

```
N3:       [PB đề xuất, TB duyệt] 2.0 khóa δ & ngưỡng A/B/C (commit riêng)
                │
                ▼
N3–N4:    [PC sinh tấn công + AB kiểm cờ & 2 ô đầu phiếu + PB chạy weight_diagnostics] 2.1 B4.5 ──┐
                                                                                                   │
N3 (đã code): [TB] 2.2 A3 + device GPU (chờ đo T4 -> merge) ──► N4: [NB] 2.3 chọn RCE/TCE_PARAMS ─┤
              [NB - ĐÃ MERGE PR #15] 2.3 phần R-CE + unit test                                     │
                                                                                                   ▼
Trưa N4:  [PC] 2.4 vá stage2.py + random_drop ──► Chiều N4: [PC] --timing-check 6 mô hình ──► Cuối N4: [PC, NB; AB & PB rà] 2.5 khóa danh sách Stage 2
```

**Phạm vi Stage 2 phụ thuộc biên bản B4.5 (2.1):**
- **Hướng A:** cài thêm M3–M6 của ESAR ở bước tiếp theo.
- **Hướng B hoặc C:**
  - **Bỏ M4–M6.**
  - Giữ đủ khung `docs/DO_AN.md`:
    - **2a:** đủ 6 mô hình (`popular`, `itemknn`, `als`, `bpr`, `mf_bce`, `lightfm`).
    - **2b:** M0 (gốc), M1 (Lọc cứng), đối chứng loại ngẫu nhiên (`random_drop`), M2 (Trust Weight), R-CE, và T-CE nếu kịp hạn ngày 4.
  - **M3** chỉ giữ khi Bảng 4 của B4.5 cho thấy trọng số M3 tách khỏi M2 vượt ngưỡng δ đã khóa.
  - Trình bày như **nghiên cứu đo lường** (không đề xuất mô hình mới).

---

## 2. Giao việc theo người

### 🔵 Thiên Bảo (TB): duyệt khóa B4.5, hoàn tất A3 và hỗ trợ GPU

**A1 (2.0). Duyệt khóa δ và ngưỡng quyết định A/B/C.**
- **Hạn:** ngay khi Phúc Bảo mở PR — duyệt **trước** khi chạy bất kỳ lệnh đo B4.5 nào.
- **Nhánh:** duyệt PR `docs/B45-lock-thresholds` của Phúc Bảo.
- **File liên quan:** `docs/DS300_E2_Mau_B45.md`.
- **Lệnh kiểm tra:**
  ```bash
  git fetch origin
  git diff origin/main..origin/docs/B45-lock-thresholds -- docs/DS300_E2_Mau_B45.md
  ```
- **Nghiệm thu:** giá trị δ (Bảng 4–5) và ngưỡng phân nhánh A/B/C rõ ràng, không mơ hồ; PR được merge thành commit riêng **trước** thời điểm chạy `weight_diagnostics.py`.

**A2 (2.2). A3 và hỗ trợ GPU — `Trạng thái: ĐÃ XONG CODE & PYTEST, CHỜ ĐO GPU T4 ĐỂ MERGE`.**
- **Hạn:** hoàn tất đo T4 và merge sớm ngày 4 (**22/12/2026**) để mở đường cho D2 và 2.5.
- **Nhánh:** `feat/A3-sampler-gpu`.
- **File đã sửa:** `bigdata/runner.py`, `recsys/models/_torch_mf.py`, `recsys/models/base.py`, `recsys/models/mf_bce.py`, `recsys/models/bpr.py`, `tests/bigdata/test_bigdata.py`, `tests/recsys/test_negatives_history.py`.
- **Nội dung bắt buộc:**
  1. Viết lại `sample_negatives` dạng vector hóa với `max_tries = 10` (không vòng lặp Python theo từng người dùng).
  2. Thêm tham số `exclude_history` vào `Recommender.recommend(...)` (giữ hành vi cũ khi để `None`; loại đúng sản phẩm đã xem kể cả khi người dùng mất hết lịch sử sau lọc).
  3. Thêm tham số `device` (`"cpu"`, `"cuda"`, `"auto"`, **mặc định `"cpu"`** để test cũ giữ nguyên) cho `_torch_mf.py`, `mf_bce.py`, `bpr.py`.
     - **Chỉ đổi thiết bị, không đổi thuật toán tối ưu:** giữ nguyên `torch.optim.Adam` dense, giữ nguyên `nn.Embedding` thường (không `sparse=True`, không `SparseAdam`), giữ nguyên `MF_BCE_PARAMS` và `BPR_PARAMS` đã chốt.
  4. Ghi trường `device` vào `summary.json` (phối hợp đồng nhất tên trường với 2.4 của Phú Cường).
  5. Đo tách riêng thời gian `sample_negatives` và thời gian `forward/backward/Adam` trên dữ liệu giả (đã đo trên CPU 1 luồng: sampler cũ `0,31 s`, sampler mới `1,0 s`, forward/backward/Adam `50,55 s`).
  6. Đo **1 lượt MF-BCE trên `all_0core` bằng GPU T4** (Colab) và chạy `pytest tests/recsys/test_negatives_history.py` trên T4, ghi rõ `device` và `fit_s`.
- **Lệnh chạy kiểm thử:**
  ```bash
  pytest -q
  ```
- **Nghiệm thu:**
  - `pytest -q` qua toàn bộ (trên CPU máy cục bộ: `184 passed, 5 skipped`; trên Colab T4: 2 test CUDA chạy qua).
  - Trong PR có đủ 2 bảng đo: (i) profile tách riêng sampler vs forward/backward/Adam trên dữ liệu giả; (ii) thời gian 1 lượt MF-BCE `all_0core` trên GPU T4.

---

### 🟢 An Bình (AB): kiểm quy tắc cờ, 2 ô kiểm tra B4.5 và rà khóa Stage 2

**B1 (trong 2.1). Kiểm quy tắc cờ và lập 2 ô kiểm tra đầu phiếu E2.**
- **Hạn:** sớm ngày 4 (**22/12/2026**) — phối hợp trực tiếp với Phúc Bảo và Phú Cường trong 2.1.
- **Nhánh:** `feat/B45-flag-checks` *(hoặc đóng góp trực tiếp vào nhánh `feat/B45-diagnostics` của Phúc Bảo để giảm phân mảnh PR)*.
- **File được sửa:** hàm kiểm tra trong `recsys/experiments/weight_diagnostics.py` (phần kiểm tra đầu phiếu), `tests/recsys/test_weight_diagnostics.py` (test trên dữ liệu giả), và 2 ô kiểm tra đầu phiếu trong `docs/DS300_E2_Mau_B45.md`.
- **Nội dung bắt buộc:**
  1. Kiểm tra quy tắc gắn cờ áp cho B4.5 trên `all_0core` (cửa sổ `< t_val`): xác nhận gọi đúng chuỗi `train_window` → gộp review giả → `flag_reviews` → `attach_flags`, không đọc `is_fake`, giữ nguyên λ đã chốt.
  2. Viết kiểm tra và điền **Ô kiểm tra cặp thiếu bản ghi cờ** (đếm `|K_train \ K_cờ|` trước `attach_flags`, điều kiện đạt: **0 cặp thiếu cờ**).
  3. Viết kiểm tra và điền **Ô minh chứng cửa sổ thời gian review chèn** (kiểm tra `created_at < t_val` trên toàn bộ review giả của 4 kiểu × 3 mức, điều kiện đạt: **100% review chèn `< t_val`**).
- **Lệnh chạy:**
  ```bash
  pytest -q tests/recsys/test_weight_diagnostics.py
  python -m recsys.experiments.weight_diagnostics --star all --k 0 --seeds 0
  ```
- **Nghiệm thu:** test dữ liệu giả cho 2 ô kiểm tra qua (`pytest -q` xanh); 2 ô đầu phiếu trong `docs/DS300_E2_Mau_B45.md` điền đủ số thật và đều đạt (**0 cặp thiếu cờ**, **100% review chèn `< t_val`**).

**B2 (trong 2.5). Rà văn bản khóa danh sách lượt Stage 2 theo `docs/DO_AN.md`.**
- **Hạn:** **cuối ngày 4 (22/12/2026)**.
- **Nhánh:** duyệt và góp ý trực tiếp trên PR `docs/stage2-plan` của Phú Cường & Nhật Bảo.
- **File kiểm tra:** văn bản khóa Stage 2 trong `docs/` (vd `docs/DS300_Khoa_Stage2.md`), đối chiếu với `docs/DO_AN.md` và biên bản B4.5 trong `docs/DS300_E2_Mau_B45.md`.
- **Nội dung rà soát:**
  1. Danh sách lượt khớp đúng hướng A hoặc B/C đã chốt ở B4.5 (nếu B/C: không cài M4–M6, giữ đủ 2a 6 mô hình + 2b gồm M0, M1, `random_drop`, M2, R-CE, T-CE nếu có, M3 chỉ khi vượt δ).
  2. Có đủ điều kiện sạch `(None, 0.0)` cho các biện pháp 2b, cố định một thiết bị duy nhất, chưa mở `test`, giữ đúng tinh thần nghiên cứu đo lường của `docs/DO_AN.md` và ghi nhất quán hạn chế E1 (64/230 = 27,83%).
- **Lệnh kiểm tra:**
  ```bash
  git fetch origin
  git diff origin/main..origin/docs/stage2-plan -- docs/
  ```
- **Nghiệm thu:** có nhận xét xác nhận (hoặc danh sách điểm cần chỉnh) trên PR `docs/stage2-plan` trước khi khóa cuối ngày 4.

---

### 🟠 Phú Cường (PC): dữ liệu tấn công B4.5, vá `stage2.py`, timing 6 mô hình và khóa Stage 2

**C1 (trong 2.1). Sinh dữ liệu tấn công `all_0core` (`< t_val`) phục vụ B4.5.**
- **Hạn:** gấp, bàn giao sớm cho Phúc Bảo và An Bình để chốt 2.1.
- **Nhánh:** dùng thẳng `origin/main` (chỉ tạo nhánh `fix/B4-b45-input` nếu phát hiện lỗi cần vá ở `generate.py`).
- **File đầu ra (cục bộ, không commit `data/`):** `data/attacks/all_0core/*` và `results/attacks/all_0core/summary.json`.
- **Lệnh chạy:**
  ```bash
  python -m recsys.attacks.generate --star all --k 0 --seeds 0
  ```
  *(Chỉ chạy thêm `--seeds 1 2` nếu bảng seed 0 của B4.5 có dấu hiệu bất thường.)*
- **Nghiệm thu:** đủ 4 kiểu × 3 mức cho seed 0 trên `all_0core`; bàn giao file tổng hợp `results/attacks/all_0core/summary.json` và hướng dẫn/dữ liệu chạy cho Phúc Bảo & An Bình (tuân thủ quy tắc không đưa `data/` lên Git).

**C2 (2.4). Vá 6 lỗi `stage2.py` và bổ sung đối chứng `random_drop`.**
- **Hạn:** **trưa ngày 4 (22/12/2026)**.
- **Nhánh:** `fix/stage2-ready`.
- **File được sửa:** `recsys/experiments/stage2.py`, `recsys/mitigation/trust.py`, `recsys/schema.py`, cùng các test trong `tests/` (vd `tests/recsys/test_stage2.py`, `tests/recsys/test_trust.py`).
- **Nội dung bắt buộc (đủ 8 ý):**
  1. Thêm điều kiện sạch `(None, 0.0)` vào `stage2_configs("2b")` cho các biện pháp phòng thủ.
  2. Nâng cấp `skip_existing`: kiểm đủ các file kết quả (`summary.json`, `per_user.parquet`, `per_user_targets.parquet`, `per_target_hits.parquet`) cùng `effective_params`, `device`, `git_commit`, và ghi các trường này vào `summary.json` (lấy thiết bị bằng `getattr(model, "device_used", None) or "cpu"` đồng bộ với `bigdata/runner.py`).
  3. Bỏ hành vi im lặng dùng `{}` ở `stage2.py:94`: thiếu **hoặc rỗng (`{}`)** `TCE_PARAMS`/`RCE_PARAMS` trong `recsys/config.py` khi chạy `tce`/`rce` thì **báo lỗi ngay** *(lưu ý: `TCE_PARAMS` hiện đang là `{}` trong `config.py` sau PR #15)*.
  4. Thêm cờ lọc CLI `--models`, `--attacks`, `--levels`, `--mitigations` và cờ `--device` (chỉ truyền `device` cho các mô hình PyTorch `mf_bce`, `bpr`).
  5. Thêm đối chứng `random_drop`: loại ngẫu nhiên đúng bằng số cặp mà `filter` loại trên cùng tập dữ liệu, có `seed` tái lập.
  6. Bỏ việc tính khuyến nghị 2 lần trong `run_config` (`stage2.py:476, 480`).
  7. Sửa `--timing-check` để in ước tính thời gian theo phương án **72 lượt** và **291 lượt**.
  8. Chạy toàn bộ `pytest -q`, phải qua hết.
- **Lệnh chạy kiểm thử:**
  ```bash
  pytest -q
  ```
- **Nghiệm thu:** có unit test bao phủ đủ điều kiện sạch 2b, `skip_existing` thiếu file/lệch tham số/lệch `device`, lỗi khi thiếu/rỗng `TCE_PARAMS`/`RCE_PARAMS`, lọc CLI, và `random_drop` khớp số cặp bị loại với `filter`; `pytest -q` qua 100%.

**C3 (2.5). Đo `--timing-check` đủ 6 mô hình và cùng Nhật Bảo khóa danh sách Stage 2.**
- **Hạn:** **cuối ngày 4 (22/12/2026)** (chạy sau khi 2.2 và 2.4 đã merge vào `main`).
- **Nhánh:** `docs/stage2-plan`.
- **File được sửa:** tạo văn bản khóa danh sách trong `docs/` (vd `docs/DS300_Khoa_Stage2.md`) và lưu kết quả timing trong `results/stage2/` nếu phù hợp.
- **Lệnh chạy (trên validation, đúng thiết bị sẽ dùng cho Stage 2):**
  ```bash
  python -m recsys.experiments.stage2 --part 2a --eval-split val --timing-check --device cuda
  ```
  *(Thay `--device cpu` nếu chốt chạy CPU; LightFM và ALS giữ nguyên CPU theo thiết kế hiện có.)*
- **Nghiệm thu:**
  - Có bảng thời gian thực của **cả 6 mô hình** trên validation và ước tính cho 72 / 291 lượt.
  - Cùng Nhật Bảo chốt bằng văn bản: chọn 72 hay 291 lượt, danh sách cụ thể kiểu/mức/biện pháp (khớp biên bản A/B/C), danh sách M0 dùng chung 2a–2b, cố định 1 thiết bị duy nhất; An Bình và Phúc Bảo đã rà; **chưa mở tập `test`**.

---

### 🟣 Nhật Bảo (NB): cài `denoise.py` (R-CE/T-CE), chọn tham số và khóa Stage 2

> **Lưu ý tiến độ & tránh xung đột:**
> - **Phần R-CE + unit test (D1) đã hoàn thành và merge qua PR #15 (`e566102`).**
> - Bước **chọn tham số `RCE_PARAMS` (và `TCE_PARAMS` nếu cài kịp T-CE) (D2)** chỉ chạy sau khi 2.2 (`feat/A3-sampler-gpu`) đã merge vào `main` để dùng đúng sampler mới và thiết bị GPU.
> - Nếu viết thêm `tce_loss` trong `denoise.py`, mọi tensor hằng tạo bên trong cần đặt theo `logits.device` để chạy đúng trên CUDA; nếu cần sửa `recsys/models/mf_bce.py` phải báo Thiên Bảo trước.

**D1 (2.3 — phần 1). Cài `recsys/mitigation/denoise.py` (R-CE trước, T-CE sau) + unit test.**
- **Trạng thái:** **R-CE + unit test: ĐÃ XONG & MERGE (PR #15, `e566102`)** · **T-CE (nếu kịp): hạn chiều ngày 4 (22/12/2026)**.
- **Nhánh (nếu cài tiếp T-CE):** `feat/B5-tce-denoise`.
- **File được sửa:** `recsys/mitigation/denoise.py`, `tests/recsys/test_denoise.py`.
- **Lệnh chạy kiểm thử:**
  ```bash
  pytest -q tests/recsys/test_denoise.py
  pytest -q
  ```
- **Nghiệm thu:** nếu đến cuối ngày 4 chưa xong T-CE thì **bỏ T-CE** và ghi rõ vào mục hạn chế (không để kéo chậm Bước 2).

**D2 (2.3 — phần 2). Chọn `RCE_PARAMS` (và `TCE_PARAMS` nếu có) trên validation sạch.**
- **Hạn:** **cuối ngày 4 (22/12/2026)** — **CHỈ chạy sau khi 2.2 đã merge vào `main`**.
- **Nhánh:** `feat/B5-denoise-params`.
- **File được sửa:** `recsys/config.py` (cập nhật `RCE_PARAMS` thay cho giá trị tạm `{"beta": 1.0}`, và `TCE_PARAMS` nếu giữ T-CE) + ghi nhận bảng chọn tham số trong `docs/` hoặc `results/stage2/`.
- **Lệnh chạy:** chạy trên tập validation **sạch** của `all_0core` (không tấn công, đúng thiết bị cố định của Stage 2, `--eval-split val`), sau đó kiểm tra lại:
  ```bash
  pytest -q
  ```
- **Nghiệm thu:** `RCE_PARAMS` (và `TCE_PARAMS` nếu giữ) đã ghi vào `recsys/config.py`, kèm số đo validation sạch làm căn cứ chọn; nếu bỏ T-CE thì ghi rõ quyết định trong tài liệu khóa 2.5.

**D3 (trong 2.5). Phối hợp Phú Cường khóa danh sách lượt Stage 2.**
- **Hạn:** **cuối ngày 4 (22/12/2026)**.
- **Nhánh:** cùng làm trên PR `docs/stage2-plan`.
- **Nội dung:** chốt danh sách biện pháp 2b (R-CE, trạng thái T-CE, đối chứng `random_drop`), chốt phương án 72 hay 291 lượt và danh sách M0 dùng chung 2a–2b dựa trên kết quả `--timing-check` 6 mô hình.
- **Nghiệm thu:** PR `docs/stage2-plan` đầy đủ chữ ký xác nhận của Phú Cường và Nhật Bảo, đã qua rà soát của An Bình và Phúc Bảo.

---

### 🔴 Phúc Bảo (PB): khóa ngưỡng B4.5, chủ trì `weight_diagnostics.py` và rà khóa Stage 2

**E1 (2.0). Đề xuất và khóa δ (Bảng 4–5) cùng ngưỡng quyết định A/B/C.**
- **Hạn:** **gấp — phải commit xong TRƯỚC khi chạy `weight_diagnostics.py`**.
- **Nhánh:** `docs/B45-lock-thresholds`.
- **File được sửa:** `docs/DS300_E2_Mau_B45.md` (mục khóa δ và quy tắc A/B/C).
- **Lệnh kiểm tra:**
  ```bash
  git diff -- docs/DS300_E2_Mau_B45.md
  ```
- **Nghiệm thu:** Phúc Bảo đề xuất, **Thiên Bảo duyệt**, merge thành commit riêng trong `docs/DS300_E2_Mau_B45.md` trước khi có bất kỳ số đo B4.5 nào (commit này là mốc chứng minh khóa trước khi xem số).

**E2 (2.1). Chủ trì viết `weight_diagnostics.py`, chạy B4.5 và lập biên bản A/B/C.**
- **Hạn:** sớm ngày 4 (**22/12/2026**, cần có trước khi khóa 2.5).
- **Nhánh:** `feat/B45-diagnostics`.
- **File được sửa:** `recsys/experiments/weight_diagnostics.py`, `docs/DS300_E2_Mau_B45.md` (điền đủ 5 bảng số đo và biên bản quyết định hướng A/B/C), `tests/recsys/test_weight_diagnostics.py` (phối hợp với An Bình).
- **Nội dung bắt buộc:**
  1. Phối hợp Phú Cường nhận dữ liệu tấn công `all_0core` (`< t_val`, 4 kiểu × 3 mức × seed 0) và phối hợp An Bình tích hợp 2 ô kiểm tra đầu phiếu (0 cặp thiếu cờ, 100% review chèn `< t_val`).
  2. Xuất đủ **5 bảng trong `docs/DS300_E2_Mau_B45.md`** cho 4 kiểu × 3 mức × seed 0 (chỉ chạy thêm seed 1–2 nếu bảng seed 0 có dấu hiệu bất thường). Không in nội dung review hay `user_id` gốc.
  3. Đối chiếu bảng kết quả với ngưỡng đã khóa ở E1 và ghi rõ **biên bản chọn Hướng A / B / C** trong `docs/DS300_E2_Mau_B45.md`.
- **Lệnh chạy:**
  ```bash
  python -m recsys.experiments.weight_diagnostics --star all --k 0 --seeds 0
  pytest -q
  ```
- **Nghiệm thu:** đủ 5 bảng E2 + 2 ô kiểm tra đầu phiếu đạt; có mã commit của E1 nằm trước lần đo; biên bản chọn **A / B / C** rõ ràng và nhất quán với ngưỡng đã khóa.

**E3 (trong 2.5). Cùng An Bình rà văn bản khóa Stage 2 theo `docs/DO_AN.md`.**
- **Hạn:** **cuối ngày 4 (22/12/2026)**.
- **Nhánh:** duyệt trên PR `docs/stage2-plan`.
- **Nội dung:** kiểm tra danh sách lượt Stage 2 khớp biên bản A/B/C từ E2, bảo đảm điều kiện giữ/bỏ M3–M6 đúng theo Bảng 4 và ngưỡng δ, trình bày đúng định hướng nghiên cứu đo lường của `docs/DO_AN.md`.
- **Nghiệm thu:** có xác nhận rà soát trên PR `docs/stage2-plan` trước khi kết thúc Bước 2.

---

## 3. Điều kiện xong Bước 2 (trưởng nhóm kiểm trước khi chạy Stage 2 hàng loạt)

- [ ] **2.0 (E1 + A1):** có commit riêng khóa δ và ngưỡng A/B/C trong `docs/DS300_E2_Mau_B45.md` **trước** thời điểm chạy đo B4.5.
- [ ] **2.1 (E2 + C1 + B1):** đủ 5 bảng B4.5 (4 kiểu × 3 mức × seed 0; thêm seed 1–2 nếu cần), 2 ô kiểm tra đầu phiếu đạt (**0 cặp thiếu cờ**, **100% review chèn `< t_val`**), và đã có biên bản chọn **Hướng A / B / C**.
- [ ] **2.2 (A2):** PR `feat/A3-sampler-gpu` đã merge; giữ nguyên Adam dense + `nn.Embedding` thường + `device="cpu"` mặc định; có số đo profile trên dữ liệu giả và số đo 1 lượt MF-BCE `all_0core` trên GPU T4.
- [ ] **2.3 (D1 + D2):** R-CE đã qua unit test *(PR #15 đã merge)*; `RCE_PARAMS` (và `TCE_PARAMS` nếu kịp) đã chốt trên validation sạch sau khi 2.2 merge và ghi vào `recsys/config.py`. Nếu bỏ T-CE thì đã ghi rõ quyết định vào phần hạn chế.
- [ ] **2.4 (C2):** `stage2.py` đã vá đủ 8 điểm (điều kiện sạch 2b, `skip_existing` chặt + ghi `effective_params`/`device`/`git_commit`, báo lỗi ngay khi thiếu/rỗng `TCE_PARAMS`/`RCE_PARAMS`, lọc CLI + `--device`, `random_drop`, bỏ tính khuyến nghị 2 lần, `--timing-check` theo 72/291 lượt); toàn bộ `pytest -q` qua.
- [ ] **2.5 (C3 + D3 + B2 + E3):** đã chạy `--timing-check` đủ **6 mô hình** trên đúng thiết bị sẽ dùng; danh sách lượt Stage 2 (72 hay 291 lượt, kiểu/mức/biện pháp, M0 dùng chung, 1 thiết bị cố định) đã khóa thành văn bản trong `docs/`; **chưa mở tập `test`**.

---

## 4. Báo cáo tiến độ

Cuối mỗi ngày (21/12 và 22/12), mỗi người nhắn trong nhóm 3 dòng:
1. Đã xong gì, kèm link PR hoặc mã commit.
2. Đang vướng gì (nếu cần sửa `mf_bce.py` hay file dùng chung thì ghi rõ).
3. Ngày mai làm gì.
