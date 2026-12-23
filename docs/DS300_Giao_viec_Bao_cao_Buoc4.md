# DS300 · Phân công hoàn thiện báo cáo và slide (Bước 4)

**Người giao:** Thiên Bảo (trưởng nhóm) · **Người nhận:** An Bình, Phúc Bảo · **Ngày lập:** 23/12/2026  
**Nền báo cáo có sẵn:** thư mục [`report_ds300/`](../report_ds300/) trên nhánh `main` (đã dựng khung LaTeX chuẩn UIT, điền sẵn số liệu đã chốt của Giai đoạn 1, D2, B1/E1, Pilot RQ3 và B4.5 Nhánh 1 & 2; giữ sẵn khung chờ cho kết quả Stage 2 chính thức; cần biên dịch kiểm tra lại trên Overleaf sau khi cập nhật).

---

## 1. Bối cảnh và mục tiêu

- Hai bạn **không cần viết lại từ đầu**, mà rà soát, chuẩn hóa và hoàn thiện trực tiếp trên bộ tệp LaTeX trong `report_ds300/`:
  - `report_ds300/main.tex`: khung báo cáo UIT (bìa, nhận xét GVHD, mục lục, danh mục bảng/hình, viết tắt, lời mở đầu, nối 5 chương, tài liệu tham khảo `IEEEtran`).
  - `report_ds300/references.bib`: 21 tài liệu tham khảo.
  - `report_ds300/figures/`: `logo_uit.jpg` và `h1_phan_bo_sao.png` đến `h5_pilot.png`.
  - `report_ds300/chapters/chuong1.tex` đến `chuong5.tex`: bản thảo đủ 5 chương.
  - `report_ds300/slide_outline.md`: dàn ý 15 slide bám sát 5 chương.
- Song song đó, 300 lượt chạy Stage 2 chính thức (`228` danh sách chính + `72` phần thử cơ chế `2m` trên `mech_random`, từ mã khóa `f64702b`) đang được triển khai tách biệt theo [DS300_Khoa_Stage2.md](DS300_Khoa_Stage2.md).
- **Mục tiêu hai chặng:**
  1. **Chặng 1 (làm ngay, không chờ Stage 2):** rà soát kỹ toàn bộ Chương 1–3, Mục 4.1–4.4, danh mục tài liệu tham khảo, hình thức PDF trên Overleaf và khung slide.
  2. **Chặng 2 (ngay khi có kết quả Stage 2 đã qua kiểm toán `stage2_audit` ĐẠT):** điền số liệu, bảng và hình (H6, H7) vào các khung chờ ở Mục 4.5, 4.6, Chương 5 và các slide 10–13, điền thông tin `[máy chạy chính thức: GPU, CPU]`, rồi đọc chéo trước khi Thiên Bảo duyệt nộp.

---

## 2. Phân công chi tiết

### A. An Bình — Nền tảng lý thuyết, dữ liệu, Giai đoạn 1, tài liệu tham khảo & hình thức PDF

- **Nhánh làm việc đề xuất:** `docs/report-an-binh` (tạo từ `main`).
- **Tệp phụ trách chính:**
  - `report_ds300/main.tex`
  - `report_ds300/references.bib`
  - `report_ds300/chapters/chuong1.tex`
  - `report_ds300/chapters/chuong2.tex`
  - `report_ds300/chapters/chuong3.tex`
  - `report_ds300/chapters/chuong4.tex` (**Mục 4.1 và 4.2**)
  - `report_ds300/figures/`
