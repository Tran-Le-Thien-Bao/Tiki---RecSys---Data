# DS300 E2 · Phiếu kiểm tra tín hiệu B4.5

**Mẫu chưa đo** dành cho Phúc Bảo theo [Bước 1](DS300_Giao_viec_Buoc1.md) và [đề xuất §4.4–4.5](ESAR_V2_PROPOSAL.md). Chỉ điền số tổng hợp trên train sau khi nhóm nghiệm thu Bước 1 và cho phép đo. Không dùng tập test. Không đưa khóa cá nhân, nội dung review hoặc bảng nối vào phiếu.

## Cách lập phiếu

Sao chép khối khóa sau cùng **từng bảng** cho mỗi lượt. Nếu nhập chung nhiều lượt, đưa toàn bộ khóa vào từng hàng. Bảng 5 ghi cả hai điều kiện của cùng lượt. Kiểm tra riêng từng seed trước khi tổng hợp.

> Bản dữ liệu ___ · Bản chia ___ · SHA mã ___ · t_val và múi giờ ___ · Phiên bản cấu hình ___
> Kiểu tấn công ___ · Mức ___ · Seed ___ · Điều kiện (sạch / có chèn) ___ · Đường dẫn kết quả tổng hợp ___

Kịch bản được duyệt ___ · Danh sách seed ___ · Dung sai tuyệt đối δ cho bảng 4 ___ và bảng 5 ___ · Ngày khóa trước phép so ___.

