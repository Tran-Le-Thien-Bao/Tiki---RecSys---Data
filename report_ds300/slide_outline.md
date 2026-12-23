# Dàn ý Slide báo cáo đồ án DS300 (15 slide)

**Đề tài:** Đánh giá độ bền vững của hệ khuyến nghị trước đánh giá rác và độ lệch đánh giá trên dữ liệu Tiki  
**Môn học:** Hệ khuyến nghị (DS300) — Nhóm 12 — GVHD: ThS. Huỳnh Văn Tín  
**Bảng màu đề xuất:** Navy `#14213D` (tiêu đề), Teal `#0F7C8C` (nhấn), Cam `#F2A65A` (cảnh báo/điểm nổi bật), nền sáng tối giản, font Segoe UI.

---

## Slide 1 — Trang bìa
- Tên đề tài (tiếng Việt), môn học DS300, khoa KHKT Thông tin — ĐH CNTT (UIT).
- Giảng viên hướng dẫn: ThS. Huỳnh Văn Tín.
- Danh sách 5 thành viên Nhóm 12 + MSSV.
- Thời gian báo cáo: 12/2026.

## Slide 2 — Bối cảnh và động lực nghiên cứu
- Đánh giá rác (spam/seeding) và thiên lệch đánh giá phổ biến trên sàn thương mại điện tử, đặc biệt trên dữ liệu rất thưa như Tiki (88,0% 5 sao, 75,7% người dùng 1 tương tác, mật độ 0,02%).
- Các nghiên cứu trước thường mắc 2 điểm yếu: rò rỉ thời gian khi chia tập/lọc $k$-core và thiếu tách bạch giữa chi phí trên dữ liệu sạch với lợi ích phòng thủ.
- Định vị rõ: **Nghiên cứu đo lường có kiểm soát** (không đề xuất mô hình mới; công bố trung thực cả kết quả âm và hạn chế).

