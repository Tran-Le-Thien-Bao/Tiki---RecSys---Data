# 2. Nghiên cứu liên quan (NB04)

> **Phụ trách:** Trần Nguyễn Nhật Bảo (`NB`) · **Mục tiêu ACL:** Mục 2 (~0,75 trang).

## Bản nháp nội dung

### 2.1. Phản hồi ngầm và đánh giá Top-$K$

Trong các hệ khuyến nghị thương mại điện tử, dữ liệu thường được mô hình hóa dưới dạng phản hồi ngầm (implicit feedback) thay vì dự đoán trực tiếp điểm sao \cite{hu2008collaborative,rendle2009bpr}. Các phương pháp kinh điển trải dài từ lọc cộng tác lân cận theo sản phẩm (`ItemKNN`) \cite{sarwar2001item,deshpande2004item}, phân rã ma trận trọng số (`ALS`) \cite{hu2008collaborative}, tối ưu thứ hạng theo cặp (`BPR`) \cite{rendle2009bpr} đến mô hình lai kết hợp đặc trưng sản phẩm (`LightFM`) \cite{kula2015metadata}. Về mặt đánh giá, \citet{ferraridacrema2019progress} và \citet{sun2023fresh} nhấn mạnh tầm quan trọng của việc đối chiếu công bằng trên các mô hình nền được tinh chỉnh cẩn thận, trong khi \citet{tamm2021quality} chỉ ra rằng cách tính và ngưỡng cắt $K$ trong các chỉ số xếp hạng Top-$K$ (như $\mathrm{NDCG}@K$, $\mathrm{Recall}@K$) ảnh hưởng trực tiếp đến kết luận thực nghiệm.

### 2.2. Thao túng hệ khuyến nghị và đánh giá rác

Các cuộc tấn công thao túng (shilling / data poisoning) chèn các hồ sơ giả gồm sản phẩm mục tiêu và các sản phẩm đệm (filler) nhằm đẩy hạng sản phẩm mục tiêu \cite{lam2004shilling,burke2015robust}. Các chiến lược phổ biến như `random`, `average` và `bandwagon` được tổng hợp trong các khảo sát gần đây về hệ khuyến nghị bền vững \cite{zhang2023robust,wang2024poisoning}. Gần với bối cảnh của nghiên cứu này nhất, \citet{shrestha2021empirical} khảo sát tác động của đánh giá bị gắn cờ trên bốn bộ dữ liệu Yelp và Amazon qua việc giữ lại hoặc loại bỏ các tài khoản liên quan, ghi nhận độ dịch chuyển dự đoán tuyệt đối trung bình 0,087–0,160 trên dữ liệu thực (và dẫn lại mốc mô phỏng 0,5–1,5 từ \citet{lam2004shilling} để đối chiếu, không phải phép đo trực tiếp trên cùng bốn bộ dữ liệu). Tuy nhiên, nghiên cứu đó dùng kiểm định chéo 5-fold (khiến tập kiểm tra thay đổi khi loại tài khoản bị gắn cờ), gán nhãn đáng ngờ bằng bộ lọc nền tảng trên Yelp và tiêu chí 4–5 sao có tỷ lệ hữu ích $\le 0{,}4$ trên Amazon, đánh giá dự đoán điểm sao cùng xếp hạng Top-5. Ngược lại, nghiên cứu của chúng tôi cố định tập kiểm tra theo mốc thời gian toàn cục, đo lường xếp hạng Top-$K$ ($K \in \{10, 20\}$) trên phản hồi ngầm và kết hợp kiểm toán nhãn thủ công với cả bốn kịch bản chèn có kiểm soát.

### 2.3. Độ lệch phân bố sao, thiên lệch chọn mẫu và dữ liệu MNAR

Phân bố điểm đánh giá trên các sàn thương mại điện tử thường lệch mạnh về phía tích cực (dạng chữ J) \cite{hu2009jshaped}. Ngoài ra, việc người dùng chọn viết đánh giá hay không chịu ảnh hưởng của thiên lệch chọn mẫu (selection bias) và cơ chế thiếu dữ liệu không ngẫu nhiên (MNAR — Missing Not At Random) \cite{marlin2009collaborative,steck2010training,schnabel2016recommendations}. Trong bài toán phản hồi ngầm, điểm sao cao có thể khiến tỷ lệ giữ lại tương tác giữa `ALL` (mọi mức sao) và `POS45` (chỉ $\ge 4$ sao) không chênh lệch lớn về số lượng nhưng khác nhau về quần thể đánh giá; vì vậy, nghiên cứu tách riêng phân tích độ nhạy ngưỡng sao trên `validation` khỏi thí nghiệm chính.

### 2.4. Khử nhiễu trong hệ khuyến nghị

\citet{wang2021denoising} chỉ ra rằng phản hồi ngầm chứa nhiều tương tác nhiễu (false positive) thường biểu hiện qua giá trị hàm mất mát lớn trong quá trình huấn luyện, từ đó đề xuất hai phương pháp khử nhiễu hàm mất mát là **T-CE** (Truncated Cross-Entropy — loại dần một tỷ lệ mẫu dương có mất mát cao) và **R-CE** (Reweighted Cross-Entropy — giảm trọng số mềm của các mẫu có xác suất dự đoán ít phù hợp với nhãn quan sát, theo $p^\beta$ cho mẫu dương và $(1-p)^\beta$ cho mẫu âm). Các hướng tiếp cận tiếp theo như tự hướng dẫn khử nhiễu \cite{gao2022selfguided} hoặc hiệu chỉnh kép \cite{he2024double} tiếp tục khai thác tín hiệu mất mát và trọng số mẫu. Nghiên cứu này kiểm tra trực tiếp khả năng chuyển giao của R-CE và T-CE từ bài toán nhiễu tự nhiên sang bối cảnh có chèn hồ sơ giả trên dữ liệu thưa.

