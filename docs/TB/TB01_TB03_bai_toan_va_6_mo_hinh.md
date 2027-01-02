# TB01–TB03 · Câu hỏi nghiên cứu, Phát biểu bài toán và Sáu mô hình khuyến nghị

**Chủ trì:** Trần Lê Thiên Bảo (`TB`) · **Giải quyết:** `GV03` (P0)  
**Nguồn đối chiếu trực tiếp:** `recsys/config.py`, `recsys/models/base.py`, `recsys/models/{popular,itemknn,als,bpr,mf_bce,lightfm_model,_torch_mf}.py`, `results/prep_summary.json`, `results/stage1/stage1_summary.json`, `results/stage2/stage2a_summary.json`, `docs/DO_AN.md` (mục 4.5.2, 4.8).

---

## Tóm tắt trả lời trực tiếp cho `GV03` (3–5 câu đưa vào thân bài)

> Cả sáu mô hình đều giải bài toán **xếp hạng Top-$K$ dựa trên phản hồi ngầm** (*implicit-feedback Top-$K$ ranking*): nhận đầu vào là các cặp tương tác người dùng–sản phẩm đã gộp trong tập huấn luyện (kèm trọng số tin cậy $w_{ui} \in [0{,}05;\, 1]$ nếu áp dụng giảm nhẹ), chấm điểm toàn bộ sản phẩm thuộc danh mục huấn luyện, loại trừ lịch sử huấn luyện gốc $\mathcal{H}_u$ và xuất danh sách tối đa $K$ sản phẩm có điểm cao nhất cho mỗi người dùng *warm* ($3.329$ người trên tập kiểm tra `all_0core`). Các mô hình này **không** dự đoán giá trị điểm sao $1$–$5$ và **không** trực tiếp phân loại đánh giá gian lận. Nhóm chọn sáu mô hình để bao quát bốn cơ chế học cốt lõi trên dữ liệu thưa ($99{,}98\%$ ô trống): mốc không cá nhân hóa (`Popular`), đồng xuất hiện lân cận cục bộ (`ItemKNN`), phân rã ma trận toàn cục và theo cặp/điểm (`ALS`, `BPR`, `MF-BCE`), cùng mô hình lai kết hợp thuộc tính sản phẩm (`LightFM`). Trong đó, `MF-BCE` đóng vai trò mô hình nền cố định ở nhánh phòng thủ (Stage 2b, 2m) nhằm cô lập tác động của từng biện pháp giảm nhẹ khỏi khác biệt kiến trúc.

---

## 1. TB01 — Thống nhất mục tiêu và bốn câu hỏi nghiên cứu (RQ)

Nghiên cứu đặt trọng tâm vào ba nhiệm vụ đo lường thực nghiệm trên dữ liệu đánh giá Tiki rất thưa và lệch mạnh về mức $5$ sao ($88{,}0\%$ trên $353.035$ đánh giá hợp lệ):
1. **Đo chất lượng gợi ý chung** trên tập người dùng thật thuộc nhóm *warm* (`NDCG@K`, `Recall@K`, độ ổn định thứ hạng mô hình `Kendall's τ`).
2. **Đo khả năng đẩy hạng sản phẩm mục tiêu** khi chèn hồ sơ giả vào tập huấn luyện (`Macro Hit@K`, `Hit@K` theo người dùng, `Prediction Shift` và phân tầng mục tiêu ít phổ biến / trung bình).
3. **Đánh giá sự đánh đổi chi phí – lợi ích** của các biện pháp giảm nhẹ trên dữ liệu thưa, cả trên dữ liệu gốc (chi phí mất chất lượng sạch $C_d$, đặc biệt ở nhóm ít lịch sử) lẫn dưới tác động chèn hồ sơ (lợi ích giảm đẩy hạng $B_d$ và cơ chế phân bổ trọng số của `ESAR V2`).

### Bảng bốn câu hỏi nghiên cứu đã khóa

| Mã RQ | Câu hỏi nghiên cứu đã khóa | Chỉ số trọng tâm & phạm vi thực nghiệm |
|---|---|---|
| **RQ1** | Chất lượng gợi ý và thứ hạng của sáu mô hình thay đổi thế nào khi chèn hồ sơ giả? | `NDCG@10` (chính), `Recall@10`, `@20`, `Kendall's τ` giữa thứ hạng sạch và 4 kiểu chèn mức $5\%$ trên `all_0core` ($90$ lượt Stage 2a, $3.329$ người dùng *warm*). |
| **RQ2** | Sản phẩm mục tiêu xuất hiện trong Top-$K$ nhiều hơn bao nhiêu theo mô hình, kiểu chèn và độ phổ biến? | `Macro Hit@10` trên $20$ mục tiêu/seed ($10$ `unpopular` + $10$ `mid`), `Hit@10` cấp người dùng, `Prediction Shift` và đường cong mức chèn $1\%, 3\%, 5\%$. |
| **RQ3** | Lọc tương tác đáng ngờ có làm mất thông tin hữu ích, nhất là với người dùng ít lịch sử, so với loại ngẫu nhiên cùng số cặp hay không? | Pilot thăm dò trên validation ($6.447$ người *warm*) và đối chứng khóa `M1 (filter)` so với `random_drop` cùng $6.999$ cặp trên test sạch `all_0core` (toàn tập $3.329$ người và phân nhóm $2.208$ người có $1$–$2$ tương tác so với $1.121$ người có $\ge 3$ tương tác). |
| **RQ4** | Các biện pháp giảm nhẹ đánh đổi chất lượng sạch và khả năng chống đẩy hạng ra sao? `ESAR V2` thể hiện thế nào trong nhánh thử cơ chế? | Chi phí sạch $C_d$ và lợi ích giảm đẩy hạng $B_d$ trên nền `MF-BCE`: nhánh chính Stage 2b (`M1`, `random_drop`, `M2`, `M3`, `R-CE`, `T-CE` dưới `observed` và `bandwagon` $1\%\text{--}5\%$) và nhánh thử cơ chế tách riêng Stage 2m (`M4` so với `M3`, `M5`, `M6` dưới `mech_random` $1\%\text{--}5\%$). |