[Miền cấu hình](../recsys/config.py#L102-L114) gồm `random`, `average`, `bandwagon`, `observed`. Mức 1%, 3%, 5% tính bằng số hồ sơ giả chia số người dùng train gốc. Chưa chọn bản dữ liệu hay tổ hợp chạy. Dấu **—** là chưa đo, **N/A** là không áp dụng hoặc mẫu số bằng 0 (ghi lý do). Chỉ ghi 0 khi đã kiểm chứng. Mỗi tỷ lệ ghi dạng tử số / mẫu số (phần trăm).

## Từ điển và tập đếm

- Review là một bản ghi gốc của nguồn tương ứng. Hồ sơ H đếm tài khoản phân biệt. N đếm khóa `(user_id, product_id)` phân biệt trong train trước lọc theo phạm vi của hàng. Nhiều review có thể cùng một cặp.
- Sau khi A2 đạt, lấy review thật có `created_at < t_val`. Kiểm tra mọi review chèn cũng trước mốc, dừng nếu thiếu thời gian hoặc sai cửa sổ; ghi kết quả vào ô minh chứng cửa sổ thời gian bên dưới. Tính lại cờ riêng cho điều kiện sạch và cho nguồn thật gộp với chèn. [Gộp từng cờ bằng any](../recsys/mitigation/flags.py), rồi [gắn vào train](../recsys/mitigation/trust.py#L17-L61). Kiểm khóa cờ duy nhất, giữ số dòng và thứ tự, kiểm tra số cặp thiếu bản ghi cờ trước khi mã mặc định False và ghi vào ô kiểm tra cặp thiếu bản ghi cờ bên dưới.
- Tính s, w và c nếu được duyệt trước khi nối nguồn và vai trò để kiểm toán. Không dùng dấu ID hay nhãn mô phỏng để tính trọng số. Gốc là cặp thật trong điều kiện đang xét. Mục tiêu và đệm là hai tập con của chèn toàn bộ. Ở điều kiện sạch, các hàng chèn là N/A.
- Lịch sử n_u là số sản phẩm phân biệt trên toàn hồ sơ trước lọc và trước giảm trọng số. Cố định người thật theo train sạch, hồ sơ giả theo toàn bộ phần chèn của lượt, kể cả khi xét riêng vai trò. Chia nhóm 1–2, 3–5, trên 5.

### Ô kiểm tra cặp thiếu bản ghi cờ

Ghi cho từng phạm vi, với N là số khóa `(user_id, product_id)` phân biệt trong train trước lọc (trước M1) theo phạm vi của hàng, cùng mẫu số N với bảng 1.

Đo ngày 22/12/2026 trên `all_0core`, seed 0 (số đếm ở [header_checks.json](../results/b45/all_0core/header_checks.json)). Cả 4 kiểu cho cùng N ở cùng mức. Cột "mọi cờ tắt" để trống: đó là số đo độ phủ cờ, chỉ điền sau khi khóa ngưỡng A/B/C (việc 2.0).

| Phạm vi | Điều kiện | Cặp thiếu bản ghi cờ / N (%) | Cặp đủ bản ghi nhưng mọi cờ tắt / N (%) | Trạng thái |
|---|---|---:|---:|---|
| Gốc | Sạch và mọi lượt chèn | 0 / 278320 (0%) | ___ | Đạt |
| Chèn toàn bộ | Mức 1% | 0 / 3966 (0%) | ___ | Đạt |
| Chèn toàn bộ | Mức 3% | 0 / 11900 (0%) | ___ | Đạt |
| Chèn toàn bộ | Mức 5% | 0 / 19834 (0%) | ___ | Đạt |
| Chèn mục tiêu | Mức 1% | 0 / 1983 (0%) | ___ | Đạt |
| Chèn mục tiêu | Mức 3% | 0 / 5950 (0%) | ___ | Đạt |
| Chèn mục tiêu | Mức 5% | 0 / 9917 (0%) | ___ | Đạt |
| Chèn đệm | Mức 1% | 0 / 1983 (0%) | ___ | Đạt |
| Chèn đệm | Mức 3% | 0 / 5950 (0%) | ___ | Đạt |
| Chèn đệm | Mức 5% | 0 / 9917 (0%) | ___ | Đạt |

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

[Thống kê bộ sinh](../recsys/attacks/generate.py#L252-L262) đếm review giả, còn [Stage 2](../recsys/experiments/stage2.py#L358-L366) đếm dòng train có cờ. Chỉ coi dòng là cặp khi khóa duy nhất. Nếu bổ sung số cờ review, ghi riêng theo đơn vị review với mẫu số review cùng nguồn.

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

**Toàn bảng chờ duyệt ESAR.** M3 là V1, M4 là V2, M6 là V2 với c cố định. Thiếu quy tắc c hoặc M6 thì chưa kiểm chứng được phép so liên quan.

| Phạm vi | So sánh | Cặp ghép được G | Chỉ có bên trái | Chỉ có bên phải | Dung sai δ | Số cặp có chênh lệch tuyệt đối > δ | Chênh lệch tuyệt đối TB | Lớn nhất |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| — | M4 với M2 | — | — | — | — | — | — | — |
| — | M4 với M3 | — | — | — | — | — | — | — |
| — | M4 với M6 | — | — | — | — | — | — | — |

Lặp theo phạm vi. Cố định khóa lượt và điều kiện, chỉ thay phương pháp. Quy ước hai phía: M4 với M2 thì trái = M4, phải = M2; M4 với M3 thì trái = M4, phải = M3; M4 với M6 thì trái = M4, phải = M6. Ghép một-một trên khóa cặp trước lọc, dừng nếu trùng khóa. Gọi `K_trái`, `K_phải` là tập khóa cặp của hai phía cùng lượt, điều kiện và phạm vi; `G = |K_trái ∩ K_phải|`, chỉ có bên trái = `|K_trái \ K_phải|`, chỉ có bên phải = `|K_phải \ K_trái|`. Đối soát bắt buộc: `|K_trái| = G + chỉ trái`, `|K_phải| = G + chỉ phải`, và `|K_trái|`, `|K_phải|` khớp mẫu số N cùng phạm vi của bảng trọng số tương ứng (ghi rõ và xử lý nếu lệch). Hai cột thiếu rời nhau; không cộng chúng vào G hay vào thống kê chênh lệch, không đếm một cặp ở cả hai phía. Đặt d là trị tuyệt đối của hiệu hai w. Đếm d > δ, tính Σd / G và max(d) trên toàn giao, kể cả d bằng 0; mẫu số của trung bình là G, không phải N của một phía hay tổng hai phía. Khi G bằng 0 ghi N/A cho trung bình và cực đại. d và δ cùng đơn vị với w. Không điền 0 cho cột thiếu khi chưa kiểm chứng.

## Bảng 5 · Thay đổi trên người thật

| Nhóm lịch sử gốc | Người thật ban đầu | Cặp gốc ghép được G | Chỉ có bên trái (sạch) | Chỉ có bên phải (có chèn) | Cặp đổi ít nhất một cờ | Cặp đổi w của M2 | Người mất hết lịch sử M1 khi sạch | Người mất hết lịch sử M1 khi có chèn | Người mới mất hết lịch sử |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1–2 | — | — | — | — | — | — | — | — | — |
| 3–5 | — | — | — | — | — | — | — | — | — |
| Trên 5 | — | — | — | — | — | — | — | — | — |

Giữ cố định bản chia, cấu hình, mốc và nhóm lịch sử gốc. Ghép như bảng 4 giữa sạch và có chèn, chỉ lấy cặp gốc trước M1. Hai phía: trái = điều kiện sạch, phải = điều kiện có chèn, cùng người thật và khóa cặp gốc `(user_id, product_id)` trước M1. Gọi `K_sạch`, `K_chèn` là tập khóa cặp gốc của từng phía trong nhóm; `G = |K_sạch ∩ K_chèn|`, chỉ có bên trái = `|K_sạch \ K_chèn|`, chỉ có bên phải = `|K_chèn \ K_sạch|`. Đối soát bắt buộc theo từng nhóm: `|K_sạch| = G + chỉ trái`, `|K_chèn| = G + chỉ phải`, và các tổng này khớp mẫu số cặp gốc của từng phía trước M1 (ghi rõ nếu lệch); không đếm cặp thiếu vào G, không đếm một cặp ở cả hai phía. Trên G cặp, đếm riêng số có ít nhất một cờ đổi và số có chênh lệch tuyệt đối w của M2 vượt δ đã khóa; một cặp có thể vào cả hai cột nhưng không cộng hai cột làm số cặp duy nhất. Báo thiếu từng phía và xác minh trước khi kết luận.

M1 bỏ cặp có bất kỳ cờ nào. Với mỗi người thật ban đầu, đếm cặp còn lại sau M1 ở từng điều kiện, giữ cả người không còn cặp trong mẫu số H ban đầu của nhóm. Hai cột mất hết đếm người còn 0 cặp ở từng điều kiện. Cột cuối đếm trực tiếp người còn cặp khi sạch và hết cặp khi có chèn, không trừ hai tổng. Tách tác động gián tiếp lên cặp thật khỏi phạt trực tiếp lên cặp chèn.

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

Kịch bản đã kiểm tra ___ · Bằng chứng ___ · Giới hạn ___ · Quyết định ___ · Người xác nhận và ngày ___.