### 2.5. Độ đồng thuận gán nhãn và rò rỉ thời gian

Khi xây dựng bộ dữ liệu kiểm toán đánh giá rác thủ công, độ tin cậy giữa các người gán được đo bằng hệ số Cohen's Kappa ($\kappa$) nhằm hiệu chỉnh phần đồng thuận ngẫu nhiên theo phân bố biên \cite{cohen1960coefficient,mchugh2012interrater}. Về giao thức chia dữ liệu, \citet{meng2020splitting} và \citet{ji2023critical} chứng minh rằng việc chia ngẫu nhiên gây rò rỉ thông tin tương lai và làm sai lệch thứ hạng mô hình, đòi hỏi chia theo mốc thời gian toàn cục. Gần đây, \citet{gusak2026fivecore} lưu ý thêm rằng lọc $k$-core và chia theo thời gian không giao hoán; do đó, nhóm thực hiện chia thời gian trước rồi mới kiểm tra lọc $k$-core trên tập huấn luyện, và chọn `all_0core` để bảo toàn quy mô người dùng *warm*.

---

## Bảng rà soát nguồn trích dẫn (`references.bib`)

Tất cả 25 khóa trích dẫn trên đều đã được đối chiếu từ `report_ds300/references.bib` (20 khóa trong tổng 25 mục), `docs/AB/references_AB.bib` (4 khóa MNAR/J-shaped) và `docs/NB/references_NB.bib` (1 khóa bổ sung `cohen1960coefficient`):

| Khóa BibTeX | Tác giả & Năm | Chủ đề trong NB04 | Nguồn tệp | Trạng thái |
|---|---|---|---|---|
| `hu2008collaborative` | Hu và cs. (2008) | Phản hồi ngầm, ALS | `report_ds300/references.bib` | Đã có DOI |
| `rendle2009bpr` | Rendle và cs. (2009) | BPR | `report_ds300/references.bib` | Đã có arXiv |
| `kula2015metadata` | Kula (2015) | LightFM | `report_ds300/references.bib` | Đã có URL/arXiv |
| `sarwar2001item` | Sarwar và cs. (2001) | ItemKNN | `report_ds300/references.bib` | Đã có DOI |
| `deshpande2004item` | Deshpande & Karypis (2004) | Item-based Top-N | `report_ds300/references.bib` | Đã có DOI |
| `ferraridacrema2019progress` | Ferrari Dacrema và cs. (2019) | Đánh giá Top-K | `report_ds300/references.bib` | Đã có DOI |
| `sun2023fresh` | Sun (2023) | Đánh giá thực nghiệm | `report_ds300/references.bib` | Đã có DOI |
| `tamm2021quality` | Tamm và cs. (2021) | Thước đo Top-K | `report_ds300/references.bib` | Đã có DOI |
| `lam2004shilling` | Lam & Riedl (2004) | Tấn công shilling | `report_ds300/references.bib` | Đã có DOI |
| `burke2015robust` | Burke và cs. (2015) | Khuyến nghị bền vững | `report_ds300/references.bib` | Đã có DOI |
| `shrestha2021empirical` | Shrestha và cs. (2021) | Đánh giá rác Yelp/Amazon | `report_ds300/references.bib` | Đã có URL |
| `zhang2023robust` | Zhang và cs. (2026) | Survey bền vững | `report_ds300/references.bib` | Đã có DOI |
| `wang2024poisoning` | Wang và cs. (2024) | Survey poisoning | `report_ds300/references.bib` | Đã có DOI |
| `hu2009jshaped` | Hu và cs. (2009) | Phân bố chữ J | `docs/AB/references_AB.bib` | Đã có DOI |
| `marlin2009collaborative` | Marlin & Zemel (2009) | MNAR | `docs/AB/references_AB.bib` | Đã có DOI |
| `steck2010training` | Steck (2010) | MNAR | `docs/AB/references_AB.bib` | Đã có DOI |
| `schnabel2016recommendations` | Schnabel và cs. (2016) | Selection bias | `docs/AB/references_AB.bib` | Đã có URL |
| `wang2021denoising` | Wang và cs. (2021) | R-CE, T-CE | `report_ds300/references.bib` | Đã có DOI |
| `gao2022selfguided` | Gao và cs. (2022) | Khử nhiễu tự hướng dẫn | `report_ds300/references.bib` | Đã có DOI |
| `he2024double` | He và cs. (2024) | Hiệu chỉnh kép | `report_ds300/references.bib` | Đã có DOI |
| `cohen1960coefficient` | Cohen (1960) | Định nghĩa gốc Cohen's Kappa | `docs/NB/references_NB.bib` | Đã có DOI |
| `mchugh2012interrater` | McHugh (2012) | Diễn giải Cohen's Kappa | `report_ds300/references.bib` | Đã có DOI |
| `meng2020splitting` | Meng và cs. (2020) | Chia dữ liệu | `report_ds300/references.bib` | Đã có DOI |
| `ji2023critical` | Ji và cs. (2023) | Rò rỉ thời gian | `report_ds300/references.bib` | Đã có DOI |
| `gusak2026fivecore` | Gusak & Frolov (2026) | k-core và chia thời gian | `report_ds300/references.bib` | Đã có DOI |
