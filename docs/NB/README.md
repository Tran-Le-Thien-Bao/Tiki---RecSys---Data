# NB — Phần của Trần Nguyễn Nhật Bảo (GV10, RQ4 nhánh gốc)

| Tệp | Nội dung |
|---|---|
| `01_gioi_thieu.md` | NB01: Mục 1 (Giới thiệu, khoảng trống, 4 RQ, đóng góp đo lường) |
| `02_nghien_cuu_lien_quan.md` | NB04: Mục 2 (Nghiên cứu liên quan 5 chủ đề và bảng rà soát 25 khóa trích dẫn) |
| `03_dinh_nghia_danh_gia_rac.md` | NB02: GV10 — định nghĩa đánh giá rác, 3 cờ (`dup_content`, `promo`, `burst`), ví dụ tự tạo |
| `04_khu_nhieu_va_ket_qua_6_4.md` | NB03: R-CE/T-CE (Mục 4 + D2), Bảng **T6a** rút gọn (mức 5%) cho thân bài, phân tích 6.4, giới hạn (Mục 7) và Bảng T6a đầy đủ cho phụ lục (Phần C) |
| `05_bang_thuat_ngu_vi_en.md` | NB05: Bảng thuật ngữ Việt–Anh và ký hiệu chuẩn theo `PC03` |
| `Mitigation_2b.xlsx` | Số liệu Stage 2b chưa làm tròn, công thức Excel tính $C_d$ và $B_d$ (kèm giá trị đệm và ghi chú thang đo), kèm bảng D2 |
| `figures/H5a_chi_phi_loi_ich_2b.pdf`, `.png` | Hình **H5a**: chi phí chất lượng sạch $C_d$ và lợi ích $B_d$ trên `observed` và `bandwagon` (chuẩn 16 cm cho ACL) |
| `references_NB.bib` | Khóa bổ sung `cohen1960coefficient` (20 khóa trong tổng 25 mục ở `report_ds300/references.bib` và 4 khóa ở `docs/AB/references_AB.bib`) |

## Cách tạo

Workbook `Mitigation_2b.xlsx` và hình `H5a` được tạo bằng script Python tạm ngoài repo từ `results/stage2/stage2b_summary.json` và `docs/DS300_D2_Chon_tham_so_denoise.md`, không sửa mã dự án và không huấn luyện lại (tuân thủ Phương án A).

## Còn lại cho Nhật Bảo / Nhóm khi ghép bài

- [ ] Mở `Mitigation_2b.xlsx` trong Excel, kiểm tra các ô công thức (`=AVERAGE(...)`, `=$E$2-E...`, `=G...-G...`) khớp với bảng T6a.
- [ ] Ngày 4: Phản biện chéo phần của Phú Cường (ghép cặp sạch/chèn, chỉ số `@10` và `@20`).
- [ ] Ngày 5: Điều phối `NB05` (dịch bản tiếng Anh, đối chiếu Abstract, số liệu, caption và giới hạn giữa hai bản).
