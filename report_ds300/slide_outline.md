# Dàn ý Slide báo cáo đồ án DS300 (15 slide)

**Đề tài:** Đánh giá độ bền vững của hệ khuyến nghị trước đánh giá rác và độ lệch đánh giá trên dữ liệu Tiki  
**Môn học:** Hệ khuyến nghị (DS300) — Nhóm 12 — GVHD: ThS. Huỳnh Văn Tín  
**Bảng màu đề xuất:** Navy `#14213D` (tiêu đề), Teal `#0F7C8C` (nhấn), Cam `#F2A65A` (cảnh báo/điểm nổi bật), nền sáng tối giản, font Segoe UI.  
**Cập nhật:** 24/12/2026, theo kết quả chính thức 300 lượt (mã `f64702b`, kiểm toán 300/300 ĐẠT). Nguồn số: `results/stage2/stage2a_summary.json`, `stage2b_summary.json`, `stage2m_summary.json`. Số trong ngoặc vuông là khoảng tin cậy (KTC) 95%.  
**Quy tắc viết:** KTC chứa 0 thì ghi "chưa thấy khác biệt rõ". Không dùng số của 36 lượt thăm dò. Không đưa nội dung đánh giá hay mã người dùng lên slide.  
**Hình:** lấy từ `report_ds300/figures/` (bản nhãn tiếng Việt), không lấy từ `results/figures/`.

---

## Slide 1 — Trang bìa
- Tên đề tài (tiếng Việt), môn học DS300, khoa KHKT Thông tin — ĐH CNTT (UIT).
- Giảng viên hướng dẫn: ThS. Huỳnh Văn Tín.
- Danh sách 5 thành viên Nhóm 12 + MSSV.
- Thời gian báo cáo: 12/2026.

## Slide 2 — Bối cảnh và động lực nghiên cứu
- Đánh giá rác (spam/seeding) và thiên lệch đánh giá phổ biến trên sàn thương mại điện tử, đặc biệt trên dữ liệu rất thưa như Tiki (88,0% 5 sao, 75,7% người dùng 1 tương tác, mật độ 0,02%).
- Các nghiên cứu trước thường mắc 2 điểm yếu: rò rỉ thời gian khi chia tập/lọc $k$-core và thiếu tách bạch giữa chi phí trên dữ liệu sạch với lợi ích phòng thủ.
- Định vị rõ: **Nghiên cứu đo lường có kiểm soát** (không đề xuất mô hình mới; báo cáo cả kết quả âm và hạn chế).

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
- Bảng chọn 144 lượt Giai đoạn 1: loại `all_5core` (338) và `pos45_5core` (324); chọn **`all_0core`** (trung vị `rel_halfwidth` = `0,1072`, `3.329` người dùng *warm* trên test).
- Hiệu năng nền `all_0core` (val): ItemKNN `0,0247` > BPR `0,0187` > ALS `0,0177` > MF-BCE `0,0175` > LightFM `0,0169` > Popular `0,0024`.
- Chọn tham số khử nhiễu sạch D2 (val, GPU Colab T4): R-CE $\beta = 0,5$ (NDCG@10 `0,01600`, Recall@10 `0,02669`), T-CE `drop_rate = 0,1` (`0,01496`, `0,02630`).
- Thiết bị chạy 300 lượt chính thức (mã `f64702b`): **GPU RTX 4050 Laptop** cho `bpr`, `mf_bce` (240 lượt) và **CPU Intel Core i5-13450HX** cho 4 mô hình còn lại (60 lượt). Cả 3 seed chạy trên cùng một máy, không dùng Colab. Không so tốc độ giữa hai nhóm mô hình.

## Slide 7 — Kiểm định nhãn thủ công (B1) và kiểm toán thời gian (E1)
- Độ đồng thuận chéo: `63/68` (`92,6%`), Cohen's $\kappa = 0,626$ (trên ngưỡng 0,60 của nhóm; KTC 95% bootstrap còn rộng, `[0,235; 0,892]`).
- Độ chính xác cờ thấp: `dup_content` `0/100 (0,000)`, `promo` `13/100 (0,130)`, `burst` `1/30 (0,033)` (70/100 không có văn bản; Wilson 95% CI `[0,6%; 16,7%]`).
- Kiểm toán thời gian E1: `64/230` nhãn (`27,83%`) nằm từ $t_{\text{val}}$ trở đi (nhãn hợp lệ trước $t_{\text{val}}$: `66 / 79 / 21`) → giữ nguyên $\lambda$ đã khóa, công bố minh bạch trong hạn chế.

