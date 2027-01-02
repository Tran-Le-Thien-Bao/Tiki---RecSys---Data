# TB07 · Kết quả ESAR V2: Đối chiếu chẩn đoán B4.5 trước huấn luyện và Stage 2m sau huấn luyện

**Chủ trì:** Trần Lê Thiên Bảo (`TB`) · **Giải quyết:** `GV06` (P0) & `RQ4` (nhánh cơ chế `ESAR V2`)  
**Nguồn đối chiếu trực tiếp:** `results/b45/all_0core/b45_tables.md`, `results/b45/all_0core/b45_mechanism.md`, `results/stage2/stage2m_tables.md`, `results/stage2/stage2m_summary.json`, `docs/DS300_Khoa_Stage2.md`, `report_ds300/chapters/phu_luc.tex` (Bảng LOSO/LOPO M4).

---

## Tóm tắt trả lời trực tiếp cho `GV06` (3–5 câu đưa vào thân bài)

> Báo cáo trình bày đầy đủ động cơ, công thức toán học và kiểm chứng thực nghiệm hai giai đoạn của **ESAR V2 (`M4`)** trên nền `MF-BCE` (`all_0core`, tham số khóa trước test: $\alpha = 1, \tau = 5, \kappa = 40, \varepsilon = 0{,}05$, $m_{\text{promo}} = 79, m_{\text{burst}} = 21$). Ở bốn kịch bản chèn gốc, chẩn đoán trước huấn luyện B4.5 phát hiện $100\%$ hồ sơ giả đều có điểm nghi ngờ $s_{ui} = 0$ (riêng `observed` bật cờ `dup_content` nhưng $\lambda_{\text{dup}} = 0$), khiến mọi phương pháp trọng số (`M2`–`M6`) gán $w_{ui} = 1$ cho cặp giả; nhóm vì thế thiết kế nhánh kiểm chứng cơ chế tách riêng `mech_random` (bật tất định `promo` hoặc `burst` trên cặp mục tiêu giả, đạt **Hướng A ở cả $12/12$ ô chẩn đoán B4.5** trước huấn luyện). Tuy nhiên, sau $40$ epoch huấn luyện ở Stage 2m ($84$ lượt, chấm trên $3.329$ người dùng thật *warm* và $60$ cặp seed–mục tiêu), **`M4` không đạt tiêu chí vượt trội ở bất kỳ đối sánh nào trong $9$ đối sánh đã khóa** với `M3 (ESAR V1)`, `M5` (Trust đồng ngân sách) và `M6` (nội suy hằng số $c_0$ đồng ngân sách). Kết quả âm này chứng minh rằng việc tạo được chênh lệch phân bổ trọng số đầu vào dưới tín hiệu cờ yếu ($s_{ui} \le 0{,}130$) chưa bảo đảm cải thiện thứ hạng Top-$10$ đầu ra, đồng thời cho thấy vai trò thiết yếu của hai đối chứng đồng ngân sách `M5`, `M6` để không quy nhầm hiệu ứng cường độ phạt cho cơ chế phân bổ.

---

## 1. Mục 6.5 (theo cấu trúc: Câu hỏi → Bằng chứng định lượng → Giải thích → Kết luận)

### 1.1. Câu hỏi kiểm chứng
Khi hồ sơ chèn ngắn ($n_u = 2$) mang tín hiệu cờ có hệ số phạt dương ($\lambda_k > 0$), liệu việc kết hợp độ dài lịch sử $g_u$ với mức hỗ trợ số lượng nhãn $c_{ui}$ trong `ESAR V2` (`M4`) có chuyển hóa từ khác biệt phân bổ trọng số trước huấn luyện thành lợi thế giảm đẩy hạng sau huấn luyện — vượt qua `ESAR V1` (`M3`) và hai đối chứng cùng tổng ngân sách phạt (`M5`, `M6`) — mà không làm tăng chi phí chất lượng sạch hay không?

