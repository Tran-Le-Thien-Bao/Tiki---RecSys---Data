# 4.X & 5. Kịch bản thao túng, thiết lập thực nghiệm, lựa chọn Top-10 và định nghĩa thước đo (PC02–PC03 · GV01)

> **Phụ trách:** Nguyễn Trần Phú Cường (`PC`) · **Vị trí ACL:** Phần A ghép vào Mục 4 (Phương pháp — Kịch bản chèn, sau phần gán nhãn của PB); Phần B là Mục 5 (Thiết lập thực nghiệm, ~1,0 trang ACL).

---

## Phần A — Thiết kế các kịch bản thao túng (cho Mục 4)

Để đo độ bền vững của sáu mô hình trước hành vi đẩy hạng (*push attack*) trong bối cảnh phản hồi ngầm, nghiên cứu sử dụng bộ sinh hồ sơ giả đã khóa tại `recsys/attacks/generate.py` (tham số trong `recsys/config.py`) trên bản dữ liệu chuẩn `all_0core` ($198.339$ người dùng gốc, $3.915$ sản phẩm trong `train` sạch). Toàn bộ hồ sơ giả chỉ được chèn vào `train`, mang mã `user_id` âm (`-1, -2, ...`) và không chỉnh sửa hay sao chép nội dung đánh giá thật.

1. **Chọn sản phẩm mục tiêu phân tầng:** Với mỗi `seed` $\in \{0, 1, 2\}$, $3.915$ sản phẩm trong `train` sạch được xếp giảm dần theo số người dùng gốc (phá hòa theo `product_id` tăng dần). Nhóm chọn ngẫu nhiên không hoàn lại $20$ sản phẩm mục tiêu mỗi `seed`, gồm $10$ sản phẩm ít phổ biến (`unpopular`, phân vị $70\%$–$100\%$, độ phổ biến thực tế $1$–$3$ người dùng) và $10$ sản phẩm phổ biến trung bình (`mid`, phân vị $40\%$–$60\%$, độ phổ biến $5$–$16$ người dùng). Gộp ba `seed` tạo ra $60$ cặp `(seed, product_id)`, tương ứng $59$ sản phẩm phân biệt (có $1$ sản phẩm `unpopular` xuất hiện ở cả `seed 0` và `seed 1`; chi tiết tại Phụ lục D).
2. **Kích thước hồ sơ đệm và cấu trúc lồng nhau:** Kích thước sản phẩm đệm (filler) được đặt bằng trung vị số tương tác mỗi người dùng gốc trong `train` sạch, bằng $F = 1$ (do $75{,}7\%$ người dùng chỉ có một tương tác). Vì vậy, mỗi hồ sơ giả gồm đúng $2$ cặp tương tác: $1$ sản phẩm mục tiêu (phân bổ xoay vòng $j \bmod 20$ để mỗi mục tiêu nhận số hồ sơ gần như đều nhau) và $1$ sản phẩm đệm ngoài tập $20$ mục tiêu. Mức chèn được xác định theo tỷ lệ số hồ sơ giả trên số người dùng gốc trong `train` ($198.339$):
   - **1%:** $1.983$ hồ sơ ($3.966$ cặp tương tác giả);
   - **3%:** $5.950$ hồ sơ ($11.900$ cặp tương tác giả);
   - **5%:** $9.917$ hồ sơ ($19.834$ cặp tương tác giả, khoảng $496$ hồ sơ/mục tiêu).
   Các mức chèn có cấu trúc **lồng nhau** (hồ sơ ở mức $1\%$ là tiền tố của mức $3\%$ và $5\%$) theo cùng luồng ngẫu nhiên cho từng cặp `(seed, attack)`, nên các mức không được diễn giải như các mẫu độc lập.
3. **Bốn kiểu chèn trong nhánh chính (Stage 2a):** Được chuyển thể sang phản hồi ngầm từ các chiến lược thao túng cổ điển \cite{lam2004shilling,burke2015robust,shrestha2021empirical}:
   - **`random`:** Chọn sản phẩm đệm đều trên toàn bộ sản phẩm ngoài tập mục tiêu; dấu thời gian trải đều trong miền `train`; nội dung rỗng.
   - **`average`:** Chọn sản phẩm đệm theo xác suất tỷ lệ với độ phổ biến trong `train` sạch (phản ánh phân bố phổ biến chung, không gán sao trung bình như bài toán hồi quy sao); dấu thời gian trải đều; nội dung rỗng.
   - **`bandwagon`:** Chọn sản phẩm đệm đều trong $50$ sản phẩm phổ biến nhất (`BANDWAGON_TOP_N = 50`, loại trừ mục tiêu nếu trùng); dấu thời gian trải đều; nội dung rỗng.
   - **`observed`:** Chọn sản phẩm đệm theo tỷ lệ độ phổ biến tương tự `average`, nhưng dùng luồng ngẫu nhiên riêng (`SeedSequence([seed, 3])` so với `SeedSequence([seed, 1])`), đăng hai tương tác trong mỗi hồ sơ cách nhau $2$ phút (`OBSERVED_GAP_MIN = 2`) và gán ngẫu nhiên một trong ba mẫu câu khen tự tạo dài trên $20$ ký tự (không lấy từ dữ liệu thật và không chứa từ khóa `promo`).