## Slide 8 — Thí nghiệm thăm dò RQ3 (Pilot trên dữ liệu sạch)
- Hình `h5_pilot.png` + bảng rút gọn `all_0core` (6.447 người dùng *warm*):
  - Popular: $\Delta\text{NDCG@10} = -0,87\;[-1,26; -0,50]\times 10^{-3}$, Jaccard `0,826` (giữ `9,04/10` SP).
  - ItemKNN: $\Delta\text{NDCG@10} = -0,82\;[-1,51; -0,23]\times 10^{-3}$, Jaccard `0,892` (giữ `9,34/10` SP; khi loại 25 người mất sạch lịch sử vẫn có $\Delta = -0,75\;[-1,45; -0,12]\times 10^{-3}$).
  - ALS: KTC chứa 0 (*chưa thấy khác biệt rõ*); Jaccard khi lọc (`0,342`) gần với khi chỉ đổi seed (`0,362`), nên *giả thuyết* là phần lớn do khởi tạo ngẫu nhiên.
- Quyết định: giữ RQ3 và kiểm chứng kèm `random_drop` ở Giai đoạn 2b (lưu ý pilot tính cờ toàn kỳ).

## Slide 9 — Phép kiểm tra tín hiệu B4.5: Nhánh 1 (gốc) và Nhánh 2 (cơ chế)
- **Nhánh 1 (36 ô gốc):** 36/36 qua Cổng 0 (`0` cặp thiếu cờ; 12 ô seed 0 đạt `142.800/142.800` review giả `< t_val`, $U = 0$).
  - $F = J = 0$ (`dup_content` bắt 100% `observed` nhưng $\lambda_{\text{dup}} = 0$), $S = 1$, $R = 0,000600$, $D = 0,0433$ (phần phạt M4 chia khác M6).
  - Độ nhạy: `×0,5` và `×1` → **B**; `×2` → **C** ($F, J, R < 2b = 0,00066$) → Kết luận chung **Chưa phân định (Hoãn)**; ngoại lệ duyệt chạy **phạm vi chung của B và C** (phân tích chi phí người gốc là thăm dò).
  - M3 đạt 5/5 điều kiện giữ trên train sạch (`5.726` cặp M3 khác M2, $\eta_{\text{sparse}} = 0,5833$, $H_{32} = 247$).
- **Nhánh 2 (`mechanism_n2`, 12 ô seed 0):** Hướng **A** ổn định 12/12 ô ($F \approx 0,0815\text{--}0,0819$, $D \approx 0,0446\text{--}0,0498$, 100% cặp mục tiêu có M4 khác M6) → mở phần 2m (`mech_random`). *Lưu ý:* 4 kiểu nền cho cùng số (không phải 4 bằng chứng độc lập) và hồ sơ được dựng sẵn nên chỉ kiểm cơ chế.

## Slide 10 — Kết quả 2a: chất lượng gợi ý và thứ hạng mô hình (RQ1)
- **Thông điệp:** ở mức chèn 5%, chưa thấy NDCG@10 giảm rõ ở mô hình nào, nhưng thứ hạng giữa các mô hình có đổi.
- Bảng rút gọn từ T1 và T4 (NDCG@10, 3.329 người dùng *warm*):

| Mô hình | Sạch | `random` | `average` | `bandwagon` | `observed` |
|---|---:|---:|---:|---:|---:|
| ItemKNN | 0,0152 | 0,0172 | 0,0152 | 0,0152 | 0,0152 |
| BPR | 0,0129 | 0,0130 | 0,0127 | 0,0125 | 0,0124 |
| LightFM | 0,0124 | 0,0109 | 0,0117 | 0,0112 | 0,0125 |
| MF-BCE | 0,0109 | 0,0114 | 0,0114 | 0,0126 | 0,0119 |
| ALS | 0,0101 | 0,0103 | 0,0103 | 0,0102 | 0,0103 |
| Popular | 0,0017 | 0,0018 | 0,0017 | 0,0020 | 0,0017 |
| **Kendall's $\tau$ so với sạch** | — | 0,87 | 1,00 | 0,73 | 0,87 |

- Trong 24 đối sánh $\Delta$NDCG@10 với điều kiện sạch: 21 KTC chứa 0, 3 KTC nằm trên 0 (Popular và MF-BCE ở `bandwagon`, ItemKNN ở `random`), không KTC nào nằm dưới 0.
- Ở `bandwagon`, MF-BCE từ hạng tư lên hạng hai.
- **Lưu ý khi nói:** chưa thấy giảm rõ không có nghĩa là mô hình miễn nhiễm. `Jaccard@10` chỉ có ở pilot (slide 8).