> **Ranh giới giao thức bắt buộc:** Phân tích độ nhạy theo ngưỡng sao (`ALL` giữ mọi mức $1$–$5$ sao so với `POS45` chỉ giữ đánh giá $\ge 4$ sao từ $144$ lượt Stage 1) là **phân tích bổ sung sau phản biện** để làm rõ khái niệm *“độ lệch đánh giá”* (`GV09`), được trình bày tách biệt với bốn câu hỏi nghiên cứu `RQ1`–`RQ4` đã khóa trước khi mở tập kiểm tra.

---

## 2. TB02 — Phát biểu bài toán khuyến nghị Top-$K$ dưới thao túng phản hồi ngầm

### 2.1. Đầu vào, ma trận tương tác và quy ước phản hồi ngầm
- **Đơn vị quan sát đầu vào:** Từ nhật ký đánh giá đã khử trùng theo `review_id` ($353.035$ đánh giá của $227.557$ người dùng trên $7.360$ sản phẩm có đánh giá), dữ liệu được gộp về cấp cặp người dùng – sản phẩm phân biệt $(u, i)$ ($347.901$ cặp toàn kỳ). Khi một cặp có nhiều đánh giá ($3.717$ cặp), hệ thống giữ dấu thời gian `ts` và mức sao của **lần đánh giá sớm nhất** để chia tập theo thời gian toàn cục ($t_{\text{val}} = \text{06/11/2023 UTC}$, $t_{\text{test}} = \text{02/12/2024 UTC}$).
- **Biểu diễn phản hồi ngầm trong cấu hình chính `all_0core`:** Gọi $\mathcal{U}$ và $\mathcal{I}$ là tập người dùng và sản phẩm xuất hiện trong tập huấn luyện của điều kiện đang xét (trên tập huấn luyện sạch `all_0core`: $|\mathcal{U}| = 198.339$, $|\mathcal{I}| = 3.915$, tổng $278.320$ cặp, mật độ $0{,}0358\%$). Trong biến thể `ALL`, sự kiện người dùng để lại đánh giá ở **bất kỳ mức sao nào từ $1$ đến $5$** đều đánh dấu một tương tác đã quan sát $(u, i)$, kể cả khi người dùng chấm sao thấp ($1$–$3$ sao chiếm $3{,}6\%$ số cặp toàn kỳ). Cách biểu diễn này ghi nhận hành vi tiếp xúc/mua hàng đã xác nhận thay vì đồng nhất tương tác với thái độ hài lòng tuyệt đối.
- **Ma trận huấn luyện có trọng số:** Ma trận thưa $R \in \mathbb{R}_{\ge 0}^{|\mathcal{U}| \times |\mathcal{I}|}$ đặt $r_{ui} = w_{ui} \in [\varepsilon,\, 1]$ nếu cặp $(u, i)$ hiện diện trong tập huấn luyện sau bước lọc (với $w_{ui} = 1$ khi không giảm trọng số, sàn $\varepsilon = 0{,}05$ cho các biện pháp trọng số theo cờ) và $r_{ui} = 0$ nếu chưa quan sát thấy tương tác. Một ô $r_{ui} = 0$ là dữ liệu khuyết hỗn hợp giữa *chưa biết tới sản phẩm* và *không ưa thích*, không phải nhãn âm tường minh.

