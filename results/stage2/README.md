# DS300 · Kết quả Giai đoạn 2

Đợt chạy ngày 24/12/2026 dùng `all_0core`, tập `test`, seed 0, 1, 2 và mã huấn luyện `f64702be47a78904669279d9865187b28a1b2c16`. [Biên bản kiểm toán](../stage2_audit.md) và [JSON kiểm toán](../stage2_audit.json) ghi nhận 300 lượt đạt, 0 lỗi, 0 lượt thừa và 3.329 người dùng đánh giá mỗi lượt. Mã công cụ khi kiểm toán lại là `117dd51`.

## Tra cứu số liệu

| Vị trí trong báo cáo | Bảng và hình | Nguồn số chưa làm tròn |
|---|---|---|
| 4.5, T1–T5 | [2a](stage2a_tables.md) · [H6](h6_hit_ratio.png) | [stage2a_summary.json](stage2a_summary.json) và các tệp theo lượt cho K = 20 |
| 4.6, T6 | [2b](stage2b_tables.md) · [H7](h7_chi_phi_loi_ich.png) | [stage2b_summary.json](stage2b_summary.json), mục `clean_cost`, `direct_clean_comparisons` và `main` |
| 4.6, T6a | [Nhóm lịch sử](stage2b_subgroup.md) | [stage2b_subgroup.json](stage2b_subgroup.json) |
| 4.6, T7 | [2m](stage2m_tables.md) | [stage2m_summary.json](stage2m_summary.json), mục `clean_cost` và `mechanism` |

Mỗi thư mục lượt chạy chứa `summary.json` gốc. Trường `config` xác định mô hình, biện pháp, kiểu chèn, mức chèn và seed. `metrics` chứa các chỉ số tổng hợp. `per_target_hits` cho biết số lượt trúng và mẫu số theo sản phẩm. Kiểm tra `git_commit` và `config.eval_split` trước khi ghép dữ liệu. Các tệp tinh chỉnh, đo thời gian trên validation và 36 lượt trong [stage2_tham_do](../stage2_tham_do/) nằm ngoài bộ 300.

Để đối chiếu với Chương 4, dùng `T3_target_groups` cho T3, `T3_delta_ndcg10` cùng `T4_kendall_tau` cho T4 và `T5_m0_curve` cho T5. Hầu hết bảng nhân 1.000, riêng T7b nhân 1.000.000. Hình, hệ số Kendall và độ dịch điểm giữ thang gốc. Dùng cận khoảng tin cậy trong JSON để xét dấu vì các bảng Markdown có thể làm tròn số nhỏ thành 0.

## Phạm vi và cách tính lại

| Nhóm lượt duy nhất | Số lượt |
|---|---:|
| Sáu mô hình, sạch và bốn kiểu chèn 5% | 90 |
| Sáu biện pháp của 2b | 126 |
| M0 bổ sung ở 1% và 3% | 12 |
| Cơ chế 2m, 63 lượt chèn và 9 lượt sạch bổ sung | 72 |
| **Tổng** | **300** |

Các báo cáo 2a, 2b và 2m lần lượt đọc 102, 147 và 84 lượt vì dùng lại một số lượt đối chứng. Thí nghiệm 2m được báo cáo riêng. Các so sánh trực tiếp lấy vế trái trừ vế phải trong cùng điều kiện. Chi phí dương là mất NDCG@10 sạch, lợi ích dương là giảm mức đẩy hạng so với M0.

Để kiểm toán và tính lại khoảng tin cậy ghép cặp, dùng gói riêng của nhóm theo [mục 8 hướng dẫn](../../docs/DS300_Huong_dan_chay_300_luot.md#8-lệnh-kiểm-toán-và-tổng-hợp-sau-khi-nhận-đủ-300-lượt). Có thể trỏ `--root` đến thư mục giải nén riêng chứa `stage2/`. Phân tích nhóm còn dùng `data/splits/all_0core/train.parquet`. Các tệp tổng hợp trong Git đủ để đối chiếu trung bình, nhưng thiếu dữ liệu từng người để chạy lại toàn bộ kiểm toán và bootstrap. Giữ ZIP, Parquet và nhật ký máy ở kênh riêng của nhóm.

SHA-256 của `stage2_ket_qua_300_luot.zip` là `8b56237e32959690365ad4089cbaf5ca4bc4bc3dbbfcce191b924c7ba52d5cff`.