- **Danh sách việc cụ thể:**
  1. **Đối chiếu số liệu Chương 1–3 với nguồn gốc trong repo:**
     - Chương 1 & Chương 3: đối chiếu Bảng tổng quan dữ liệu và Bảng $k$-core với `results/prep_summary.json` và `results/splits_summary.json` (nếu có); kiểm tra chính xác định nghĩa 3 cờ (`dup_content`, `promo`, `burst`), cửa sổ `train_window` (`created_at < t_val`), bộ $\lambda$ khóa và công thức M0–M6, R-CE, T-CE khớp `recsys/config.py`, `recsys/mitigation/esar.py`, `recsys/mitigation/denoise.py`.
     - Chương 2: rà soát ký hiệu toán học thống nhất xuyên suốt các mô hình (Popular, ItemKNN, ALS, BPR, MF-BCE, LightFM), công thức NDCG@K, Recall@K, Hit@K, `macro_hit@K`, *prediction shift*, Kendall's $\tau$, Jaccard@K, paired bootstrap và bảng đối chiếu với Shrestha (2021).
  2. **Rà soát Chương 4 (Mục 4.1 & 4.2):**
     - Đối chiếu bảng chọn Stage 1 (144 lượt, chọn `all_0core`) và bảng 6 mô hình với `results/stage1/stage1_summary.json`, `results/stage1/b2_bang.md`.
     - Đối chiếu bảng chọn tham số D2 (`NDCG@10` và `Recall@10`) với `results/stage2/d2_tuning_summary.json`; kiểm tra số thời gian với `results/stage1/b3_thoi_gian.json` và `results/stage2/timing_check_hybrid_val.json`.
     - Đối chiếu bảng nhãn thủ công B1 và kiểm toán thời gian E1 (`64/230 = 27,83%`, số nhãn trước $t_{\text{val}}$: `66 / 79 / 21`) với `docs/DS300_E1_Kiem_tra_nhan.md`.
     - Khi có thông tin máy chạy chính thức (từ `docs/DS300_Khoa_Stage2.md` mục 4), thay toàn bộ khung chờ `[máy chạy chính thức: GPU, CPU]` trong `chuong3.tex`, `chuong4.tex`, `chuong5.tex` và `slide_outline.md`.
  3. **Kiểm tra tài liệu tham khảo (`references.bib`) và trình bày PDF trên Overleaf:**
     - Mở kiểm tra lại từng mục trong `references.bib` (tác giả, năm, hội nghị/tạp chí, số trang, DOI — đặc biệt `gusak2026fivecore`, `burke2015robust`, `zhang2023robust`, `wang2024poisoning`, `he2024double`).
     - Tải `report_ds300/` lên Overleaf, biên dịch kiểm tra không lỗi, không tràn lề bảng/phương trình, hình sắc nét (`h1`–`h5`, sau này thêm `h6`, `h7`), mục lục / danh mục bảng / danh mục hình / danh mục viết tắt đầy đủ, thống nhất dấu phẩy thập phân tiếng Việt.
     - Kiểm tra thông tin trang bìa (họ tên, MSSV 5 thành viên, tên lớp, GVHD ThS. Huỳnh Văn Tín).
  4. **Slide phần mình (dựa trên `report_ds300/slide_outline.md`):**
     - Hoàn thiện nội dung và bố cục **Slide 1, 2, 4, 5, 6, 7** (bảng màu Navy `#14213D`, Teal `#0F7C8C`, Cam `#F2A65A`, font Segoe UI).

---

### B. Phúc Bảo — Pilot RQ3, B4.5 hai nhánh, điền kết quả Stage 2 và Chương 5

- **Nhánh làm việc đề xuất:** `docs/report-phuc-bao` (tạo từ `main`).
- **Tệp phụ trách chính:**
  - `report_ds300/chapters/chuong4.tex` (**Mục 4.3, 4.4, 4.5, 4.6**)
  - `report_ds300/chapters/chuong5.tex`
  - `report_ds300/slide_outline.md` (cập nhật số liệu slide 8–15)
