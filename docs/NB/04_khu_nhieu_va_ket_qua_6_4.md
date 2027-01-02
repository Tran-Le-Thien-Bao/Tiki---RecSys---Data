# 4.Y & 6.4. Khử nhiễu hàm mất mát (R-CE, T-CE) và kết quả giảm nhẹ trên MF-BCE (NB03 · RQ4 nhánh gốc)

> **Phụ trách:** Trần Nguyễn Nhật Bảo (`NB`) · **Vị trí ACL:** Phần phương pháp khử nhiễu ở Mục 4 (sau Filter/Trust của AB) và Mục 6.4 (Kết quả chi phí–lợi ích nhánh gốc Stage 2b, kèm **Bảng T6a** và **Hình H5a**).

---

## Phần A — Phương pháp khử nhiễu hàm mất mát (cho Mục 4)

Bên cạnh các biện pháp dựa trên bộ gắn cờ (`Filter`, `Trust`, `ESAR`), nghiên cứu khảo sát hai phương pháp khử nhiễu hàm mất mát trên nền `MF-BCE` theo \citet{wang2021denoising} (triển khai tại `recsys/mitigation/denoise.py`), không phụ thuộc vào từ khóa hay quy tắc gắn cờ:

1. **R-CE (Reweighted Cross-Entropy):** Với xác suất dự đoán $p_{ui} = \sigma(\hat{y}_{ui})$, R-CE nhân thêm trọng số $p_{ui}^\beta$ cho mẫu dương ($y_{ui} = 1$) và $(1 - p_{ui})^\beta$ cho mẫu âm ($y_{ui} = 0$), với $\beta \ge 0$ (làm tròn kẹp dưới tại $10^{-6}$ để ổn định số học). Khi $\beta > 0$, các mẫu dương có xác suất dự đoán thấp (mất mát BCE cao) bị giảm trọng số đóng góp vào gradient.
2. **T-CE (Truncated Cross-Entropy):** Giữ nguyên toàn bộ mẫu âm trong mini-batch và loại bỏ tỷ lệ $d(t)$ các mẫu dương có mất mát BCE lớn nhất ở bước cập nhật $t$. Tỷ lệ loại tăng dần theo lịch `drop_rate_schedule`:
   $$d(t) = d_{\max} \cdot \min\left(1, \frac{t}{T_{\text{gradual}}}\right)^{\gamma}$$
   với $d_{\max}$ là `drop_rate`, $T_{\text{gradual}}$ là `num_gradual` và $\gamma$ là `exponent`.

**Chọn siêu tham số trên `validation` sạch (biên bản D2):** Trên `all_0core` sạch (`val`, `seed=0`, `mf_bce` với `factors=64, lr=1e-3, epochs=40, neg_per_pos=4`), cấu hình gốc `M0` đạt $\mathrm{NDCG@10} = 0{,}01617$. Với R-CE, nhóm thử $\beta \in \{0{,}5; 1{,}0; 1{,}5; 2{,}0\}$ và chọn `RCE_PARAMS = {"beta": 0.5}` ($\mathrm{NDCG@10} = 0{,}01600$), vì các giá trị $\beta \ge 1{,}0$ làm chất lượng sụt mạnh xuống $0{,}00432$ ($\beta=1{,}0$) và $0{,}00262$–$0{,}00264$ ($\beta=1{,}5; 2{,}0$). Với T-CE, cố định `num_gradual = 1000`, `exponent = 1.0` và thử `drop_rate` $\in \{0{,}1; 0{,}2; 0{,}3\}$; nhóm chọn `TCE_PARAMS = {"drop_rate": 0.1, "num_gradual": 1000, "exponent": 1.0}` ($\mathrm{NDCG@10} = 0{,}01496$, cao nhất trong ba mức). Cả hai giá trị được chọn đều là giá trị nhỏ nhất trong lưới thử.

