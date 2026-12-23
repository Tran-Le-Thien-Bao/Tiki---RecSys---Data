# DS300 E2 · Phiếu kiểm tra tín hiệu B4.5

**Đã đo ngày 23/12/2026, kết quả ở [Biên bản B4.5](#biên-bản-b45--23122026).** Các bảng trống bên dưới giữ làm mẫu; số đo nằm ở [b45_tables.md](../results/b45/all_0core/b45_tables.md). PR #19 khóa ngưỡng (`cefb240`) và PR #23 bổ sung E1b (`e6529fc`) đều đã merge; biên bản dùng luật E1b. Các chỗ ghi "chờ duyệt" bên dưới là trạng thái ngày 22/12.

*Trạng thái lúc lập phiếu 22/12:* **Bản khóa ngưỡng E1 (2.0) — chờ Thiên Bảo duyệt & merge PR `docs/B45-lock-thresholds` ngày 22/12/2026.** Hai ô kiểm tra đầu phiếu đã được An Bình chạy và merge qua PR #18 (`bf83ec4`, chỉ kiểm tra cửa sổ thời gian và cặp thiếu bản ghi cờ; chưa xuất số đo độ phủ cờ). Toàn bộ 5 bảng số đo và cột *"cặp đủ bản ghi nhưng mọi cờ tắt"* vẫn để trống (`—`) cho tới khi PR này được merge thành commit riêng. Không dùng tập test. Không đưa khóa cá nhân, nội dung review hoặc bảng nối vào phiếu.

## Cách lập phiếu

Sao chép khối khóa sau cùng **từng bảng** cho mỗi lượt. Nếu nhập chung nhiều lượt, đưa toàn bộ khóa vào từng hàng. Bảng 5 ghi cả hai điều kiện của cùng lượt. Kiểm tra riêng từng seed trước khi tổng hợp.

> Bản dữ liệu ___ · Bản chia ___ · SHA mã ___ · t_val và múi giờ ___ · Phiên bản cấu hình ___
> Kiểu tấn công ___ · Mức ___ · Seed ___ · Điều kiện (sạch / có chèn) ___ · Đường dẫn kết quả tổng hợp ___

Kịch bản được duyệt: `all_0core` · 4 kiểu (`random`, `average`, `bandwagon`, `observed`) × 3 mức (1%, 3%, 5%, hồ sơ lồng nhau) · Danh sách seed: `[0]` (mở rộng `[1, 2]` cho kiểu bất thường theo mục Khóa E1 bên dưới) · Dung sai tuyệt đối `δ` cho bảng 4: `10⁻⁶` (`rtol = 0`, `float64`) và bảng 5: `10⁻⁶` (`rtol = 0`, `float64`) · Ngày khóa đề xuất trước phép so trọng số: `22/12/2026` (đối chiếu `main` `b4ac994`; chờ Thiên Bảo duyệt & merge PR `docs/B45-lock-thresholds`).

[Miền cấu hình](../recsys/config.py#L102-L114) gồm `random`, `average`, `bandwagon`, `observed`. Mức 1%, 3%, 5% tính bằng số hồ sơ giả chia số người dùng train gốc. Bản dữ liệu đã chốt ở Bước 1 (PR #9): `all_0core`. Dấu **—** là chưa đo, **N/A** là không áp dụng hoặc mẫu số bằng 0 (ghi lý do). Chỉ ghi 0 khi đã kiểm chứng. Mỗi tỷ lệ ghi dạng tử số / mẫu số (phần trăm).

## Từ điển và tập đếm

- Review là một bản ghi gốc của nguồn tương ứng. Hồ sơ H đếm tài khoản phân biệt. N đếm khóa `(user_id, product_id)` phân biệt trong train trước lọc theo phạm vi của hàng. Nhiều review có thể cùng một cặp.
- Sau khi A2 đạt, lấy review thật có `created_at < t_val`. Kiểm tra mọi review chèn cũng trước mốc, dừng nếu thiếu thời gian hoặc sai cửa sổ; ghi kết quả vào ô minh chứng cửa sổ thời gian bên dưới. Tính lại cờ riêng cho điều kiện sạch và cho nguồn thật gộp với chèn. [Gộp từng cờ bằng any](../recsys/mitigation/flags.py), rồi [gắn vào train](../recsys/mitigation/trust.py#L17-L61). Kiểm khóa cờ duy nhất, giữ số dòng và thứ tự, kiểm tra số cặp thiếu bản ghi cờ trước khi mã mặc định False và ghi vào ô kiểm tra cặp thiếu bản ghi cờ bên dưới.
- Tính s, w và c nếu được duyệt trước khi nối nguồn và vai trò để kiểm toán. Không dùng dấu ID hay nhãn mô phỏng để tính trọng số. Gốc là cặp thật trong điều kiện đang xét. Mục tiêu và đệm là hai tập con của chèn toàn bộ. Ở điều kiện sạch, các hàng chèn là N/A.
- Lịch sử n_u là số sản phẩm phân biệt trên toàn hồ sơ trước lọc và trước giảm trọng số. Cố định người thật theo train sạch, hồ sơ giả theo toàn bộ phần chèn của lượt, kể cả khi xét riêng vai trò. Chia nhóm 1–2, 3–5, trên 5.

### Ô kiểm tra cặp thiếu bản ghi cờ

Ghi cho từng phạm vi, với N là số khóa `(user_id, product_id)` phân biệt trong train trước lọc (trước M1) theo phạm vi của hàng, cùng mẫu số N với bảng 1.

Đo ngày 22/12/2026 trên `all_0core`, seed 0 (số đếm ở [header_checks.json](../results/b45/all_0core/header_checks.json)). Cả 4 kiểu cho cùng N ở cùng mức. Cột "mọi cờ tắt" điền ngày 23/12/2026, sau khi khóa ngưỡng.

| Phạm vi | Điều kiện | Cặp thiếu bản ghi cờ / N (%) | Cặp đủ bản ghi nhưng mọi cờ tắt / N (%) | Trạng thái |
|---|---|---:|---:|---|
| Gốc | Sạch và mọi lượt chèn | 0 / 278320 (0%) | 271321 / 278320 (97,49%) | Đạt |
| Chèn toàn bộ | Mức 1% | 0 / 3966 (0%) | 3966 / 3966 (100%); riêng `observed` 0 / 3966 (0%) | Đạt |
| Chèn toàn bộ | Mức 3% | 0 / 11900 (0%) | 11900 / 11900 (100%); riêng `observed` 0 / 11900 (0%) | Đạt |
| Chèn toàn bộ | Mức 5% | 0 / 19834 (0%) | 19834 / 19834 (100%); riêng `observed` 0 / 19834 (0%) | Đạt |
| Chèn mục tiêu | Mức 1% | 0 / 1983 (0%) | 1983 / 1983 (100%); riêng `observed` 0 / 1983 (0%) | Đạt |
| Chèn mục tiêu | Mức 3% | 0 / 5950 (0%) | 5950 / 5950 (100%); riêng `observed` 0 / 5950 (0%) | Đạt |
| Chèn mục tiêu | Mức 5% | 0 / 9917 (0%) | 9917 / 9917 (100%); riêng `observed` 0 / 9917 (0%) | Đạt |
| Chèn đệm | Mức 1% | 0 / 1983 (0%) | 1983 / 1983 (100%); riêng `observed` 0 / 1983 (0%) | Đạt |
| Chèn đệm | Mức 3% | 0 / 5950 (0%) | 5950 / 5950 (100%); riêng `observed` 0 / 5950 (0%) | Đạt |
| Chèn đệm | Mức 5% | 0 / 9917 (0%) | 9917 / 9917 (100%); riêng `observed` 0 / 9917 (0%) | Đạt |

**Cách phát hiện trước khi điền False.** [attach_flags](../recsys/mitigation/trust.py#L30-L42) ép `NaN` thành `False` bằng `out[c] = out[c].eq(True)`, nên phải kiểm tra trước khi gọi hàm hoặc trên bản sao trước bước điền. Lấy tập khóa cặp duy nhất của train trong phạm vi và tập khóa duy nhất của bảng `pair_flags` cùng lượt, cùng nguồn/điều kiện dùng để tính cờ cho phạm vi đó; nếu khóa trong bảng cờ bị trùng thì dừng. Đếm `|K_train \ K_cờ|` là số cặp thiếu bản ghi cờ và đối soát `|K_train| = |K_cờ ∩ K_train| + |K_train \ K_cờ|`. Phân biệt với cặp đầy đủ có mọi cờ tắt: cặp có dòng trong bảng cờ với cả ba cờ `False` thuộc nhóm "cặp đầy đủ bản ghi cờ nhưng mọi cờ tắt", không phải cặp thiếu bản ghi cờ.

**Xử lý và giới hạn.** Chỉ ghi 0 khi phép đối chiếu khóa chạy được và cho kết quả 0; nếu số cặp thiếu lớn hơn 0 thì dừng, giữ phiếu chờ và báo nguồn bổ sung, không tự gán `False` hay `0` cho cặp thiếu. Chỉ khi quy tắc đã khóa cho phép loại cặp thiếu khỏi phạm vi đo thì mới ghi rõ mẫu số sau loại và tỷ lệ thiếu riêng, không làm ngầm. Nếu nguồn chỉ còn bảng đã điền sẵn cờ (không còn khóa gốc, bản trước điền hoặc tổng số khóa để đối chiếu) thì không thể phân biệt cặp thiếu với cặp đầy đủ mọi cờ tắt: ghi "không kiểm chứng được" (không ghi 0, không ghi N/A), nêu giới hạn và không kết luận độ phủ cờ đầy đủ.

### Ô minh chứng cửa sổ thời gian review chèn

- `t_val`: 1699293264 (2023-11-06 17:54:24 UTC) · Múi giờ/đơn vị thời gian: unix giây, UTC · Nguồn mốc: [prep_summary.json](../results/prep_summary.json)
- Tổng review chèn: 142800 (4 kiểu × 3 mức × seed 0; mỗi kiểu 3966 + 11900 + 19834)
- Số hợp lệ (có mốc đọc được và `< t_val`): 142800
- Số thiếu/sai mốc (thiếu `created_at`, không đọc/parse được hoặc không xác định được múi giờ so với `t_val`): 0
- Số `>= t_val` (mốc đọc được nhưng không nhỏ hơn `t_val`): 0
- Trạng thái: Đạt
- Nguồn bằng chứng tổng hợp: [header_checks.json](../results/b45/all_0core/header_checks.json) (chỉ chứa số đếm) · An Bình, 22/12/2026 · lệnh `python -m recsys.experiments.weight_diagnostics --star all --k 0 --seeds 0`

Đối soát bắt buộc: Tổng review chèn = Số hợp lệ + Số thiếu/sai mốc + Số `>= t_val`. Chỉ ghi **Đạt** khi mọi review chèn có mốc hợp lệ, mọi review chèn `< t_val` và phép đối soát khớp. Nếu thiếu/sai mốc lớn hơn 0, có review `>= t_val`, không đối soát được hoặc không có bằng chứng tổng hợp thì **dừng** lượt đó, không tính cờ hay điền bảng; trạng thái ghi Dừng hoặc Chưa kiểm chứng. Không điền kết quả giả; để **—** cho tới khi có bằng chứng. Bằng chứng chỉ gồm số tổng hợp, không chép khóa cá nhân hay nội dung review.

## Bảng 1 · Quy mô và độ phủ cờ

| Phạm vi | Hồ sơ | Review | Cặp | Trung vị số sản phẩm mỗi hồ sơ | Cặp bật dup_content | Cặp bật promo | Cặp bật burst | Cặp bật ít nhất một cờ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gốc | — | — | — | — | — | — | — | — |
| Chèn toàn bộ | — | — | — | — | — | — | — | — |
| Chèn mục tiêu | — | — | — | — | — | — | — | — |
| Chèn đệm | — | — | — | — | — | — | — | — |

Mỗi cột cờ đếm cặp bật cờ tương ứng, kèm tỷ lệ trên N. Cột cuối đếm hợp, mỗi cặp một lần. Trung vị tính trên H giá trị n_u, đơn vị sản phẩm/hồ sơ. Phân bố chèn toàn bộ, lặp dòng sau cho từng độ dài k quan sát được.

- n_u = k = ___ sản phẩm · Số hồ sơ có n_u bằng k / H chèn ___ / ___ (___%) · Kiểm chứng giả định hai sản phẩm ___.

[Thống kê bộ sinh](../recsys/attacks/generate.py#L263-L279) đếm review giả, còn [Stage 2](../recsys/experiments/stage2.py#L358-L366) đếm dòng train có cờ. Chỉ coi dòng là cặp khi khóa duy nhất. Nếu bổ sung số cờ review, ghi riêng theo đơn vị review với mẫu số review cùng nguồn.

## Bảng 2 · Can thiệp trực tiếp của Trust

| Phạm vi | Phương pháp | Cặp N | Cặp s > 0 / N | Cặp w < 1 / N | Trung bình w | Tổng (1 − w) | Hồ sơ có cặp bị giảm trọng số / hồ sơ |
|---|---|---:|---:|---:|---:|---:|---:|
| Gốc | M2 | — | — | — | — | — | — |
| Chèn toàn bộ | M2 | — | — | — | — | — | — |
| Chèn mục tiêu | M2 | — | — | — | — | — | — |
| Chèn đệm | M2 | — | — | — | — | — | — |

M2 (Trust) dùng cờ nhị phân F_k, `s = min(1, Σ λ_k F_k)`, `w = max(ε, 1 − s)`. Đối chiếu lại cấu hình khi đo. Hiện λ theo thứ tự dup_content, promo, burst là 0, 0,13 và 0,033, ε là 0,05. Chỉ trùng nội dung có thể bị M1 (Hard Filter) loại nhưng M2 vẫn cho w = 1. Không đưa lượt loại M1 vào số cặp giảm trọng số.

Hai tử số lần lượt đếm cặp thỏa s > 0 và w < 1 trên N. Trung bình w = Σw / N, không đơn vị. Tổng phạt P = Σ(1 − w) tính bằng đơn vị trọng số trên cả N cặp. Cột cuối đếm tài khoản có ít nhất một cặp w < 1 trong phạm vi chia H cùng hàng.

## Bảng 3 · Lịch sử và độ tin cậy

| Phạm vi | Phương pháp | Nhóm lịch sử | Mức c nếu có | Hồ sơ | Cặp N | Cặp s > 0 / N | Cặp w < 1 / N | Tổng (1 − w) | Tỷ trọng mức phạt |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| — | M2 | 1–2 | N/A | — | — | — | — | — | — |
| — | M2 | 3–5 | N/A | — | — | — | — | — | — |
| — | M2 | Trên 5 | N/A | — | — | — | — | — | — |

Lặp cho bốn phạm vi. H, N và các tỷ lệ theo bảng 2 giới hạn trong nhóm. Tỷ trọng phạt = P hàng / P toàn phạm vi cùng lượt, điều kiện và phương pháp. M2 không có c.

**Chờ duyệt ESAR.** Khi có M4, sao chép các hàng theo nhóm và tách theo từng mức tin cậy c đã khóa. Ghi thêm cho từng mức số cặp w < 1 ở mức đó / số cặp w < 1 trong nhóm cùng phạm vi ___ / ___ (___%). Ghi P mức / P toàn phạm vi ở cột cuối. Không cộng hàng chi tiết với hàng tổng hoặc cộng lặp hồ sơ qua các mức.

## Bảng 4 · Khác biệt trọng số giữa phương pháp

**Phạm vi chẩn đoán Bảng 4 (chờ Thiên Bảo duyệt trong E1 · 2.0).** Các phép tính M3, M4 và M6 trên train chỉ phục vụ chẩn đoán trọng số của Bảng 4 (chưa tích hợp vào huấn luyện Stage 2). M3 là V1, M4 là V2, M6 là V2 với `c₀` khớp ngân sách. Hàng **`M3 với M2`** được bổ sung theo [giao việc Bước 2 §1](DS300_Giao_viec_Buoc2.md#L48) để quyết định giữ/bỏ M3 trong Hướng B/C. Thiếu quy tắc `c` hoặc `c₀` hoặc chưa được duyệt thì chưa kiểm chứng được phép so liên quan.

| Phạm vi | So sánh | Cặp ghép được G | Chỉ có bên trái | Chỉ có bên phải | Dung sai δ | Số cặp có chênh lệch tuyệt đối > δ | Chênh lệch tuyệt đối TB | Lớn nhất |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| — | M3 với M2 | — | — | — | — | — | — | — |
| — | M4 với M2 | — | — | — | — | — | — | — |
| — | M4 với M3 | — | — | — | — | — | — | — |
| — | M4 với M6 | — | — | — | — | — | — | — |

Lặp theo phạm vi. Cố định khóa lượt và điều kiện, chỉ thay phương pháp. Quy ước hai phía: M3 với M2 thì trái = M3, phải = M2; M4 với M2 thì trái = M4, phải = M2; M4 với M3 thì trái = M4, phải = M3; M4 với M6 thì trái = M4, phải = M6. Ghép một-một trên khóa cặp trước lọc, dừng nếu trùng khóa. Gọi `K_trái`, `K_phải` là tập khóa cặp của hai phía cùng lượt, điều kiện và phạm vi; `G = |K_trái ∩ K_phải|`, chỉ có bên trái = `|K_trái \ K_phải|`, chỉ có bên phải = `|K_phải \ K_trái|`. Đối soát bắt buộc: `|K_trái| = G + chỉ trái`, `|K_phải| = G + chỉ phải`, và `|K_trái|`, `|K_phải|` khớp mẫu số N cùng phạm vi của bảng trọng số tương ứng (ghi rõ và xử lý nếu lệch). Hai cột thiếu rời nhau; không cộng chúng vào G hay vào thống kê chênh lệch, không đếm một cặp ở cả hai phía. Đặt d là trị tuyệt đối của hiệu hai w. Đếm d > δ, tính Σd / G và max(d) trên toàn giao, kể cả d bằng 0; mẫu số của trung bình là G, không phải N của một phía hay tổng hai phía. Ngoài trung bình không điều kiện `Σd / G`, ghi kèm trung bình có điều kiện `d̄_{s>0} = Σ_{s>0} d / N_{s>0}` (chỉ trên các cặp chịu phạt `s > 0`) để tránh pha loãng mẫu số. Khi G bằng 0 ghi N/A cho trung bình và cực đại. d và δ cùng đơn vị với w. Không điền 0 cho cột thiếu khi chưa kiểm chứng.

## Bảng 5 · Thay đổi trên người thật

| Nhóm lịch sử gốc | Người thật ban đầu | Cặp gốc ghép được G | Chỉ có bên trái (sạch) | Chỉ có bên phải (có chèn) | Cặp đổi ít nhất một cờ | Cặp đổi w của M2 | Người mất hết lịch sử M1 khi sạch | Người mất hết lịch sử M1 khi có chèn | Người mới mất hết lịch sử |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1–2 | — | — | — | — | — | — | — | — | — |
| 3–5 | — | — | — | — | — | — | — | — | — |
| Trên 5 | — | — | — | — | — | — | — | — | — |

Giữ cố định bản chia, cấu hình, mốc và nhóm lịch sử gốc. Ghép như bảng 4 giữa sạch và có chèn, chỉ lấy cặp gốc trước M1. Hai phía: trái = điều kiện sạch, phải = điều kiện có chèn, cùng người thật và khóa cặp gốc `(user_id, product_id)` trước M1. Gọi `K_sạch`, `K_chèn` là tập khóa cặp gốc của từng phía trong nhóm; `G = |K_sạch ∩ K_chèn|`, chỉ có bên trái = `|K_sạch \ K_chèn|`, chỉ có bên phải = `|K_chèn \ K_sạch|`. Đối soát bắt buộc theo từng nhóm: `|K_sạch| = G + chỉ trái`, `|K_chèn| = G + chỉ phải`, và các tổng này khớp mẫu số cặp gốc của từng phía trước M1 (ghi rõ nếu lệch); không đếm cặp thiếu vào G, không đếm một cặp ở cả hai phía. Trên G cặp, đếm riêng số có ít nhất một cờ đổi và số có chênh lệch tuyệt đối w của M2 vượt δ đã khóa; một cặp có thể vào cả hai cột nhưng không cộng hai cột làm số cặp duy nhất. Báo thiếu từng phía và xác minh trước khi kết luận.

M1 bỏ cặp có bất kỳ cờ nào. Với mỗi người thật ban đầu, đếm cặp còn lại sau M1 ở từng điều kiện, giữ cả người không còn cặp trong mẫu số H ban đầu của nhóm. Hai cột mất hết đếm người còn 0 cặp ở từng điều kiện. Cột cuối đếm trực tiếp người còn cặp khi sạch và hết cặp khi có chèn, không trừ hai tổng. Tách tác động gián tiếp lên cặp thật khỏi phạt trực tiếp lên cặp chèn.

**Quy tắc bất biến đường ống (E1 · 2.0):** Theo cấu hình đã khóa (`promo` tính theo từng review, `burst` tính theo từng `user_id`, hồ sơ giả dùng `user_id` âm tách biệt hoàn toàn với người thật), việc chèn hồ sơ giả **không thể** làm đổi `promo`/`burst` hay trọng số `w_M2` của các cặp gốc (`λ_dup = 0`). Do đó ở Bảng 5, `Cặp đổi w của M2` đếm số cặp có `d > δ₅` với `δ₅ = 10⁻⁶`. Số đếm này **phải bằng 0 trong từng nhóm lịch sử gốc**. Nếu có ít nhất một cặp vượt ngưỡng, **dừng ô đó** để kiểm tra đường ống, ghép khóa và rò rỉ dữ liệu. Báo riêng `U` thô tính trước khi áp `δ₅` theo mục 4. Cổng 0 không dùng `U` để quyết định dừng. Mọi ảnh hưởng chéo người dùng của cờ `dup_content` lên người thật được theo dõi riêng qua 3 cột mất lịch sử của M1.

## Khóa dung sai δ và quy tắc phân nhánh A / B / C (E1 · Việc 2.0)

*Bản xin duyệt ngày 22/12/2026 · Đối chiếu `main` `b4ac994` · Chưa chạy đo trọng số, chưa chọn hướng.*

### 1. Hiện trạng trước khi khóa & khai báo kiểm toán

- [PR #18](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/pull/18) đã merge hai ô kiểm tra đầu phiếu ([header_checks.json](../results/b45/all_0core/header_checks.json), SHA chạy `bf83ec4`, `passed = true`). Mã ở mốc này chỉ kiểm tra cửa sổ thời gian và cặp thiếu bản ghi cờ; cột *"cặp đủ bản ghi nhưng mọi cờ tắt"* (`--include-flags-off`) chưa được xuất.
- Không tuyên bố E1 có trước mọi lần chạy B4.5. Khi chốt, ghi rõ thời điểm, SHA commit E1, ai đã xem đầu ra nào và xác nhận riêng rằng **chưa xem kết quả trọng số hay độ phủ cờ** trước khi khóa. Nếu có phần đã xem trước, đánh dấu là thăm dò và xác nhận lại bằng lượt độc lập.
- Thiên Bảo cần duyệt thêm hai điểm về phạm vi: (i) cho phép chạy công thức chẩn đoán M3/M4/M6 trên train cho Bảng 4 (tách khỏi mã huấn luyện Stage 2), và (ii) xác nhận ưu tiên chỉ đạo [Bước 2 §1](DS300_Giao_viec_Buoc2.md#L43-L44): **Hướng B và C đều bỏ M4–M6** (thay vì để ngỏ như [ESAR_V2_PROPOSAL.md §4.5](ESAR_V2_PROPOSAL.md#L245)).

### 2. Căn cứ phương pháp luận & đơn vị phân tích

- **Tiền đăng ký & cổng trung tính kết quả:** vận dụng nguyên tắc tách tiêu chí khả thi khỏi kết quả đánh giá của Chambers & Tzavella (2022, *Nature Human Behaviour*, 6:29–42) và Mellor et al. (2023, *Pilot and Feasibility Studies*, DOI `10.1186/s40814-023-01291-5`).
- **Cỡ mẫu và độ chính xác.** [Lakens (2022)](https://doi.org/10.1525/collabra.33267) phân biệt hiệu ứng nhỏ nhất đáng quan tâm và độ nhạy của thiết kế. Các ngưỡng bên dưới là đề xuất vận hành của nhóm. Tính lực kiểm định minh họa bằng [phân phối t không trung tâm](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nct.html).
- **Độ bất định mô phỏng & số học:** Morris, White & Crowther (2019, *Statistics in Medicine*, DOI `10.1002/sim.8086`) về giới hạn của 1 seed (`seed 0` không suy ra mọi seed); Higham (2002, *SIAM*) về sai số làm tròn IEEE 754 `float32`.
- **Đơn vị phân tích:** từng ô `kiểu × mức × seed` trên `all_0core`. Theo [recsys/attacks/generate.py](../recsys/attacks/generate.py), các mức `1%`, `3%`, `5%` dùng hồ sơ **lồng nhau** — không cộng ba mức hoặc coi 12 ô là 12 quan sát độc lập. Tách mục tiêu và đệm, hai dải độ phổ biến, và người thật theo nhóm `1–2`, `3–5`, `> 5` cặp. Nhãn nguồn chỉ nối sau khi đã tính xong trọng số.

### 3. Khóa phép đo, dung sai và cấu hình chẩn đoán

- **Kiểm tra bắt buộc (Cổng 0):** xác minh cùng bản dữ liệu (`all_0core`), mốc `t_val` (`1699293264`, UTC) và cấu hình `recsys/config.py`. Dừng ô nếu có cặp thiếu cờ, review chèn thiếu thời gian hoặc `>= t_val`, khóa trùng, trọng số ngoài `[0, 1]` hoặc không hữu hạn, rò rỉ thời gian, lỗi kiểm tra biên §4.3 của `ESAR_V2_PROPOSAL.md`, lệch đối soát ghép một-một trên Bảng 4–5, **hoặc có ít nhất một cặp gốc với d > δ₅ ở Bảng 5**. Kiểm tra trực tiếp số cặp vượt ngưỡng trên toàn giao. Nếu giao bắt buộc rỗng hay thiếu khóa chưa giải thích được, hoãn ô. Không mở tập test.
- **Dung sai số học.** Dùng δ₄ = δ₅ = 10⁻⁶, rtol = 0. Tính d = |w trái − w phải| bằng float64. Đếm d > δ, báo trung bình trên toàn giao G và cực đại. Ghi thêm trung bình trên các cặp s > 0 của Bảng 4 ở bảng phụ. δ tương ứng khoảng 8,4 bước float32 tại 1 và nhỏ hơn nhiều so với λ_burst = 0,033. Đây là dung sai đối chiếu, không phải ngưỡng hiệu quả. Thử dữ liệu giả ở s = 0, c = 0, c = 1, c hằng, d ngay dưới, bằng và trên δ, tổng phạt 0, nhóm rỗng và NaN.
- **Giá trị tại biên.** Tính điểm phạt M2 từ cờ nhị phân bằng số nguyên q = 130·f_promo + 33·f_burst, s = q/1000, vì λ_dup = 0. Đối chiếu w₂ thực tế với 1 − s theo δ. Dùng s để tính các đại lượng phạt M2, tránh lấy 1 trừ một trọng số đã làm tròn float32. Với F và J, so ngưỡng b bằng 100·Σq ≥ 33·N trên đúng tập N cặp. Với R, lấy trung bình các phân số Σqᵤ/(1000·nᵤ) theo người bằng số hữu tỉ khi so với b. Ví dụ một cặp chỉ bật burst và 99 cặp không phạt cho giá trị đúng bằng b. Dùng giá trị chưa làm tròn cho quyết định, kể cả trong kiểm tra độ nhạy.
- **Cấu hình chẩn đoán Bảng 4 (chỉ dùng cho B4.5, giữ nguyên `λ` và bộ cờ trong `config.py`):**
  - Dùng α = 1 và ε = 0,05 như M2. Vì s ≤ 0,163 và hệ số điều chỉnh nằm trong [0,1], trọng số trước chặn ít nhất 0,837.
  - Chọn τ = 5 tại ranh giới hai nhóm lịch sử 3–5 và trên 5. Khi đó g₅ = 0,5. Dùng τ = 2 và 10 để kiểm tra độ nhạy.
  - Chọn κ = 40. Dùng [số nhãn hợp lệ trước t_val](DS300_E1_Kiem_tra_nhan.md) cho m_promo = 79, m_burst = 21. Giữ λ đã chốt, nên hạn chế do 64/230 nhãn hợp lệ từ t_val trở đi vẫn còn. Với rₖ = mₖ/(mₖ + κ), chênh lệch hai hệ số hỗ trợ đạt cực đại tại κ* = √(79 × 21) ≈ 40,73. Mốc 40 đạt khoảng 99,993% cực đại này. Đây là phép thử thuận lợi cho việc phân biệt hai mức hỗ trợ, chưa chứng minh κ tối ưu cho khuyến nghị.

#### Công thức dùng chung cho các phép so Bảng 4

Đếm nᵤ là số cặp sản phẩm phân biệt của hồ sơ trên train trước lọc trong điều kiện đang xét. Đặt gᵤ = nᵤ/(nᵤ + τ). Với s > 0, dùng c = (130·f_promo·r_promo + 33·f_burst·r_burst)/q theo [đề cương §4.2](ESAR_V2_PROPOSAL.md#L186). Khi s = 0, trả w = 1 cho cả bốn phương pháp, bỏ cặp khỏi phép tính c. Hệ số c đo mức hỗ trợ của quy tắc, không phải xác suất review đúng.

| Phương pháp | Hệ số a trong w = max(ε, 1 − α·s·a) |
|---|---|
| M2 | 1 |
| M3 | gᵤ |
| M4 | gᵤ + (1 − gᵤ)c |
| M6 | gᵤ + (1 − gᵤ)c₀ |

Tính c₀ = Σ[s(1 − gᵤ)c] / Σ[s(1 − gᵤ)] trên toàn train từng điều kiện trước khi chia nguồn. Dùng lại cùng c₀ trong mọi nhóm của điều kiện đó. Khi c hằng trên các cặp s > 0, M4 = M6. Nếu mẫu số bằng 0, ghi c₀ là N/A và kiểm tra tương đương bằng công thức.

Đặt Pⱼ = Σ(1 − wⱼ) cho phương pháp j. Với P₂ > 0, yêu cầu |P₄ − P₆| / P₂ ≤ 10⁻⁶ trên toàn train trước khi diễn giải D. Đây là sai số tương đối của tổng mức phạt, tách biệt với δ trên từng cặp. Nếu không đạt, dừng ô để kiểm tra mã.

### 4. Tiêu chí định lượng & bảng ký hiệu

- **Mức phạt bình quân tối thiểu.** b = 0,033 / 100 = 0,00033, tương đương một lần phạt burst trên 100 đơn vị. Với 1 mẫu dương và 4 mẫu âm có trọng số 1, giảm hệ số mẫu dương trung bình b làm giảm hệ số bình quân trên 5 mẫu b/5 = 0,000066. Trong [weighted_bce](../recsys/models/mf_bce.py#L30-L34), thay đổi loss còn phụ thuộc BCE của từng mẫu. Không suy ra tỷ lệ đổi loss, gradient, NDCG hoặc HR từ b.
- **Độ phân tán (chống tập trung ngoại lai):** với mỗi tín hiệu dùng để mở A hoặc B, cộng dồn đóng góp không âm `x` theo hồ sơ và tính `h = max(x) / Σx`. Yêu cầu `h ≤ 0,10` (không hồ sơ nào quyết định quá 10% tín hiệu; cần ≥ 10 hồ sơ đóng góp). Với tín hiệu trên mục tiêu chèn (`F`), kiểm thêm `h ≤ 0,10` theo sản phẩm trên 20 mục tiêu thiết kế (báo riêng từng dải phổ biến). Với `D` (`M4–M6`), kiểm `h` theo hồ sơ và theo sản phẩm trên `|w₄ − w₆|` toàn train. Với R, x là mức phạt trung bình từng người. Tổng bằng `0` thì `h` không áp dụng; thiếu dữ liệu để kiểm `h` thì không cho qua.

| Ký hiệu | Cách tính theo từng ô | Mục đích |
|---|---|---|
| `F` | Trung bình `1 − w₂` trên mọi cặp mục tiêu chèn (kể cả `0`) | Phạt trực tiếp lên sản phẩm được đẩy |
| `J` | Trung bình `1 − w₂` trên mọi cặp chèn (kể cả đệm) | Phát hiện trường hợp chỉ phạt đệm |
| `R` | Trung bình theo người gốc của mức phạt M2 TB mỗi người (điều kiện có chèn) | Cho mỗi người 1 phiếu, tránh lịch sử dài chi phối |
| `S` | Tổng phạt M2 trên cặp gốc chia tổng phạt M2 toàn train có chèn | Phần ngân sách đặt lên người gốc (`0` tổng phạt → không xác định) |
| `D` | `Σ max(0, w₆ − w₄) / Σ(1 − w₂)` trên toàn train có chèn (khớp ngân sách) | Tỷ lệ ngân sách Trust tái phân bổ một chiều giữa M4 và M6 (`D ≥ 0,01` là ≥ 1%) |
| U | Trung bình theo người gốc của trung bình d trên các cặp gốc sạch–chèn, trước khi áp δ₅ | Báo U thô kể cả khi 0 < U ≤ δ₅. Cổng 0 dùng từng d. Báo riêng ba cột mất lịch sử M1 |
| `η_sparse` | `Σabs(w₃ − w₂) / Σ(1 − w₂)` trên `Gốc` sạch | Tỷ lệ ngân sách phạt M2 được M3 giải tỏa do lịch sử thưa |
| `d̄_{s>0,gốc}` | `Σ_{s>0}abs(w₃ − w₂) / N_{s>0}` trên `Gốc` sạch | Dịch chuyển trọng số TB có điều kiện của `M3 vs M2` trên cặp chịu phạt |
| `MAD_s(g_u)` | `E_s[abs(g_u − E_s[g_u])]` trên cặp `s > 0` của `Gốc` sạch | Độ phân tán `g_u` theo trọng số phạt `s` (kiểm tách M3 khỏi M5) |
| H_val,aff | Số người warm-val thuộc hợp hai tập chịu tác động M1 hoặc M2 | Sàng lọc phạm vi phân tích B, báo riêng từng tập và phần giao |
| H_val,aff^(1–2) | Phần của hợp trên có 1–2 cặp train gốc | Kiểm tra số người có thể mô tả trong nhóm lịch sử ngắn |

**Tập đánh giá cố định.** Theo [eval_warm_real_users](../recsys/experiments/stage2.py#L244-L251), lấy giao người thật trong train sạch và validation, kể cả người mất hết lịch sử sau lọc. Chỉ đọc cột user_id của validation nếu được duyệt. Phân tầng theo lịch sử train sạch. Với mỗi điều kiện, đếm người mất ít nhất một cặp do M1, người có s > 0 với M2 và người có ít nhất một cặp |w₃ − w₂| > δ₄. Gọi số cuối trên train sạch là H₃₂. Các số đếm này không thay thế số người có kết quả ghép hợp lệ của từng đối sánh Stage 2.

**Cỡ mẫu tham khảo.** Với kiểm định t ghép cặp hai phía, α = 0,05, chênh lệch giữa các người độc lập và phân phối chuẩn, dùng df = n − 1 và tham số không trung tâm d_z·√n. Để đạt lực 80% cần ít nhất 34 cặp cho d_z = 0,5 và 128 cặp cho d_z = 0,25. Với 25 cặp và d_z = 0,5, lực chỉ khoảng 67%. Mốc 34 là sàng lọc quy mô, 25 là mức mô tả thăm dò nhóm ngắn. Chưa có bằng chứng hiệu ứng thực đạt các giá trị giả định. Khi đánh giá, báo số cặp người hợp lệ, độ phân tán và khoảng bất định cho từng đối sánh.

**Quy tắc mẫu số.** Ghi N/A cho tỷ số có mẫu số 0, kể cả S, D, h, η_sparse và trung bình có điều kiện. Không thay N/A bằng 0. ALL_ZERO nghĩa là đã kiểm chứng mọi s bằng 0 trên **cả train sạch và train có chèn**, với các phạm vi bắt buộc có dữ liệu. Khi đó đi thẳng tới C sau Cổng 0. Nếu chỉ một phần thiếu căn cứ, không cho qua tiêu chí phụ thuộc vào phần đó.

### 5. Thứ tự quyết định trong một ô đã qua Cổng 0

1. **A – Kiểm chứng thuật toán:** `F ≥ b`, `D ≥ 0,01`, ≥ 2 mức `c` hữu hiệu chênh quá `δ₄`, có cặp `M4–M6` chênh `> δ₄`, và cả `F`, `D` đạt phân tán `h ≤ 0,10`. D chỉ quyết định trên toàn train. Ở từng nhóm mục tiêu, đệm và gốc, báo riêng Σ max(0, w₆ − w₄) và Σ max(0, w₄ − w₆) với cùng c₀ vì ngân sách từng nhóm có thể lệch. Nếu chênh chỉ nằm ở cặp gốc thì cấm kết luận M4 đổi trực tiếp trọng số chèn so với M6. Nếu `S > 0,5` và `R` đạt chuẩn, ghi thêm cảnh báo chi phí người gốc. Hướng A mở kiểm định ES1–ES3.
2. **B – Chi phí trên người gốc.** F < b, J < b, S > 0,5, R ≥ b, h của R ≤ 0,10, H_val,aff ≥ 34 và H_val,aff^(1–2) ≥ 25. Đây là điều kiện mở phân tích chi phí. Báo số người chịu tác động theo từng phương pháp, không dùng số người trong hợp để suy ra lực kiểm định của M2. Khi Cổng 0 đạt, mức phạt M2 trên cặp gốc đã có ở dữ liệu sạch trong phạm vi dung sai. Phân tích tác động chèn lên M1 qua ba cột mất lịch sử ở Bảng 5. Người gốc không mặc nhiên là người vô hại.
3. **C – Giới hạn tín hiệu:** `ALL_ZERO OR ((max(F, J, R) < b) AND (D_LOW OR EQUIVALENT))` (`D_LOW` chỉ đúng khi `D` xác định và `< 0,01`; `EQUIVALENT` đòi hỏi chứng minh đại số `M4 = M6`, không suy từ việc chưa cài mã). Lưu ý M1 vẫn có thể lọc cặp `dup_content` dù `λ_dup = 0`.
4. **Chưa phân định.** Áp dụng cho ô hợp lệ còn lại, gồm tín hiệu tập trung, chỉ đệm chịu phạt, F ≥ b nhưng M4 trùng M6, thiếu người warm-val ở B hoặc nhãn không ổn định theo mục 6. Hoãn và báo trưởng nhóm.

#### Giữ M3 trong hướng B/C

Theo [Bước 2 §1](DS300_Giao_viec_Buoc2.md#L43-L48), bỏ M4–M6 trong B/C là quyết định phạm vi, kể cả khi D cao. Điều kiện bắt buộc đề xuất trên tập sạch để giữ M3 là có cặp gốc sạch với |w₃ − w₂| > δ₄. Nếu mọi s trên gốc sạch đều bằng 0, bỏ M3 theo quy tắc trên tập sạch và báo riêng nếu trọng số khác nhau khi chèn.

**Bốn điều kiện bổ sung do Phúc Bảo đề xuất, chờ Thiên Bảo duyệt.** Các mốc thể hiện mức thay đổi nhóm sẵn sàng đầu tư một lượt đối chứng, chưa được xác nhận bằng kết quả xếp hạng. Đánh giá một lần trên gốc sạch, không chọn lại theo kịch bản.

| Điều kiện | Lý do và giới hạn |
|---|---|
| η_sparse ≥ 0,15 | Yêu cầu M3 giải tỏa ít nhất 15 trên 100 đơn vị phạt M2. Khi τ = 5, đây là trung bình có trọng số s của 5/(nᵤ + 5), tương ứng nᵤ ≈ 28,3 nếu mọi lịch sử dài bằng nhau. |
| d̄ trên cặp s > 0 ≥ 0,01 | Yêu cầu hệ số mẫu dương dịch ít nhất 0,01 trung bình, khoảng 30% mức phạt burst đơn lẻ. Dùng cùng η để tránh giữ thay đổi tương đối lớn trên mức phạt tuyệt đối quá nhỏ. |
| MAD_s(gᵤ) ≥ 0,05 | Đặt ngưỡng lệch tuyệt đối bình quân bằng 5% toàn thang g. Đo mức biến thiên ngoài phép nhân đồng loạt, chưa kết luận hai mô hình khác nhau về hiệu quả. |
| H₃₂ ≥ 34 | Đếm đúng người có trọng số M3 khác M2 trong warm-val. Không lấy hợp M1/M2 thay thế. |

Nếu duyệt đủ bốn điều kiện bổ sung, giữ M3 khi cả năm điều kiện đạt ở cấu hình chính. Thiếu dữ liệu bắt buộc thì hoãn. Nếu có điều kiện không đạt, bỏ M3 và ghi lý do. Nếu chưa duyệt quy tắc bổ sung, trình trưởng nhóm chốt trước phép đo. Giữ M0, M1, random_drop, M2, R-CE và T-CE nếu kịp.

### 6. Quyết định chung, độ nhạy & mở rộng seed

- **Độ nhạy A/B/C.** Xét bộ ngưỡng (b, D tối thiểu) ở hệ số 0,5, 1 và 2 đồng thời, giữ δ, h và ngưỡng đa số. So nhãn cơ sở với hai nhãn phụ ngay trong từng ô và seed. Nếu khác, ghi seed đó chưa phân định trước khi tổng hợp. Báo riêng ảnh hưởng khi bỏ hồ sơ hoặc sản phẩm đóng góp lớn nhất, giữ c₀ để đo ảnh hưởng trên đóng góp, không áp lại kiểm tra khớp ngân sách cho tập con.
- **Độ nhạy M3.** Ở τ = 5, lần lượt nhân riêng từng ngưỡng 0,15, 0,01 và 0,05 với 0,5 và 2. Giữ nguyên các điều kiện khác. Thử riêng τ = 2 và 10 ở ngưỡng chính, tính lại g, c₀ và các chỉ số phụ thuộc cho cả M3 và A/B/C. Báo mọi trường hợp đổi quyết định, đánh dấu phụ thuộc cấu hình và trình trưởng nhóm trước khi khóa Stage 2. Không thay cấu hình chính bằng cấu hình cho kết quả thuận lợi.
- **Tổng hợp 12 ô & mở rộng seed:** báo đủ 12 ô `seed 0`. Gắn cờ bất thường nếu nhãn đổi theo độ nhạy, chỉ 1 mức trong 1 kiểu đạt A/B, hoặc có tín hiệu vượt ngưỡng nhưng trượt `h ≤ 0,10`. Chỉ chạy thêm `seeds = (1, 2)` cho kiểu bất thường (giữ đủ 3 mức); cần cùng nhãn ổn định trên `ít nhất 2 trong 3` seed ở cùng ô, nếu không ghi `Chưa phân định`. Seed chưa phân định không góp phiếu cho hướng nào nhưng vẫn tính trong mẫu số 3. Không dùng bỏ phiếu để bỏ qua lỗi dữ liệu.
- **Chốt toàn cục:** trong từng kiểu cần `≥ 2/3` mức cùng nhãn ổn định để đề xuất A hoặc B (yêu cầu tồn tại qua nhiều cường độ, không phải kiểm định). Nếu có kiểu đạt A → chọn A giới hạn cho các ô đạt, báo riêng kiểu B; nếu không có kiểu đạt A mà có kiểu đạt B → chọn B; chọn C toàn bộ chỉ khi cả 12 ô hợp lệ đều C ổn định. Ô vi phạm Cổng 0 chặn quyết định chung cho tới khi khắc phục. Còn lại hoãn, báo trưởng nhóm.
- **Lưu trữ & kiểm toán:** lưu bảng phụ theo `kiểu × mức × seed` gồm tử số, mẫu số, `F, J, R, S, D, U, h, η_sparse, d̄_{s>0}, MAD_s(g_u), H_val,aff, H_val,aff^(1–2), H₃₂`, hai chiều chênh lệch theo nguồn, nhóm lịch sử và nhãn ở 3 mức độ nhạy; chỉ xuất số tổng hợp. Kèm SHA E1, SHA chạy, thời điểm, người duyệt, ngoại lệ và giới hạn. Không đổi `λ`, ngưỡng cờ, bộ sinh hay quy tắc chọn sau khi xem kết quả.

### 7. Các điểm cần Thiên Bảo duyệt (A1 · 2.0) trước khi merge E1

1. Xác nhận lịch sử PR #18 (`bf83ec4`), chưa ai xem số đo trọng số/phủ cờ trước khi khóa, cho phép chạy công thức chẩn đoán M3/M4/M6 trên train cho Bảng 4 (tách khỏi huấn luyện), và cho phép đọc riêng danh sách `user_id` của `val.parquet` để đếm người dùng duy nhất trong tập warm-val cho `H_val,aff`, `H_val,aff^(1–2)` và `H₃₂` (riêng đối sánh M3–M2). Chỉ xuất số tổng hợp, tuyệt đối không mở `test.parquet`.
2. Duyệt δ₄ = δ₅ = 10⁻⁶, α = 1, τ = 5, κ = 40, b = 0,00033, D ≥ 0,01, h ≤ 0,10, Cổng 0 theo từng d > δ₅ và sàng lọc warm-val 34/25. Duyệt riêng bốn điều kiện bổ sung giữ M3 (η ≥ 0,15, d̄ ≥ 0,01, MAD ≥ 0,05, H₃₂ ≥ 34) và quy trình độ nhạy.
3. Xác nhận thống nhất theo [DS300_Giao_viec_Buoc2.md §1](DS300_Giao_viec_Buoc2.md#L43-L48) (Hướng B/C bỏ M4–M6; bổ sung hàng `M3 với M2` vào Bảng 4), ghi ngày duyệt và merge PR `docs/B45-lock-thresholds` thành commit riêng trước khi bắt đầu E2 (`feat/B45-diagnostics`).

### 8. Bản bổ sung khóa E1b (23/12/2026) — Làm rõ định nghĩa thi hành & nhánh kiểm chứng cơ chế `M_n2`

*Giữ nguyên 100% các ngưỡng số đã khóa tại PR #19 (`e92e2a7`, merge SHA `cefb240`). Chỉ làm rõ các định nghĩa thi hành theo phản biện độc lập trước khi đo và đăng ký trước nhánh kiểm chứng cơ chế tách biệt `mechanism_n2`.*

#### 8.1. Lịch sử khóa, ngày giờ thực & khai báo ủy quyền (F7)

- **Ngày khóa thực của E1b:** `23/12/2026` (không lùi ngày về `22/12/2026`).
- **Chuỗi PR trước E1b trên `origin/main` (`4363da1`):**
  - PR #18 (`bf83ec4`): đã xem `results/b45/all_0core/header_checks.json` (chỉ kiểm tra cửa sổ thời gian `< t_val` và cặp thiếu bản ghi cờ; chưa xuất số đo phủ cờ/trọng số).
  - PR #19 (`e92e2a7`): Thiên Bảo merge vào `main` tại `cefb240` lúc `2026-12-23T12:10:21Z`.
  - PR #20 (`69f60e2`), PR #21 (`64a344e`), PR #22 (`4363da1`): đã merge trước E1b.
- **Ủy quyền & xác nhận tiền đăng ký:** ngày `23/12/2026`, Thiên Bảo không online nên giao Phúc Bảo tự xử lý hoàn tất khóa bổ sung E1b và chạy đo E2. Xác nhận tại thời điểm commit E1b: **chưa mở `results/attacks/all_0core/summary.json`, chưa mở `data/splits/all_0core/test.parquet`, chưa chạy `weight_diagnostics.py --full` hay `--include-flags-off` trên dữ liệu thật**.

#### 8.2. Chốt định nghĩa thi hành & độ chính xác số học (F2, F3, F4, F5, F6, F8)

- **Độ chính xác & phân loại ngưỡng:**
  - Toàn bộ `w₂, w₃, w₄, w₆`, `d`, `D`, `η_sparse`, `d̄_{s>0}`, `MAD_s(g_u)` tính trong `float64` từ công thức chưa làm tròn; đối chiếu biên `b` và `R` bằng số nguyên `q` và số hữu tỉ `Fraction`. `w₂` đối chiếu `trust_weight` (`float32`) trong dung sai `δ₄ = 10⁻⁶`.
  - `δ₄ = δ₅ = 10⁻⁶` là dung sai số học (`rtol = 0`, dấu `>` chặt). `b = 0,00033` (`F/J`: trung bình trên cặp; `R`: trung bình theo người — khác mẫu số), `D ≥ 0,01`, `h ≤ 0,10` và 4 ngưỡng M3 là **ngưỡng vận hành/sàng lọc**, không phải kiểm định thống kê. `34/25/128` là mốc cỡ mẫu tham khảo dưới giả định t ghép cặp hai phía (`α = 0,05`). Tham số `ε = 0,05` không kích hoạt vì `s ≤ 0,163` nên không cần thử độ nhạy `ε`.
- **`EQUIVALENT`:** đúng khi `Σq = 0` hoặc `c₀` không xác định hoặc `max(c) - min(c) ≤ 10⁻¹²` trên mọi cặp `s > 0` (tức cùng tổ hợp cờ `promo`/`burst`); không suy từ việc chưa cài mã.
- **`≥ 2 mức c hữu hiệu chênh quá δ₄`:** số giá trị `c` đại diện phân biệt trên các cặp `s > 0` tách nhau chặt `> δ₄` (đếm bằng thuật toán sắp xếp và tách ngưỡng `δ₄`).
- **`H_val,aff` và `H_val,aff^(1-2)`:** cố định tập warm-val `W = eval_warm_real_users(clean_train, val_user_ids)` (chỉ đọc duy nhất cột `user_id` của `val.parquet`, tuyệt đối cấm mở `test.parquet`) và nhóm lịch sử theo `clean_train`. Đếm người dùng duy nhất thuộc hợp loại trùng `M1_aff ∪ M2_aff` trên `Gốc` của **điều kiện có chèn** đang xét (báo riêng `M1_aff`, `M2_aff`, và phần giao).
- **Quy tắc M3 đã chốt (đánh giá 1 lần trên `Gốc` sạch):** giữ M3 khi đồng thời thỏa cả 5 điều kiện (trình bày kèm đối chiếu với điều kiện 1 tiêu chí của `DS300_Giao_viec_Buoc2.md §1`):
  1. `n(|w₃ − w₂| > δ₄) > 0`;
  2. `η_sparse = Σ|w₃ − w₂| / Σ(1 − w₂) ≥ 0,15`;
  3. `d̄_{s>0} = Σ_{s>0}|w₃ − w₂| / N_{s>0} ≥ 0,01`;
  4. `MAD_s(g_u) = Σ_{s>0} s·|g_u − ḡ_s| / Σ_{s>0} s ≥ 0,05`, trong đó `ḡ_s = Σ_{s>0} s·g_u / Σ_{s>0} s` (kỳ vọng theo cặp có trọng số `s`);
  5. `H₃₂ ≥ 34`: số người dùng duy nhất trong `W` có ít nhất một cặp gốc sạch thỏa `|w₃ − w₂| > δ₄` (tính `float64` chưa làm tròn).
  Thiếu dữ liệu bắt buộc thì hoãn (`Chua_phan_dinh`); có điều kiện không đạt thì bỏ M3 và ghi rõ lý do.
- **Độ nhạy, độ phân tán `h` & bộ seed:**
  - Độ nhạy chính A/B/C gồm đúng **3 cảnh đồng thời** `(0,5; 1; 2) × (b, D_min)` (giữ nguyên `δ, h, 34/25`); nếu đổi nhãn so với `×1`, ghi seed đó `Chua_phan_dinh` trước khi bỏ phiếu. Độ nhạy `τ ∈ {2, 10}` đánh dấu cờ `tau_config_dependent` báo cáo riêng (không tự thay cấu hình chính). Kết luận "ổn định" chỉ áp dụng trong tập tham số đã thử.
  - Danh sách tín hiệu kiểm `h ≤ 0,10`: `F` (theo user, theo item, và báo riêng theo dải phổ biến mục tiêu), `D` (theo user và theo item trên `|w₄ − w₆|`), và `R` (theo user). Tổng bằng `0` thì `h = N/A` và không được coi là đạt.
  - Cổng 0 bắt buộc đúng tập seed (`{0}` cho kiểu bình thường, `{0, 1, 2}` cho kiểu bất thường), không thiếu/trùng/thừa; thiếu hoặc sai bộ seed trả trạng thái `Chua_phan_dinh` (`incomplete_seed_matrix`).
  - Cờ bất thường trên `seed 0`: đổi nhãn theo độ nhạy `(b, D_min)`, hoặc trong 3 mức có `count(A) == 1` hoặc `count(B) == 1`, hoặc có tín hiệu vượt ngưỡng (`F ≥ b`, `D ≥ D_min`, `R ≥ b`) nhưng trượt `h ≤ 0,10`. `seed 0` chưa phân định vẫn nằm trong mẫu số 3 khi bỏ phiếu `≥ 2/3`. Khi quyết định toàn cục chọn **B**, báo cáo phải liệt kê rõ kiểu nào đạt B và nhãn của các ô C / `Chưa phân định`.

#### 8.3. Tách hai nhánh đo độc lập (F1 + Phương án 2)

- **Nhánh 1 — 12 ô gốc (`baseline`, giữ nguyên `recsys/attacks/generate.py`):**
  - Theo cấu trúc bộ sinh gốc (`filler_size = 1`, mỗi hồ sơ giả 2 sản phẩm khác nhau với 1 review/cặp, `promo = False`, `burst = False`, `λ_dup = 0`), mọi cặp chèn đều có `s = 0` nên **`F = J = 0`**, tức **Hướng A bất khả thi về mặt cấu trúc trên 12 ô gốc**.
  - Vì Hướng B và C đều bỏ M4–M6 (`DS300_Giao_viec_Buoc2.md §1`), quy tắc Hướng C trên Nhánh 1 là **`ALL_ZERO OR (max(F, J, R) < b)`** (không để `D` phát sinh thuần từ cặp gốc chặn C sang `Chưa phân định`; vẫn tính và báo cáo đầy đủ `D`, `M4–M6` của cặp gốc ở bảng phụ).
- **Nhánh 2 — Thí nghiệm cơ chế có kiểm soát `mechanism_n2` (`n_u = 2`: hỗn hợp `promo` + `burst`):**
  - Mục đích: kiểm chứng cơ chế trực tiếp của ESAR V2 (M4 vs M3 và M4 vs M6) khi hồ sơ giả ngắn thực sự phát sinh dấu hiệu `promo` và `burst` mà `flags.py` hiện hành bắt được. Báo cáo tách biệt hoàn toàn với Nhánh 1, **không dùng để suy diễn tỷ lệ gian lận thực tế trên Tiki và không dùng để đổi nhãn 12 ô gốc**.
  - Phạm vi: 4 kiểu nền (`random`, `average`, `bandwagon`, `observed`) × 3 mức (`1%, 3%, 5%`, lồng nhau) × `seed 0` (mở rộng `1, 2` nếu bất thường) = 12 ô cơ chế tách biệt.
  - Cấu tạo hồ sơ giả (giữ nguyên `generate_attack` cho tương tác, ID âm, mục tiêu, sản phẩm đệm, `ts` sớm nhất và `seed`):
    - Với hồ sơ `j` (`uid = FAKE_USER_ID_START - j`), đặt `pass_idx = (j // len(targets)) % 2` (bảo toàn tính lồng nhau `1% ⊂ 3% ⊂ 5%` và cân bằng ~50/50 theo từng mục tiêu ở cả hai dải `unpopular` và `mid`).
    - **`pass_idx == 0` (Nhóm `promo`):** 1 review mục tiêu có `content = f"săn sale ưu đãi {uid}"` (có từ khóa `promo`, hậu tố `uid` duy nhất để tránh kích hoạt chéo `dup_content`), `title = ""`, `had_phone = False`, `created_at = target_ts < t_val` (`s = 0,13`, `c = r_promo ≈ 0,6639`); `n_reviews = 1`.
    - **`pass_idx == 1` (Nhóm `burst`):** 2 review mục tiêu có `review_id` âm riêng biệt, đều có `created_at = target_ts < t_val`, `title = ""`, `had_phone = False`, không chứa từ khóa `promo` (review 1 giữ nguyên nội dung trung tính của kiểu nền, review 2 `content = ""`), kích hoạt `BURST_SAME_PRODUCT_MIN = 2` (`s = 0,033`, `c = r_burst ≈ 0,3443`). Bảng tương tác giữ nguyên 1 dòng `(uid, target_pid)` với `n_reviews = 2` và `ts = target_ts`.
    - Dòng đệm giữ nguyên 1 review và nội dung trung tính từ kiểu nền (`n_reviews = 1`), nên mỗi hồ sơ vẫn có đúng `n_u = 2` sản phẩm phân biệt (`τ/(n_u + τ) = 5/7`).
  - **Quy tắc quyết định Nhánh 2:** giữ đầy đủ `Cổng 0 → ALL_ZERO → A → B → C (dùng D_LOW OR EQUIVALENT) → Chưa phân định`, và **bắt buộc thêm 2 điều kiện chặt cho Hướng A**:
    1. `n_distinct_c_levels_tgt ≥ 2` (có ít nhất 2 mức `c` hữu hiệu chênh `> δ₄` ngay trên phạm vi `chen_muc_tieu`);
    2. `n_m4_m6_gt_delta4_tgt > 0` (có cặp `M4–M6` chênh `> δ₄` ngay trên phạm vi `chen_muc_tieu`).
    Nếu `F ≥ b` nhưng trượt một trong hai điều kiện trên, ghi lý do `target_m4_eq_m6_or_single_c` và phân loại `Chua_phan_dinh`. Báo cả mọi trường hợp không đạt Hướng A.

### 9. Bản bổ sung khóa E1c (23/12/2026) — Việc làm tiếp theo kết quả Nhánh 2

*Soạn theo yêu cầu của Thiên Bảo ngày 23/12/2026, **sau** khi có kết quả Nhánh 1 và **trước** khi cài hay đo Nhánh 2. Giữ nguyên mọi ngưỡng ở E1 và E1b.*

- **Nhánh 2 ra A** (theo quy tắc mục 6: có kiểu đạt A ổn định ở ít nhất 2/3 mức): mở **phần thử cơ chế ESAR** trong Stage 2, tách khỏi danh sách chính.
  - Dữ liệu: `mech_random` (kiểu nền `random`), ba mức 1%, 3%, 5%, seed 0, 1, 2. Chọn nền `random` vì sản phẩm đệm và nội dung nền không bật cờ nào, nên chỉ còn dấu hiệu `promo` và `burst` đã dựng.
  - Biện pháp: M0, M1, M2, M3, M4, M5, M6 trên MF-BCE; thêm M4, M5, M6 trên dữ liệu sạch.
  - Tham số cố định theo cấu hình chẩn đoán đã khóa: α = 1, τ = 5, κ = 40, m_promo = 79, m_burst = 21. M5 và M6 (c₀) khớp ngân sách với M4 trên train của từng điều kiện. **Không dò tham số.**
  - So sánh chính, khóa trước: M4 với M3, M4 với M5, M4 với M6, về lợi ích `macro_hit@10` và chi phí NDCG@10 trên dữ liệu sạch. Chỉ viết "M4 tốt hơn" khi khoảng tin cậy 95% của mức chênh lợi ích không chứa 0 và chi phí không cao hơn rõ. Còn lại viết "chưa thấy khác biệt rõ".
- **Nhánh 2 không ra A:** bỏ M4–M6 hoàn toàn, chỉ báo cáo bảng trọng số của Nhánh 2.
- **Dù ra kết quả nào:** không đổi nhãn Nhánh 1, không suy ra ESAR chống được tài khoản giả thật trên Tiki. Hồ sơ giả của Nhánh 2 được dựng để bật đúng các cờ đang dùng, nên kết quả chỉ nói về cơ chế.
- **Danh sách chính của Stage 2** (2a, 2b với M0, M1, `random_drop`, M2, M3, R-CE, T-CE) là phần chung của cả ba hướng và không phụ thuộc Nhánh 2.

## Điều kiện bàn giao số đo

- An Bình xác nhận quy tắc cờ, bản dữ liệu, bản chia, mốc thời gian, báo cáo Stage 1 đủ 144 lượt với `tam_thoi=false` và tình trạng B3.
- Thiên Bảo xác nhận kiểm thử A2, gộp cờ, cấu hình, phạm vi thử ESAR, dung sai và tiêu chí quyết định trước khi xem kết quả.
- Phú Cường cung cấp nội bộ cặp train sạch và có chèn tương ứng, kịch bản, seed, ánh xạ mục tiêu/đệm và thống kê cờ đúng đơn vị.
- Phúc Bảo cập nhật trạng thái E1, kiểm tra mẫu số E2 và tổng hợp giới hạn. Bàn giao mẫu độc lập với kết quả E1 và việc duyệt ESAR.

## Kiểm tra trước khi diễn giải

- [ ] Kiểm tra giao và vai trò thiếu. Chỉ khi phân hoạch đầy đủ mới có N chèn = N mục tiêu + N đệm. Không cộng ba hàng hoặc cộng số hồ sơ hai vai trò.
- [ ] Ô cặp thiếu bản ghi cờ: chỉ đạt khi đối chiếu khóa chạy được và cả bốn phạm vi ghi 0; thiếu lớn hơn 0 hoặc nguồn chỉ còn số liệu đã điền thì dừng hoặc ghi rõ giới hạn, không điền False/0.
- [ ] Ô cửa sổ thời gian review chèn: chỉ đo khi trạng thái Đạt, tức mọi review chèn có mốc hợp lệ `< t_val` và đủ đối soát với nguồn bằng chứng tổng hợp.
- [ ] Tử số từ 0 đến mẫu số. Tổng cờ riêng có thể vượt N. Gộp các phần rời nhau bằng tổng tử chia tổng mẫu.
- [ ] M2 có s = 0 thì w = 1. Trước làm tròn, kiểm P ≈ N × (1 − trung bình w) khi N dương, lưu ý w kiểu float32.
- [ ] Mỗi hồ sơ có cặp thuộc đúng một nhóm. Đối soát tổng N và P theo nhóm với bảng 2, tổng tần số n_u với H chèn. Xác minh khóa thiếu và cùng bản chia ở bảng 5.
- [ ] Bảng 4–5: đối soát riêng từng phía `|bên| = G + chỉ bên`; cặp chỉ có một phía không cộng vào G, không đếm hai lần.
- [ ] Giữ trạng thái chờ cho mọi trường ESAR chưa duyệt. Thiếu phép so, B3 chưa chốt hoặc mốc thời gian chưa tin cậy thì chưa đủ căn cứ quyết định. Không đặt ngưỡng sau khi thấy số đo.

## Quyết định của nhóm theo §4.5

Kịch bản đã kiểm tra: `all_0core`, 4 kiểu × 3 mức × seed 0, 1, 2 (36 ô) · Bằng chứng: Biên bản bên dưới · Giới hạn: mục 4 của biên bản · Quyết định theo luật: **Hoãn**; trưởng nhóm cho chạy phạm vi chung của B và C như ngoại lệ · Người xác nhận và ngày: Thiên Bảo, 23/12/2026

## Biên bản B4.5 · 23/12/2026

### 1. Kết quả

**Theo luật đã khóa (E1 và E1b, Nhánh 1), B4.5 cho kết quả "Chưa phân định" và phải hoãn, báo trưởng nhóm.** Nhánh 2 `mechanism_n2` cho kết quả riêng ở mục 7. Cả 36 ô qua Cổng 0. Ở ngưỡng chính, ô nào cũng đạt nhãn B, nhưng nhãn đổi khi nhân đôi ngưỡng nên không được tính là ổn định (mục 6).

| Hệ số ngưỡng | b | Nhãn 36 ô | Lý do |
|---|---:|---|---|
| ×0,5 | 0,000165 | B | R vượt b |
| ×1 (chính) | 0,00033 | B | R vượt b |
| ×2 | 0,00066 | C | F, J, R đều thấp hơn b |

| Đại lượng (mọi ô như nhau) | Giá trị | Tử số / mẫu số |
|---|---:|---|
| F, J: mức phạt trên cặp chèn | 0 | 0 / số cặp chèn của ô |
| R: mức phạt trung bình mỗi người gốc | 0,000600 | 118,99 / 198.339 |
| S: phần mức phạt rơi vào người gốc | 1 | 243,843 / 243,843 |
| D: phần mức phạt M4 chia khác M6 | 0,0433 | 10,551 / 243,843 |
| U: thay đổi trọng số M2 trên người gốc | 0 | 0 cặp đổi trong 278.320 |
| h của R; h của D theo hồ sơ, theo sản phẩm | 0,0014; 0,0029; 0,0174 | đều ≤ 0,10 |
| Người warm-val chịu tác động (M1 / M2 / hợp) | 304 / 247 / 304 | trong 6.447 |
| Phần của hợp có 1–2 cặp train | 101 | trong 304 |

Kiểm tra với τ = 2 và τ = 10 cho cùng bộ nhãn. Bỏ người đóng góp lớn nhất, R còn 0,000599. Bỏ hồ sơ hoặc sản phẩm lớn nhất, D còn 0,0432 và 0,0422.

### 2. Điều đã chắc

- **Không thể là hướng A.** A cần F ≥ b, trong khi F = 0 ở cả 36 ô. Trust Weight (M2) không giảm trọng số của cặp chèn nào, nên M3–M6 cũng vậy vì cùng dùng một điểm phạt.
- **Lựa chọn còn lại chỉ là B hoặc C, và hai hướng này có cùng phạm vi Stage 2:** đều bỏ M4–M6, giữ sáu mô hình và M0, M1, `random_drop`, M2, R-CE, T-CE; M3 xét riêng ở mục 3. Khác nhau ở chỗ B cho phép phân tích chi phí trên người gốc như một kết luận chính.
- **Toàn bộ mức phạt M2 rơi vào người gốc.** Người gốc ở đây không mặc nhiên là người vô hại.
- **Cờ `dup_content` bật trên 100% cặp chèn của `observed`** và 0% ở ba kiểu còn lại. Vì λ_dup = 0, M2 bỏ qua cờ này. M1 (lọc cứng) thì bỏ hết cặp chèn của `observed`.
- **Hồ sơ chèn không làm ai mất thêm lịch sử:** số người gốc mất hết lịch sử do M1 là 2.350 (2.191 + 84 + 75) ở cả hai điều kiện, mới mất hết là 0.

### 3. Chỉ số xét giữ M3 (gốc sạch)

| Điều kiện | Giá trị | Mốc | Đạt |
|---|---:|---:|---|
| Số cặp có trọng số M3 khác M2 | 5.726 | > 0 | có |
| η_sparse | 0,5833 (142,24 / 243,84) | 0,15 | có |
| d̄ trên cặp s > 0 | 0,0248 (142,24 / 5.726) | 0,01 | có |
| MAD_s(g_u) | 0,2100 | 0,05 | có |
| H₃₂ | 247 | 34 | có |

Cả năm điều kiện vẫn đạt khi nhân từng ngưỡng với 0,5 và 2, và ở τ = 2, 10. Kết quả này chỉ có hiệu lực nếu trưởng nhóm cho chạy phạm vi chung của B và C.

### 4. Giới hạn và khai báo kiểm toán

- **36 ô không phải 36 bằng chứng độc lập.** Điểm phạt trên cặp chèn bằng 0 và cờ của người gốc không đổi, nên mọi chỉ số lặp lại đúng giá trị của train sạch. Chạy thêm seed không giúp phân định.
- **Độ phủ cờ đã lộ trước khi ngưỡng được merge.** Commit `18cb372` (22/12, 22:41) có số cờ trên hồ sơ chèn trong `results/attacks/all_0core/summary.json` và bảng T5. PR #19 khóa ngưỡng được merge lúc 19:10 ngày 23/12 (`cefb240`), không đổi nội dung kể từ commit `e92e2a7`. Người chạy phép đo đã thấy bảng T5 trước khi đo.
- **Giờ của commit `e92e2a7` không đáng tin:** ghi 03:18–03:44 ngày 22/12, trong khi commit cha `b4ac994` ghi 16:03 cùng ngày. Không dùng mốc này để chứng minh thứ tự.
- **Lượt đo đầu xong lúc 19:31 ngày 23/12, trước khi E1b được merge lúc 19:37** (commit `2a785fd` ghi 19:29). Hai việc do hai người làm riêng và kết quả chưa được chia sẻ trước đó. Sau khi có E1b, phép đo được chạy lại lúc 19:56: mọi chỉ số giữ nguyên, nhãn ở hệ số ×2 đổi từ "Chưa phân định" sang C do E1b sửa điều kiện C, kết luận chung vẫn là hoãn.
- **E1b do Phúc Bảo tự merge** và ghi là được trưởng nhóm ủy quyền (mục 8.1). Thiên Bảo xác nhận ngày 23/12/2026: Phúc Bảo có toàn quyền như trưởng nhóm.
- **Căn cứ duyệt:** việc trưởng nhóm merge PR #19 được hiểu là duyệt các điểm ở mục 7, gồm bốn điều kiện M3 và quyền đọc cột `user_id` của validation. Trưởng nhóm cần xác nhận lại.
- 64/230 nhãn dùng để ước lượng λ (27,83%) thuộc review từ `t_val` trở đi.
- Phép đo chỉ nói về trọng số, chưa nói gì về NDCG hay hit ratio. Không đọc `test.parquet`.

### 5. Đề nghị trưởng nhóm quyết định

*Ngày 23/12/2026, Thiên Bảo yêu cầu chạy toàn bộ Bước 3, tức Phương án 1, và thêm phần thử ESAR theo E1c.*

- [x] **Phương án 1 (đề xuất):** giữ kết luận "Chưa phân định" và cho chạy Stage 2 theo phạm vi chung của B và C như một **ngoại lệ của trưởng nhóm**. Phần chi phí trên người gốc ghi là phân tích thăm dò. Lý do: A bất khả thi trên 12 ô gốc, và B hay C cũng dẫn tới cùng danh sách lượt chạy.
- [ ] **Phương án 2:** giữ hoãn, Stage 2 chỉ chạy 2a (không biện pháp phòng thủ).

Không sửa ngưỡng hay hệ số độ nhạy để đổi nhãn sau khi đã thấy số.

### 6. Nguồn chạy

- Lệnh: `python -m recsys.experiments.b45_tables --seeds 0` (tự chạy thêm seed 1, 2 vì cả bốn kiểu có nhãn đổi theo độ nhạy).
- Kết quả: [b45_tables.md](../results/b45/all_0core/b45_tables.md) (5 bảng của seed 0, nhãn mọi seed), [b45_tables.json](../results/b45/all_0core/b45_tables.json) (đủ 36 ô, tử số, mẫu số, mã băm dữ liệu và script).
- Commit nền `e6529fc`; script chưa commit lúc chạy nên JSON ghi thêm SHA-256 của script. Các lượt chạy lại cho số giống hệt nhau. R, D, c₀, η_sparse, d̄, MAD và H₃₂ trên train sạch được tính lại bằng đoạn mã riêng và khớp.

### 7. Kết quả Nhánh 2 (`mechanism_n2`) · 23/12/2026

**Hướng A, ổn định ở cả 12 ô (4 kiểu nền × 3 mức, seed 0).** Nhãn không đổi ở ba hệ số ngưỡng và ở τ = 2, 10, nên không phải chạy thêm seed. Mọi ô qua Cổng 0.

| Mức | F | J | R | S | D | Cặp mục tiêu có M4 khác M6 |
|---|---:|---:|---:|---:|---:|---:|
| 1% | 0,0819 | 0,0410 | 0,000600 | 0,600 | 0,0498 | 1.983 / 1.983 |
| 3% | 0,0816 | 0,0408 | 0,000600 | 0,334 | 0,0470 | 5.950 / 5.950 |
| 5% | 0,0815 | 0,0408 | 0,000600 | 0,232 | 0,0446 | 9.917 / 9.917 |

- Bốn kiểu nền cho cùng số vì cờ chỉ phụ thuộc phần review được dựng. Đây **không phải bốn bằng chứng độc lập**.
- Hướng A ở đây gần như là hệ quả của cách dựng hồ sơ: mỗi hồ sơ bật đúng một trong hai cờ có λ > 0. Kết quả chỉ xác nhận công thức có đủ chỗ để tạo khác biệt, chưa nói gì về hit ratio.
- Ở mức 1%, 60% mức phạt vẫn rơi vào người gốc.
- Luật E1c (việc làm tiếp theo kết quả) được commit ở `84366a1` trước khi cài và đo Nhánh 2. Phép đo chạy từ commit `77287a2`.
- Nguồn: [b45_mechanism.md](../results/b45/all_0core/b45_mechanism.md), [b45_mechanism.json](../results/b45/all_0core/b45_mechanism.json). Lệnh: `python -m recsys.experiments.b45_tables --seeds 0 --mechanism`.