### 1.2. Bằng chứng định lượng: Từ cổng chẩn đoán B4.5 đến kết quả Stage 2m

#### (a) Chẩn đoán B4.5 trước huấn luyện (tách riêng $12$ ô chẩn đoán khỏi $9$ đối sánh sau huấn luyện)
- **Vì sao `dup_content` kích hoạt nhưng $\lambda_{\text{dup}} = 0$, và hệ quả ở kịch bản gốc (B4.5 Nhánh 1):**
  - Trong mẫu nhãn thủ công B1, $0/100$ đánh giá bật cờ `dup_content` được gán nhãn rác (phần lớn là câu nhận xét ngắn quen thuộc của người mua thật), dẫn tới hệ số khóa $\lambda_{\text{dup}} = 0{,}000$.
  - Trên tập huấn luyện `all_0core` ($278.320$ cặp gốc), ba kịch bản `random`, `average`, `bandwagon` có nội dung rỗng và đúng $2$ sản phẩm phân biệt mỗi hồ sơ nên tắt cả ba cờ ($0\%$ cặp giả bật cờ). Kịch bản `observed` dùng lặp $3$ mẫu câu nên kích hoạt `dup_content` trên $100\%$ cặp chèn ($3.966$, $11.900$ và $19.834$ cặp ở mức $1\%, 3\%, 5\%$), nhưng không chứa từ khóa `promo` và không thỏa ngưỡng `burst`.
  - **Hệ quả đại số:** Trong khi `M1 (filter)` lọc theo phép tuyển nhị phân $\bigvee_k f_{uik} = 1$ nên xóa sạch $100\%$ cặp giả của `observed`, điểm phạt cơ sở $s_{ui} = \min(1, \sum_k f_{uik}\lambda_k)$ của **mọi hồ sơ giả ở cả bốn kịch bản gốc đều bằng $0$**. Do đó, `M2 (Trust)`, `M3 (ESAR V1)` và `M4 (ESAR V2)` đều gán trọng số $w_{ui} = 1$ cho toàn bộ cặp chèn ($F = J = 0$, toàn bộ ngân sách phạt $243{,}843$ đơn vị của `M2` rơi $100\%$ vào $5.726$ cặp người dùng thật gốc, $S = 1$). Cả $12$ ô gốc nhận nhãn **Chưa phân định / Hoãn** (khi nhân đôi ngưỡng sàng lọc, phân loại đổi từ `B` sang `C`); nhóm giữ `M3` ở Stage 2b để đo chi phí người thật vì `M3` đạt đủ $5/5$ điều kiện giữ trên tập gốc sạch ($5.726$ cặp khác `M2`, giải tỏa $\eta_{\text{sparse}} = 58{,}33\%$ ngân sách phạt `M2`, $\bar{d}_{s>0} = 0{,}0248$, $\text{MAD}_s(g_u) = 0{,}2100$, $H_{32} = 247$ người *warm-val*), và không chạy `M4`–`M6` trên kịch bản không có tín hiệu cờ dương.