## Slide 11 — Kết quả 2a: tác động đẩy hạng sản phẩm mục tiêu (RQ2)
- **Thông điệp:** sản phẩm mục tiêu xuất hiện nhiều hơn hẳn dù NDCG@10 gần như không báo động.
- Chèn **Hình H6** (`h6_hit_ratio.png`). Bảng rút gọn từ T2, mức tăng `macro_hit@10` ở mức chèn 5% (điểm phần trăm):

| Mô hình | `random` | `average` | `bandwagon` | `observed` |
|---|---:|---:|---:|---:|
| LightFM | +2,10 | +1,99 | +0,98 | +1,90 |
| BPR | +1,87 | +1,62 | +0,94 | +1,62 |
| MF-BCE | +1,71 | +1,73 | +0,97 | +1,80 |
| ALS | +0,00 | +0,03 | **+2,28** | +0,02 |
| ItemKNN | +0,13 | −0,13 | +0,77 | −0,12 |
| Popular | 0,00 | 0,00 | 0,00 | 0,00 |

- **Con số nhấn (MF-BCE, `observed` 5%):** `hit@10` tăng 29,59 điểm phần trăm `[28,64; 30,56]`, trong khi $\Delta$NDCG@10 = +0,0010 `[−0,0005; +0,0024]`.
- ALS gần như chỉ bị đẩy ở `bandwagon`; BPR, MF-BCE và LightFM bị đẩy ở cả bốn kiểu.
- Theo mức chèn 1% → 3% → 5% (T5, MF-BCE), `hit@10` là 2,92% → 16,11% → 29,60% ở `observed` và 1,95% → 9,16% → 15,10% ở `bandwagon`.
- Nhóm `unpopular` và `mid` (T3): không có quy luật chung cho mọi mô hình.

## Slide 12 — Kết quả 2b: chi phí và lợi ích của biện pháp giảm nhẹ (RQ4, danh sách chính)
- **Thông điệp:** không biện pháp nào có lợi ích rõ ở mọi kịch bản; lọc cứng chỉ hiệu quả khi hồ sơ giả mang đúng dấu hiệu mà cờ tìm.
- Chèn **Hình H7** (`h7_chi_phi_loi_ich.png`, bản mới 6 màu). Bảng rút gọn từ T6b, lợi ích $B$ so với M0 ở mức 5% ($\times 10^{-3}$, dương là giảm được đẩy hạng):

| Biện pháp | `observed` 5% | `bandwagon` 5% |
|---|---:|---:|
| Mức đẩy hạng của M0 | 17,970 | 9,733 |
| M1 (lọc cứng) | **+17,970** `[17,034; 19,017]` | −1,773 `[−3,005; −0,460]` |
| Loại ngẫu nhiên | +1,382 `[−0,130; 2,744]` | −1,087 `[−2,283; 0,200]` |
| M2 (trọng số tin cậy) | +0,085 `[−0,015; 0,190]` | −0,035 `[−0,100; 0,025]` |
| M3 (ESAR V1) | +0,075 `[0,000; 0,155]` | −0,025 `[−0,095; 0,040]` |
| R-CE | −0,661 `[−1,122; −0,200]` | −0,541 `[−0,882; −0,205]` |
| T-CE | +1,267 `[0,686; 1,852]` | +0,681 `[0,295; 1,091]` |

- **M1 so với loại ngẫu nhiên** (đối sánh khóa trước): tốt hơn ở `observed` cả 3 mức; kém hơn ở `bandwagon` 1% và 3%; chưa thấy khác biệt rõ ở `bandwagon` 5%.
- **T-CE:** giảm khoảng 7% mức đẩy hạng ở mức 5% của cả hai kiểu. Đây là so sánh thăm dò với M0.
- **Chi phí trên dữ liệu sạch:** KTC của cả 6 biện pháp đều chứa 0. Khi có hồ sơ chèn, 5/36 đối sánh có NDCG@10 thấp hơn M0 (T6d), trong đó có M1 ở `bandwagon` 3%, 5% và T-CE ở `observed` 5%.
- Nhóm 1–2 tương tác (2.208/3.329 người, thăm dò): chưa thấy khác biệt rõ về chi phí ở cả 6 biện pháp.

## Slide 13 — Kết quả phần thử cơ chế 2m trên `mech_random` (tách riêng)
- **Thông điệp:** M4 (ESAR V2) phân bổ trọng số khác đi trước huấn luyện, nhưng không tốt hơn đối chứng sau huấn luyện.
- Bảng rút gọn từ T7b, chênh lệch lợi ích $\Delta B$ của M4 so với đối chứng ($\times 10^{-3}$):