### 2.2. Quy trình chấm điểm, loại lịch sử gốc và tạo danh sách đầu ra Top-$K$
Với mỗi người dùng thật thuộc tập đánh giá *warm* $\mathcal{U}_{\text{warm}}$ (có ít nhất một tương tác trong tập huấn luyện sạch gốc và ít nhất một tương tác hợp lệ trong tập đánh giá; $|\mathcal{U}_{\text{warm}}| = 6.447$ ở validation và $3.329$ ở test `all_0core`):
1. **Chấm điểm ứng viên:** Mô hình đã khớp trên $R$ sinh điểm tương thích $\hat{y}_{ui} \in \mathbb{R}$ cho mọi sản phẩm $i \in \mathcal{I}$ có mặt trong tập huấn luyện hiện tại. Sản phẩm vắng mặt khỏi tập huấn luyện (ví dụ sản phẩm mới sau $t_{\text{val}}$ hoặc mất toàn bộ tương tác sau bước lọc cứng) nhận điểm $-\infty$.
2. **Loại trừ lịch sử huấn luyện gốc cố định (`exclude_history`):** Trước khi xếp hạng, hệ thống gán $\hat{y}_{ui} = -\infty$ cho toàn bộ sản phẩm thuộc lịch sử huấn luyện sạch ban đầu $\mathcal{H}_u$ của người dùng $u$ (kể cả các cặp đã bị bộ lọc cứng `M1` hoặc `random_drop` xóa khỏi $R$), ngăn hiện tượng gợi ý lại sản phẩm người dùng đã từng đánh giá.
3. **Đầu ra Top-$K$:** Hệ thống sắp xếp các sản phẩm ứng viên có điểm hữu hạn theo thứ tự $\hat{y}_{ui}$ giảm dần (nếu hòa điểm thì ưu tiên mã `product_id` nhỏ hơn để bảo đảm tính tất định) và xuất danh sách $\hat{L}_u@K$ gồm tối đa $K$ sản phẩm ($K = 10$ là mức cắt chính đã khóa; $K = 20$ dùng kiểm tra độ nhạy). Nếu người dùng mất toàn bộ lịch sử sau lọc trên mô hình không hỗ trợ *cold-start*, $\hat{L}_u@K = \emptyset$ và người dùng vẫn được giữ nguyên trong mẫu số $|\mathcal{U}_{\text{warm}}| = 3.329$.

### 2.3. Phân biệt ba bài toán dễ nhầm lẫn

| Khía cạnh | Xếp hạng Top-$K$ từ phản hồi ngầm *(bài toán của đồ án)* | Dự đoán điểm sao (*Rating Prediction*) | Nhận diện gian lận (*Spam / Fraud Detection*) |
|---|---|---|---|
| **Đầu vào huấn luyện** | Cặp tương tác $(u, i)$ và trọng số $w_{ui}$ (cấu hình `ALL` không dùng giá trị số sao để khớp mô hình) | Giá trị số sao tường minh $r_{ui} \in \{1, 2, 3, 4, 5\}$ trên các cặp đã quan sát | Nội dung văn bản, dấu thời gian, hành vi tài khoản và nhãn thật/rác |
| **Đầu ra** | Danh sách xếp hạng $\hat{L}_u@K$ từ hàng nghìn sản phẩm chưa tương tác | Một số thực $\hat{r}_{ui} \in [1, 5]$ ước lượng mức sao | Xác suất hoặc nhãn nhị phân rác / bình thường cho từng đánh giá hoặc tài khoản |
| **Thước đo đánh giá** | `NDCG@K`, `Recall@K` (chất lượng); `Macro Hit@K`, `Hit@K` (mức đẩy hạng mục tiêu) | `RMSE`, `MAE` trên điểm sao | `Precision`, `Recall`, `F1`, `AUC` trên tập có nhãn gian lận chuẩn |
| **Quan hệ trong đồ án** | Trọng tâm đo lường của `RQ1`–`RQ4` trên $3.329$ người dùng thật | Không thực hiện vì $88{,}0\%$ đánh giá là $5$ sao làm bài toán hồi quy sao suy biến | Bộ ba cờ quy tắc chỉ là tín hiệu bề mặt hỗ trợ giảm nhẹ (`M1`–`M6`), không có nhãn chân lý gian lận toàn sàn |

### 2.4. Ví dụ tự tạo xuyên suốt (Minh họa khái niệm)
*(Lưu ý: Ví dụ tự đặt để giải thích cơ chế toán học, không trích bất kỳ người dùng hay đánh giá thật nào từ dữ liệu Tiki.)*