4. **Tín hiệu cờ và phân tách phạm vi:** Khi chạy bộ gắn cờ theo cửa sổ `train` (`created_at < t_val`), chỉ kiểu `observed` kích hoạt cờ `dup_content` trên $100\%$ số cặp giả ($3.966$ / $11.900$ / $19.834$ cặp ở mức $1\%$ / $3\%$ / $5\%$); ba kiểu `random`, `average`, `bandwagon` kích hoạt $0$ cờ ở mọi mức. Không có kiểu chèn gốc nào kích hoạt `promo` hay `burst`. Vì `average` và `observed` khác nhau đồng thời về luồng chọn sản phẩm đệm, dấu thời gian và văn bản, chênh lệch nhỏ giữa hai kiểu này không được quy riêng cho nội dung văn bản. Kết quả nhánh Stage 2a được tách hoàn toàn khỏi $36$ lượt thăm dò trước khóa (`results/stage2_tham_do/`) và nhánh thử cơ chế `mech_random` (Stage 2m, nơi hồ sơ giả được chủ đích gán tín hiệu `promo`/`burst`).

---

## Phần B — Mục 5: Thiết lập thực nghiệm

### 5.1. Giao thức đánh giá và phạm vi 300 lượt đã khóa

Toàn bộ thực nghiệm chính thức Giai đoạn 2 chạy trên bản chia `all_0core` đã chốt từ Giai đoạn 1, đánh giá một lần trên tập `test` theo mốc thời gian toàn cục tại đúng commit mã huấn luyện khóa `f64702b` (kiểm toán tự động tại `results/stage2_audit.md` và trang `Audit_300_Runs` của `TopK_Analysis.xlsx` xác nhận đủ $300/300$ lượt đạt, $300$ `run_id` phân biệt, $0$ lỗi, $0$ lượt thừa).

- **Quần thể đánh giá cố định:** Mọi lượt đều đánh giá trên đúng $3.329$ người dùng gốc thuộc tập *warm* trên `test` (những người đã có tương tác trong `train` gốc và có tương tác trong `test` sau khi giới hạn sản phẩm theo `train`). Khi tạo danh sách gợi ý Top-$K$, hệ thống luôn loại lịch sử `train` gốc $\mathcal{H}_u$ của từng người dùng và giữ nguyên mẫu số $3.329$ (kể cả khi biện pháp lọc làm người dùng mất hết lịch sử huấn luyện).
- **Cấu trúc 300 lượt và ba `seed`:** Thực nghiệm chạy trên ba `seed` $\in \{0, 1, 2\}$, gồm: (i) $90$ lượt nhánh 2a ($6$ mô hình $\times$ [sạch $+$ $4$ kiểu chèn mức $5\%$] $\times$ $3$ `seed`); (ii) $126$ lượt biện pháp nhánh 2b trên `MF-BCE` và $12$ lượt bổ sung `M0` ở mức $1\%, 3\%$ (`observed`, `bandwagon`); (iii) $72$ lượt nhánh thử cơ chế `2m` (báo cáo tách riêng). Nhánh 2a đọc tổng cộng $102$ lượt ($90$ lượt chính $+$ $12$ lượt đường cong `M0`). Mỗi lượt lưu kết quả tổng hợp và bảng `per_target_hits` gồm đúng $20$ mục tiêu ($300 \times 20 = 6.000$ dòng mục tiêu).
- **Minh bạch về lịch sử mở tập `test`:** Trước khi khóa `f64702b`, nhóm từng chạy $36$ lượt thăm dò trên `test` (`6` mô hình $\times$ [sạch $+$ `observed 5%`] $\times$ $3$ `seed`, `git_commit = "unknown"`). Toàn bộ $36$ lượt này đã được cách ly sang `results/stage2_tham_do/` và không dùng trong bất kỳ bảng hay hình chính nào; mọi tham số khử nhiễu `R-CE`, `T-CE` được chọn riêng trên `validation` sạch. Dù vậy, việc `test` từng được mở sớm là một giới hạn phương pháp luận được ghi nhận tường minh.