- **Danh sách việc cụ thể:**
  1. **Rà soát Chương 4 (Mục 4.3 & 4.4) — làm ngay ở Chặng 1:**
     - **Mục 4.3 (Pilot RQ3):** đối chiếu lại toàn bộ số liệu bảng `tab:pilot_rq3` và hai kiểm tra phụ (nhiễu seed ALS, loại 25 người mất hết lịch sử trên ItemKNN) với `docs/archive/DS300_Chuong_4.md`; đảm bảo không diễn đạt quá mức bằng chứng và ghi rõ pilot tính cờ toàn kỳ.
     - **Mục 4.4 (B4.5 Nhánh 1 & Nhánh 2):** đối chiếu toàn bộ bảng `tab:b45_branch1`, `tab:b45_m3`, `tab:b45_branch2` với `docs/DS300_E2_Mau_B45.md`, `results/b45/all_0core/b45_tables.md` và `results/b45/all_0core/b45_mechanism.md`. Kiểm tra kỹ các điểm bắt buộc: nhãn $\times 2$ của Nhánh 1 là **C** (kết luận chung là Chưa phân định / Hoãn), ngoại lệ duyệt là **phạm vi chung của B và C**, Nhánh 2 đạt Hướng A ổn định 12/12 ô nhưng bốn kiểu nền không phải bốn bằng chứng độc lập và hồ sơ dựng sẵn chỉ kiểm cơ chế.
  2. **Điền Chương 4 (Mục 4.5 & 4.6) — ngay khi có kết quả Stage 2 chính thức đã kiểm toán:**
     - Chỉ lấy số sau khi `scripts/stage2_audit.py --official-300` báo **ĐẠT** đủ 300 lượt cùng commit khóa `f64702b` (tuyệt đối không dùng 36 lượt thăm dò trong `results/stage2_tham_do/`).
     - **Mục 4.5 (Stage 2a — RQ1, RQ2):** điền Bảng T1 (có `macro_hit@10` kèm KTC 95%), Bảng T2–T5 (gồm `Kendall's tau`, *prediction shift*, phân tầng `unpopular`/`mid`, đường cong $1\%, 3\%, 5\%$; *lưu ý đã chính thức bỏ `Jaccard@10` khỏi Bảng T4 / Slide 10 do mã khóa `f64702b` không lưu danh sách Top-10 từng user, chỉ giữ ở Pilot RQ3*) và chèn Hình H6 vào `report_ds300/figures/`.
     - **Mục 4.6 (Stage 2b & Phần 2m — RQ4):**
       - Điền Bảng T6 (6 biện pháp chính `filter`, `random_drop`, `trust`, `esar_v1`, `rce`, `tce`), chèn Hình H7 (`h7_chi_phi_loi_ich.png`), trình bày hai đối sánh trực tiếp (`filter` vs `random_drop`, `esar_v1` vs `trust`) và bảng thăm dò nhóm người dùng `1–2` tương tác (`stage2b_subgroup.md`).
       - Điền Bảng T7 tách riêng cho phần **2m** (`mech_random`, 72 lượt) với ba đối sánh khóa trước **M4 vs M3**, **M4 vs M5**, **M4 vs M6**; tuân thủ chặt luật đọc kết quả ở `docs/DS300_Khoa_Stage2.md` mục 6 (chỉ viết "M4 tốt hơn" khi KTC 95% của chênh lệch lợi ích không chứa 0 và chi phí không cao hơn rõ).
  3. **Hoàn thiện Chương 5 (`chuong5.tex`):**
     - Điền đầy đủ câu trả lời **RQ1** (NDCG@K, Kendall's $\tau$), **RQ2** (`macro_hit@10`, `hit@10`, *prediction shift*), **RQ3** (cập nhật kết quả chính thức đối sánh M1 với `random_drop`) và **RQ4** (đánh đổi chi phí--lợi ích 2b và kết quả cơ chế 2m) khớp 100% với Chương 1 và Chương 4.
     - Rà soát đủ cả **6 hạn chế bắt buộc** (Mục 5.3) và hoàn thiện phần thảo luận, kết luận.
  4. **Slide phần mình (dựa trên `report_ds300/slide_outline.md`):**
     - Hoàn thiện nội dung và gắn số/hình H6, H7 cho **Slide 3, 8, 9, 10, 11, 12, 13, 14, 15**, rồi ghép với phần slide của An Bình thành bộ slide nộp cuối cùng.

---

## 3. Quy tắc phối hợp tránh xung đột tệp

- Hai bạn cùng chạm `report_ds300/chapters/chuong4.tex` ở hai nửa khác nhau (**An Bình:** Mục 4.1–4.2; **Phúc Bảo:** Mục 4.3–4.6).
- **Cách phối hợp sạch nhất:**
  1. Chặng 1: An Bình sửa `main.tex`, `references.bib`, `chuong1–3.tex` và Mục 4.1–4.2 của `chuong4.tex`, mở PR gộp vào nhánh báo cáo trước.
  2. Phúc Bảo kéo bản đó về, sửa Mục 4.3–4.6 của `chuong4.tex` và `chuong5.tex`, rồi mở PR.
  3. Sau khi có kết quả Stage 2 chính thức, Phúc Bảo điền số vào Mục 4.5–4.6 & Chương 5; An Bình điền thông tin máy chạy chính thức, chèn file ảnh H6/H7 vào `figures/` và biên dịch chốt PDF cuối trên Overleaf.
- **Đọc chéo bắt buộc:** An Bình rà lại toàn bộ số liệu ở Chương 4 (Mục 4.3–4.6) và Chương 5 của Phúc Bảo; Phúc Bảo rà lại Chương 1–3 và Mục 4.1–4.2 của An Bình trước khi gửi Thiên Bảo duyệt cuối.

---

## 4. Quy tắc viết bắt buộc (kiểm trước khi nộp PR)

1. **Nguồn số liệu rõ ràng:** Mọi con số phải lấy từ tệp kết quả đã chốt trong repo (ghi rõ tên tệp nguồn trong mô tả PR). Tuyệt đối **không** dùng số từ 36 lượt thăm dò trong `results/stage2_tham_do/` cho bảng chính.
2. **Định vị nghiên cứu đo lường:** Không viết "đề xuất mô hình mới" hay "Trust Weight phát hiện được tài khoản giả". Kết quả âm, kết quả "Chưa phân định" ở B4.5 Nhánh 1 và giới hạn tín hiệu đều trình bày trung thực.
3. **Diễn giải khoảng tin cậy đúng chuẩn:** Khi KTC 95% chứa $0$, viết **"chưa thấy khác biệt rõ"**, không viết "bằng nhau" hay "tương đương". Tránh phủ định hai lần (viết "giảm $0,87$" hoặc "$\Delta = -0,87$", không viết "giảm $-0,87$").
4. **An toàn dữ liệu:** Không đưa nội dung đánh giá gốc, `user_id` hay `user_hash` vào báo cáo hoặc slide.
5. **Đủ 6 hạn chế bắt buộc** (xem `docs/DS300_Khoa_Stage2.md` mục 7 và `report_ds300/chapters/chuong5.tex` Mục 5.3).

---

## 5. Checklist nghiệm thu Bước 4 (trước khi Thiên Bảo duyệt nộp)

- [ ] Biên dịch PDF sạch trên Overleaf (0 lỗi LaTeX, 0 lỗi thiếu `\cite` / `\ref`, không tràn lề bảng hay công thức).
- [ ] Đủ 5 chương, đã xóa sạch mọi khung chờ `[CHỜ KẾT QUẢ...]` và `[máy chạy chính thức: GPU, CPU]`.
- [ ] Mỗi câu hỏi nghiên cứu RQ1–RQ4 có câu trả lời định lượng kèm KTC 95%, nhất quán giữa Chương 1, Chương 4, Chương 5 và bộ 15 slide.
- [ ] Phần thử cơ chế 2m (`mech_random`) tách bảng riêng khỏi danh sách chính 2b, không suy diễn thành hiệu quả chống tài khoản giả thật.
- [ ] Đủ 6 hạn chế bắt buộc, có khai báo lộ tập test sớm (36 lượt thăm dò) và mốc chốt R-CE/T-CE.
- [ ] Đã đọc chéo giữa An Bình và Phúc Bảo; kiểm tra lại từng mục trong `references.bib`.
- [ ] Bộ 15 slide đồng bộ số liệu với báo cáo PDF.