**Giả định khi áp dụng vào tương tác giả:** R-CE và T-CE giả định rằng các tương tác nhiễu (bao gồm tương tác giả) khó khớp nên có mất mát huấn luyện cao hơn tương tác gốc. Giả định này có thể không đúng với hồ sơ giả: hồ sơ có cấu trúc lặp lại có thể dễ khớp và có mất mát thấp, trong khi tương tác gốc của người dùng ít lịch sử lại có thể có mất mát cao. Nghiên cứu chưa đo mất mát theo từng nhóm nên chưa kiểm chứng trực tiếp giả định này.

---

## Phần B — Kết quả 6.4: Chi phí và lợi ích trên MF-BCE (nhánh gốc Stage 2b)

### 1. Quy ước thước đo và nguồn số liệu

Số liệu được trích và tái tính trực tiếp từ 147 lượt chạy Stage 2b (`all_0core`, `mf_bce`, tập `test`, 3.329 người dùng *warm*, 20 sản phẩm mục tiêu $\times$ 3 seed = 60 cặp `(seed, product_id)`, nguồn `results/stage2/stage2b_summary.json`, đối chiếu cùng `results/stage2/stage2b_tables.md`). Theo quy ước tại `PC03` và mã tổng hợp `recsys/experiments/stage2b_report.py`:
- **Chi phí chất lượng sạch:** $C_d = \mathrm{NDCG@10}_{\text{sạch}}(M_0) - \mathrm{NDCG@10}_{\text{sạch}}(d)$ (hiệu có dấu trên thang $\mathrm{NDCG@10}$; $C_d > 0$ nghĩa là biện pháp làm giảm chất lượng sạch so với `M0`).
- **Mức tăng đẩy hạng khi chèn:** $L_d = \mathrm{MacroHit@10}_{\text{chèn}}(d) - \mathrm{MacroHit@10}_{\text{sạch}}(d)$ (**hiệu có dấu** trên thang tỷ lệ gốc, $L_d \in [-1, 1]$; nhân 100 để đổi sang **điểm phần trăm**; $L_d > 0$ nghĩa là chèn hồ sơ làm tăng mức xuất hiện của sản phẩm mục tiêu).
- **Lợi ích giảm đẩy hạng:** $B_d = L_0 - L_d$ (**hiệu có dấu** trên thang tỷ lệ gốc, $B_d \in [-2, 2]$; nhân 100 để đổi sang **điểm phần trăm**; $B_d > 0$ nghĩa là biện pháp giảm mức đẩy hạng so với `M0`, $B_d < 0$ nghĩa là đẩy hạng tăng mạnh hơn `M0`).
- **Chênh lệch chất lượng khi chèn (so với `M0`):** $\Delta\mathrm{NDCG@10}_{\text{chèn}}(d) = \mathrm{NDCG@10}_{\text{chèn}}(d) - \mathrm{NDCG@10}_{\text{chèn}}(M_0)$, ghép cặp theo người dùng ở **cùng kịch bản và mức chèn** ($\Delta\mathrm{NDCG@10}_{\text{chèn}} < 0$ nghĩa là biện pháp có chất lượng xếp hạng khi chèn thấp hơn `M0`). Lưu ý phân biệt đại lượng đối chứng với `M0` này với $\Delta\mathrm{NDCG@K} = \mathrm{NDCG@K}_{\text{chèn}} - \mathrm{NDCG@K}_{\text{sạch}}$ (chèn trừ sạch) dùng trong nhánh 2a (`PC05`).

Mọi kiểm tra KTC 95% (chứa 0 hay không) đều xét trên **số chưa làm tròn** trong `results/stage2/stage2b_summary.json`. Khi KTC 95% chứa 0, kết luận là *chưa phân định được tác động* (không khẳng định khác 0 hoặc tương đương).

### 2. Bảng T6a — Chi phí sạch và lợi ích giảm đẩy hạng ở mức chèn 5%

Từ đây, số liệu trong thân bài dùng đơn vị $\times 10^{-3}$. Bảng đầy đủ cho ba mức 1%, 3%, 5% nằm ở Phần C (phụ lục).