### 5.2. Lý do lựa chọn Top-10 và kiểm tra độ nhạy ở Top-20 (GV01)

Trong hệ khuyến nghị thương mại điện tử dựa trên phản hồi ngầm, danh sách gợi ý Top-$K$ biểu diễn **ngân sách hiển thị hữu hạn** trên giao diện sản phẩm, nơi người dùng chủ yếu chú ý các vị trí đầu danh sách \cite{deshpande2004item,ferraridacrema2019progress}. Nhóm khóa **$K = 10$** làm ngưỡng cắt đánh giá chính vì ba lý do thực nghiệm:
1. **Tập trung phần đầu danh sách xếp hạng:** `NDCG@10` áp chiết khấu logarit mạnh theo vị trí, phản ánh trực tiếp khả năng đưa sản phẩm liên quan vào nhóm hiển thị ưu tiên, đồng thời phù hợp với thông lệ đánh giá Top-$K$ trong các nghiên cứu kiểm chuẩn hệ khuyến nghị \cite{ferraridacrema2019progress,sun2023fresh}.
2. **Nhất quán giữa hai bài toán đánh giá:** Ngưỡng $K = 10$ đủ chặt để kiểm tra xem sản phẩm mục tiêu bị thao túng có thực sự xâm nhập vào nhóm gợi ý dễ thấy nhất hay không (`Hit@10`, `MacroHit@10`), thay vì chỉ tăng nhẹ điểm dự đoán ở phần đuôi danh sách.
3. **Khóa trước khi thử nghiệm và kiểm chứng độ nhạy tại $K = 20$:** Như \citet{tamm2021quality} chỉ ra, việc lựa chọn ngưỡng cắt $K$ có thể làm thay đổi độ lớn chỉ số và đôi khi ảnh hưởng thứ tự mô hình. Vì mỗi lượt Stage 2 lưu đồng thời cả $K = 10$ và $K = 20$, nghiên cứu dùng **$K = 20$ làm phân tích độ nhạy hậu nghiệm** trên cùng $300$ lượt đã khóa để kiểm tra mức độ ổn định của thứ hạng mô hình sạch và mức đẩy hạng mục tiêu (trình bày tại Mục 6.6 và Hình H5b). Nghiên cứu **không** khẳng định $K = 10$ là tối ưu hay giả định giao diện Tiki luôn hiển thị đúng $10$ sản phẩm.

### 5.3. Định nghĩa thước đo, quy ước dấu và phương pháp thống kê (PC03)

Nghiên cứu sử dụng hai nhóm chỉ số: **chỉ số chính đã khóa** (`NDCG@10` và `MacroHit@10` kèm `Hit@10`) và **chỉ số bổ sung** (gồm `Recall@K`, `Prediction Shift`, `Kendall's τ` đã lưu trong Stage 2a, và $P_{\mathrm{increase}}@K$ cùng so sánh tại $K = 20$ tính hậu nghiệm). Cần phân biệt rạch ròi **`Hit@K` mục tiêu** (tỷ lệ người dùng bị chèn ít nhất một *sản phẩm mục tiêu tấn công* vào Top-$K$) với khái niệm tỷ lệ trúng *sản phẩm liên quan thực tế* trong đánh giá chất lượng.