- **Lý do mở nhánh `mech_random` và bằng chứng B4.5 Nhánh 2 ($12/12$ ô đạt Hướng A):**
  - Để kiểm chứng cơ chế trọng số của `ESAR V2` đúng trong điều kiện có tín hiệu cờ dương mà không sửa quy tắc cờ hay bộ $\lambda_k$ đã khóa, bộ sinh `mechanism_n2` giữ nguyên cấu trúc tương tác $n_u = 2$, tập $20$ mục tiêu, sản phẩm đệm và mốc thời gian `< t_val`, chỉ gắn tất định cho dòng mục tiêu chèn hoặc $1$ đánh giá chứa từ khóa `promo` ($s_{ui} = 0{,}130$, $c_{ui} = 79/119 \approx 0{,}6639$, xấp xỉ $50\%$) hoặc $2$ đánh giá trùng sản phẩm kích hoạt `burst` ($s_{ui} = 0{,}033$, $c_{ui} = 21/61 \approx 0{,}3443$, xấp xỉ $50\%$).
  - Trên $12$ ô chẩn đoán của B4.5 Nhánh 2 (`4 kiểu nền × 3 mức`, seed $0$, cửa sổ $< t_{\text{val}}$), **cả $12/12$ ô đều đạt Hướng A ổn định** qua mọi phép thử độ nhạy ngưỡng ($\times 0{,}5 / \times 1 / \times 2$) và $\tau \in \{2, 10\}$: mức phạt trực tiếp bình quân trên cặp mục tiêu chèn đạt $F \in [0{,}0815;\, 0{,}0819] \ge b = 0{,}00033$, tỷ trọng ngân sách `M2` được tái phân bổ một chiều giữa `M4` và đối chứng cố định `M6` đạt $D \in [0{,}0446;\, 0{,}0498] \ge 0{,}01$ ($4{,}46\%\text{--}4{,}98\%$), và độ tập trung đóng góp thỏa $h \le 0{,}0502 \le 0{,}10$. Theo khóa E1c, nhóm chọn đại diện `mech_random` ($3$ mức $1\%, 3\%, 5\% \times 3$ seed) để chạy $72$ lượt Stage 2m tách riêng.

#### (b) Kết quả sau huấn luyện ở Stage 2m và Bảng `TB_T6b` (tương ứng Bảng `T6b` trong bài ACL)

- **Điều kiện & mẫu số:** Mô hình nền `MF-BCE` ($d=64, 40$ epoch, GPU CUDA tất định, mã khóa `f64702b`), tổng hợp $84$ lượt ($72$ lượt `2m` mới $+$ $12$ lượt sạch dùng chung của `M0`–`M3`). Chi phí sạch $C_d = \text{NDCG@10}_{\text{M0}}^{\text{clean}} - \text{NDCG@10}_{d}^{\text{clean}}$ tính trên $3.329$ người dùng thật *warm* (mốc `M0` sạch $= 0{,}010888$); mức đẩy hạng $L_d = \text{MacroHit@10}_{d}^{\text{atk}} - \text{MacroHit@10}_{d}^{\text{clean}}$ và lợi ích $B_d = L_0 - L_d$ lấy mẫu lại bootstrap ghép cặp ($1.000$ vòng, seed $12345$) trên $60$ cặp $(\text{seed}, \text{product\_id})$ ($20$ mục tiêu $\times 3$ seed).

##### Phần A của `TB_T6b`: Chi phí sạch $C_d$, mức đẩy hạng $L_d$ và lợi ích $B_d$ trên `mech_random` (thang $\times 10^{-3}$; đối với `Macro Hit@10`, $1{,}000 \times 10^{-3} = 0{,}10$ điểm phần trăm)

| Phương pháp | Chi phí sạch $C_d$ [KTC 95%] ($\times 10^{-3}$) | $L_d$ 1% | $B_d$ 1% [KTC 95%] | $L_d$ 3% | $B_d$ 3% [KTC 95%] | $L_d$ 5% | $B_d$ 5% [KTC 95%] |
|---|---:|---:|---:|---:|---:|---:|---:|
| **M0 (Gốc)** | `0,000` *(mốc 10,888)* | `1,232` | — | `8,577` | — | `17,088` | — |
| **M1 (Filter)** | `-0,400 [-1,818; +1,200]` | `-0,010` | `+1,242 [+1,107; +1,402]`* | `-0,010` | `+8,587 [+8,021; +9,193]`* | `0,000` | `+17,088 [+16,147; +18,010]`* |
| **M2 (Trust)** | `-0,018 [-0,153; +0,120]` | `1,247` | `-0,015 [-0,070; +0,045]` | `8,812` | `-0,235 [-0,345; -0,115]`* | `17,359` | `-0,270 [-0,481; -0,045]`* |
| **M3 (ESAR V1)** | `-0,035 [-0,097; +0,021]` | `1,207` | `+0,025 [-0,005; +0,055]` | `8,602` | `-0,025 [-0,080; +0,040]` | `17,178` | `-0,090 [-0,195; +0,010]` |
| **M4 (ESAR V2)** | `-0,072 [-0,160; -0,0002]`* | `1,212` | `+0,020 [-0,025; +0,070]` | `8,757` | `-0,180 [-0,270; -0,090]`* | `17,399` | `-0,310 [-0,491; -0,125]`* |
| **M5 (Đồng ngân sách $\beta s$)** | `-0,084 [-0,171; -0,014]`* | `1,217` | `+0,015 [-0,030; +0,060]` | `8,752` | `-0,175 [-0,265; -0,085]`* | `17,369` | `-0,280 [-0,461; -0,095]`* |
| **M6 (Đồng ngân sách $c_0$)** | `-0,073 [-0,159; -0,003]`* | `1,222` | `+0,010 [-0,035; +0,055]` | `8,762` | `-0,185 [-0,270; -0,090]`* | `17,384` | `-0,295 [-0,471; -0,115]`* |