## Slide 3 — Mục tiêu và 4 câu hỏi nghiên cứu (RQ1–RQ4)
- **RQ1 (Chất lượng chung & thứ hạng mô hình):** Tấn công đẩy hạng có làm giảm NDCG@$K$ (nhóm *warm*) và xáo trộn thứ hạng giữa 6 mô hình (Kendall's $\tau$) không?
- **RQ2 (Tác động đẩy hạng mục tiêu — câu hỏi lõi):** Mức đẩy sản phẩm mục tiêu vào Top-$K$ (`macro_hit@10`, `hit@10`) và độ dịch chuyển điểm dự đoán (*prediction shift*) theo kiểu tấn công, mức chèn ($1\%, 3\%, 5\%$) và nhóm mục tiêu (`unpopular` vs `mid`).
- **RQ3 (Tương tác đáng ngờ sẵn có):** Lọc cứng đánh giá bị gắn cờ trên dữ liệu sạch có làm thay đổi đáng kể Top-10 (Jaccard@10) và $\Delta$NDCG@10 không?
- **RQ4 (Đánh đổi chi phí — lợi ích trên MF-BCE):** So sánh chi phí $C_d$ và lợi ích $B_d$ của 6 biện pháp chính (M1, `random_drop`, M2, M3, R-CE, T-CE) và phần thử cơ chế 2m (M4 vs M3, M5, M6).

## Slide 4 — Dữ liệu Tiki và giao thức chia theo thời gian
- Quy mô tập dữ liệu gốc (`353.035` đánh giá, `347.901` cặp, `227.557` người dùng, `7.360` sản phẩm).
- Hình `h1_phan_bo_sao.png` và `h3_theo_thoi_gian.png`: phân bố điểm sao lệch mạnh về 5 sao và dòng thời gian chia `train / val / test` theo mốc $t_{\text{val}}, t_{\text{test}}$.
- Bảng so sánh $k$-core + Hình `h4_kcore_warm.png`: lọc 5-core làm mất lực thống kê (`test_warm` $< 500$).

## Slide 5 — Thiết kế mô hình, tấn công và biện pháp giảm nhẹ (300 lượt khóa)
- **6 mô hình:** Popular, ItemKNN, ALS, BPR, MF-BCE, LightFM (có đặc trưng sản phẩm).
- **4 kiểu tấn công:** `random`, `average`, `bandwagon`, `observed`; 20 mục tiêu/seed (10 `unpopular` + 10 `mid`), 3 seed.
- **Danh sách chính (228 lượt):** 2a (`90`) + 2b (`126`, 6 biện pháp M1, `random_drop`, M2, M3, R-CE, T-CE trên `observed`, `bandwagon`) + M0 bổ sung (`12`).
- **Phần thử cơ chế 2m (72 lượt, tách riêng):** MF-BCE trên `mech_random` (3 mức $\times$ 7 biện pháp M0–M6 + 9 lượt sạch M4–M6; tham số khóa $\alpha=1, \tau=5, \kappa=40$, M5/M6 khớp ngân sách).
- Nguyên tắc chống rò rỉ: mọi cờ huấn luyện tính chặt trong cửa sổ `created_at < t_val` (`train_window`); loại lịch sử theo tập train gốc.

## Slide 6 — Kết quả Giai đoạn 1, chọn tham số D2 và cấu hình chạy chính thức
- Bảng chọn 144 lượt Giai đoạn 1: loại `all_5core` (338) và `pos45_5core` (324); chọn **`all_0core`** (trung vị `rel_halfwidth` = `0,1072`, `3.329` người ấm trên test).
- Hiệu năng nền `all_0core` (val): ItemKNN `0,0247` > BPR `0,0187` > ALS `0,0177` > MF-BCE `0,0175` > LightFM `0,0169` > Popular `0,0024`.
- Chọn tham số khử nhiễu sạch D2 (val, GPU Colab T4): R-CE $\beta = 0,5$ (NDCG@10 `0,01600`, Recall@10 `0,02669`), T-CE `drop_rate = 0,1` (`0,01496`, `0,02630`).
- Thiết bị khóa cho 300 lượt chính thức (mã `f64702b`): **[máy chạy chính thức: GPU, CPU]** (`bpr`/`mf_bce` trên GPU, 4 mô hình còn lại trên CPU; mỗi nhóm chạy trọn trên một máy). Cấu hình RTX 3050 Laptop / i5-12450HX chỉ dùng cho lượt kiểm 36 cấu hình trên validation.

## Slide 7 — Kiểm định nhãn thủ công (B1) và kiểm toán thời gian (E1)
- Độ đồng thuận chéo: `63/68` (`92,6%`), Cohen's $\kappa = 0,626 > 0,60$.
- Độ chính xác cờ thấp: `dup_content` `0/100 (0,000)`, `promo` `13/100 (0,130)`, `burst` `1/30 (0,033)` (70/100 không có văn bản; Wilson 95% CI `[0,6%; 16,7%]`).
- Kiểm toán thời gian E1: `64/230` nhãn (`27,83%`) nằm từ $t_{\text{val}}$ trở đi (nhãn hợp lệ trước $t_{\text{val}}$: `66 / 79 / 21`) → giữ nguyên $\lambda$ đã khóa, công bố minh bạch trong hạn chế.

## Slide 8 — Thí nghiệm thăm dò RQ3 (Pilot trên dữ liệu sạch)
- Hình `h5_pilot.png` + bảng rút gọn `all_0core` (6.447 người ấm):
  - Popular: $\Delta\text{NDCG@10} = -0,87\;[-1,26; -0,50]\times 10^{-3}$, Jaccard `0,826` (giữ `9,04/10` SP).
  - ItemKNN: $\Delta\text{NDCG@10} = -0,82\;[-1,51; -0,23]\times 10^{-3}$, Jaccard `0,892` (giữ `9,34/10` SP; khi loại 25 người mất sạch lịch sử vẫn có $\Delta = -0,75\;[-1,45; -0,12]\times 10^{-3}$).
  - ALS: KTC chứa 0 (*chưa thấy khác biệt rõ*); Jaccard thấp chủ yếu do nhiễu seed (`0,362`).
- Quyết định: giữ RQ3 và kiểm chứng kèm `random_drop` ở Giai đoạn 2b (lưu ý pilot tính cờ toàn kỳ).

## Slide 9 — Phép kiểm tra tín hiệu B4.5: Nhánh 1 (gốc) và Nhánh 2 (cơ chế)
- **Nhánh 1 (36 ô gốc):** 36/36 qua Cổng 0 (`0` cặp thiếu cờ; 12 ô seed 0 đạt `142.800/142.800` review giả `< t_val`, $U = 0$).
  - $F = J = 0$ (`dup_content` bắt 100% `observed` nhưng $\lambda_{\text{dup}} = 0$), $S = 1$, $R = 0,000600$, $D = 0,0433$ (phần phạt M4 chia khác M6).
  - Độ nhạy: `×0,5` và `×1` → **B**; `×2` → **C** ($F, J, R < 2b = 0,00066$) → Kết luận chung **Chưa phân định (Hoãn)**; ngoại lệ duyệt chạy **phạm vi chung của B và C** (phân tích chi phí người gốc là thăm dò).
  - M3 đạt 5/5 điều kiện giữ trên train sạch (`5.726` cặp M3 khác M2, $\eta_{\text{sparse}} = 0,5833$, $H_{32} = 247$).
- **Nhánh 2 (`mechanism_n2`, 12 ô seed 0):** Hướng **A** ổn định 12/12 ô ($F \approx 0,0815\text{--}0,0819$, $D \approx 0,0446\text{--}0,0498$, 100% cặp mục tiêu có M4 khác M6) → mở phần 2m (`mech_random`). *Lưu ý:* 4 kiểu nền cho cùng số (không phải 4 bằng chứng độc lập) và hồ sơ được dựng sẵn nên chỉ kiểm cơ chế.

## Slide 10 — Kết quả Giai đoạn 2a: Chất lượng chung & thứ hạng mô hình (RQ1)
- `[CHỜ KẾT QUẢ STAGE 2a CHÍNH THỨC — KHÔNG DÙNG 36 LƯỢT THĂM DÒ]`
- Bảng rút gọn từ T1 và T4: NDCG@10 (nhóm *warm*) sạch vs có tấn công 5% và tương quan hạng mô hình Kendall's $\tau$ trên 6 mô hình. *(Bỏ `Jaccard@10` khỏi T4 vì mã khóa `f64702b` không lưu Top-10 từng user; chỉ báo cáo ở Pilot RQ3.)*
- Tóm tắt câu trả lời RQ1.

## Slide 11 — Kết quả Giai đoạn 2a: Tác động đẩy hạng sản phẩm mục tiêu (RQ2)
- `[CHỜ KẾT QUẢ STAGE 2a CHÍNH THỨC]`
- Chèn **Hình H6** (so sánh $\Delta\text{Macro Hit@10}$ kèm KTC 95% của 6 mô hình và 4 kiểu tấn công ở mức chèn 5%).
- Tóm tắt từ T2 (4 kiểu `random`, `average`, `bandwagon`, `observed` & *prediction shift*), T3 (`unpopular` vs `mid`), T5 (đường cong $1\%, 3\%, 5\%$ của M0).

## Slide 12 — Kết quả Giai đoạn 2b: Đánh đổi chi phí và lợi ích (RQ4 — danh sách chính)
- `[CHỜ KẾT QUẢ STAGE 2b CHÍNH THỨC]`
- Chèn **Hình H7** (`h7_chi_phi_loi_ich.png` — trục ngang chi phí $C_d$, trục dọc lợi ích $B_d$, thanh KTC 95%).
- Bảng rút gọn 6 biện pháp trên MF-BCE (`filter`, `random_drop`, `trust`, `esar_v1`, `rce`, `tce`) + đối sánh `filter` vs `random_drop`, `esar_v1` vs `trust`, và bảng thăm dò nhóm `1–2` tương tác.

## Slide 13 — Kết quả phần thử cơ chế 2m trên `mech_random` (tách riêng)
- `[CHỜ KẾT QUẢ PHẦN 2m CHÍNH THỨC]`
- Bảng rút gọn T7 (M0–M6 trên `mech_random` $1\%, 3\%, 5\%$) và 3 đối sánh chính khóa trước: **M4 vs M3**, **M4 vs M5**, **M4 vs M6**.
- Áp quy tắc kết luận khóa trước: chỉ viết "M4 tốt hơn" khi KTC 95% chênh lợi ích không chứa 0 và chi phí không cao hơn rõ. Nhắc rõ phạm vi kiểm chứng cơ chế.

## Slide 14 — Sáu hạn chế bắt buộc và tính minh bạch khoa học
1. Lộ tập test sớm ngày 22/12 (36 lượt thăm dò `git_commit = "unknown"` — đã cách ly); `RCE_PARAMS`/`TCE_PARAMS` chốt sau mốc đó (`0f28ade`, chỉ dùng số validation).
2. B4.5 Nhánh 1 đổi từ B (`×0,5`, `×1`) sang C (`×2`) → kết luận chung Hoãn; ngoại lệ chạy phạm vi chung B/C, phân tích chi phí người gốc là thăm dò.
3. `64/230` nhãn B1 (`27,83%`) nằm từ $t_{\text{val}}$ trở đi; `burst` chỉ `30/100` gán nhãn được.
4. Trust Weight không chạm hồ sơ giả gốc ($F = J = 0$) → không khẳng định ``phát hiện tài khoản giả''; phần 2m dùng hồ sơ dựng sẵn chỉ nói về cơ chế.
5. Giới hạn 3 seed, 20 mục tiêu/seed, 1 nền tảng (Tiki), tấn công mô phỏng, thiết bị khác nhau giữa hai nhóm mô hình.
6. Danh sách chính 2b không có đối chứng đồng ngân sách cho M3 vs M2; M5 chỉ chạy ở phần 2m trên `mech_random`, không dùng để kết luận cho danh sách chính. Không hiệu chỉnh đa so sánh (nhóm `1–2` tương tác là thăm dò); $c_{ui}$ trong M4/M6 là mức hỗ trợ theo quy tắc, không phải xác suất hiệu chỉnh.

## Slide 15 — Kết luận và hướng phát triển
- Tổng kết ngắn câu trả lời RQ1–RQ4 (đồng bộ sau khi điền số Stage 2).
- Đóng góp phương pháp luận: pipeline đo lường có kiểm soát chống rò rỉ thời gian, kiểm toán tiền thực nghiệm B4.5 hai nhánh và khung công cụ kiểm toán/tổng hợp sẵn sàng cho 300 lượt khóa (chưa chạy test chính thức).
- Hướng phát triển: bộ nhãn sạch theo thời gian, đặc trưng đồ thị đồng đánh giá + mô hình ngôn ngữ tiếng Việt, mở rộng sang GNN/Sequential RecSys.
- Lời cảm ơn và hỏi đáp (Q&A).