| Biện pháp | Chi phí sạch $C_d$ | $B_d$, `observed` 5% | $B_d$, `bandwagon` 5% |
|---|---|---|---|
| `M1 (Filter)` | $-$0,40 [$-$1,82; 1,20] | **17,97 [17,03; 19,02]** | **$-$1,77 [$-$3,00; $-$0,46]** |
| `random_drop` | $-$0,58 [$-$2,22; 1,13] | 1,38 [$-$0,13; 2,74] | $-$1,09 [$-$2,28; 0,20] |
| `M2 (Trust)` | $-$0,02 [$-$0,15; 0,12] | 0,09 [$-$0,02; 0,19] | $-$0,04 [$-$0,10; 0,03] |
| `M3 (ESAR V1)` | $-$0,03 [$-$0,10; 0,02] | **0,08 [0,00; 0,16]**$^{\dagger}$ | $-$0,03 [$-$0,10; 0,04] |
| `R-CE` ($\beta=0{,}5$) | $-$0,27 [$-$0,83; 0,25] | **$-$0,66 [$-$1,12; $-$0,20]** | **$-$0,54 [$-$0,88; $-$0,20]** |
| `T-CE` ($d_{\max}=0{,}1$) | $-$0,01 [$-$0,75; 0,81] | **1,27 [0,69; 1,85]** | **0,68 [0,30; 1,09]** |

*Bảng T6a: Chi phí chất lượng sạch $C_d$ và lợi ích giảm đẩy hạng $B_d$ trên `MF-BCE` (`all_0core`, `test`), đơn vị $\times 10^{-3}$, KTC 95% trong ngoặc vuông; **in đậm** khi KTC không chứa 0 theo số chưa làm tròn. `M0` có $\mathrm{NDCG@10}$ sạch là 10,89; mức đẩy hạng $L_0$ ở 5% là 17,97 (`observed`) và 9,73 (`bandwagon`), cùng đơn vị. $^{\dagger}$ Cận dưới dương nhưng sát 0, xem Phần C.*

### 3. Phân tích đánh đổi chi phí – lợi ích (Hình H5a)

Hình **H5a** (`figures/H5a_chi_phi_loi_ich_2b.pdf`) đối chiếu $C_d$ và $B_d$ ở cả ba mức chèn. Trục $B_d$ của hình dùng điểm phần trăm (1 điểm % $= 10 \times 10^{-3}$).

1. **Chi phí sạch chưa phân biệt được khỏi 0.** KTC 95% của $C_d$ chứa 0 ở cả sáu biện pháp. Kết quả này không chứng minh các biện pháp không có chi phí.
2. **Lọc theo cờ chỉ có lợi khi hồ sơ giả kích hoạt cờ.**
   - Với `observed`, hồ sơ giả mang cờ `dup_content` nên `M1 (Filter)` loại được toàn bộ: $L_d$ về 0 và $B_d = L_0$ ở cả ba mức 1%, 3%, 5% (1,50; 8,88; 17,97). $\Delta\mathrm{NDCG@10}_{\text{chèn}}$ so với `M0` chưa phân biệt được khỏi 0.
   - Với `bandwagon`, hồ sơ giả không kích hoạt cờ. `M1` chỉ loại 6.999 cặp gốc và bỏ sót hồ sơ giả, nên $B_d$ âm ở mức 3% ($-$1,05 [$-$1,84; $-$0,28]) và 5% ($-$1,77 [$-$3,00; $-$0,46]). $\mathrm{NDCG@10}$ khi chèn cũng thấp hơn `M0` ở hai mức này ($-$1,91 [$-$3,45; $-$0,35] và $-$1,64 [$-$3,16; $-$0,05]).
   - So trực tiếp với `random_drop` (loại ngẫu nhiên cùng số cặp), `M1` có lợi ích cao hơn ở `observed` 5%, với hiệu $B_d$ (`M1` trừ `random_drop`) là 16,59 [15,71; 17,55]. Ở `bandwagon`, `M1` kém hơn `random_drop` ở mức 1% ($-$0,29 [$-$0,45; $-$0,12]) và 3% ($-$0,85 [$-$1,66; $-$0,11]); ở mức 5% chưa phân định được ($-$0,69 [$-$2,19; 0,71]).
   - Loại ngẫu nhiên cũng có chi phí: `random_drop` làm $\mathrm{NDCG@10}$ khi chèn thấp hơn `M0` ở `observed` 3% ($-$1,65 [$-$3,10; $-$0,12]) và 5% ($-$2,33 [$-$3,85; $-$0,81]).
   - `M2 (Trust)` có KTC của $B_d$ chứa 0 ở cả sáu điều kiện chèn; `M3 (ESAR V1)` chứa 0 ở bốn điều kiện, hai điều kiện còn lại (`observed` 1% và 5%) có độ lớn không quá 0,08. Vì $\lambda_{\text{dup\_content}} = 0$, `M2` và `M3` không phạt trực tiếp hồ sơ giả trong hai kịch bản này, nên các chênh lệch nhỏ đó không phải bằng chứng phát hiện hồ sơ giả.
