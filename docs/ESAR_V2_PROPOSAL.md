# Đề xuất nghiên cứu DS300 | ESAR V2

**Tên tiếng Việt:** Sự đánh đổi giữa bảo toàn tín hiệu của người dùng ít lịch sử và khả năng chống thao túng trong hệ khuyến nghị

**English title:** *On the Trade-off Between Sparse-User Preservation and Shilling Resistance in Recommender Systems*

**Ngày lập:** 18/12/2026 · **Thời gian dự kiến:** 7 ngày · **Phạm vi:** DS300, dữ liệu Tiki, mô hình nền MF-BCE

**Cập nhật sau rà soát PR ngày 18/12/2026.** Hai ngày đầu dành cho việc xác minh Stage 1 và đo tỷ lệ hồ sơ thực sự chịu phạt. Nhóm tận dụng mã B4 và B6 đã có trên nhánh riêng. Cuối ngày 2, chọn kiểm chứng ESAR V2, nghiên cứu chi phí với người dùng thật hoặc báo cáo giới hạn của tín hiệu. Xem [trạng thái PR](#prs), [quyết định B4.5](#gate) và [phân công năm thành viên](#team).

> **Quyết định đề xuất.** Giữ ESAR V2 làm ứng viên thực nghiệm. Chỉ dành thời gian huấn luyện quy mô lớn sau khi chứng minh được rằng bộ gắn cờ có tác động và độ tin cậy mang thông tin phân biệt. Đóng góp cần kiểm chứng là cách phân bổ mức can thiệp giữa các tương tác khi tổng mức can thiệp được giữ cố định. Cấu trúc nội suy đã có tiền lệ trong PAD.

Đây là đề cương để nhóm ra quyết định trước khi chạy. Các số liệu lịch sử được dẫn về nguồn. Mọi ngưỡng, công thức hiệu chỉnh bổ sung, kế hoạch chạy và tiêu chí lựa chọn trong tài liệu là phương án đề xuất. Chưa có kết quả huấn luyện ESAR V2.

**Mục lục** · [Bài toán](#problem) · [Tiền lệ và tính mới](#prior) · [Mô hình](#model) · [Độ tin cậy](#evidence) · [Câu hỏi và mẫu](#questions) · [Thực nghiệm](#experiment) · [Phân tích](#analysis) · [Lộ trình](#plan) · [Công bố và nguồn](#sources)

<a id="problem"></a>
## 1. Bài toán và quyết định về phạm vi

Một người dùng thật có thể chỉ đánh giá một sản phẩm. Nếu bộ lọc loại nhầm đánh giá đó, mô hình mất toàn bộ lịch sử của người dùng. Nhưng hồ sơ giả trong kịch bản của nhóm cũng có thể rất ngắn. Chính sách bảo toàn mọi hồ sơ ít lịch sử có thể vô tình giữ lại ảnh hưởng của hồ sơ giả. Nhóm cần kiểm tra hai hậu quả này trong cùng một thực nghiệm.

**Mục tiêu tổng quát** là xác định khi nào việc điều chỉnh trọng số theo lượng lịch sử và độ tin cậy của dấu hiệu bất thường giúp duy trì chất lượng gợi ý cho người dùng ít lịch sử, đồng thời hạn chế mức tăng xuất hiện của sản phẩm mục tiêu.

### 1.1. Căn cứ từ dự án

| Quan sát có nguồn | Hệ quả đối với thiết kế |
|---|---|
| [Thống kê tiền xử lý](../../results/prep_summary.json) và [đề cương, mục 3.1](../DO_AN.md#L127-L135) ghi 353.035 review sau loại trùng, 347.901 cặp, 227.557 người dùng, 7.360 sản phẩm có review. Khoảng 75,7% người dùng chỉ có một tương tác trong toàn bộ mẫu. | Dùng số cặp của từng người trong **train trước can thiệp** để phân nhóm. Không gán tỷ lệ 75,7% cho tập người dùng chấm điểm. |
| Ở cấu hình all_0core, [thống kê chia dữ liệu](../../results/prep_summary.json) ghi 6.447 người warm ở validation và 3.329 ở test. Test có 6.275 tương tác warm trên 34.791 tương tác ban đầu. | Kết luận chính chỉ áp dụng cho người đã có lịch sử và sản phẩm đã biết. Cần đếm lại nhóm lịch sử 1–2 trong chính tập chấm. |
| [Pilot](../../results/pilot/pilot_summary.json) loại 2.234/278.320 cặp train ở 0-core. NDCG@10 trung bình giảm trong sáu tổ hợp. Chỉ hai KTC riêng lẻ không chứa 0. [Chương 4, mục 4.4](../DS300_Chuong_4.md#L67-L77) ghi ALS đổi seed cũng thay đổi mạnh danh sách. | Có lý do kiểm tra chi phí lọc. Pilot chưa cô lập mất dữ liệu, biến động huấn luyện và ảnh hưởng của thông tin tương lai. |
| [Nhãn B1, bảng 4.2](../DS300_Chuong_4.md#L22-L40) ghi 0/100 mẫu trùng nội dung, 13/100 quảng bá và 1/30 dồn dập được gán rác. Trong 100 mẫu dồn dập, 70 mẫu thiếu nhãn hợp lệ. | Precision theo review không đo trực tiếp xác suất cả cặp gây hại cho mô hình. Không coi mẫu thiếu nhãn là bình thường. |
| [Cấu hình](../../recsys/config.py#L101-L109) và [hàm trọng số](../../recsys/mitigation/trust.py#L43-L53) dùng ba hệ số 0, 0,13 và 0,033. | Với cờ nhị phân và cường độ bằng 1, mức phạt cao nhất là 0,163. Nếu chỉ kích hoạt cờ trùng, cả Trust Weight, V1 và V2 đều cho trọng số 1. |

### 1.2. Việc làm trong tuần và việc để sau

- Giữ bốn RQ trong [đề cương DS300](../DO_AN.md#L209-L215). Dùng RQ1–2 để đo tác động toàn cục và lên mục tiêu. Đào sâu RQ3–4 qua thí nghiệm trên MF-BCE. Các câu hỏi ES1–ES3 dưới đây là câu hỏi con.
- Giữ sáu mô hình trong bối cảnh benchmark của đồ án. Tuần này chỉ mở rộng phần trọng số trên MF-BCE để tránh trộn ảnh hưởng kiến trúc với ảnh hưởng can thiệp.
- Không mở rộng IE212, Spark, LLM hoặc mạng học trọng số mới. Để kiểm chứng ngoài Tiki và nhiều mốc thời gian cho giai đoạn chuẩn bị bài báo.
- Chỉ gọi dữ liệu trước mô phỏng là **dữ liệu gốc**. Chưa có nhãn đủ để xác nhận dữ liệu này hoàn toàn sạch.

<a id="prs"></a>
### 1.3. Tiến độ đã đối chiếu với các nhánh chưa merge

Mốc rà soát ngày 18/12/2026, [main tại 8ad1832](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/tree/8ad1832496ae740e7c2f6c2b26b964b927763196). [Lộ trình dự án](../Lộ%20trình%20dự%20án.md) là căn cứ phân công ban đầu. Bảng này ghi nhận cả phần đã có trên nhánh riêng. Trạng thái kiểm thử do tác giả PR báo cáo, chưa được chạy lại trên bản tích hợp.

| Hạng mục | Bằng chứng tại thời điểm rà soát | Việc còn lại cho DS300 |
|---|---|---|
| B0–B2 | Đã có hạ tầng, nhãn B1, sáu mô hình và cấu hình B2 | Kiểm tra thời gian lấy nhãn, lấy mẫu âm và cấu hình thực tế |
| B3 · An Bình | [#2](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/pull/2) đã merge. [#6 · fc36006](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/pull/6) đủ 144 lượt, đang xung đột với main | Xác minh 23 lượt khác số liệu, kiểm tra cả 72 lượt thuộc ba mô hình B2 rồi mới chốt bản dữ liệu |
| B4 · Phú Cường | [#4 · 4d16fce](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/pull/4) có bộ sinh 4 kiểu × 3 mức, 20 mục tiêu, thống kê cờ và 12 test trên dữ liệu giả | Rà phạm vi review, kiểm thử tích hợp. Chỉ sinh dữ liệu chính sau khi B1 và B3 hợp lệ |
| B5 · An Bình, Nhật Bảo | [#3](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/pull/3) đã merge Hard Filter và Trust Weight. [Giao việc B5](../Giao%20việc%20B5%20-%20Nhật%20Bảo%20-%20T-CE%20và%20R-CE.md) quy định Nhật Bảo dùng chung nhánh B6 ở đợt 4 | Chưa xác minh được PR riêng hoặc nhánh `feat/B5-denoise`. Đối chiếu commit thực tế trước khi giao thêm việc. Ưu tiên R-CE rồi T-CE |
| B6 · Phú Cường, Nhật Bảo | [#5 · 8b7d794](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/pull/5) do Phú Cường mở, có runner 2a/2b/2c, báo cáo 2a, 8 test và giao diện gọi T-CE/R-CE | Tích hợp #4 trước #5 do phụ thuộc `attacks.generate`. Chưa thấy kết quả Stage 2 chính thức trong bản kiểm tra |
| B7–B8 | [#1](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/pull/1) đã merge và IE212 đã báo cáo | Dừng mở rộng Big Data. Chuyển công sức sang phân tích, kiểm định và báo cáo DS300 |

### 1.4. Điều kiện để chốt Stage 1

[Báo cáo trên #6](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/fc36006e68e6c3ee2faf8ca36b6654bcbc022cbd/results/stage1/stage1_summary.json) ghi 6 mô hình × 8 bản × 3 seed, `tam_thoi=false`. Điểm lựa chọn thấp hơn được ưu tiên. Theo quy tắc đã đặt, hai bản đầu chênh dưới 10% nên bản có nhiều người warm hơn được chọn. Hai bản 5-core bị loại do dưới 500 người warm ở test.

| Bản dữ liệu | Điểm lựa chọn trên #6 | Người warm ở test |
|---|---:|---:|
| all_0core | 0,1080 | 3.329 |
| pos45_0core | 0,1138 | 3.198 |
| all_2core | 0,1199 | 1.700 |
| pos45_2core | 0,1227 | 1.646 |
| all_3core | 0,1469 | 980 |
| pos45_3core | 0,1495 | 933 |

**Vấn đề tái lập.** Báo cáo tổng hợp trên main ghi 72 lượt trong khi thư mục chứa 95 tệp kết quả từng lượt. Trong số đó, 23 lượt có cùng `run_id` với #6 nhưng khác cả Recall và NDCG tại K = 10 và 20. Ba ví dụ dưới đây dùng cùng `all_3core`, seed 0 và validation. Số được làm tròn đến sáu chữ số thập phân.

| Mô hình | NDCG@10 trên main | NDCG@10 trên #6 | Mặc định nếu chạy mã #6 với params rỗng | Cấu hình B2 trên main |
|---|---:|---:|---|---|
| MF-BCE | 0,029456 | 0,023584 | 64 chiều, 20 epoch | 64 chiều, 40 epoch |
| BPR | 0,031654 | 0,033146 | 64 chiều, 20 epoch | 64 chiều, 40 epoch |
| LightFM | 0,025990 | 0,018210 | 64 chiều, 20 epoch, runner không truyền thuộc tính sản phẩm | 32 chiều, 10 epoch, runner hỗ trợ truyền thuộc tính sản phẩm |

[Runner ở nhánh #6](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/fc36006e68e6c3ee2faf8ca36b6654bcbc022cbd/bigdata/runner.py#L56-L63) thiếu [thay đổi b52311b](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/commit/b52311b). Đây là một nguyên nhân khả dĩ. Các tệp lưu `params={}` nên chưa chứng minh được phiên bản và tham số đã dùng trên máy chạy. Không chọn tệp theo điểm cao hơn hoặc ghi đè toàn bộ một phía khi giải quyết xung đột.

1. **An Bình** lập bảng đối chiếu 72 lượt B2, đánh dấu riêng 23 lượt trùng mã. Thu lại mã commit, cấu hình sau khi áp dụng mặc định, đặc trưng LightFM, bản chia, seed và tệp kết quả theo người từ máy chạy.
2. **Thiên Bảo** rà runner và cơ chế bỏ qua lượt đã có. Cách ly kết quả cũ, chỉ chạy lại lượt sai hoặc không xác minh được. Giữ 72 lượt nền nếu còn hợp lệ. Nếu sửa lấy mẫu âm làm đổi giao thức, đánh dấu các lượt bị ảnh hưởng.
3. **An Bình và Thiên Bảo** tổng hợp lại bằng [stage1.py](../../recsys/experiments/stage1.py#L54-L65) từ đúng các tệp `per_user.parquet`. Bản kiểm tra cục bộ thiếu các tệp này. Giữ quy tắc chọn ban đầu, công khai việc dùng số người warm ở test và ghi lại bản được chọn. Nếu thay đổi, cập nhật mọi thống kê và mục tiêu phụ thuộc vào bản đó trước B4.5.

<a id="prior"></a>
## 2. Cơ sở khoa học và giới hạn tuyên bố tính mới

### 2.1. Những công trình gần nhất

Các trang trong bảng là trang PDF. Tên công trình trong từng dòng dẫn đến nguồn. Cột cuối nêu điểm nhóm phải kiểm chứng riêng.

| Công trình | Cơ chế, bối cảnh và bằng chứng | Hàm ý cho ESAR |
|---|---|---|
| [Zeng, Lu & Zhang, 2026, PAD, tr. 4–6, PT 13–16](https://arxiv.org/pdf/2606.14046#page=4) | Nội suy trọng số khử nhiễu theo độ phổ biến sản phẩm. Trên MovieLens, Amazon-Book và Yelp, tác giả báo cáo giảm suy giảm độ phủ và đa dạng trong nhiều điều kiện. | Tiền lệ gần nhất về đại số. Cần đối chứng điều tiết theo sản phẩm trên cùng trọng số cơ sở. Kết quả về đa dạng chưa chứng minh chống thao túng. |
| [Li et al., 2026, NDL, tr. 4–5, PT 7–9, bảng 3](https://arxiv.org/pdf/2611.11801#page=4) | Số tương tác điều tiết kết hợp tín hiệu nhất quán lịch sử và loss, sau đó giới hạn số chiều biểu diễn. Bỏ thành phần kết hợp theo hoạt động làm Recall@5 từ 0,1126 xuống 0,1103 trên MovieLens-1M. | Mức hoạt động đã được dùng để kết hợp bằng chứng. V2 tác động lên trọng số loss của từng cặp. |
| [Zhang et al., 2025, PLD, tr. 4, mục 4.2](https://arxiv.org/pdf/2502.00348#page=4) | Phân bố loss cá nhân có thể dao động mạnh khi lịch sử thưa. PLD lấy mẫu lại theo phân bố riêng của người dùng. | Cần kiểm tra riêng người có 1–2 cặp vì rất ít quan sát để so trong cùng lịch sử. |
| [Liu et al., 2025, EARD, tr. 3, PT 4–5](https://arxiv.org/pdf/2508.10851#page=3) | Nhân độ tin cậy của tương tác, người dùng và sản phẩm từ thống kê loss. | Kết hợp nhiều cấp tin cậy đã có tiền lệ. V2 cần chứng minh giá trị của độ bất định từ nhãn bên ngoài. |
| [Liu et al., 2023, CLSD, tr. 3, mục 3.3–3.4](https://arxiv.org/pdf/2309.16322#page=3) | Ước lượng độ tin cậy của click và điều chỉnh theo nhóm người dùng. Bài minh họa theo tuổi. | Phân biệt bài toán CTR với đánh giá thao túng Top-K. |
| [Yang & Shi, 2025, S-LLMR, tr. 3](https://arxiv.org/pdf/2512.21526#page=3) | Dùng lịch sử ngắn, độ phổ biến và độ bất định mô hình để quyết định mức dùng tín hiệu LLM. | Có tiền lệ kết hợp lịch sử và bất định, dù nguồn bất định khác. |
| [Li et al., 2021, CARM, Neurocomputing 455, 283–296](https://doi.org/10.1016/j.neucom.2021.03.122) | Khai thác review, lịch sử đánh giá và ma trận tin cậy để hạn chế bình luận gây hiểu nhầm trên bốn tập dữ liệu. | Mới xác minh tóm tắt và thông tin công bố. Phải kiểm tra công thức toàn văn trước khi khẳng định khác biệt. |
| [Zhang et al., 2020, GraphRfi, tr. 5–6, mục 2.5](https://arxiv.org/pdf/2005.10150#page=5) và [Zhang et al., LoRec, tr. 6, PT 18](https://arxiv.org/pdf/2401.17723#page=6) | Giảm ảnh hưởng theo xác suất tài khoản hợp lệ hoặc trọng số người dùng được hiệu chỉnh. | Phòng thủ bằng trọng số đã có tiền lệ. Phải giải thích giá trị của xử lý từng cặp dưới tín hiệu yếu. |
| [Fan et al., 2023, GraphDA, tr. 1–3](https://arxiv.org/pdf/2304.03344#page=3) và [Zhou & Shen, 2023, FREEDOM, tr. 3–4](https://arxiv.org/pdf/2211.06924#page=4) | Điều chỉnh xử lý theo hoạt động hoặc bậc nút. GraphDA dùng 5-core phía người dùng trên ba miền Amazon. | Kiểm tra điều kiện 0-core và nhóm rất ít lịch sử thay vì suy rộng kết quả từ dữ liệu đã lọc. |
| [Bell & Koren, 2007, mục 4.1](https://www.cs.uic.edu/~liub/KDD-cup-2007/proceedings/Neighbor-Koren.pdf#page=5) | Co hệ số tương đồng theo số người cùng đánh giá với dạng n/(n+τ). | Hàm co đã có tiền lệ. Số quan sát trong ESAR là lịch sử người dùng. |
| [Wang et al., 2021, ADT](https://arxiv.org/abs/2006.04153) và [He et al., DeBaTeR, tr. 5, PT 25](https://arxiv.org/pdf/2411.09181#page=5) | T-CE, R-CE và cơ chế học trọng số có tín hiệu thời gian. | Ưu tiên một đối chứng đã công bố có thể triển khai đúng. Không mặc định khử nhiễu tự nhiên sẽ chống được thao túng. |

### 2.2. Ba khoảng trống cần kiểm chứng

1. **Bảo toàn người dùng thật hay giữ luôn ảnh hưởng hồ sơ giả?** Đo song song thiệt hại trên nhóm thật có lịch sử ngắn và mức tăng xuất hiện của mục tiêu do hồ sơ giả ngắn. Không dùng độ dài để kết luận một tài khoản gian lận.
2. **Bằng chứng yếu có còn hữu ích không?** So độ tin cậy ước lượng từ mẫu hợp lệ với hệ số cố định. Chỉ gán lợi ích cho độ tin cậy nếu phép đối chứng phân biệt được hai cơ chế.
3. **Phân bổ hay cường độ?** So các chính sách cùng tổng mức giảm trọng số. Nếu kết quả chỉ tốt hơn khi can thiệp ít hơn, kết luận phải phản ánh điều đó.

Trong khảo sát trước, chưa tìm thấy công trình trùng toàn bộ tổ hợp ESAR V2. Đây là kết luận có giới hạn từ khảo sát định hướng. PAD và NDL được dùng như bản thảo công khai. Chưa có tổng quan hệ thống toàn bộ Scopus, Web of Science hoặc toàn văn mọi nguồn trả phí.

<a id="model"></a>
## 3. Mô hình và giới hạn toán học

Tên làm việc **Evidence-Aware Sparsity-Adaptive Reweighting (ESAR V2)**. Với mỗi cặp dương $(u,i)$, đặt $n_u$ là số sản phẩm khác nhau của tài khoản trong dữ liệu huấn luyện của điều kiện đang xét, trước lọc và trước giảm trọng số. Với người thật, cố định nhóm phân tích theo lịch sử train gốc. Không dùng nhãn mô phỏng để tính trọng số.

| Biến | Định nghĩa | Nguồn và phạm vi |
|---|---|---|
| $s_{ui}$ | Mức phạt cơ sở trong [0,1] | Cờ tính trong train và hệ số đã khóa, không coi là xác suất gian lận đã hiệu chỉnh |
| $c_{ui}$ | Độ tin cậy đối với ước lượng mức phạt, trong [0,1] | Phải nêu rõ độ phân giải theo quy tắc hay theo tương tác, xem mục 4 |
| $g_u$ | Hệ số theo độ dài lịch sử | $n_u/(n_u+\tau)$ với $\tau>0$ |
| $\alpha$ | Cường độ can thiệp chung, không âm | Khởi đầu bằng 1 để đối chiếu Trust Weight. Chỉ chọn trên validation |
| $\varepsilon$ | Sàn trọng số | Giữ cùng giá trị cấu hình giữa các biến thể, đề cương hiện dùng 0,05 |

### 3.1. Công thức triển khai

$$
a_{ui}=c_{ui}+(1-c_{ui})g_u
       =\frac{n_u+c_{ui}\tau}{n_u+\tau}
$$

$$
w^{V2}_{ui}=\max\left\{\varepsilon,\ 1-\alpha s_{ui}a_{ui}\right\}.
$$

Giữ cách [MF-BCE hiện tại](../../recsys/models/mf_bce.py#L22-L26) nhân trọng số cho mẫu dương và giữ mẫu âm bằng 1. Với lô có $m$ mẫu, nhãn $y_j$ và logit $z_j$, dùng

$$
\mathcal L=\frac{1}{m}\sum_{j=1}^{m}
[y_jw_j+(1-y_j)]\operatorname{BCEWithLogits}(z_j,y_j).
$$

Cố định cách chuẩn hóa loss, số mẫu âm, tập ứng viên, cách dừng sớm và ngân sách chọn tham số giữa các phương pháp có thể so sánh. Ghi riêng các khác biệt bắt buộc của T-CE hoặc R-CE.

### 3.2. Vì sao công thức chưa đủ để tuyên bố tính mới

Trước khi chặn sàn, đặt $b_{ui}=1-\alpha s_{ui}$ và $v_{ui}=1-\alpha s_{ui}g_u$. Khi đó

$$
w^{V2}_{raw}=(1-a_{ui})+a_{ui}b_{ui}
            =c_{ui}b_{ui}+(1-c_{ui})v_{ui}.
$$

- Vế thứ nhất có cùng dạng với [PAD, PT 13](https://arxiv.org/pdf/2606.14046#page=4). PAD dùng độ phổ biến sản phẩm. ESAR dùng lịch sử người dùng và độ tin cậy.
- Vế thứ hai cho thấy V2 nội suy giữa Trust Weight và V1. Nếu $c_{ui}$ là hằng số, nội suy cố định có thể tái tạo V2 chính xác.
- Chặn sàn **sau** khi nội suy. Nội suy hai trọng số đã bị chặn có thể cho giá trị khác. Với cùng $\alpha,s,\tau,\varepsilon$, ta vẫn có $w^{Trust}\leq w^{V2}\leq w^{V1}$. Bất đẳng thức này không xếp hạng được NDCG hay khả năng phòng thủ.

Trong miền chưa chạm sàn:

$$
\frac{\partial w^{V2}}{\partial c_{ui}}
=-\alpha s_{ui}\frac{\tau}{n_u+\tau}.
$$

Công thức cho phép tính mức thay đổi lớn nhất giữa $c=0$ và $c=1$ trước khi tốn thời gian huấn luyện. Nếu $s=0$, mọi biến thể ESAR với cùng mức phạt đều trả 1.

| Ví dụ với $n_u=2$, $\tau=5$, $\alpha=1$ | $s$ theo cấu hình hiện tại | $w(c=0)$ | $w(c=1)$ | Chênh lệch tối đa |
|---|---:|---:|---:|---:|
| Chỉ trùng nội dung | 0 | 1,0000 | 1,0000 | 0 |
| Chỉ quảng bá | 0,130 | 0,9629 | 0,8700 | 0,0929 |
| Chỉ dồn dập | 0,033 | 0,9906 | 0,9670 | 0,0236 |
| Cả ba | 0,163 | 0,9534 | 0,8370 | 0,1164 |

Đây là ví dụ số học. Giá trị $\tau=5$ chưa được lựa chọn qua thực nghiệm.

<a id="evidence"></a>
## 4. Xác định độ tin cậy và quyết định có nên chạy V2

### 4.1. Tách ba đại lượng

- **Dấu hiệu quan sát** là các cờ trùng, quảng bá và dồn dập. Chúng được tính trước khi lọc và chỉ từ thông tin hợp lệ theo thời gian.
- **Mức phạt cơ sở** kế thừa Trust Weight để so sánh công bằng. Với cờ $f_{uik}$ và precision mẫu $\hat p_k$ của quy tắc $k$, dùng $s_{ui}=\min(1,\sum_k f_{uik}\hat p_k)$. Các cờ có thể tương quan. Tổng này là điểm phạt quy ước.
- **Độ tin cậy của ước lượng** phản ánh mức hỗ trợ của dữ liệu cho từng quy tắc. Không lấy lại $\hat p_k$ làm $c_{ui}$ rồi coi là hai nguồn thông tin độc lập. Kappa chung 0,626 trên 68 mẫu có hai nhãn hợp lệ chỉ mô tả mức đồng thuận trên mẫu đó.

### 4.2. Một cách tính tối thiểu để thử trong tuần

Đây là **phương án vận hành đề xuất thêm**, chưa được kiểm chứng. Nếu chỉ có số đếm B1, nhóm chỉ ước lượng được mức hỗ trợ theo **quy tắc**. Không nên gọi nó là xác suất đúng riêng của từng review.

1. Rà thời điểm của từng review đã gán nhãn. Tính lại cờ trước mốc train và kiểm tra khung lấy mẫu có còn đại diện cho từng cờ. Nếu mẫu cũ đã chọn theo thông tin sau mốc chia, ưu tiên lấy mẫu lại từ cờ train. Nếu không đủ thời gian, ghi rõ đây là phân tích thăm dò.
2. Với quy tắc $k$, ghi $m_k$ là số mẫu có nhãn hợp lệ, $N_k$ là số đã lấy mẫu và $x_k$ là số được gán rác. Khi $m_k>0$, tính $\hat p_k=x_k/m_k$. Tách tỷ lệ có nhãn $m_k/N_k$ để mô tả thiếu nhãn.
3. Thử một hệ số hỗ trợ theo số mẫu $r_k=m_k/(m_k+\kappa)$ với $\kappa>0$ là số mẫu tại đó hệ số bằng 1/2. Khóa $\kappa$ trước test, ghi rõ đây là tham số thiết kế. Cách này đo lượng thông tin có nhãn, không sửa được sai lệch do thiếu nhãn có hệ thống.
4. Với các quy tắc đóng góp mức phạt dương, lấy trung bình theo phần đóng góp:

$$
c_{ui}=
\frac{\sum_k f_{uik}\hat p_k r_k}
     {\sum_k f_{uik}\hat p_k}
\quad\text{khi mẫu số dương}.
$$

Nếu mẫu số bằng 0, trả trực tiếp $w=1$. Nếu một quy tắc chưa có nhãn hợp lệ, ghi là chưa ước lượng được và loại khỏi mọi nhánh dùng chung điểm phạt, không gán ngầm precision bằng 0. Ghi rõ phạm vi bao phủ còn lại.

**Giới hạn quyết định.** Với số đếm lịch sử, chỉ quảng bá và dồn dập có mức phạt dương. Công thức trên cho tối đa ba mức $c$ hữu hiệu ứng với quảng bá, dồn dập và cả hai. Hai người có cùng mẫu cờ nhận cùng $c$. Nếu chỉ một mẫu cờ chiếm gần hết phần phạt, V2 có thể gần như trùng đối chứng cố định. Khi đó nên báo cáo giới hạn này thay vì thêm tham số. Nếu có nhãn độc lập, kiểm chứng độ ổn định của $\hat p_k$ theo nhóm thời gian hoặc cụm nội dung trước khi nâng cấp cách tính $c$.

### 4.3. Kiểm tra trước huấn luyện

| Phép kiểm tra trên train | Ghi nhận | Quyết định |
|---|---|---|
| Cờ theo thời gian | Số cặp thay đổi khi thêm review sau mốc train | Nếu khác 0, dừng để xử lý rò rỉ. Kiểm tra cả cặp nhiều review |
| Độ bao phủ | Tỷ lệ $s>0$, $w<1$ và phân bố trọng số theo cờ, nhóm lịch sử, hồ sơ mô phỏng | Nếu toàn bộ $s=0$, các nhánh dùng điểm phạt trùng mô hình gốc. Nếu chỉ nhóm mô phỏng có $s=0$, không tuyên bố giảm trọng số trực tiếp trên nhóm ấy |
| Khả năng phân biệt | Đếm số mức $c$ riêng trong các cặp $s>0$, tỷ lệ mức phạt theo từng mức và chênh lệch trọng số V2 với nội suy cố định | Nếu $c$ hằng trên các cặp chịu phạt, ghi nhận tương đương đại số. Bỏ lần chạy trùng |
| Kiểm tra biên | $c=0$ khớp V1, $c=1$ khớp Trust khi $\alpha=1$, $s=0$ cho 1. Trọng số hữu hạn, đúng thứ tự dòng | Không đạt thì chưa chạy ma trận chính |
| Mẫu âm và ứng viên | Không trùng dương đã quan sát, xử lý tài khoản không còn ứng viên. So tập người, sản phẩm và lịch sử loại trừ | Chỉ so ghép cặp khi xác nhận đúng tập chấm và đúng giao thức |

Xem các điểm cần kiểm tra trong [pilot](../../recsys/experiments/pilot.py#L39-L65), [bộ lấy mẫu âm](../../recsys/models/_torch_mf.py#L33-L47) và [hàm tạo Top-K](../../recsys/models/base.py#L96-L120). Nhãn mô phỏng chỉ dùng để kiểm toán và tính metric, không đưa vào đặc trưng, $s$, $c$ hay lựa chọn trọng số.

<a id="gate"></a>
### 4.4. B4.5 · Kiểm tra tín hiệu trước khi đầu tư vào ESAR

**Phúc Bảo phụ trách phân tích, Phú Cường cung cấp dữ liệu và An Bình xác nhận quy tắc gắn cờ.** Dùng lại [bộ sinh của #4](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/4d16fcebb0e3b755dbc3b11b41da6a109d342c7c/recsys/attacks/generate.py#L97-L193). Nếu trung vị train vẫn là 1, mỗi hồ sơ có một mục tiêu và một sản phẩm đệm khác mục tiêu. Hai sản phẩm khác nhau không thỏa điều kiện lặp cùng sản phẩm hoặc ít nhất năm sản phẩm trong 60 phút. [Ba mẫu câu Observed](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/4d16fcebb0e3b755dbc3b11b41da6a109d342c7c/recsys/config.py#L113-L126) được thiết kế không chứa từ khóa quảng bá.

| Kiểu | Cách lấy sản phẩm đệm | Nội dung và thời gian | Dự đoán có điều kiện cho hồ sơ chèn |
|---|---|---|---|
| Random | Chọn đều | Nội dung trống, thời gian ngẫu nhiên | Cả ba cờ tắt, $w=1$ |
| Average | Theo độ phổ biến | Nội dung trống, thời gian ngẫu nhiên | Cả ba cờ tắt, $w=1$ |
| Bandwagon | Trong top 50, loại mục tiêu | Nội dung trống, thời gian ngẫu nhiên | Cả ba cờ tắt, $w=1$ |
| Observed | Theo độ phổ biến | Ba mẫu câu, cách nhau 2 phút | Có thể bật cờ trùng nhưng $\lambda_{dup}=0$, dự kiến $w=1$ |

**Đây là suy luận từ mã, chưa phải số đo.** Hard Filter vẫn có thể loại cặp chỉ bật cờ trùng. Với Trust, V1 và V2, $s=0$ luôn cho $w=1$. Mức tăng HR vẫn có thể thay đổi gián tiếp do trọng số của các cặp gốc thay đổi. Phải tách hai cơ chế trong phần thảo luận.

Tận dụng [thống kê review giả của #4](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/4d16fcebb0e3b755dbc3b11b41da6a109d342c7c/recsys/attacks/generate.py#L252-L262) và [thống kê cặp của #5](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/8b7d7948db04452b96493938688dfc4f62965df8/recsys/experiments/stage2.py#L358-L366). Tính cờ trên review train thật gộp với review chèn, sau đó gộp theo cặp. Chỉ nối nhãn nguồn để kiểm toán **sau** khi đã tính $s,c,w$. Không dùng dấu của mã người dùng để tính trọng số.

| Đầu ra cần bàn giao theo kiểu, mức và seed | Đơn vị và cách đọc |
|---|---|
| Số hồ sơ, số cặp, phân phối $n_u$ và số lần bật từng cờ | Tách review, cặp và hồ sơ. Xác nhận giả định hai sản phẩm trên dữ liệu đã chọn |
| Tỷ lệ $s>0$, tỷ lệ $w<1$, trung bình $w$, tổng $1-w$ | Báo cáo tử số và mẫu số riêng cho cặp gốc, cặp chèn, mục tiêu và sản phẩm đệm. Đếm thêm hồ sơ có ít nhất một cặp chịu phạt |
| Phân bố mức phạt theo lịch sử và độ tin cậy | Tách 1–2, 3–5, trên 5. Đếm mức $c$ ở cặp chịu phạt và phần ngân sách của mỗi mức |
| Chênh lệch M4 với M2, M3, M6 | Đếm cặp khác trọng số, báo cáo trung bình và cực đại của chênh lệch tuyệt đối. Ghi dung sai số học trước khi đối chiếu |
| Tác động lên người dùng gốc | Đối chiếu cờ và trọng số trước/sau chèn trên cùng cặp. Đếm người mất toàn bộ lịch sử với M1 |

### 4.5. Quyết định cuối ngày 2

| Nhánh | Bằng chứng trên train và kiểm tra khả thi | Phạm vi tiếp tục |
|---|---|---|
| **A · Kiểm chứng thuật toán** | Có phạt trực tiếp lên cặp chèn, có đủ quan sát để phân tích và $c$ tạo khác biệt thực tế so với M6 | Làm B5.5, kiểm tra ES1–ES3 trên validation rồi khóa thiết kế. Chỉ kết luận về kiểu và mức được kiểm chứng |
| **B · Chi phí đối với người thật** | Phần phạt chủ yếu rơi vào cặp gốc, hồ sơ chèn hầu như giữ nguyên trọng số | Ưu tiên ES1, M0–M3 và đối chứng loại ngẫu nhiên. Chỉ thêm M4–M6 khi phân biệt được. Báo cáo HR như tác động hệ thống, không tuyên bố giảm trọng số trực tiếp nếu không quan sát thấy |
| **C · Giới hạn tín hiệu** | Hầu như không có can thiệp hoặc $c$ không phân biệt được và không đủ dữ liệu để kiểm tra lợi ích cho người thật | Giữ các đối chứng thực sự khác nhau. Báo cáo giới hạn của quy tắc và độ phủ. Đề xuất tín hiệu hành vi cho nghiên cứu tiếp theo |

Trước khi xem test, nhóm ghi tiêu chí về số quan sát, độ phân tán và mức khác biệt có ý nghĩa dựa trên train và validation. Nếu chưa đủ căn cứ, ghi kết quả thăm dò. Nếu B3 chưa chốt hoặc kiểm tra thời gian còn lỗi, **hoãn quyết định** và chỉ kiểm thử trên dữ liệu giả. Không thay đổi λ, ngưỡng cờ hoặc cách sinh hồ sơ để tăng độ phủ sau khi thấy kết quả. Nếu $c$ hằng và M6 dùng đúng hằng số đó, chỉ chạy một lần cho hai cấu hình tương đương.

<a id="questions"></a>
## 5. Câu hỏi, giả thuyết và mẫu nghiên cứu

| Câu hỏi và mục tiêu | Dữ liệu và cách lấy mẫu | So sánh và phân tích | Điều làm suy yếu giả thuyết |
|---|---|---|---|
| **ES1 · RQ3.** Người ít lịch sử có mất ít chất lượng hơn khi giảm mức phạt theo lịch sử? | Toàn bộ người warm đủ điều kiện trên dữ liệu gốc. Phân tầng theo số cặp trước can thiệp | M3, M4 so M2 và M0. ΔNDCG@10 ghép cặp ở nhóm 1–2 và toàn bộ | Lợi ích biến mất khi đối sánh cường độ, hoặc chỉ do thay đổi tập ứng viên |
| **ES2 · RQ2, RQ4.** Đưa mức hỗ trợ bằng chứng vào có hạn chế việc bảo vệ hồ sơ giả ngắn? | Dữ liệu gốc và dữ liệu mô phỏng của dự án, cùng mục tiêu theo seed, chấm người thật | M4 so M3. Đo mức tăng HR theo từng sản phẩm và chi phí NDCG ở nhóm lịch sử ngắn | Không giảm mức tăng HR, hoặc chi phí chất lượng vượt biên chấp nhận trước khi xem test |
| **ES3 · RQ1, RQ4.** Cách phân bổ mức phạt có ích khi giữ cùng ngân sách? | Cùng dữ liệu train, người chấm, seed, danh sách ứng viên và mục tiêu giữa các phương pháp | M4 so M5, M6 và đối chứng theo sản phẩm M7. So ghép cặp hai chiều chất lượng và phòng thủ | M5 hoặc M6 đạt kết quả tương đương trong biên đã định, hay V2 bị phương pháp đơn giản hơn vượt ở cả hai chiều |

**Giả thuyết làm việc.** H1 dự báo giảm tổn thất NDCG của người thật ít lịch sử. H2 dự báo V2 giảm mức tăng HR của sản phẩm mục tiêu so với V1. H3 dự báo lợi ích vẫn còn sau khi khớp ngân sách và so với nội suy cố định. Ba giả thuyết có thể bị bác bỏ riêng rẽ.

### 5.1. Tổng thể và cách lấy mẫu

- **Nguồn:** dùng snapshot Tiki đã có. Không thu thập thêm thông tin nhận dạng. Mỗi cặp lấy lần đánh giá đầu theo quy tắc hiện hành. Chia theo thời gian toàn cục rồi mới k-core trên train. Xem [mã chia](../../recsys/prep/split.py#L76-L85).
- **Cấu hình chính.** #6 chọn `all_0core` theo quy tắc ban đầu. [Báo cáo trên main](../../results/stage1/stage1_summary.json) còn tạm thời. Chỉ khóa bản dữ liệu sau khi hoàn tất [đối chiếu B3](#prs). Không lựa chọn theo điểm đánh giá test.
- **Người dùng:** dùng toàn bộ người dùng gốc đủ điều kiện. Nhóm chính 1–2 cặp, hai nhóm đối chiếu 3–5 và trên 5 cặp. Nếu đủ mẫu, tách riêng 1 và 2 cặp. Giữ người mất lịch sử sau lọc trong phép đo toàn hệ thống, báo cáo tỷ lệ danh sách rỗng và phân tích nhạy cảm trên nhóm còn lịch sử.
- **Sản phẩm:** dùng cùng tập mục tiêu theo seed cho mọi phương pháp. Theo [đặc tả dự án](../DO_AN.md#L258), dự kiến 10 sản phẩm ít phổ biến và 10 trung bình mỗi seed. Đo từng mục tiêu trên người thật chưa tương tác với mục tiêu trong lịch sử gốc. Báo cáo mẫu số sau loại trừ. Thiếu người đủ điều kiện thì đánh dấu không ước lượng được.
- **Phạm vi mô phỏng:** dùng kịch bản đã có trong kế hoạch DS300. Chọn trước một điều kiện chính theo tính khả thi và câu hỏi nghiên cứu. Mở rộng các mức 1%, 3%, 5% khi đủ máy. Không suy ra tỷ lệ gian lận thực tế trên Tiki từ ngân sách mô phỏng. Khi so Average và Observed để cô lập metadata, cố định ma trận tương tác trong một phép thử riêng. Bộ sinh #4 dùng luồng ngẫu nhiên khác nhau theo kiểu nên cùng seed chưa bảo đảm cùng ma trận.
- **Cỡ mẫu và lần lặp:** số người và sản phẩm bị giới hạn bởi snapshot. Chạy thử ghép cặp trên validation, đo độ phân tán theo người, mục tiêu và seed. Dự kiến 3 seed thăm dò, ưu tiên 5 seed cho so sánh chính nếu đủ thời gian. Đây là lựa chọn nguồn lực, chưa phải bằng chứng đủ lực thống kê. Muốn tính số lần lặp cần mức hiệu ứng nhỏ nhất có ý nghĩa, phương sai chênh lệch, cấu trúc phụ thuộc và mức sai số chấp nhận. Không nhân số người với số seed rồi xem mọi hàng là độc lập.

<a id="experiment"></a>
## 6. Ma trận đối chứng và phép loại thành phần

| Mã | Cấu hình trên MF-BCE | Mục đích | Ưu tiên |
|---|---|---|---|
| M0 | BCE, mọi trọng số bằng 1 | Mốc gốc cho chất lượng và độ nâng mục tiêu | P0 |
| M1 | Hard Filter | Chi phí mất tương tác. Khóa và công khai bộ cờ | P0 |
| M2 | Trust Weight | Giá trị của tín hiệu cơ sở | P0 |
| M3 | V1, $a=g_u$ | Tác động khi chỉ xét độ dài lịch sử | P0 |
| M4 | V2, $a=c_{ui}+(1-c_{ui})g_u$ | Ứng viên chính | P0 |
| M5 | Trust Weight cùng ngân sách | Tách phân bổ khỏi cường độ | P0 |
| M6 | V2 với $c_0$ cố định | Kiểm tra giá trị của việc phân biệt độ tin cậy | P0 |
| M7 | Điều tiết theo độ phổ biến sản phẩm, lấy cảm hứng từ PAD | So sánh với tiền lệ gần nhất về công thức | P1 |
| M8 | R-CE | Đối chứng đã công bố | P1 |
| M9 | T-CE | Đối chứng khử nhiễu bổ sung | P1 |

**Mỗi phương pháp cần cả điều kiện gốc và điều kiện đã chèn hồ sơ.** Với 7 phương pháp P0, 1 kịch bản chèn, 3 seed và một bộ tham số khóa, có 42 tổ hợp danh nghĩa. Có đủ 10 phương pháp thì thành 60 tổ hợp. Chưa tính tuning, lần chạy lỗi, đối chứng ngẫu nhiên và phân tích độ nhạy. Đo thời gian trên máy trước khi tăng số tổ hợp.

### 6.1. M5 — Cùng tổng mức giảm trọng số

Với từng bộ train $D$ và cấu hình M4, tính ngân sách trên các mẫu dương:

$$
B_4=\sum_{(u,i)\in D}(1-w^{V2}_{ui}).
$$

Tìm $\beta\geq0$ sao cho

$$
\sum_{(u,i)\in D}\min(1-\varepsilon,\beta s_{ui})=B_4,
\qquad w^{M5}_{ui}=\max(\varepsilon,1-\beta s_{ui}).
$$

Khi $\sum s>0$ và không chạm sàn, dùng $\beta=B_4/\sum s$. Nếu có chặn sàn, vế trái liên tục không giảm, có thể tìm bằng chia đôi trên $[0,\alpha]$ vì $0\leq a\leq1$. Nếu ngân sách bằng 0, trả trọng số 1. Lưu sai lệch ngân sách và dung sai số học. Chỉ dùng dữ liệu train của chính điều kiện đó.

Đối chứng này khớp tổng trọng số bị giảm trên mẫu dương, không bảo đảm tổng gradient hay mức thay đổi tham số giống nhau. Báo cáo thêm ngân sách theo nhóm lịch sử để biết phần nào được chuyển dịch.

### 6.2. M6 — Nội suy cố định

Thay $c_{ui}$ bằng một hằng số $c_0\in[0,1]$ ở mọi cặp và chặn sàn theo đúng thứ tự M4. Chọn hằng số trên validation với ngân sách chọn tham số tương đương. Một mốc chẩn đoán có thể khớp ngân sách trong miền chưa chặn bằng

$$
c_0=\frac{\sum_{ui}s_{ui}(1-g_u)c_{ui}}
{\sum_{ui}s_{ui}(1-g_u)}.
$$

Nếu mẫu số bằng 0, không thể phân biệt các giá trị $c$ bằng trọng số. Nếu có chặn, đo lại ngân sách sau chặn. Ghi rõ đã dùng hằng số tối ưu trên validation hay hằng số khớp ngân sách. Không chọn phương án sau khi xem test.

### 6.3. M7 và các đối chứng bổ sung

- **M7:** đặt $g_i=(pop_{train}(i)/\max_j pop_{train}(j))^\eta$ và $w=\max(\varepsilon,1-\alpha s_{ui}g_i)$. Đây là biến thể điều tiết theo sản phẩm dùng cùng điểm phạt, không phải tái lập đầy đủ PAD. PAD gốc dùng R-CE trong thực nghiệm và có cách xử lý mẫu âm riêng.
- **M1:** so bỏ ngẫu nhiên cùng số cặp với bộ lọc. Nếu đủ nguồn lực, ghép theo độ dài lịch sử và độ phổ biến. Báo cáo riêng pilot dùng hai cờ và lọc cứng ba cờ vì phạm vi khác nhau.
- **M8–M9:** chỉ đưa vào bảng kết quả sau khi module hoạt động, loss và gradient hữu hạn và có kiểm thử. [Giao diện MF-BCE](../../recsys/models/mf_bce.py#L29-L37) từng phụ thuộc module chưa có tại thời điểm audit. Nếu thiếu, ghi rõ phần chưa hoàn thành.
- **Nếu còn thời gian:** thêm $a=c_{ui}$ để đo phần đóng góp riêng của độ tin cậy. Không hy sinh M5 và M6 để mở rộng số biến thể.

### 6.4. Ngân sách Stage 2 trong một tuần

Kế hoạch 810 lượt ban đầu gồm 390 lượt 2a, 240 lượt 2b và 180 lượt 2c. Tạm hoãn 2c chuyển giao Trust sang mô hình khác. Dùng kết quả 2b để phân tích thành phần ESAR, tránh huấn luyện lặp. Bảng sau dành cho nhánh A và giả định một cấu hình đã khóa cho mỗi phương pháp.

| Phạm vi | 2a · Sáu mô hình, không phòng thủ | 2b · MF-BCE, gồm M0 | M0 dùng chung | Lượt riêng biệt |
|---|---:|---:|---:|---:|
| Tối thiểu | 6 × (1 gốc + 1 kịch bản) × 3 seed = 36 | 7 × 2 × 3 = 42 | 2 × 3 = 6 | **72** |
| Mục tiêu | 6 × (1 gốc + 4 kiểu ở 1 mức) × 3 = 90 | 10 × (1 gốc + 2 kiểu × 3 mức) × 3 = 210 | (1 gốc + 2 kiểu ở mức chung) × 3 = 9 | **291** |

Hai phần phải dùng cùng kịch bản ở phương án tối thiểu. Chỉ trừ lượt trùng khi dữ liệu, mục tiêu, seed, tham số thực, phiên bản mã, tập ứng viên và giao thức đánh giá khớp. Nếu không tái sử dụng được, dự trù 78 hoặc 300 lượt. Mức 291 giảm khoảng 64% so với 810. Chưa tính Stage 1, chạy thử, tuning, chạy lỗi, lọc ngẫu nhiên hoặc phân tích độ nhạy.

Phú Cường và Nhật Bảo khóa cùng danh sách cấu hình trước khi chạy. Chọn kiểu và mức theo câu hỏi nghiên cứu, ghi trước lý do chọn, không chọn theo điểm test. Đo thời gian trên validation. Nếu thiếu tài nguyên, cắt kịch bản phụ và P1 trước. Với nhánh B/C, tính lại số lượt theo phương pháp còn phân biệt được. Nếu thiếu R-CE/T-CE, ghi rõ hạn chế so sánh với công trình đã công bố.

<a id="analysis"></a>
## 7. Đo lường và phân tích kết quả

Ký hiệu $D_0$ là dữ liệu gốc, $D_1$ là dữ liệu có hồ sơ chèn, $d$ là phương pháp đang xét và $0$ là M0. Tất cả so sánh phải ghép cùng người dùng đủ điều kiện, cùng mục tiêu, cùng seed và cùng giao thức.

| Đại lượng | Công thức hoặc cách đo | Diễn giải |
|---|---|---|
| Chất lượng $Q(D,d)$ | Trung bình NDCG@10 theo người. Báo thêm Recall@10 | Cao hơn tốt hơn. Đo riêng toàn bộ và nhóm 1–2 cặp |
| Chi phí $C_d$ | $Q(D_0,0)-Q(D_0,d)$ | Dương nghĩa là mất chất lượng khi chưa chèn hồ sơ |
| Tỷ lệ mục tiêu $H_j(D,d)$ | Tỷ lệ người dùng đủ điều kiện thấy sản phẩm $j$ trong Top-10 | Tính từng mục tiêu rồi lấy trung bình đều theo sản phẩm, tách hai nhóm phổ biến |
| Mức tăng $L_d$ | Trung bình theo $j$ của $H_j(D_1,d)-H_j(D_0,d)$ | Đo phần tăng so với chính phương pháp đó trên dữ liệu gốc |
| Lợi ích $B_d^{HR}$ | $L_0-L_d$ | Dương nghĩa là giảm được mức tăng so với M0 |
| Thay đổi chất lượng khi có chèn | $Q(D_1,d)-Q(D_1,0)$ | Dương nghĩa là duy trì chất lượng tốt hơn M0 dưới tác động |
| Độ ổn định | Jaccard@10, tỷ lệ mất lịch sử, danh sách rỗng hoặc ngắn, thay đổi tập ứng viên | Đối chiếu với trường hợp chỉ đổi seed. Jaccard không đo thứ tự |

### 7.1. Quy tắc phân tích

1. Khóa phương pháp chọn epoch, metric chính, danh sách seed và tiêu chí dừng trên validation. Không dùng điểm test để điều chỉnh $\alpha,\tau,\kappa,\eta$ hay hằng số M6. Dùng cùng ngân sách tìm tham số và lưu toàn bộ lựa chọn.
2. Báo cáo chênh lệch **trực tiếp** giữa M4 và từng đối chứng, đặc biệt M3, M5, M6. Tính KTC 95% ghép cặp theo người cho NDCG, theo mục tiêu cho HR khi đủ mẫu. Giữ ghép cặp giữa các phương pháp. Nếu cùng mục tiêu xuất hiện ở nhiều seed, nêu rõ phụ thuộc và báo cáo phân bố theo seed riêng.
3. Trình bày trung bình, độ lệch chuẩn và từng hiệu ứng theo seed. KTC chỉ theo người dùng chưa bao quát huấn luyện lại. Nếu có rất ít mục tiêu hoặc seed, xem ước lượng là thăm dò. Dùng điều chỉnh Holm cho nhóm kiểm định xác nhận đã chốt nếu tiến hành nhiều kiểm định.
4. Đặt trước biên chi phí NDCG tối đa chấp nhận và mức giảm HR tối thiểu đáng quan tâm dựa trên ý nghĩa sử dụng và độ phân tán validation. Khi chưa có căn cứ cho biên, báo cáo hai chiều riêng và biểu đồ Pareto. Không kết luận tương đương chỉ vì KTC chứa 0.
5. Trình bày song song tác động toàn hệ thống và phân tích nhạy cảm với tập ứng viên cố định. Ghi rõ cách xử lý sản phẩm biến mất, mục tiêu không còn chấm được, người mất lịch sử và sản phẩm đã xem.

### 7.2. Mẫu bảng điền sau khi chạy

Mỗi dòng tương ứng một phương pháp, điều kiện, nhóm lịch sử, tầng phổ biến và seed. Dấu “—” là chưa đo.

| Mã | Seed | Số người / mục tiêu | Tỷ lệ $w<1$ | Tổng mức phạt | NDCG gốc / chèn | $L_d$ | $C_d$ | $B_d^{HR}$ |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| M4 | — | — | — | — | — | — | — | — |
| M5 | — | — | — | — | — | — | — | — |
| M6 | — | — | — | — | — | — | — | — |

**Ba hình ưu tiên:** phân bố mức phạt theo lịch sử và nguồn cờ, chênh lệch ghép cặp M4 với M3/M5/M6 kèm KTC, biểu đồ chi phí NDCG theo trục ngang và lợi ích HR theo trục dọc. Ghi rõ số quan sát trên từng hình.

### 7.3. Quy tắc ra quyết định

| Kết quả có thể gặp | Kết luận được phép và hành động |
|---|---|
| $s=0$ trên toàn bộ hồ sơ mô phỏng | Không có tác động trực tiếp lên hồ sơ đó. Báo cáo thất bại về độ bao phủ. Không tăng $\alpha$ để cố tạo hiệu ứng cho điểm bằng 0 |
| M4 và M6 sinh cùng trọng số | Chưa có bằng chứng về lợi ích của độ tin cậy biến thiên. Dùng phiên bản đơn giản và phân tích lý do |
| M4 tốt hơn M2 nhưng không hơn M5 | Có thể do tổng mức can thiệp thấp hơn. Chưa chứng minh lợi ích phân bổ |
| M4 tốt hơn M3 về HR nhưng NDCG nhóm ngắn giảm nhiều | Có sự đánh đổi. Báo cáo điều kiện, chưa tuyên bố cải thiện toàn diện |
| Kết quả đảo chiều giữa seed hoặc KTC rộng | Tách kết quả thăm dò và giới hạn độ chính xác. Chưa đủ cơ sở bác bỏ hoặc xác nhận lợi ích |
| M4 đạt biên lợi ích và chi phí đã chốt, nhất quán trước M5 và M6 | Tiếp tục kiểm chứng ngoài Tiki và so với công trình gần nhất trước khi tuyên bố ưu thế tổng quát |

<a id="plan"></a>
## 8. Lộ trình tích hợp và phân công bảy ngày

B1 và B3 phải hợp lệ trước khi sinh dữ liệu chính ở B4. Có thể rà mã và test dữ liệu giả song song. Tích hợp #4 trước #5, chạy lại kiểm thử chung rồi mới dùng runner. B4.5 quyết định phạm vi B5.5. B6 chỉ mở test sau khi đã khóa thiết kế trên validation. B8 ghi kết quả theo nhánh thực sự đã chạy.

<a id="team"></a>
### 8.1. Phân công đề xuất

| Người phụ trách | Phần việc kế thừa | Việc ưu tiên trong tuần | Bàn giao cho nhóm |
|---|---|---|---|
| **Thiên Bảo** | B0, B2, runner và tích hợp | Cùng An Bình xử lý #6, rà mẫu âm, tích hợp #4 → #5. Chủ trì B5.5 khi đủ điều kiện | Phiên bản mã thống nhất, kiểm thử mẫu âm, công thức M3–M6 và bảng cấu hình thực |
| **An Bình** | [B3 và Trust Weight](../Giao%20việc%20B3%20-%20An%20Bình%20-%20Giai%20đoạn%201%20và%20trọng%20số%20tin%20cậy.md) | Xác minh 72 lượt B2, kiểm tra nhãn B1 và cờ chỉ từ train. Đối chiếu cặp nhiều review | Bảng đối chiếu 23 lượt, Stage 1 tái tổng hợp, bản chia đã chốt cho Phú Cường và phạm vi nhãn cho Phúc Bảo |
| **Phú Cường** | [B4 và B6a](../Giao%20việc%20B4%20-%20Phú%20Cường%20-%20Viết%20code%20tấn%20công.md), #4 và #5 | Dùng lại bộ sinh, bổ sung validation, điều kiện gốc và đánh giá cùng tập ứng viên. Phụ trách đường chạy chung | Hồ sơ, mục tiêu, thống kê cờ cho B4.5, kết quả 2a và danh sách M0 dùng chung với Nhật Bảo |
| **Nhật Bảo** | B5, B6b và phần B6c được thu hẹp | Xác nhận mã hiện có, rà loss, gradient và tham số R-CE rồi T-CE. Cùng Phú Cường kiểm tra giao diện #5 | Commit hoặc trạng thái thực tế của từng đối chứng, kết quả validation, 2b và bảng loại thành phần. Tạm hoãn chuyển giao đa mô hình |
| **Phúc Bảo** | B1, B7 đã báo cáo | Chủ trì B4.5, phối hợp An Bình về nhãn và Phú Cường về thống kê. Thiết kế ghép cặp, bootstrap, KTC và viết B8 | Bảng độ phủ và quyết định A/B/C, bảng kết quả theo người và mục tiêu, biểu đồ, phần khoảng trống, kết quả và thảo luận |

Phú Cường phụ trách chỉnh runner dùng chung. Thiên Bảo phụ trách công thức và cấu hình mô hình. Nhật Bảo xác nhận giao diện loss trước khi chạy 2b. Phúc Bảo tổng hợp báo cáo từ kết quả đã khóa. Đây là phân công đề xuất để nhóm thống nhất, chưa phải xác nhận tiến độ cá nhân.

### 8.2. Việc cần sửa trong mã khi triển khai

| Ưu tiên | Vị trí | Thay đổi đề xuất và cách nghiệm thu |
|---|---|---|
| P0 | [B4 đọc review](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/4d16fcebb0e3b755dbc3b11b41da6a109d342c7c/recsys/attacks/generate.py#L284-L285) và [B6 gộp review](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/8b7d7948db04452b96493938688dfc4f62965df8/recsys/experiments/stage2.py#L334-L359) | Hai nơi đọc toàn bộ review đã làm sạch. Dùng chung hàm giới hạn theo mốc thời gian và phạm vi train trước khi gộp review chèn. Thêm review tương lai không được làm thay đổi cờ hoặc trọng số train |
| P0 | [Cấu hình Stage 2](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/8b7d7948db04452b96493938688dfc4f62965df8/recsys/experiments/stage2.py#L406-L475) và [đo thời gian](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/8b7d7948db04452b96493938688dfc4f62965df8/recsys/experiments/stage2.py#L519-L525) | Hiện các cấu hình đặt test và 2b/2c chỉ có dữ liệu chèn. Thêm lựa chọn validation cả khi đo thời gian và lượt gốc cho mọi phương pháp giữ lại. Test chỉ mở sau khi khóa lựa chọn |
| P0 | [Cơ chế chạy tiếp](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/8b7d7948db04452b96493938688dfc4f62965df8/recsys/experiments/stage2.py#L323-L332), `schema.py`, `config.py` | Đối chiếu tham số sau khi áp dụng mặc định, phiên bản mã, dữ liệu và giao thức trước khi dùng kết quả cũ. Tách tham số ESAR khỏi tham số khởi tạo mô hình. Không bỏ qua lượt chỉ vì đã có `summary.json` |
| P0 | `_torch_mf.py`, `stage2.py`, hàm Top-K | Bảo đảm mẫu âm không trùng dương đã biết của train. [PR #5](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/8b7d7948db04452b96493938688dfc4f62965df8/recsys/experiments/stage2.py#L167-L224) đã giữ người warm gốc nhưng loại sản phẩm dựa trên ma trận sau lọc. Dùng lịch sử gốc cho Top-K và thứ hạng. Kiểm thử trường hợp mất toàn bộ lịch sử và sản phẩm mất khỏi train |
| P0 nếu chạy V2 | `recsys/mitigation/esar.py`, `trust.py`, `tests/recsys/test_esar.py` | Thêm công thức, nghiệm đối sánh M5 và M6, gọi qua [điểm gắn trọng số](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/8b7d7948db04452b96493938688dfc4f62965df8/recsys/experiments/stage2.py#L98-L111). Dùng lại sample_weight của MF-BCE. Kiểm tra mục 4.3 và sai số M5 |
| P0 | `recsys/experiments/weight_diagnostics.py`, `stage2_report.py` và nếu cần `esar_report.py` | Xuất bảng B4.5. Bổ sung tử số và mẫu số theo từng mục tiêu. [Hit theo nhóm hiện có](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/blob/8b7d7948db04452b96493938688dfc4f62965df8/recsys/experiments/stage2.py#L248-L278) chưa đủ để tính trung bình đều theo sản phẩm. Lưu kết quả theo người đã ẩn danh cho phân tích ghép cặp |

### 8.3. Lịch thực hiện

| Ngày | Thiên Bảo | An Bình | Phú Cường | Nhật Bảo | Phúc Bảo | Mốc bàn giao |
|---|---|---|---|---|---|---|
| **1** | Rà runner, #6 và mẫu âm | Đối chiếu kết quả B3, nhãn | Rà #4 → #5 và phạm vi review | Xác minh B5, kiểm tra giao diện | Lập mẫu bảng B4.5 | Danh sách lượt cần xác minh và lỗi chặn |
| **2** | Xác nhận cấu hình B2 | Tổng hợp và chốt B3 nếu đủ căn cứ | Sinh hồ sơ khi B1/B3 hợp lệ | Kiểm thử loss và gradient | Đo độ phủ, so M4 với M6 | Ghi quyết định A/B/C hoặc lý do hoãn |
| **3** | Cài M3–M6 theo quyết định | Test cờ theo thời gian | Bổ sung điều kiện gốc và validation | Chạy thử R-CE, T-CE | Phân tầng và kiểm tra trọng số | Kiểm thử tích hợp trên tập nhỏ |
| **4** | Kiểm tra biên, chọn tham số | Kiểm tra bản chia | Đo thời gian 2a trên validation | Validation 2b | Kiểm tra ghép cặp và biên đánh giá | Khóa cấu hình, seed, lịch chạy và giới hạn kết luận |
| **5** | Kiểm soát phiên bản và lỗi | Rà số lượt, dữ liệu | Chạy 2a | Chạy 2b, dùng lại M0 hợp lệ | Kiểm tra đủ cặp so sánh | Kết quả gốc và chèn theo seed |
| **6** | Rà đối chứng M5/M6 | Kiểm tra tái lập | Tổng hợp tác động theo mục tiêu | So sánh các phương pháp | Bootstrap, KTC, đồ thị | Bảng chính, kết quả âm và độ bất định |
| **7** | Viết phương pháp | Viết dữ liệu và kiểm tra B3 | Viết kịch bản và 2a | Viết đối chứng và 2b | Tổng hợp thảo luận và giới hạn | Báo cáo DS300 và khung bài báo quốc tế |

**Nguồn lực.** Ước lượng ban đầu 25–40 giờ công bổ sung cho triển khai và kiểm tra, chưa tính giờ máy hoặc việc chạy lại B3. Lịch giả định năm người làm song song. Khi B3 chậm, tiếp tục kiểm thử bằng dữ liệu giả, giảm phạm vi theo mục 6.4 và giữ nguyên điều kiện mở test. Nếu thiếu nhãn hợp lệ, báo cáo V2 dưới dạng phân tích độ nhạy giả định. Nếu chưa có mô phỏng, chỉ báo cáo chi phí trên dữ liệu gốc và để ngỏ ES2.

### 8.4. Ưu tiên và điều kiện bàn giao

| Mức | Quyết định trong tuần |
|---|---|
| **P0** | Xử lý #6, xác minh B5, tích hợp #4 trước #5, loại rò rỉ, khóa giao thức và đo độ phủ. Với nhánh A, giữ M0–M6 và kiểm định ghép cặp cho kết luận chính |
| **P1** | Mở rộng M7–M9 nếu sẵn sàng, ưu tiên R-CE trước T-CE khi thiếu thời gian. Bổ sung độ nhạy và các mức tấn công phụ |
| **P2** | Kiểm tra chuyển giao sang mô hình khác, dữ liệu khác và nhiều mốc thời gian trước khi khái quát hóa |
| **P3** | Giữ nguyên B7, không mở rộng Spark, IE212 hoặc hạ tầng mới trong tuần DS300 |

- [ ] B3 đã được xác minh hoặc ghi rõ giới hạn. Có kết quả kiểm thử tích hợp và trạng thái từng baseline.
- [ ] Có bảng B4.5, quyết định A/B/C hoặc lý do hoãn, cùng danh sách lượt dùng chung giữa 2a và 2b.
- [ ] Không dùng dữ liệu tương lai để tính cờ, chọn nhãn hiệu chỉnh hoặc xác định độ dài lịch sử.
- [ ] Lưu phiên bản dữ liệu, mã, seed, tham số, mục tiêu, tập người và số cặp bị tác động của từng lần chạy.
- [ ] Nếu chạy V2, kiểm tra M4 có thực sự khác V1, Trust Weight và nội suy cố định. Ghi sai lệch ngân sách M5.
- [ ] Lưu số liệu ghép cặp ở vùng riêng có kiểm soát để tái tổng hợp. Không đưa review thô hoặc mã định danh gốc vào báo cáo.
- [ ] Mỗi kết luận ghi rõ phạm vi dữ liệu, đối chứng, hiệu ứng, bất định và kết quả trái giả thuyết.
- [ ] Tách kết quả pilot cũ, validation mới và test xác nhận. Mọi phần chưa chạy đều có nhãn trạng thái.

<a id="sources"></a>
## 9. Đạo đức, hạn chế và hướng công bố

**Bảo vệ dữ liệu.** Dùng dữ liệu đã ẩn danh theo phạm vi dự án được phép. Kiểm tra điều kiện sử dụng trước khi chia sẻ dữ liệu. Chỉ dùng hồ sơ mô phỏng trong thử nghiệm ngoại tuyến. Không gán nhãn gian lận cho cá nhân từ cờ, không chuyển review riêng tư cho dịch vụ ngoài và không xuất ví dụ nhận diện được người viết.

**Giới hạn cần công khai.** Bộ nhãn nhỏ và thiếu có hệ thống ở cờ dồn dập. Cặp có nội dung không hữu ích vẫn có thể phản ánh giao dịch thật. Không có bằng chứng giả lập đại diện cho tỷ lệ gian lận ngoài đời. Lịch sử thưa, số người warm hạn chế, một nền tảng và một mô hình nền giới hạn suy rộng. Phép đối sánh ngân sách không kiểm soát mọi khác biệt tối ưu hóa.

### 9.1. Ba đóng góp có điều kiện

1. **Bằng chứng thực nghiệm.** Xác định khi nào bảo toàn tín hiệu người ít lịch sử đi kèm tăng ảnh hưởng của hồ sơ giả ngắn.
2. **Biến thể phương pháp.** Chứng minh giá trị tăng thêm của hệ số hỗ trợ bằng chứng trên cùng ngân sách và so với nội suy cố định. Nếu chưa đạt, gọi ESAR là biến thể đã thử nghiệm.
3. **Giao thức đánh giá.** Báo cáo song song chi phí và lợi ích theo nhóm, công khai mức thay đổi trọng số và kết quả âm.

Nếu bằng chứng ủng hộ cả bảo toàn chất lượng và phòng thủ, có thể cân nhắc tên *Protecting Sparse Users without Shielding Fake Profiles: Evidence-Aware Reweighting for Robust Recommendation*. Nếu chưa đạt, giữ tiêu đề trung tính ở đầu tài liệu.

Trước khi gửi bài quốc tế, kiểm tra toàn văn CARM và nguồn gần nhất, cập nhật tìm kiếm theo cả hai dạng đại số ở mục 3, bổ sung ít nhất một kiểm chứng ngoài môi trường hiện tại, xác minh giao thức đánh giá và phân biệt nghiên cứu dùng chung dữ liệu. Không tuyên bố “đầu tiên” hoặc “vượt trội” chỉ từ ma trận tài liệu.

### 9.2. Nguồn thiết kế đánh giá và hồ sơ dự án

Các nguồn phương pháp được liên kết sát từng nhận định tại mục 2. Các tài liệu sau hỗ trợ lựa chọn đối chứng và kiểm tra giới hạn.

- [Shrestha et al. (2021). An Empirical Analysis of Collaborative Recommender Systems Robustness to Shilling Attacks](https://ceur-ws.org/Vol-3012/OHARS2021-paper4.pdf). Đối chiếu tác động lọc theo nhóm người dùng.
- [Oh et al. (2022). Rank List Sensitivity of Recommender Systems to Interaction Perturbations](https://arxiv.org/abs/2201.12686). Kiểm soát độ nhạy danh sách khi thay đổi dữ liệu.
- [Ji et al. (2023). A Critical Study on Data Leakage in Recommender System Offline Evaluation](https://arxiv.org/abs/2010.11060). Cơ sở kiểm tra dòng thời gian.
- [Are We Really Making Recommendations Robust? Revisiting Model Evaluation for Denoising Recommendation (RecSys 2025)](https://opus.lib.uts.edu.au/handle/10453/191245). Kiểm soát ảnh hưởng của validation và lựa chọn epoch.
- Hồ sơ bốn vòng gồm [hiện trạng](RESEARCH_AUDIT.md), [khoảng trống](LITERATURE_GAP.md), [phương pháp](METHODOLOGY_REVIEW.md) và [lộ trình trước khi thu hẹp còn bảy ngày](IMPROVEMENT_PLAN.md). Tài liệu này là đề xuất riêng cho DS300 và giữ nguyên các hồ sơ đó.