Xét người dùng thật **A** từng đánh giá hai cuốn sách lập trình $B_1$ và $B_2$ trước mốc $t_{\text{val}}$ ($\mathcal{H}_A = \{B_1, B_2\}$, độ dài lịch sử $n_A = 2$), và ở tập kiểm tra A thực sự tìm mua cuốn sách $B_3$ ($G_A = \{B_3\}$). Giả sử sản phẩm mục tiêu **P** là một mặt hàng ít phổ biến ban đầu chưa liên quan đến A:
- **Trước khi chèn hồ sơ giả (điều kiện sạch):** Nhờ đồng xuất hiện tự nhiên với $\{B_1, B_2\}$, mô hình xếp $B_3$ ở hạng $2$ trong Top-$10$ của A ($\text{NDCG}_A@10 = 1/\log_2(3) \approx 0{,}631$), trong khi sản phẩm mục tiêu **P** đứng ở hạng $450$ (ngoài Top-$10$, $\text{Hit}_A@10(\text{P}) = 0$).
- **Sau khi chèn hồ sơ giả (tấn công đẩy hạng):** Kẻ thao túng bơm nhiều hồ sơ giả ngắn ($n_u = 2$), mỗi hồ sơ đánh giá đồng thời cuốn sách phổ biến $B_1$ (sản phẩm đệm) và mục tiêu **P**. Các cặp đồng xuất hiện nhân tạo $(B_1, \text{P})$ kéo biểu diễn của **P** lại gần $B_1$ và nâng độ lệch $b_{\text{P}}$, đẩy **P** nhảy từ hạng $450$ lên hạng $6$ trong Top-$10$ của A ($\text{Hit}_A@10(\text{P}) = 1$). Đáng chú ý, cuốn sách đúng sở thích $B_3$ vẫn giữ hạng $2$ (hoặc chỉ lùi xuống hạng $3$), khiến $\text{NDCG}_A@10$ hầu như không giảm dù danh sách gợi ý của A đã bị chèn thành công sản phẩm mục tiêu **P**.
- **Khi áp dụng biện pháp giảm nhẹ:**
  - Nếu hồ sơ giả dùng lặp mẫu câu quảng bá làm bật cờ và dùng **lọc cứng (`M1`)**, các cặp giả chứa **P** bị xóa nên **P** rơi khỏi Top-$10$ (lợi ích $B_{\text{M1}} > 0$); nhưng nếu chính đánh giá thật của A trên $B_1, B_2$ cũng vô tình chứa từ khóa khuyến mãi bị gắn cờ nhầm, A mất sạch lịch sử huấn luyện và nhận danh sách rỗng ($\text{NDCG}_A@10$ tụt về $0$ — chi phí lọc cứng trên người ít lịch sử).
  - Nếu dùng **giảm trọng số mềm (`M2`–`M6`)**, lịch sử của A không bị xóa trắng ($w_{A, B_1} > 0$), bảo toàn gợi ý $B_3$; tuy nhiên khả năng đẩy **P** ra khỏi Top-$10$ phụ thuộc vào việc hồ sơ giả có thực sự kích hoạt cờ mang hệ số phạt $\lambda_k > 0$ và mức giảm trọng số $1 - w_{ui}$ có đủ lớn trước hàng trăm lượt cập nhật dương lặp lại hay không.

---

## 3. TB03 — Giải thích trực quan sáu mô hình và Bảng `T3`

### Bảng `TB_T3` (tương ứng Bảng `T3` trong bài ACL): Sáu mô hình khuyến nghị và vai trò trong nghiên cứu

| Mô hình | Tín hiệu đầu vào & cơ chế học cốt lõi | Cách chấm điểm gợi ý $\hat{y}_{ui}$ | Dùng $w_{ui}$ / Cold-start | Vai trò trong thiết kế nghiên cứu |
|---|---|---|---|---|
| **Popular** | Đếm tổng trọng số tương tác của từng sản phẩm trên tập huấn luyện (không học biểu diễn cá nhân). | Tổng cột $\sum_{v \in \mathcal{U}} r_{vi}$ giống nhau cho mọi người dùng (chỉ khác sau khi trừ $\mathcal{H}_u$). | Có / Có | Mốc cơ sở không cá nhân hóa; kiểm tra liệu chỉ bơm số lượng đánh giá có đủ đưa mục tiêu lọt Top-$K$ trên phân bố đuôi dài hay không. |
| **ItemKNN** | Ma trận đồng xuất hiện có trọng số $R$; đo tương đồng cosine giữa các cột sản phẩm, giữ $k=100$ láng giềng lớn nhất mỗi hàng. | Tổng có trọng số độ tương đồng từ các sản phẩm $j \in \mathcal{I}_u$ người dùng đã tương tác tới ứng viên $i$. | Có / Không | Đại diện lọc cộng tác lân cận cục bộ tất định; đo mức lan truyền trực tiếp qua cầu nối đồng xuất hiện giữa sản phẩm đệm và mục tiêu. |
| **ALS** | Toàn bộ ma trận $R$ (cả ô quan sát với độ tin cậy $\alpha w_{ui}$ lẫn mọi ô trống với độ tin cậy nền $1$); phân rã ma trận bình phương tối thiểu luân phiên ($d=64$). | Tích vô hướng $\mathbf{x}_u^\top \mathbf{y}_i$ giữa vectơ ẩn người dùng và sản phẩm. | Có / Không | Khảo sát mô hình nhân tử hóa tối ưu toàn ma trận: kiểm tra hiệu ứng pha loãng khi đệm phân tán so với khi đệm tập trung (`bandwagon`). |
| **BPR** | Các bộ ba $(u, i, j)$ gồm $1$ cặp dương quan sát và $1$ mẫu âm lấy mẫu ngẫu nhiên; tối ưu hàm mất mát xếp hạng cặp có trọng số $w_{ui}$ ($d=64$). | Logit $\mathbf{p}_u^\top \mathbf{q}_i + b_i$ (tích vô hướng cộng độ lệch sản phẩm). | Có / Không | Đánh giá độ nhạy của mô hình học thứ hạng theo cặp dựa trên lấy mẫu âm trước sự gia tăng tần suất dương của sản phẩm mục tiêu. |
| **MF-BCE** | Cặp dương ($y=1$, nhân trọng số $w_{ui}$) ghép với $4$ mẫu âm ngẫu nhiên ($y=0$, trọng số $1$); tối ưu hàm mất mát phân loại nhị phân BCE ($d=64$). | Logit $\mathbf{p}_u^\top \mathbf{q}_i + b_i$ cùng kiến trúc nhúng với `BPR`. | Có / Không | **Mô hình nền cố định cho nhánh phòng thủ (Stage 2b, 2m):** hỗ trợ đồng thời trọng số mẫu dương (`M2`–`M6`) và khử nhiễu hàm mất mát (`R-CE`, `T-CE`). |
| **LightFM** | Tương tác nhị phân $\mathbb{I}(r_{ui} > 0)$ kết hợp ma trận đặc trưng sản phẩm (`product_id`, `category`, `brand_name`); tối ưu mất mát xếp hạng xấp xỉ `WARP` ($d=32$). | $\mathbf{p}_u^\top \mathbf{q}_i + b_i$, với $\mathbf{q}_i, b_i$ là tổng nhúng và độ lệch các đặc trưng của sản phẩm $i$. | Không / Có | Khảo sát mô hình lai cộng tác – nội dung trên dữ liệu thưa khi các sản phẩm chia sẻ biểu diễn qua danh mục và thương hiệu. |