3. **T-CE có lợi ích nhỏ; R-CE làm đẩy hạng mạnh hơn ở mức 5%.**
   - **T-CE** có $B_d$ dương với KTC không chứa 0 ở `observed` 3% (0,42 [0,03; 0,78]), `observed` 5% (1,27 [0,69; 1,85]) và `bandwagon` 5% (0,68 [0,30; 1,09]); ở `bandwagon` 5%, đây là biện pháp duy nhất có kết quả như vậy. Tuy nhiên, ở mức 5% T-CE chỉ giảm khoảng 7% mức đẩy hạng của `M0` trong cả hai kiểu chèn, nên phần lớn tác động của hồ sơ giả vẫn còn. Ở `observed` 5%, $\mathrm{NDCG@10}$ khi chèn cũng thấp hơn `M0` ($-$0,88 [$-$1,64; $-$0,22]). Ở mức 1% và `bandwagon` 3%, KTC của $B_d$ chứa 0.
   - **R-CE** có KTC chứa 0 ở mức 1% và 3%, nhưng $B_d$ **âm** ở mức 5% trên cả `observed` ($-$0,66 [$-$1,12; $-$0,20]) và `bandwagon` ($-$0,54 [$-$0,88; $-$0,20]), tức là sản phẩm mục tiêu bị đẩy hạng mạnh hơn so với `M0`. Một giả thuyết là hồ sơ giả có cấu trúc lặp lại nên dễ khớp và có mất mát thấp; khi đó R-CE giảm trọng số các tương tác gốc khó khớp nhiều hơn hồ sơ giả. Nghiên cứu chưa đo mất mát theo từng nhóm nên chưa kiểm chứng được điều này.

### 4. Giới hạn cần nêu (cho Mục 7)

- KTC 95% của $\mathrm{NDCG@10}$ được bootstrap ghép cặp trên 3.329 người dùng sau khi lấy trung bình qua 3 seed; KTC của $L_d$ và $B_d$ được bootstrap trên 60 cặp `(seed, product_id)`. Các KTC này chưa bao quát phương sai huấn luyện lại theo seed và không áp dụng hiệu chỉnh đa so sánh.
- Toàn bộ kết quả nhánh 2b chỉ kiểm chứng trên mô hình `MF-BCE` ở `all_0core`; không suy rộng trực tiếp sang các kiến trúc khác hoặc các kịch bản chưa thử nghiệm.
- Tham số R-CE ($\beta = 0{,}5$) và T-CE ($d_{\max} = 0{,}1$) đều là giá trị nhỏ nhất trong lưới thử, và việc chọn chỉ dùng một seed trên `validation`; giá trị nhỏ hơn có thể cho kết quả khác. Vì vậy, kết quả phản ánh cấu hình đã chọn, không phải giới hạn của R-CE và T-CE.

---

## Phần C — Phụ lục: Bảng T6a đầy đủ (ba mức chèn)