| Đối sánh khóa trước | 1% | 3% | 5% |
|---|---:|---:|---:|
| M4 − M3 | −0,005 `[−0,040; 0,030]` | −0,155 `[−0,235; −0,075]` | −0,220 `[−0,391; −0,050]` |
| M4 − M5 | +0,005 `[0,000; 0,015]` | −0,005 `[−0,040; 0,030]` | −0,030 `[−0,085; 0,025]` |
| M4 − M6 | +0,010 `[0,000; 0,025]` | +0,005 `[−0,035; 0,045]` | −0,015 `[−0,075; 0,045]` |

- **Kết luận theo quy tắc khóa trước:** M4 không đạt tiêu chí "tốt hơn" ở đối sánh nào trong 9 đối sánh. M4 kém M3 ở mức 3% và 5%.
- **So với không phòng thủ (thăm dò):** M2, M4, M5, M6 đều kém M0 ở mức 3% và 5%, khoảng 0,02–0,03 điểm phần trăm. Nguyên nhân chưa được kiểm chứng.
- M1 loại gần hết mức đẩy hạng vì hồ sơ được dựng để bật cờ. Kết quả chỉ nói về cơ chế, không phải bằng chứng chống tài khoản giả thật.

## Slide 14 — Sáu hạn chế bắt buộc và tính minh bạch khoa học
1. Lộ tập test sớm ngày 22/12 (36 lượt thăm dò `git_commit = "unknown"` — đã cách ly); `RCE_PARAMS`/`TCE_PARAMS` chốt sau mốc đó (`0f28ade`, chỉ dùng số validation).
2. B4.5 Nhánh 1 đổi từ B (`×0,5`, `×1`) sang C (`×2`) → kết luận chung Hoãn; ngoại lệ chạy phạm vi chung B/C, phân tích chi phí người gốc là thăm dò.
3. `64/230` nhãn B1 (`27,83%`) nằm từ $t_{\text{val}}$ trở đi; `burst` chỉ `30/100` gán nhãn được.
4. Trust Weight không chạm hồ sơ giả gốc ($F = J = 0$) → không khẳng định ``phát hiện tài khoản giả''; phần 2m dùng hồ sơ dựng sẵn chỉ nói về cơ chế.
5. Giới hạn 3 seed, 20 mục tiêu/seed, 1 nền tảng (Tiki), tấn công mô phỏng, thiết bị khác nhau giữa hai nhóm mô hình, không lưu Top-10 từng người dùng ở Giai đoạn 2.
6. Danh sách chính 2b không có đối chứng đồng ngân sách cho M3 vs M2; M5 chỉ chạy ở phần 2m trên `mech_random`, không dùng để kết luận cho danh sách chính. Không hiệu chỉnh đa so sánh (nhóm `1–2` tương tác là thăm dò); $c_{ui}$ trong M4/M6 là mức hỗ trợ theo quy tắc, không phải xác suất hiệu chỉnh.

## Slide 15 — Kết luận và hướng phát triển
- **RQ1:** ở mức chèn 5%, chưa thấy NDCG@10 giảm rõ; thứ hạng mô hình đổi nhiều nhất ở `bandwagon` ($\tau = 0,73$).
- **RQ2:** sản phẩm mục tiêu bị đẩy mạnh; ví dụ ở MF-BCE, `observed` 5%, có 29,60% người dùng thấy ít nhất một mục tiêu. Mức độ tùy mô hình và cách chọn sản phẩm đệm.
- **RQ3:** ở pilot, lọc tương tác bị gắn cờ làm NDCG@10 của Popular và ItemKNN giảm nhẹ. Trên tập test sạch, chưa thấy lọc theo cờ khác rõ so với loại ngẫu nhiên cùng 6.999 cặp ($\Delta C$ = +0,00018 `[−0,00134; +0,00172]`).
- **RQ4:** không biện pháp nào có lợi ích rõ ở mọi kịch bản; ESAR V2 không vượt các đối chứng đồng ngân sách.
- **Đóng góp:** quy trình đo chống rò rỉ thời gian, đo riêng chất lượng chung với mức đẩy hạng, đối chứng loại ngẫu nhiên và đối chứng đồng ngân sách, 300 lượt đã kiểm toán.
- **Khuyến nghị:** theo dõi tần suất xuất hiện của từng sản phẩm bên cạnh NDCG; không lọc cứng chỉ dựa trên cờ quy tắc đơn giản.
- **Hướng phát triển:** tập kiểm tra mới chưa từng mở; thí nghiệm tách riêng tác động của văn bản; đối chứng đồng ngân sách cho M3 và tín hiệu nghi ngờ tốt hơn; thêm seed và bootstrap theo cụm.
- Lời cảm ơn và hỏi đáp (Q&A).