*(Dấu `*` chỉ KTC 95% không chứa `0` tính trên số chưa làm tròn. Chi phí $C_d < 0$ nghĩa là `NDCG@10` sạch cao hơn nhẹ so với `M0`; lợi ích $B_d < 0$ nghĩa là sản phẩm mục tiêu xuất hiện nhiều hơn so với `M0`.)*

##### Phần B của `TB_T6b`: Chín đối sánh ghép cặp trực tiếp đã khóa của `M4 (ESAR V2)` (thang $\times 10^{-6}$; đối với `Macro Hit@10`, $100 \times 10^{-6} = 0{,}01$ điểm phần trăm)

| Đối sánh (Trái $-$ Phải) | Mức `mech_random` | $\Delta B = B_{\text{trái}} - B_{\text{phải}}$ [KTC 95%] ($\times 10^{-6}$) | $\Delta B$ từng seed (`s0 / s1 / s2`, $\times 10^{-6}$) | $\Delta C = C_{\text{trái}} - C_{\text{phải}}$ sạch [KTC 95%] ($\times 10^{-6}$) | Kết luận theo quy tắc khóa |
|---|---:|---:|---|---:|---|
| **M4 $-$ M3** (`ESAR V2` vs `V1`) | `1%` | `-5,01 [-40,06; +30,04]` | `-15,0 / -45,1 / +45,1` | `-37,09 [-120,37; +20,91]` *(dùng chung 3 mức)* | Chưa thấy khác biệt rõ |
| **M4 $-$ M3** (`ESAR V2` vs `V1`) | `3%` | `-155,22 [-235,32; -74,98]`* | `-120,2 / -180,3 / -165,2` | *(như trên)* | **`M4` kém hơn** |
| **M4 $-$ M3** (`ESAR V2` vs `V1`) | `5%` | `-220,30 [-390,68; -50,07]`* | `-225,3 / -360,5 / -75,1` | *(như trên)* | **`M4` kém hơn** |
| **M4 $-$ M5** (`ESAR V2` vs `Trust` cùng $B_4$) | `1%` | `+5,01 [0,00; +15,02]` | `+15,0 / 0,0 / 0,0` | `+12,82 [+1,28; +28,32]`* *(s0:+19,7 / s1:+17,4 / s2:+1,4)* | Lợi ích chưa rõ, chi phí cao hơn |
| **M4 $-$ M5** (`ESAR V2` vs `Trust` cùng $B_4$) | `3%` | `-5,01 [-40,06; +30,04]` | `-0,0 / -45,1 / +30,0` | *(như trên)* | Lợi ích chưa rõ, chi phí cao hơn |
| **M4 $-$ M5** (`ESAR V2` vs `Trust` cùng $B_4$) | `5%` | `-30,05 [-85,12; +25,03]` | `-30,0 / -45,1 / -15,0` | *(như trên)* | Lợi ích chưa rõ, chi phí cao hơn |
| **M4 $-$ M6** (`ESAR V2` vs hằng số $c_0$ cùng $B_4$) | `1%` | `+10,01 [0,00; +25,03]` | `+30,0 / 0,0 / 0,0` | `+1,23 [-1,66; +6,53]` *(s0:+6,2 / s1:-1,3 / s2:-1,2)* | Chưa thấy khác biệt rõ |
| **M4 $-$ M6** (`ESAR V2` vs hằng số $c_0$ cùng $B_4$) | `3%` | `+5,00 [-35,06; +45,06]` | `+15,0 / -45,1 / +45,1` | *(như trên)* | Chưa thấy khác biệt rõ |
| **M4 $-$ M6** (`ESAR V2` vs hằng số $c_0$ cùng $B_4$) | `5%` | `-15,03 [-75,11; +45,06]` | `-60,1 / -45,1 / +60,1` | *(như trên)* | Chưa thấy khác biệt rõ |