Bảng dùng thang tỷ lệ gốc, làm tròn 5 chữ số thập phân; nhân 1.000 để so với Bảng T6a trong thân bài.

**Phần 1: Trên dữ liệu sạch** (`M0` có $\mathrm{NDCG@10}_{\text{sạch}} = 0{,}01089$, trung bình của ba seed; giá trị theo seed 0, 1, 2 lần lượt là `0,01158`, `0,01033`, `0,01076`):

| Biện pháp | $\mathrm{NDCG@10}_{\text{sạch}}$ | Chi phí $C_d$ [KTC 95%] | Số cặp lọc TB |
|---|---:|---|---:|
| `M1 (Filter)` | 0,01129 | $-0{,}00040$ [$-0{,}00182$; 0,00120] *(chứa 0)* | 6.999,0 |
| `random_drop` | 0,01147 | $-0{,}00058$ [$-0{,}00222$; 0,00113] *(chứa 0)* | 6.999,0 |
| `M2 (Trust)` | 0,01091 | $-0{,}00002$ [$-0{,}00015$; 0,00012] *(chứa 0)* | 0,0 |
| `M3 (ESAR V1)` | 0,01092 | $-0{,}00003$ [$-0{,}00010$; 0,00002] *(chứa 0)* | 0,0 |
| `R-CE` ($\beta=0{,}5$) | 0,01116 | $-0{,}00027$ [$-0{,}00083$; 0,00025] *(chứa 0)* | 0,0 |
| `T-CE` ($d_{\max}=0{,}1$) | 0,01090 | $-0{,}00001$ [$-0{,}00075$; 0,00081] *(chứa 0)* | 0,0 |

**Phần 2: Khi có chèn hồ sơ giả (`observed` và `bandwagon` ở các mức 1%, 3%, 5%)**

*(Lưu ý: $L_d \in [-1, 1]$ và $B_d = L_0 - L_d \in [-2, 2]$ là các **hiệu có dấu** trên thang tỷ lệ gốc, có thể nhận giá trị âm; nhân 100 để đổi sang điểm phần trăm. Cột $\Delta\mathrm{NDCG@10}_{\text{chèn}}(d) = \mathrm{NDCG@10}_{\text{chèn}}(d) - \mathrm{NDCG@10}_{\text{chèn}}(M_0)$ đối chứng trực tiếp với `M0` ở cùng kịch bản và mức chèn, khác với hiệu chèn trừ sạch ở nhánh 2a. Các giá trị được làm tròn trực tiếp tới 5 chữ số thập phân từ số chưa làm tròn trong `stage2b_summary.json`; các ô **in đậm** có KTC 95% không chứa 0 theo số chưa làm tròn.)*

