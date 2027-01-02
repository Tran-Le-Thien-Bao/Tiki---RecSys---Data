# Thư mục bàn giao cá nhân `TB` — Trần Lê Thiên Bảo

**Kế hoạch tham chiếu:** `docs/DS300_Ke_hoach_hoan_thien_ACL.md` (Phương án A — lịch chính: **không sửa hoặc thêm mã nguồn, không huấn luyện lại, không chứa dữ liệu nhãn thô hay thông tin cá nhân**).  
**Phạm vi phụ trách:** `GV03`, `GV06`, `TB01`–`TB07` (bàn giao Ngày 1–3) và chuẩn bị sẵn hồ sơ kiểm tra khoa học `TB08` cho Ngày 4.

---

## 1. Danh mục sản phẩm đã hoàn thành trong `docs/TB/`

| Mã việc / Mã ACL | Tệp bàn giao trong `docs/TB/` | Định dạng | Mục đích & Vị trí ghép vào `report_acl/` |
|---|---|---|---|
| **TB01–TB03** (`GV03`) | `TB01_TB03_bai_toan_va_6_mo_hinh.md` | Markdown độc lập | Bản đầy đủ: 4 RQ đã khóa, phát biểu bài toán phản hồi ngầm, ví dụ người dùng A, diễn giải 6 mô hình, Bảng `T3`, Phụ lục B và tự kiểm 5 câu hỏi phản biện |
| **Mục 4 (6 mô hình)** | `latex/sec4_bai_toan_6_mo_hinh.tex` | LaTeX (2 cột ACL) | Ghép đầu Mục 4 (Phương pháp) |
| **Bảng `T3`** | `latex/tab_T3_mo_hinh.tex` | LaTeX (`table*`) | Bảng `T3`: Sáu mô hình khuyến nghị và vai trò nghiên cứu |
| **Phụ lục `B`** | `latex/app_B_sau_mo_hinh.tex` | LaTeX (Appendix) | Công thức chi tiết và bảng siêu tham số chốt của 6 mô hình |
| **TB04 / Hình `H1`** | `figures/TB_H1_overview_v3_vi.pdf` (`.png`) | Vector PDF & PNG 350 DPI | Hình `H1`: Sơ đồ quy trình nghiên cứu tổng thể (thang xám, không số liệu; có bản tiếng Anh `_en`; mã nguồn `latex/TB_H1_overview_v3_tikz.tex`) |
| **TB05** (`GV06` phương pháp) | `TB05_dong_co_va_cong_thuc_ESAR.md` | Markdown độc lập | Động cơ dữ liệu thưa, vai trò `M0`–`M6`, `random_drop`, `R-CE`/`T-CE`, công thức `ESAR V2` và Phụ lục E |
| **Mục 4 (ESAR V2)** | `latex/sec4_giam_nhe_esar.tex` | LaTeX (2 cột ACL) | Ghép cuối Mục 4 (Phương pháp) |
| **Phụ lục `E`** | `latex/app_E_cong_thuc_esar.tex` | LaTeX (Appendix) | Dẫn xuất đại số `M3`–`M6` và bảng thông số khớp ngân sách $B_4, \beta, c_0$ thực tế |
| **TB06 / Hình `H3`** | `figures/TB_H3_trong_so_v3_vi.pdf` (`.png`) | Vector PDF & PNG 350 DPI | Hình `H3`: Đường trọng số công thức `Trust`, `ESAR V1`, `ESAR V2` cho cờ `promo` và `burst` (bản tiếng Anh `_en`; mã vẽ `latex/TB_H3_ve_hinh.py`) |
| **TB06 / Workbook** | `ESAR_Illustration.xlsx` | Excel (`.xlsx`) | Công thức Excel sống 100% + 2 biểu đồ Excel gốc tại 8 mốc $n_u \in \{1,2,3,5,10,20,50,100\}$ và lưới $1\dots 100$ |
| **Khối chèn `H1`, `H3`** | `latex/fig_H1_H3_v3.tex` | LaTeX (`figure*`) | Môi trường `\begin{figure*}` kèm caption đầy đủ điều kiện & quần thể cho `H1` và `H3` |
| **TB07** (`GV06` kết quả) | `TB07_ket_qua_ESAR_V2_B45_va_2m.md` | Markdown độc lập | Đối chiếu `12/12` ô B4.5 Nhánh 2 (Hướng A) với `0/9` đối sánh vượt trội ở Stage 2m, giải thích cơ chế & hạn chế |
| **Mục `6.5` (ESAR V2)** | `latex/sec6_5_esar_v2.tex` | LaTeX (2 cột ACL) | Ghép vào Mục 6.5 (Kết quả `ESAR V2`) |
| **Bảng `T6b`** | `latex/tab_T6b_esar_2m.tex` | LaTeX (`table*`) | Bảng `T6b`: Chi phí, lợi ích và 9 đối sánh ghép cặp trực tiếp của `M4` ở Stage 2m |
| **Mục `7` (phần `TB`)** | `latex/sec7_han_che_TB.tex` | LaTeX (2 cột ACL) | Đóng góp phần giới hạn của `TB` cho Mục 7 (Thảo luận và hạn chế) |
| ** BibTeX keys** | `citation_keys_TB.md` | Markdown | Danh sách 19 khóa trích dẫn đã đối chiếu khớp 100% với `report_ds300/references.bib` |
| **TB08 (chuẩn bị Ngày 4)** | `Evidence_Mapping.xlsx` | Excel (`.xlsx`) | Truy vết 26 bằng chứng định lượng cốt lõi (`E01`–`E26`, số chưa làm tròn từ JSON gốc) + bảng ánh xạ mã cũ $\leftrightarrow$ ACL |
| **TB08 (chuẩn bị Ngày 4)** | `DS300_Giai_trinh_phan_bien.md` | Markdown | Câu trả lời ngắn + bằng chứng định lượng cho toàn bộ `GV01`–`GV10` (chờ điền số trang PDF ở Ngày 4) |
| **TB08 (chuẩn bị Ngày 4)** | `TB08_abstract_va_ket_luan_nhap.md` & `latex/sec0_abstract_sec8_ket_luan_nhap.tex` | Markdown & LaTeX | Bản nháp Tiêu đề, Abstract ($197 \le 200$ từ, giải thích rõ *đánh giá rác* & *độ lệch đánh giá*) và Mục 8 Kết luận |