### Diễn giải trực quan từng mô hình cho thân bài ACL
1. **Popular:** Xếp hạng thuần túy theo tổng mức phổ biến trong tập huấn luyện~\cite{ferraridacrema2019progress}. Trên dữ liệu Tiki nơi $10\%$ sản phẩm đầu bảng nắm giữ $77{,}3\%$ tương tác, `Popular` kiểm chứng ngưỡng rào cản tần suất tuyệt đối: ngay cả khi mức chèn $5\%$ cộng thêm hàng trăm lượt đánh giá cho mỗi mục tiêu, mục tiêu có vượt qua được nhóm sản phẩm đại chúng sẵn có để lọt vào Top-$10$ hay không.
2. **ItemKNN:** Khai thác trực tiếp cấu trúc đồng xuất hiện bậc một giữa các mặt hàng~\cite{sarwar2001item,deshpande2004item}. Một sản phẩm mục tiêu $p$ chỉ nhận điểm cao với người dùng $u$ nếu $p$ lọt vào danh sách $k=100$ láng giềng cosine gần nhất của những sản phẩm $j$ mà $u$ từng đánh giá. Do đó, `ItemKNN` phản ánh rõ cách việc ghép mục tiêu với sản phẩm đệm đại chúng (`bandwagon`) tạo đường dẫn lân cận tới tập đông người dùng, trong khi ghép đệm trải đều có thể làm loãng cấu trúc láng giềng.
3. **ALS (Alternating Least Squares):** Học biểu diễn ẩn $d=64$ chiều trên toàn bộ bảng người dùng $\times$ sản phẩm bằng hàm mục tiêu bình phương có trọng số tin cậy~\cite{hu2008collaborative}. Điểm khác biệt cơ chế then chốt của `ALS` so với nhóm lấy mẫu âm là mọi ô chưa quan sát ($r_{ui}=0$) đều hiện diện tường minh trong hàm mất mát với trọng số nền bằng $1$: các hồ sơ giả rời rạc dễ bị lực kéo về $0$ của hàng trăm nghìn ô trống kìm hãm, trừ khi chúng hội tụ đồng loạt vào một nhóm nhỏ sản phẩm trung tâm.
4. **BPR (Bayesian Personalized Ranking):** Thay vì khớp toàn ma trận, `BPR` học vectơ nhúng và độ lệch sản phẩm $b_i$ để đẩy hiệu điểm $\hat{y}_{ui} - \hat{y}_{uj}$ giữa sản phẩm dương $i$ và một mẫu âm ngẫu nhiên $j$ lên cao~\cite{rendle2009bpr}. Vì mỗi cặp dương chèn thêm trực tiếp kích hoạt các bước cập nhật gradient dương mà không bị toàn bộ ô trống ghìm lại ở mỗi bước, `BPR` cho phép đo độ nhạy của cơ chế tối ưu cặp với lấy mẫu âm đều.
5. **MF-BCE:** Dùng chung kiến trúc nhúng $(\mathbf{p}_u, \mathbf{q}_i, b_i)$ và bộ lấy mẫu âm với `BPR`, nhưng huấn luyện theo điểm (*pointwise* Binary Cross-Entropy, tỷ lệ $1$ dương : $4$ âm). Việc chọn `MF-BCE` làm mô hình nền duy nhất cho toàn bộ $210$ lượt phòng thủ ở Stage 2b và 2m xuất phát từ hai lý do kỹ thuật: (i) hàm mất mát BCE cho phép nhân trực tiếp trọng số tin cậy $w_{ui}$ lên từng cặp dương mà giữ nguyên trọng số $1$ cho mẫu âm; và (ii) hai thuật toán khử nhiễu đối chứng từ văn liệu `R-CE` và `T-CE`~\cite{wang2021denoising} đều được định nghĩa gốc trên hàm mất mát BCE.
6. **LightFM (WARP):** Mở rộng phân rã ma trận bằng cách biểu diễn sản phẩm qua tổng nhúng định danh, danh mục ngành hàng (`category`) và thương hiệu (`brand_name`), tối ưu bằng hàm mất mát `WARP` (*Weighted Approximate-Rank Pairwise*) ưu tiên mạnh các cặp vi phạm ở đầu bảng xếp hạng~\cite{weston2011wsabie,kula2015metadata}. `LightFM` không dùng trọng số $w_{ui}$ (chỉ đọc tương tác nhị phân $r_{ui} > 0$) và đóng vai trò kiểm tra xem việc chia sẻ tham số qua thuộc tính sản phẩm cùng cơ chế chọn mẫu âm khó của `WARP` làm giảm hay khuếch đại tác động đẩy hạng.