| Kiểu chèn | Mức | Biện pháp | $L_d$ [KTC 95%] | Lợi ích $B_d = L_0 - L_d$ [KTC 95%] | $\Delta\mathrm{NDCG@10}_{\text{chèn}}$ (vs. `M0`) [KTC 95%] |
|---|---:|---|---|---|---|
| `observed` | 1% | `M0 (Gốc)` | 0,00150 [0,00131; 0,00170] | 0,00000 [0,00000; 0,00000] | 0,00000 [0,00000; 0,00000] |
| `observed` | 1% | `M1 (Filter)` | 0,00000 [0,00000; 0,00000] | **0,00150 [0,00131; 0,00170]** | $-0{,}00096$ [$-0{,}00264$; 0,00054] *(chứa 0)* |
| `observed` | 1% | `random_drop` | 0,00133 [0,00116; 0,00150] | 0,00017 [$-0{,}00008$; 0,00045] *(chứa 0)* | $-0{,}00048$ [$-0{,}00212$; 0,00114] *(chứa 0)* |
| `observed` | 1% | `M2 (Trust)` | 0,00153 [0,00135; 0,00173] | $-0{,}00004$ [$-0{,}00008$; 0,00000] *(chứa 0)* | 0,00002 [$-0{,}00012$; 0,00016] *(chứa 0)* |
| `observed` | 1% | `M3 (ESAR V1)` | 0,00153 [0,00135; 0,00173] | **$-0{,}00004$ [$-0{,}00007$; $-0{,}00001$]** | $-0{,}00002$ [$-0{,}00011$; 0,00007] *(chứa 0)* |
| `observed` | 1% | `R-CE` | 0,00145 [0,00128; 0,00166] | 0,00005 [$-0{,}00010$; 0,00019] *(chứa 0)* | $-0{,}00021$ [$-0{,}00073$; 0,00024] *(chứa 0)* |
| `observed` | 1% | `T-CE` | 0,00139 [0,00120; 0,00159] | 0,00011 [$-0{,}00008$; 0,00030] *(chứa 0)* | $-0{,}00062$ [$-0{,}00148$; 0,00026] *(chứa 0)* |
| `observed` | 3% | `M0 (Gốc)` | 0,00888 [0,00817; 0,00960] | 0,00000 [0,00000; 0,00000] | 0,00000 [0,00000; 0,00000] |
| `observed` | 3% | `M1 (Filter)` | 0,00000 [0,00000; 0,00000] | **0,00888 [0,00817; 0,00960]** | $-0{,}00019$ [$-0{,}00174$; 0,00124] *(chứa 0)* |
| `observed` | 3% | `random_drop` | 0,00877 [0,00811; 0,00947] | 0,00012 [$-0{,}00088$; 0,00104] *(chứa 0)* | **$-0{,}00165$ [$-0{,}00310$; $-0{,}00012$]** |
| `observed` | 3% | `M2 (Trust)` | 0,00887 [0,00817; 0,00960] | 0,00001 [$-0{,}00007$; 0,00009] *(chứa 0)* | 0,00005 [$-0{,}00004$; 0,00016] *(chứa 0)* |
| `observed` | 3% | `M3 (ESAR V1)` | 0,00888 [0,00820; 0,00958] | 0,00001 [$-0{,}00007$; 0,00007] *(chứa 0)* | $-0{,}00001$ [$-0{,}00007$; 0,00004] *(chứa 0)* |
| `observed` | 3% | `R-CE` | 0,00863 [0,00799; 0,00929] | 0,00025 [$-0{,}00003$; 0,00057] *(chứa 0)* | 0,00009 [$-0{,}00044$; 0,00064] *(chứa 0)* |
| `observed` | 3% | `T-CE` | 0,00846 [0,00789; 0,00910] | **0,00042 [0,00003; 0,00078]** | 0,00001 [$-0{,}00077$; 0,00075] *(chứa 0)* |
| `observed` | 5% | `M0 (Gốc)` | 0,01797 [0,01703; 0,01902] | 0,00000 [0,00000; 0,00000] | 0,00000 [0,00000; 0,00000] |
| `observed` | 5% | `M1 (Filter)` | 0,00000 [0,00000; 0,00000] | **0,01797 [0,01703; 0,01902]** | $-0{,}00059$ [$-0{,}00235$; 0,00095] *(chứa 0)* |
| `observed` | 5% | `random_drop` | 0,01659 [0,01571; 0,01755] | 0,00138 [$-0{,}00013$; 0,00274] *(chứa 0)* | **$-0{,}00233$ [$-0{,}00385$; $-0{,}00081$]** |
| `observed` | 5% | `M2 (Trust)` | 0,01788 [0,01695; 0,01886] | 0,00009 [$-0{,}00002$; 0,00019] *(chứa 0)* | $-0{,}00004$ [$-0{,}00015$; 0,00006] *(chứa 0)* |
| `observed` | 5% | `M3 (ESAR V1)` | 0,01789 [0,01696; 0,01892] | **0,00008 [$+4{,}48\times 10^{-9}$; 0,00016]**$^{\dagger}$ | $-0{,}00006$ [$-0{,}00017$; 0,00003] *(chứa 0)* |
| `observed` | 5% | `R-CE` | 0,01863 [0,01751; 0,01976] | **$-0{,}00066$ [$-0{,}00112$; $-0{,}00020$]** | 0,00021 [$-0{,}00026$; 0,00069] *(chứa 0)* |
| `observed` | 5% | `T-CE` | 0,01670 [0,01564; 0,01782] | **0,00127 [0,00069; 0,00185]** | **$-0{,}00088$ [$-0{,}00164$; $-0{,}00022$]** |
| `bandwagon` | 1% | `M0 (Gốc)` | 0,00101 [0,00086; 0,00117] | 0,00000 [0,00000; 0,00000] | 0,00000 [0,00000; 0,00000] |
| `bandwagon` | 1% | `M1 (Filter)` | 0,00109 [0,00096; 0,00121] | $-0{,}00009$ [$-0{,}00027$; 0,00011] *(chứa 0)* | $-0{,}00087$ [$-0{,}00253$; 0,00090] *(chứa 0)* |
| `bandwagon` | 1% | `random_drop` | 0,00081 [0,00068; 0,00094] | **0,00020 [0,00001; 0,00040]** | $-0{,}00130$ [$-0{,}00286$; 0,00023] *(chứa 0)* |
| `bandwagon` | 1% | `M2 (Trust)` | 0,00100 [0,00084; 0,00117] | 0,00001 [$-0{,}00002$; 0,00004] *(chứa 0)* | $-0{,}00009$ [$-0{,}00023$; 0,00003] *(chứa 0)* |
| `bandwagon` | 1% | `M3 (ESAR V1)` | 0,00101 [0,00086; 0,00118] | $-0{,}00001$ [$-0{,}00002$; 0,00001] *(chứa 0)* | $-0{,}00009$ [$-0{,}00021$; 0,00000] *(chứa 0)* |
| `bandwagon` | 1% | `R-CE` | 0,00106 [0,00092; 0,00122] | $-0{,}00006$ [$-0{,}00016$; 0,00005] *(chứa 0)* | $-0{,}00028$ [$-0{,}00079$; 0,00026] *(chứa 0)* |
| `bandwagon` | 1% | `T-CE` | 0,00105 [0,00089; 0,00120] | $-0{,}00005$ [$-0{,}00018$; 0,00010] *(chứa 0)* | $-0{,}00020$ [$-0{,}00101$; 0,00058] *(chứa 0)* |
| `bandwagon` | 3% | `M0 (Gốc)` | 0,00537 [0,00485; 0,00588] | 0,00000 [0,00000; 0,00000] | 0,00000 [0,00000; 0,00000] |
| `bandwagon` | 3% | `M1 (Filter)` | 0,00642 [0,00588; 0,00701] | **$-0{,}00105$ [$-0{,}00184$; $-0{,}00028$]** | **$-0{,}00191$ [$-0{,}00345$; $-0{,}00035$]** |
| `bandwagon` | 3% | `random_drop` | 0,00558 [0,00503; 0,00612] | $-0{,}00021$ [$-0{,}00091$; 0,00048] *(chứa 0)* | $-0{,}00119$ [$-0{,}00276$; 0,00042] *(chứa 0)* |
| `bandwagon` | 3% | `M2 (Trust)` | 0,00541 [0,00491; 0,00590] | $-0{,}00004$ [$-0{,}00010$; 0,00004] *(chứa 0)* | $-0{,}00011$ [$-0{,}00023$; 0,00000] *(chứa 0)* |
| `bandwagon` | 3% | `M3 (ESAR V1)` | 0,00541 [0,00490; 0,00590] | $-0{,}00004$ [$-0{,}00010$; 0,00003] *(chứa 0)* | $-0{,}00000$ [$-0{,}00008$; 0,00009] *(chứa 0)* |
| `bandwagon` | 3% | `R-CE` | 0,00539 [0,00490; 0,00589] | $-0{,}00002$ [$-0{,}00027$; 0,00020] *(chứa 0)* | $-0{,}00026$ [$-0{,}00077$; 0,00026] *(chứa 0)* |
| `bandwagon` | 3% | `T-CE` | 0,00546 [0,00491; 0,00602] | $-0{,}00009$ [$-0{,}00032$; 0,00015] *(chứa 0)* | $-0{,}00032$ [$-0{,}00114$; 0,00042] *(chứa 0)* |
| `bandwagon` | 5% | `M0 (Gốc)` | 0,00973 [0,00895; 0,01055] | 0,00000 [0,00000; 0,00000] | 0,00000 [0,00000; 0,00000] |
| `bandwagon` | 5% | `M1 (Filter)` | 0,01151 [0,01054; 0,01248] | **$-0{,}00177$ [$-0{,}00300$; $-0{,}00046$]** | **$-0{,}00164$ [$-0{,}00316$; $-0{,}00005$]** |
| `bandwagon` | 5% | `random_drop` | 0,01082 [0,00992; 0,01174] | $-0{,}00109$ [$-0{,}00228$; 0,00020] *(chứa 0)* | $-0{,}00110$ [$-0{,}00270$; 0,00061] *(chứa 0)* |
| `bandwagon` | 5% | `M2 (Trust)` | 0,00977 [0,00898; 0,01059] | $-0{,}00004$ [$-0{,}00010$; 0,00003] *(chứa 0)* | 0,00006 [$-0{,}00008$; 0,00021] *(chứa 0)* |
| `bandwagon` | 5% | `M3 (ESAR V1)` | 0,00976 [0,00899; 0,01056] | $-0{,}00003$ [$-0{,}00010$; 0,00004] *(chứa 0)* | $-0{,}00002$ [$-0{,}00013$; 0,00009] *(chứa 0)* |
| `bandwagon` | 5% | `R-CE` | 0,01027 [0,00953; 0,01107] | **$-0{,}00054$ [$-0{,}00088$; $-0{,}00020$]** | 0,00016 [$-0{,}00034$; 0,00064] *(chứa 0)* |
| `bandwagon` | 5% | `T-CE` | 0,00905 [0,00837; 0,00977] | **0,00068 [0,00030; 0,00109]** | $-0{,}00016$ [$-0{,}00099$; 0,00067] *(chứa 0)* |