### 1.3. Giải thích cơ chế: Vì sao khác biệt trọng số ở B4.5 chưa tạo ra lợi thế xếp hạng ở Stage 2m?

Kết quả **`0/9` đối sánh đạt tiêu chí `M4` vượt trội** (trong khi `M1` đưa $L_{\text{M1}}$ về xấp xỉ $0$ vì xóa thẳng $100\%$ cặp mục tiêu giả đã dựng sẵn cờ) phản ánh ba đặc điểm cơ học của bài toán tái trọng số dưới tín hiệu yếu:
1. **Biên độ giảm trọng số quá nhỏ trước tần suất cập nhật dương lặp lại:** Với $\lambda_{\text{promo}} = 0{,}130$ và $\lambda_{\text{burst}} = 0{,}033$, ngay cả khi `M4` kéo trọng số hồ sơ ngắn ($n_u = 2$) xuống thấp hơn `M3`, trọng số mẫu dương của cặp mục tiêu giả vẫn đạt $w_{ui} = 0{,}9012$ (nhóm `promo`) và $w_{ui} = 0{,}9825$ (nhóm `burst`), thậm chí dưới `M2` cũng còn $0{,}8700$ và $0{,}9670$. Ở mức chèn $5\%$ ($9.917$ hồ sơ giả chia cho $20$ mục tiêu $\approx 496$ tương tác dương lặp lại trên mỗi sản phẩm mục tiêu qua $40$ epoch), mức giảm trọng số $1{,}8\%\text{--}13{,}0\%$ không đủ ngăn độ lệch $b_i$ và chuẩn vectơ $\mathbf{q}_i$ của mục tiêu vượt lên đầu bảng điểm.
2. **Đánh đổi đối xứng trên người dùng thật ít lịch sử:** Cơ chế giúp `M4` phạt hồ sơ giả ngắn ($n_u = 2$) mạnh hơn `M3` (nhờ hệ số hỗ trợ nhãn $c_{ui} > 0$) cũng đồng thời làm tăng mức phạt lên các cặp bị gắn cờ của người dùng thật có lịch sử ngắn $1$–$2$ tương tác (trên tập gốc sạch, nhóm $1$–$2$ tương tác chịu $46{,}07\%$ tổng mức phạt của `M2`; ở `mech_random` $1\%$, cặp người thật vẫn chiếm $S = 60{,}0\%$ tổng ngân sách phạt `M2`). So với `M3` (vốn giữ mức phạt trên mọi hồ sơ ngắn rất nhẹ), việc tăng cường độ phạt của `M2`, `M4`, `M5`, `M6` ở mức $3\%$ và $5\%$ lại đi kèm mức tăng nhẹ sự hiện diện của mục tiêu ($\approx 0{,}02\text{--}0{,}03$ điểm phần trăm so với `M0`, tương ứng $< 2\%$ tổng mức đẩy hạng $L_0$). Hai lý do trên giải thích vì sao lợi ích phòng thủ rất nhỏ, còn nguyên nhân chính xác khiến $B_d$ mang dấu âm nhẹ ($-0{,}18$ đến $-0{,}31 \times 10^{-3}$) chưa được cô lập bằng thí nghiệm riêng.
3. **Giá trị kiểm chứng của hai đối chứng đồng ngân sách `M5` và `M6`:** Khi khóa cùng tổng ngân sách phạt $B_4(\mathcal{D})$ với `M4` ($167{,}39$ đơn vị ở tập sạch và $283{,}42 \to 744{,}34$ đơn vị ở `mech_random` $1\%\text{--}5\%$), cả `M5` (bỏ hẳn chiều lịch sử $g_u$) lẫn `M6` (bỏ hẳn sự phân biệt $c_{ui}$ giữa `promo` và `burst`) đều cho mức đẩy hạng $L_d$ sát hệt `M4` (chênh lệch $|\Delta B| \le 30{,}05 \times 10^{-6}$, tức $\le 0{,}003$ điểm phần trăm; tại mức $1\%$, ước lượng dương $+5{,}01$ và $+10{,}01 \times 10^{-6}$ chỉ phát sinh từ $1$–$2$ lượt trúng ở duy nhất `seed 0` nên cận dưới KTC chạm đúng $0$). Nếu thiếu `M5` và `M6`, người nghiên cứu rất dễ diễn giải nhầm chênh lệch giữa `M3` và `M2`/`M4` thành hiệu quả của công thức phân bổ thay vì sự thay đổi tổng lượng phạt.

