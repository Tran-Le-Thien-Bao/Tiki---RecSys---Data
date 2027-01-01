# Bảng thuật ngữ Việt–Anh và ký hiệu chuẩn (NB05)

> **Phụ trách:** Trần Nguyễn Nhật Bảo (`NB`) · **Mục đích:** Chuẩn hóa thuật ngữ khi cả nhóm dịch bản tiếng Anh vào Ngày 5 (GV12), đối chiếu từ báo cáo cũ và quy ước ký hiệu tại `PC03`.

## 1. Thuật ngữ chung và dữ liệu

| Tiếng Việt | Tiếng Anh chuẩn ACL | Ký hiệu / Ghi chú |
|---|---|---|
| Hệ khuyến nghị | Recommender system (RecSys) | — |
| Phản hồi ngầm | Implicit feedback | $r_{ui} \in \{0, 1\}$ |
| Độ thưa dữ liệu | Data sparsity | $\mathrm{Sparsity} = 1 - \mathrm{Density}$ |
| Độ lệch đánh giá / Lệch phân bố sao | Rating skew / Rating distribution bias | Phân biệt rõ với selection bias / MNAR |
| Thiên lệch chọn mẫu | Selection bias | — |
| Thiếu dữ liệu không ngẫu nhiên | Missing Not At Random (MNAR) | — |
| Chia theo mốc thời gian toàn cục | Global temporal split | $t_{\text{val}}$, $t_{\text{test}}$ |
| Lọc $k$-core | $k$-core filtering | Chỉ áp dụng trên `train` |
| Người dùng warm / cold | Warm / cold users | Đánh giá Stage 2 trên nhóm *warm* |

## 2. Đánh giá rác, gán nhãn và thao túng

| Tiếng Việt | Tiếng Anh chuẩn ACL | Ký hiệu / Ghi chú |
|---|---|---|
| Đánh giá rác | Spam review | Phân biệt với *suspicious review* |
| Đánh giá đáng ngờ | Suspicious review | Bị gắn ít nhất một cờ tự động |
| Đánh giá được gán nhãn rác | Human-labeled spam review | Nhãn `1` từ kiểm toán thủ công |
| Tương tác giả mô phỏng | Simulated fake interactions | Hồ sơ giả có `user_id < 0` |
| Thao túng hệ khuyến nghị | Shilling attack / Data poisoning | — |
| Bộ gắn cờ ba dấu hiệu | Three-rule flagging heuristics | `dup_content`, `promo`, `burst` |
| Độ đồng thuận giữa người gán | Inter-annotator agreement | Cohen's Kappa ($\kappa$) |
| Mức hỗ trợ nhãn / Tỷ lệ chính xác cờ | Flag precision / Label support | $\lambda_k$, $m_k$ |
| Sản phẩm mục tiêu / sản phẩm đệm | Target item / filler item | 20 mục tiêu (10 unpopular, 10 mid) |
| Kiểu chèn / Mức chèn | Attack strategy / Attack budget | `random`, `average`, `bandwagon`, `observed`; 1%, 3%, 5% |

## 3. Thước đo đánh giá và giảm nhẹ

| Tiếng Việt | Tiếng Anh chuẩn ACL | Ký hiệu / Ghi chú |
|---|---|---|
| Chất lượng xếp hạng Top-$K$ | Top-$K$ ranking quality | $\mathrm{NDCG}@K$, $\mathrm{Recall}@K$ |
| Tỷ lệ trúng mục tiêu (cấp người dùng) | Target Hit@$K$ | $\mathrm{Hit}@K$ |
| Tỷ lệ trúng mục tiêu trung bình | Macro Target Hit@$K$ | $\mathrm{MacroHit}@K$ |
| Dịch chuyển điểm dự đoán | Prediction Shift | $\Delta \hat{y}$ |
| Hệ số tương quan hạng Kendall | Kendall's $\tau$ | Độ ổn định thứ hạng 6 mô hình |
| Tỷ lệ cặp mục tiêu tăng tỷ lệ trúng | Share of target-seed pairs with increased hit | $P_{\mathrm{increase}}@K$ |
| Chi phí chất lượng sạch | Clean-quality cost | $C_d = \mathrm{NDCG}@10_{\text{clean}}(M_0) - \mathrm{NDCG}@10_{\text{clean}}(d)$ ($C_d > 0$: giảm chất lượng sạch so với $M_0$) |
| Chênh lệch chất lượng khi chèn (so với $M_0$, Stage 2b) | Attack-condition NDCG difference (vs. $M_0$) | $\Delta\mathrm{NDCG}@10_{\text{attack}}(d) = \mathrm{NDCG}@10_{\text{attack}}(d) - \mathrm{NDCG}@10_{\text{attack}}(M_0)$ (đối chứng với $M_0$ cùng điều kiện chèn, phân biệt với $\Delta\mathrm{NDCG}@K = \mathrm{chèn} - \mathrm{sạch}$ ở Stage 2a) |
| Mức tăng đẩy hạng khi chèn | Attack lift | $L_d = \mathrm{MacroHit}@10_{\text{attack}}(d) - \mathrm{MacroHit}@10_{\text{clean}}(d)$ (hiệu có dấu trên $[-1, 1]$; $\times 100$ đổi sang điểm %) |
| Lợi ích giảm đẩy hạng | Mitigation benefit | $B_d = L_0 - L_d$ (hiệu có dấu trên $[-2, 2]$; $B_d > 0$: giảm mức đẩy hạng so với $M_0$; $\times 100$ đổi sang điểm %) |
| Khoảng tin cậy 95% | 95% Confidence Interval (CI) | Paired bootstrap (1.000 resamples) |
| Chưa phân định được tác động | Indistinguishable from zero | Khi KTC 95% chứa 0 |
| Lọc cứng | Hard filtering (`Filter`) | $M_1$ |
| Loại ngẫu nhiên cùng số cặp | Matched random drop | `random_drop` |
| Giảm trọng số tin cậy | Trust weighting (`Trust`) | $M_2$ |
| Khử nhiễu hàm mất mát | Loss-based denoising | `R-CE` (Reweighted CE), `T-CE` (Truncated CE) |
| Giảm trọng số thích ứng theo lịch sử | History- and support-aware reweighting | `ESAR V1` ($M_3$), `ESAR V2` ($M_4$) |