### Bản rút gọn cho thân bài 9 trang (`latex/rut_gon/`)

Bộ đầy đủ trong `latex/` chiếm khoảng 4,5 trang hai cột (tính cả `H1`, `H3`, Abstract và Kết luận), bộ rút gọn còn dưới 3 trang (ước lượng trên khung A4 hai cột 11pt, chưa phải template ACL). Khi ghép bài:

- Dùng bộ `rut_gon/` cho thân bài. Hai bộ trùng nhãn nên chỉ chọn một bộ. Tên tệp giống nhau.
- Đặt `tab_T3_mo_hinh.tex` và `tab_T6b_esar_2m.tex` vào thư mục `tables/`, hình vào `figures/`. Bảng `T6b` rút gọn cần gói `multirow`.
- `rut_gon/app_G_T6b_phan_A.tex` (Phần A của `T6b`) đặt ở phụ lục và bắt buộc có, vì Mục 6.5 trỏ tới bảng này.
- Abstract, Kết luận, Phụ lục B và E dùng bản trong `latex/`.

---

## 2. Bảng theo dõi tiến độ riêng của Thiên Bảo (theo chuẩn Mục 14)

**Quy ước:** ⬜ Chưa thực hiện · 🟨 Đang thực hiện · 🟦 Chờ kiểm tra · 🟩 Hoàn thành · 🟥 Có vướng mắc.

| Thành viên | Mã việc | Nhiệm vụ | Hạn kế hoạch | Trạng thái | Sản phẩm / ghi chú |
|---|---|---|---|---|---|
| Thiên Bảo | `TB01–03` | Câu hỏi, bài toán và sáu mô hình | Ngày 1 | 🟦 | `docs/TB/TB01_TB03_bai_toan_va_6_mo_hinh.md`, `docs/TB/latex/sec4_bai_toan_6_mo_hinh.tex`, `docs/TB/latex/tab_T3_mo_hinh.tex`, `docs/TB/latex/app_B_sau_mo_hinh.tex` |
| Thiên Bảo | `TB04–06` | Sơ đồ `H1` và trọng số `ESAR` (`H3`, Excel) | Ngày 2 | 🟦 | `docs/TB/figures/TB_H1_overview_v3_vi.pdf`, `docs/TB/figures/TB_H3_trong_so_v3_vi.pdf`, `docs/TB/ESAR_Illustration.xlsx`, `docs/TB/latex/sec4_giam_nhe_esar.tex`, `docs/TB/latex/app_E_cong_thuc_esar.tex` |
| Thiên Bảo | `TB07` | Chẩn đoán B4.5 và kết quả Stage 2m (`T6b`) | Ngày 3 | 🟦 | `docs/TB/TB07_ket_qua_ESAR_V2_B45_va_2m.md`, `docs/TB/latex/sec6_5_esar_v2.tex`, `docs/TB/latex/tab_T6b_esar_2m.tex`, `docs/TB/latex/sec7_han_che_TB.tex` |
| Thiên Bảo | `TB08` | Duyệt khoa học, truy vết và giải trình | Ngày 4 | 🟨 | Đã dựng sẵn `docs/TB/Evidence_Mapping.xlsx` (`E01`–`E26`), `docs/TB/DS300_Giai_trinh_phan_bien.md` (`GV01`–`GV10`) và bản nháp Abstract + Kết luận; chờ ghép PDF Ngày 4 để điền số trang cuối và duyệt chéo phần Nhật Bảo |
