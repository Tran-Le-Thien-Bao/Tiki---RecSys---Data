# PC — Phần của Nguyễn Trần Phú Cường (GV01–GV02, RQ1–RQ2)

| Tệp | Nội dung |
|---|---|
| `01_kich_ban_chen_va_thiet_lap.md` | PC02–PC03: Kịch bản chèn (Mục 4), Thiết lập thực nghiệm (Mục 5), lý do chọn Top-10 (GV01), định nghĩa 9 thước đo và quy ước dấu |
| `02_ket_qua_6_1_6_2_va_6_6.md` | PC04–PC06: Mục 6.1 (RQ1, Bảng T4, Kendall's $\tau$), Mục 6.2 (RQ2, Bảng T5, Prediction Shift, phân tầng, đường cong MF-BCE), Mục 6.6 (độ nhạy Top-$K$, $P_{\mathrm{increase}}@K$), giới hạn Mục 7 và giải trình ngắn GV01–GV02 |
| `03_phu_luc_D_G_H.md` | Phụ lục D (thiết kế chèn & cờ giả), Phụ lục G (chi tiết Stage 2a theo seed, 24 KTC, phân tầng, đường cong MF-BCE), Phụ lục H (độ nhạy $K=10$ vs $K=20$ và $P_{\mathrm{increase}}@K$) |
| `TopK_Analysis.xlsx` | Tổng hợp toàn bộ 300 lượt Stage 2 chưa làm tròn, kiểm toán 10/10 tiêu chí, Bảng T4 (`@10` vs `@20`) và độ nhạy tấn công theo $K$ dùng công thức Excel (đã tính đệm và kiểm tra 0 lỗi) |
| `Attack_Analysis.xlsx` | 102 lượt Stage 2a ghép cặp chênh lệch, Bảng T5, Kendall's $\tau$, đường cong MF-BCE, 1.680 cặp mục tiêu ghép đôi tính $P_{\mathrm{increase}}@10$/$@20$ và 6.000 dòng `per_target_hits` gốc (0 lỗi công thức) |
| `figures/H4_heatmap_thao_tung.pdf`, `.png` | Hình **H4**: Heatmap $\Delta\mathrm{MacroHit}@10$ (điểm %) và $P_{\mathrm{increase}}@10$ trên 6 mô hình $\times$ 4 kiểu chèn mức 5% (chuẩn ACL 2 cột) |
| `figures/H5b_do_nhay_topK.pdf`, `.png` | Hình **H5b**: Độ nhạy chất lượng sạch (`NDCG`/`Recall` `@10` vs `@20`) và mức đẩy hạng $\Delta\mathrm{MacroHit}@10 \to @20$ (chuẩn ACL 2 cột) |

## Khóa trích dẫn đã dùng

Toàn bộ khóa trích dẫn đều đã có sẵn và đã được đối soát DOI/URL trong `report_ds300/references.bib` (không cần tạo tệp `.bib` mới):
- Đánh giá Top-$K$: `deshpande2004item`, `ferraridacrema2019progress`, `sun2023fresh`, `tamm2021quality`.
- Thao túng hệ khuyến nghị (shilling): `lam2004shilling`, `burke2015robust`, `shrestha2021empirical`.

## Cách tạo và kiểm toán

Hai workbook và hai hình được tạo bằng script Python tạm ngoài repository từ 300 tệp `results/stage2/*/summary.json` và `results/stage2/stage2a_summary.json`, không sửa mã nguồn dự án và không huấn luyện lại (tuân thủ Phương án A). Các công thức Excel (`AVERAGEIFS`, `COUNTIFS`, `SUMIFS`, `RANK`, `IF`) đã được mở kiểm tra và lưu giá trị đệm trực tiếp bằng Microsoft Excel:
- `TopK_Analysis.xlsx`: 4 trang tính, 10/10 tiêu chí kiểm toán đạt (`300` lượt, commit `f64702b*`, `test`, `all_0core`, `3.329` người *warm*), **0 lỗi công thức**.
- `Attack_Analysis.xlsx`: 5 trang tính, `1.680/1.680` cặp mục tiêu Stage 2a khớp hoàn toàn (`0` lỗi ghép, `0` lệch `denom`), `6.000` dòng mục tiêu gốc, **0 lỗi công thức**.
- Đối chiếu khớp chính xác với toàn bộ mốc trong kế hoạch (`PC04` sạch, `PC05` ALS/ItemKNN Bandwagon 5%, `PC06` `P_increase` 60/60 và 56/60–58/60, sai khác tối đa so với `stage2a_summary.json` là $2{,}44 \times 10^{-18}$).

## Còn lại cho Phú Cường (Ngày 4–5)

- [ ] Mở nhanh `TopK_Analysis.xlsx` và `Attack_Analysis.xlsx` trong Excel để rà trực quan trước khi tạo PR.
- [ ] Ngày 4: Phản biện chéo phần của Thiên Bảo (Mục 8: mô hình, ESAR, phân biệt tín hiệu và xếp hạng) và tiếp nhận góp ý từ Nhật Bảo.
- [ ] Ngày 5: Dịch phần `PC` sang bản tiếng Anh (GV12) theo bảng thuật ngữ `docs/NB/05_bang_thuat_ngu_vi_en.md` sau khi bản tiếng Việt đã khóa.
- [ ] Ký mục 8 và điền lý do chọn `observed` 5% ở mục 1 của `docs/DS300_Khoa_Stage2.md` (nếu nhóm yêu cầu cập nhật riêng).