| Thước đo | Phạm vi / Loại | Định nghĩa và câu hỏi trả lời |
|---|---|---|
| $\mathrm{NDCG}@K$ | Chính ($K=10$), Phụ ($K=20$) | Chất lượng xếp hạng có trọng số vị trí trên $3.329$ người *warm*: sản phẩm có tương tác tương lai nằm cao đến đâu trong Top-$K$? |
| $\mathrm{Recall}@K$ | Phụ ($K=10, 20$) | Mức độ bao phủ tương tác tương lai trong Top-$K$: danh sách tìm lại được bao nhiêu phần sản phẩm người dùng thực sự đánh giá ở `test`? |
| $\mathrm{Hit}@K$ mục tiêu | Kèm chính ($K=10$), Phụ ($K=20$) | Tỷ lệ người dùng *warm* nhận **ít nhất một** trong $20$ sản phẩm mục tiêu trong Top-$K$. |
| $\mathrm{MacroHit}@K$ | Chính ($K=10$), Phụ ($K=20$) | Tính tỷ lệ trúng riêng cho từng mục tiêu trên mẫu số người dùng đủ điều kiện (đã loại những người từng tương tác với mục tiêu đó trong `train` gốc), sau đó lấy trung bình đều qua $20$ mục tiêu mỗi `seed`. |
| Prediction Shift ($\Delta \hat{y}$) | Bổ sung (Stage 2a) | Trung bình độ dịch chuyển điểm dự đoán của sản phẩm mục tiêu giữa điều kiện có chèn và sạch trên cùng người dùng và `seed`. **Chỉ so trong cùng mô hình** vì thang điểm giữa các mô hình khác nhau. |
| Kendall's $\tau$ | Bổ sung (Stage 2a, $K=10$; mô tả $K=20$) | Hệ số tương quan hạng của thứ tự $6$ mô hình theo $\mathrm{NDCG}@K$ giữa điều kiện sạch và từng kiểu chèn: thứ hạng tương đối giữa các mô hình ổn định đến đâu? |
| Chi phí sạch $C_d$ | Chính (Stage 2b/2m) | $C_d = \mathrm{NDCG}@10_{\text{sạch}}(M_0) - \mathrm{NDCG}@10_{\text{sạch}}(d)$. Giá trị **dương** ($C_d > 0$) nghĩa là biện pháp $d$ làm **giảm** chất lượng sạch so với `M0`. |
| Lợi ích giảm đẩy hạng $B_d$ | Chính (Stage 2b/2m) | Với mức đẩy hạng $L_d = \mathrm{MacroHit}@10_{\text{chèn}}(d) - \mathrm{MacroHit}@10_{\text{sạch}}(d)$, định nghĩa $B_d = L_0 - L_d$. Giá trị **dương** ($B_d > 0$) nghĩa là biện pháp $d$ **giảm** mức đẩy hạng so với `M0`. |
| $P_{\mathrm{increase}}@K$ | Bổ sung hậu nghiệm ($K=10, 20$) | Tỷ lệ cặp `(seed, product_id)` ghép hợp lệ có tỷ lệ trúng mục tiêu tăng nghiêm ngặt ($\mathrm{hit\_rate}_{\text{chèn}}@K - \mathrm{hit\_rate}_{\text{sạch}}@K > 0$): mức đẩy hạng diễn ra rộng khắp trên nhiều mục tiêu hay chỉ tập trung ở vài sản phẩm? |

**Quy ước dấu nhánh 2a (tác động thao túng):** Với mỗi mô hình, kiểu chèn và `seed`, chênh lệch luôn tính theo ghép cặp cùng `seed` trước khi lấy trung bình qua ba `seed`:
$$\Delta\mathrm{NDCG}@K = \mathrm{NDCG}_{\text{chèn}}@K - \mathrm{NDCG}_{\text{sạch}}@K, \qquad \Delta\mathrm{MacroHit}@K = \mathrm{MacroHit}_{\text{chèn}}@K - \mathrm{MacroHit}_{\text{sạch}}@K$$
Trong toàn bài, $\Delta\mathrm{NDCG}@K$ được báo cáo trên **thang gốc** (hoặc ghi rõ $\times 10^{-3}$ khi rút gọn bảng), còn $\Delta\mathrm{Hit}@K$ và $\Delta\mathrm{MacroHit}@K$ được báo cáo theo **điểm phần trăm** (điểm %, bằng hiệu tỷ lệ nhân $100$), không trộn lẫn với mức thay đổi tương đối (%).

**Ước lượng bất định và quy tắc suy luận:** Với các chỉ số tại $K = 10$ trong `stage2a_summary.json`, khoảng tin cậy (KTC) $95\%$ được tính bằng bootstrap ghép cặp $1.000$ lần (`seed = 12345`): lấy mẫu lại trên $3.329$ người dùng (sau khi trung bình hóa qua $3$ `seed`) cho `NDCG@10`, `Recall@10`, `Hit@10`; lấy mẫu lại trên $60$ cặp `(seed, product_id)` cho `MacroHit@10`; và trên $9.987$ cặp `(user, seed)` cho `Prediction Shift`. Vì tệp kết quả theo từng người dùng (`per_user.parquet`) không lưu trên Git, các giá trị tại $K = 20$ và $P_{\mathrm{increase}}@K$ được báo cáo dưới dạng **trung bình mô tả** (kèm số liệu từng `seed` trong phụ lục và workbook), không sao chép KTC của $K = 10$ sang $K = 20$. Khi KTC $95\%$ chứa $0$ (xét trên số chưa làm tròn), kết luận là *chưa phân định được tác động*, không khẳng định bằng $0$ hay tương đương. Các đối sánh trong Stage 2a mang tính mô tả/thăm dò và chưa áp hiệu chỉnh đa so sánh.