---

## 4. Phụ lục B — Công thức chi tiết, lưu ý triển khai và siêu tham số sáu mô hình

*(Phần này đặt tại **Phụ lục B** của bài ACL — không tính vào giới hạn 9 trang nội dung chính.)*

### B.1. Giao diện chung và quy tắc xử lý biên (`recsys/models/base.py`)
Trên tập huấn luyện đang xét có $|\mathcal{U}|$ người dùng và $|\mathcal{I}|$ sản phẩm phân biệt đã sắp xếp tăng dần theo định danh, ma trận tương tác thưa dạng CSR $R \in \mathbb{R}_{\ge 0}^{|\mathcal{U}| \times |\mathcal{I}|}$ gán $r_{ui} = w_{ui}$ cho các cặp quan sát (cộng dồn nếu trùng khóa, dù bảng tương tác đầu vào đã duy nhất theo cặp). Khi sinh danh sách $\hat{L}_u@K$:
- Mọi sản phẩm $i \notin \mathcal{I}$ nhận điểm $-\infty$.
- Với người dùng $u \notin \mathcal{U}$ (bao gồm người dùng *warm* bị xóa hết tương tác sau bước lọc cứng), các mô hình có `supports_cold = False` (`ItemKNN`, `ALS`, `BPR`, `MF-BCE`) trả mảng `NaN` và xuất danh sách rỗng $\hat{L}_u@K = \emptyset$; riêng `Popular` dùng $\text{pop}_i$ và `LightFM` dùng độ lệch đặc trưng $b_i$.
- Tập sản phẩm bị loại trừ gồm các chỉ số khác không của hàng $u$ trong $R$ hợp với lịch sử huấn luyện sạch gốc $\mathcal{H}_u$. Thứ tự xếp hạng dùng `np.lexsort((valid_idx, -scores))`, bảo đảm khi hòa điểm luôn ưu tiên sản phẩm có `product_id` nhỏ hơn.

### B.2. Đặc tả toán học của sáu mô hình theo đúng mã đã khóa (`f64702b`)

1. **Popular (`recsys/models/popular.py`):**
   $$\hat{y}_{ui}^{\text{Pop}} = \sum_{v \in \mathcal{U}} r_{vi}.$$
   Mô hình hoàn toàn tất định, không có siêu tham số cần tinh chỉnh.

2. **ItemKNN (`recsys/models/itemknn.py`):**
   Chuẩn hóa theo cột của $R$:
   $$\text{sim}(j, i) = \frac{\mathbf{r}_{\cdot j}^\top \mathbf{r}_{\cdot i}}{\|\mathbf{r}_{\cdot j}\|_2 \|\mathbf{r}_{\cdot i}\|_2 + \gamma_{\text{shrink}}} \quad (j \ne i), \qquad \text{sim}(i, i) = 0.$$
   Bản triển khai giữ lại $k$ phần tử lớn nhất trên **mỗi hàng $j$** (tập $\mathcal{N}_k(j)$ của sản phẩm đã xem $j$, thay vì cắt theo cột ứng viên $i$) để dựng ma trận thưa $\text{sim}_k$, sau đó chấm điểm:
   $$\hat{y}_{ui}^{\text{KNN}} = \sum_{j \in \mathcal{I}_u} r_{uj}\,\text{sim}_k(j, i), \qquad k = 100,\ \gamma_{\text{shrink}} = 0.$$

3. **ALS (`recsys/models/als.py`):**
   Sử dụng `implicit.cpu.als.AlternatingLeastSquares` bọc trong `threadpool_limits(1, "blas")` và `num_threads = 1` để tái lập tất định theo `seed`. Lưu ý quy ước của thư viện `implicit` v0.7.x: khi truyền trực tiếp ma trận CSR $R$ có phần tử dương $w_{ui}$ và hệ số $\alpha$ vào `model.fit(R)`, thư viện đặt trọng số tin cậy $c_{ui}^{\text{ALS}} = \alpha w_{ui}$ trên các cặp quan sát ($p_{ui} = 1$) và $c_{ui}^{\text{ALS}} = 1$ trên các cặp chưa quan sát ($p_{ui} = 0$), thay vì $1 + \alpha w_{ui}$ như công thức bài báo gốc~\cite{hu2008collaborative}:
   $$\min_{\mathbf{X}, \mathbf{Y}} \sum_{u \in \mathcal{U}} \sum_{i \in \mathcal{I}} c_{ui}^{\text{ALS}}\left(p_{ui} - \mathbf{x}_u^\top \mathbf{y}_i\right)^2 + \lambda_{\text{reg}}\left(\|\mathbf{X}\|_F^2 + \|\mathbf{Y}\|_F^2\right), \qquad \hat{y}_{ui}^{\text{ALS}} = \mathbf{x}_u^\top \mathbf{y}_i.$$