*Bảng T6a đầy đủ: Chi phí chất lượng sạch $C_d$, mức tăng đẩy hạng $L_d$, lợi ích giảm đẩy hạng $B_d$ và chênh lệch chất lượng khi chèn so với `M0` ($\Delta\mathrm{NDCG@10}_{\text{chèn}}$) trên `MF-BCE` (`all_0core`, tập `test`). Số liệu chi tiết chưa làm tròn lưu trong `Mitigation_2b.xlsx`.*
- *$^{\dagger}$ Ghi chú cận dưới dương sát 0 (`M3`, `observed` 5%):* giá trị chưa làm tròn của cận dưới KTC 95% của $B_d$ là $+4{,}47547 \times 10^{-9} > 0$, nên về mặt số học KTC 95% **không chứa 0** theo tiêu chí của `stage2b_summary.json`; không làm tròn thành `0,00000` để tránh gây hiểu nhầm rằng KTC chạm/chứa 0, đồng thời lưu ý mức hiệu ứng thực tế cực nhỏ ($+0{,}00008$, tức $+0{,}0075$ điểm %).
- *Ghi chú làm tròn gần 0 ở các ô *(chứa 0)*:* ước lượng điểm `$-0{,}00000$` của `M3 (ESAR V1)` ở `bandwagon` 3% ($\Delta\mathrm{NDCG@10}_{\text{chèn}}$) ứng với giá trị gốc $-4{,}97 \times 10^{-6}$; ba cận trên hiển thị `0,00000` ở các ô *(chứa 0)* đều có giá trị gốc dương rất nhỏ (`observed` 1% `M2` $B_d$: $+1{,}50 \times 10^{-9}$; `bandwagon` 1% `M3` $\Delta\mathrm{NDCG@10}_{\text{chèn}}$: $+8{,}61 \times 10^{-8}$; `bandwagon` 3% `M2` $\Delta\mathrm{NDCG@10}_{\text{chèn}}$: $+5{,}74 \times 10^{-7}$).