### 1.4. Kết luận và phạm vi suy luận của nhánh `ESAR V2`
- Chẩn đoán trọng số trước huấn luyện (B4.5 đạt Hướng A ở $12/12$ ô) là **điều kiện cần** để xác nhận phương pháp tạo ra phân bổ trọng số khác biệt, nhưng **không phải điều kiện đủ** để cải thiện thứ hạng Top-$10$ sau huấn luyện.
- Trên cấu hình tham số đã khóa ($\alpha=1, \tau=5, \kappa=40$) và tín hiệu ba cờ hiện tại ($\lambda_k \le 0{,}130$), `ESAR V2` (`M4`) **chưa cho thấy lợi thế phòng thủ vượt trội** so với `ESAR V1` hay các đối chứng đồng ngân sách `M5`, `M6`.
- **Giới hạn khái quát bắt buộc:** Hồ sơ `mech_random` được dựng nhân tạo để bật đúng cờ `promo`/`burst` nhằm thử cơ chế toán học; do đó không suy rộng kết quả của nhánh 2m (kể cả việc `M1` lọc $100\%$ cặp mục tiêu giả ở nhánh này hay kết quả chưa vượt trội của `M4`) ra toàn bộ hành vi thao túng thực tế ngoài sàn Tiki hoặc cho các hệ thống có bộ ước lượng điểm gian lận biên độ lớn hơn.

---

## 2. Đóng góp của `TB` cho Mục 7 — Thảo luận và Hạn chế

*(Các ý giới hạn dưới đây thuộc phần mô hình, B4.5, ESAR V2 và giao thức khóa do Thiên Bảo phụ trách, gửi Phúc Bảo ghép vào Mục 7 của bài ACL.)*