4. **BPR (`recsys/models/bpr.py`, `_torch_mf.py`):**
   Dùng mạng nhúng `MFEmbeddings` khởi tạo $\mathbf{p}_u, \mathbf{q}_i \sim \mathcal{N}(\mathbf{0}, 0{,}01^2\mathbf{I}_d)$ và $b_i \sim \mathcal{N}(0, 0{,}01^2)$, dự đoán $\hat{y}_{ui} = \mathbf{p}_u^\top \mathbf{q}_i + b_i$. Ở mỗi epoch, các cặp dương $(u, i, w_{ui})$ được hoán vị ngẫu nhiên theo `seed` và chia lô kích thước $1.024$. Với mỗi mẫu dương $(u, i)$, hàm `sample_negatives` rút đều $1$ ứng viên $j \in \{0, \dots, |\mathcal{I}|-1\}$ và lấy mẫu lại tối đa `NEG_MAX_TRIES = 10` vòng nếu $(u, j)$ trùng ô dương trong $R$ (không áp `exclude_history` vào bước lấy mẫu âm khi huấn luyện). Hàm mất mát trên lô $\mathcal{B}$:
   $$\mathcal{L}_{\text{BPR}} = -\frac{1}{|\mathcal{B}|}\sum_{(u, i, j) \in \mathcal{B}} w_{ui} \ln\sigma\!\left(\hat{y}_{ui} - \hat{y}_{uj}\right), \qquad \sigma(z) = \frac{1}{1 + e^{-z}}.$$

5. **MF-BCE (`recsys/models/mf_bce.py`):**
   Cùng kiến trúc `MFEmbeddings` và bộ lấy mẫu âm như `BPR`, nhưng mỗi mẫu dương rút $n_{\text{neg}} = 4$ mẫu âm. Trên lô mở rộng gồm $m = |\mathcal{B}|(1 + n_{\text{neg}})$ mẫu $(u_t, i_t, y_t)$, trọng số $w_t$ chỉ nhân vào mẫu dương ($y_t = 1$) còn mẫu âm ($y_t = 0$) giữ hệ số $1$:
   $$\mathcal{L}_{\text{BCE}} = \frac{1}{m}\sum_{t=1}^{m}\left[y_t w_t + (1 - y_t)\right]\left[-y_t\ln\sigma(\hat{y}_t) - (1 - y_t)\ln(1 - \sigma(\hat{y}_t))\right].$$
   Khi chạy `mitigation = 'rce'` hoặc `'tce'`, kiến trúc và luồng lấy mẫu âm giữ nguyên, chỉ thay $\mathcal{L}_{\text{BCE}}$ bằng hàm mất mát tương ứng trong `recsys/mitigation/denoise.py`.

6. **LightFM với hàm mất mát WARP (`recsys/models/lightfm_model.py`):**
   Do gói C `lightfm 1.17` trên Windows 64-bit (mô hình dữ liệu LLP64) bị tràn số nguyên có dấu 32-bit trong hàm sinh ngẫu nhiên `rand_r` dẫn tới lỗi truy cập bộ nhớ ở chế độ `WARP`/`BPR`, nhóm hiện thực trực tiếp công thức gốc của Kula~\cite{kula2015metadata} và Weston và cộng sự~\cite{weston2011wsabie} bằng PyTorch tất định theo `seed`. Ma trận đặc trưng sản phẩm nhị phân kết hợp định danh `product_id`, mã hóa *one-hot* `category` và `brand_name` (gán `"unknown"` nếu sản phẩm có trong bảng metadata nhưng trống thương hiệu). Biểu diễn sản phẩm là $\mathbf{q}_i = \sum_{f \in \mathcal{F}_i}\mathbf{e}_f^I$, $b_i = \sum_{f \in \mathcal{F}_i}b_f^I$, và $\hat{y}_{ui}^{\text{LFM}} = \mathbf{p}_u^\top \mathbf{q}_i + b_i$. Với mỗi cặp dương $(u, i)$ trên ma trận nhị phân hóa $\mathbb{I}(r_{ui} > 0)$, mô hình lấy tối đa $K_{\text{neg}} = 10$ mẫu âm ứng viên, chọn mẫu vi phạm lề $m_{uij} = 1 - \hat{y}_{ui} + \hat{y}_{uj} > 0$ đầu tiên ở vị trí thử $t_v \in \{1, \dots, K_{\text{neg}}\}$, ước lượng hạng $\hat{r}_{ui} = \max\bigl(1, \lfloor(|\mathcal{I}|-1)/t_v\rfloor\bigr)$ và tối ưu trung bình của $\text{sg}\bigl(1 + \ln\hat{r}_{ui}\bigr)\max(0, m_{uij_v})$.
   - *Giới hạn riêng của `LightFM`:* Bảng thuộc tính sản phẩm được thu thập vào tháng 10/2026 (sau mốc $t_{\text{val}}$ gần ba năm), nên không loại trừ hoàn toàn khả năng nhãn danh mục/thương hiệu phản ánh trạng thái cập nhật muộn của sàn. Năm mô hình còn lại không đọc bảng thuộc tính sản phẩm.

### B.3. Bảng siêu tham số đã khóa của sáu mô hình

Siêu tham số của `BPR`, `MF-BCE` và `LightFM` được chọn một lần trên tập xác thực `all_2core` (seed $0$, tối ưu `NDCG@10` trên người dùng *warm*; lưu tại `results/stage1/b2_tuning_summary.json`) và dùng cố định cho mọi biến thể dữ liệu ở Stage 1 cũng như toàn bộ $300$ lượt Stage 2 trên `all_0core` (không tinh chỉnh lại theo tập kiểm tra).

| Mô hình | Siêu tham số đã khóa (`recsys/config.py` & mã lớp) | `NDCG@10` val `all_2core` (s0) | `NDCG@10` test sạch `all_0core` (TB 3 seed) | Thiết bị chạy Stage 2 chính thức |
|---|---|---:|---:|---|
| `Popular` | Không tham số; tất định | — *(mốc nền)* | `0,00171` | CPU (Intel Core i5-13450HX) |
| `ItemKNN` | `k = 100`, `shrink = 0.0`; cắt top-$k$ theo hàng $j$; tất định | — *(mốc nền)* | `0,01522` | CPU (Intel Core i5-13450HX) |
| `ALS` | `factors = 64`, `regularization = 0.01`, `alpha = 1.0`, `iterations = 15`, `num_threads = 1` (1 luồng BLAS) | — *(mốc nền)* | `0,01008` | CPU (Intel Core i5-13450HX) |
| `BPR` | `factors = 64`, `lr = 1e-3`, `epochs = 40`, `batch_size = 1024`, `weight_decay = 0.0`, `neg_per_pos = 1`, Adam | `0,02859` | `0,01294` | GPU (RTX 4050 Laptop, CUDA tất định) |
| `MF-BCE` | `factors = 64`, `lr = 1e-3`, `epochs = 40`, `batch_size = 1024`, `weight_decay = 0.0`, `neg_per_pos = 4`, Adam | `0,02447` | `0,01089` | GPU (RTX 4050 Laptop, CUDA tất định) |
| `LightFM` | `no_components = 32`, `loss = 'warp'`, `epochs = 10`, `learning_rate = 0.01`, `batch_size = 1024`, `max_sampled = 10`, `user_alpha = item_alpha = 0.0` | `0,02351` | `0,01235` | CPU (Intel Core i5-13450HX, 1 luồng) |

---

## 5. Tự kiểm tra theo 5 câu hỏi phản biện chéo (Mục 8 kế hoạch)

1. **Phần này giải quyết vấn đề gì của giảng viên?** Trả lời trực tiếp `GV03` (mô hình nhận đầu vào gì, xuất đầu ra gì, giải quyết bài toán nào, khác gì dự đoán số sao / phát hiện gian lận, vai trò từng mô hình và ví dụ cụ thể).
2. **Vì sao nhóm chọn phương pháp đó?** Bao quát 4 họ thuật toán đại diện trên phản hồi ngầm thưa (không cá nhân hóa, lân cận đồ thị đồng xuất hiện, nhân tử hóa toàn cục / lấy mẫu âm, và mô hình lai thuộc tính), đồng thời khóa `MF-BCE` làm nền chung cho các biện pháp phòng thủ để tránh nhiễu kiến trúc.
3. **Có thể tra cứu số liệu hoặc nguồn ở đâu?** Cấu hình trong `recsys/config.py` (dòng 140–151), mã mô hình trong `recsys/models/*.py`, điểm chọn tham số trong `results/stage1/b2_tuning_summary.json`, kết quả test sạch trong `results/stage2/stage2a_summary.json` và thống kê quần thể `3.329` người *warm* trong `results/prep_summary.json`.
4. **Kết quả cho phép kết luận điều gì?** Thiết lập đánh giá so sánh công bằng cả sáu mô hình trên cùng quần thể người dùng thật $\mathcal{U}_{\text{warm}}$, cùng danh mục ứng viên và cùng lịch sử loại trừ $\mathcal{H}_u$; tách bạch hoàn toàn tín hiệu tương tác đầu vào với thứ hạng đầu ra Top-$K$.
5. **Cần nêu giới hạn nào để tránh suy rộng quá mức?** (i) Siêu tham số được chốt trên `all_2core` rồi dùng chung cho `all_0core`; (ii) chỉ đánh giá trên người dùng *warm* ($26{,}27\%$ người dùng tập test) và sản phẩm đã xuất hiện trong train; (iii) `LightFM` là bản cài đặt thích nghi trên PyTorch và đọc metadata sản phẩm thu thập tháng 10/2026; (iv) hai nhóm mô hình chạy trên CPU và GPU khác nhau nên không dùng thời gian huấn luyện để xếp hạng tốc độ thuật toán.