1. **Khoảng cách giữa tín hiệu trọng số đầu vào và thứ hạng sau huấn luyện dưới $\lambda_k$ thấp:** Với $\lambda_{\text{dup}} = 0$, $\lambda_{\text{promo}} = 0{,}130$ và $\lambda_{\text{burst}} = 0{,}033$, các biện pháp trọng số (`M2`, `M3`) không can thiệp trực tiếp lên cặp giả của bốn kịch bản gốc ($s_{ui} = 0$), còn trong nhánh cơ chế `2m` trọng số cặp giả vẫn nằm trong $[0{,}870;\, 0{,}991]$. Kết quả chưa vượt trội của `ESAR V2` gắn chặt với trần điểm phạt thấp này và cấu hình chẩn đoán không tinh chỉnh ($\alpha=1, \tau=5, \kappa=40$).
2. **Giới hạn của kịch bản thử cơ chế và thiếu đối chứng đồng ngân sách ở nhánh 2b:** Nhánh `2m` dùng hồ sơ `mech_random` dựng sẵn cờ `promo`/`burst` nên chỉ kiểm chứng cơ chế phân bổ trọng số, không đại diện cho tài khoản giả tinh vi ngoài thực tế. Ngược lại, ở nhánh chính `2b`, đối sánh giữa `M3` và `M2` chưa có đối chứng đồng ngân sách nên không tách riêng được hiệu ứng phân bổ theo $g_u$ khỏi việc giảm tổng mức phạt.
3. **Giới hạn quần thể *warm*, lịch sử mở tập kiểm tra thăm dò và phụ thuộc cấu trúc theo seed:** Toàn bộ kết quả Stage 2 chỉ đo trên $3.329/12.672$ người dùng *warm* ($26{,}27\%$) và các sản phẩm đã xuất hiện trong tập huấn luyện ($43{,}0\%$ tương tác kiểm tra thô rơi vào sản phẩm mới). Trước khi khóa mã `f64702b` và chạy $300$ lượt chính thức một lần duy nhất, nhóm từng mở $36$ lượt thăm dò trên tập kiểm tra (đã cách ly sang `results/stage2_tham_do/`); đồng thời $60$ cặp $(\text{seed}, \text{product\_id})$ chỉ đến từ $3$ seed huấn luyện ($59$ sản phẩm phân biệt dùng chung mô hình trong từng seed) và không áp hiệu chỉnh đa so sánh.

---

## 3. Tự kiểm tra theo 5 câu hỏi phản biện chéo (Mục 8 kế hoạch)

1. **Phần này giải quyết vấn đề gì của giảng viên?** Trả lời trọn vẹn `GV06` (đề cập rõ `ESAR V2`, lý do ra đời, vì sao kịch bản gốc không kích hoạt phạt trọng số, thiết kế đối chứng đồng ngân sách `M5`/`M6`, kết quả `12/12` ô B4.5 Nhánh 2 đối chiếu với `0/9` đối sánh vượt trội ở Stage 2m).
2. **Vì sao nhóm chọn phương pháp đó?** Dùng cổng B4.5 trước huấn luyện để không chạy mù trên kịch bản $s_{ui} = 0$, và dùng hai đối chứng đồng ngân sách `M5`, `M6` trên `mech_random` để cô lập chính xác giả thuyết phân bổ trọng số khỏi giả thuyết cường độ phạt.
3. **Có thể tra cứu số liệu hoặc nguồn ở đâu?** `results/b45/all_0core/b45_tables.md`, `results/b45/all_0core/b45_mechanism.md`, `results/stage2/stage2m_tables.md`, `results/stage2/stage2m_summary.json` và `report_ds300/chapters/phu_luc.tex` (Bảng `tab:app-loso-m4`).
4. **Kết quả cho phép kết luận điều gì?** Dưới tín hiệu ba cờ bề mặt có $\lambda_k \le 0{,}130$, dù `ESAR V2` phân bổ lại khoảng $4{,}5\%\text{--}5{,}0\%$ ngân sách phạt một chiều so với nội suy cố định `M6`, sự thay đổi này không đem lại lợi thế giảm `Macro Hit@10` sau khi huấn luyện `MF-BCE` $40$ epoch.
5. **Cần nêu giới hạn nào để tránh suy rộng quá mức?** Không suy rộng kết quả `mech_random` ra hành vi gian lận thực tế; không kết luận “tương đương” khi KTC chứa $0$; ghi rõ $\Delta C$ của `M4 - M5` dựa trên một cặp lượt sạch dùng chung cho ba mức chèn và chưa hiệu chỉnh đa so sánh.
