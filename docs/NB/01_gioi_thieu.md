# 1. Giới thiệu (NB01)

> **Phụ trách:** Trần Nguyễn Nhật Bảo (`NB`) · **Mục tiêu ACL:** Mục 1 (~0,75 trang).

## Bản nháp nội dung

Các hệ khuyến nghị thương mại điện tử dựa trên phản hồi ngầm (implicit feedback) thường phải vận hành trên dữ liệu lịch sử rất thưa và có phân bố điểm sao mất cân đối. Trên tập dữ liệu đánh giá Tiki được khảo sát trong nghiên cứu này, sau khi loại trùng theo mã đánh giá còn 353.035 đánh giá phân biệt (tương ứng 347.901 cặp người dùng–sản phẩm trên 227.557 người dùng và 7.360 sản phẩm có đánh giá), mật độ ma trận tương tác chỉ đạt 0,02077% (75,7% người dùng chỉ có đúng một tương tác), đồng thời 88,0% số đánh giá (310.621/353.035) tập trung ở mức 5 sao. Trong bối cảnh dữ liệu thưa như vậy, các tương tác nhân tạo — dù bắt nguồn từ *đánh giá rác* (nhận xét không phản ánh trải nghiệm thực chất như quảng bá, lôi kéo liên hệ hay sao chép hàng loạt) hay từ các hồ sơ giả được chèn có chủ đích (shilling) — có thể làm sai lệch tín hiệu đồng xuất hiện và thay đổi thứ hạng danh sách gợi ý Top-$K$.

Bên cạnh đó, *độ lệch đánh giá* — thể hiện qua sự tập trung áp đảo của điểm 5 sao và việc chỉ quan sát được hành vi của những người để lại đánh giá — đặt ra câu hỏi về cách chuyển đổi điểm sao thành phản hồi ngầm cũng như mức độ ổn định của các mô hình gợi ý. Các nghiên cứu hiện có về độ bền vững trước thao túng hệ khuyến nghị chủ yếu khảo sát trên các bộ dữ liệu tiếng Anh như Yelp hoặc Amazon, thường áp dụng chia tập ngẫu nhiên (dễ gây rò rỉ thông tin tương lai) hoặc sử dụng ngưỡng sao kết hợp chỉ số hữu ích làm nhãn thay thế cho đánh giá rác \cite{shrestha2021empirical,ji2023critical}. Trên dữ liệu thương mại điện tử tiếng Việt thưa, vẫn còn thiếu một đánh giá định lượng đồng thời cả ba khía cạnh: chất lượng gợi ý chung, khả năng đẩy hạng sản phẩm mục tiêu khi bị chèn hồ sơ giả, và sự đánh đổi khi áp dụng các biện pháp giảm nhẹ theo một giao thức chia thời gian chặt chẽ.

Nghiên cứu khảo sát độ bền vững của các hệ khuyến nghị dựa trên phản hồi ngầm trong điều kiện dữ liệu Tiki có phân bố điểm sao mất cân đối và lịch sử người dùng thưa. Nhóm đo tác động của tương tác giả lên chất lượng gợi ý và khả năng xuất hiện của sản phẩm mục tiêu, đồng thời phân tích sự đánh đổi khi áp dụng các phương pháp giảm nhẹ. Cụ thể, bài báo tập trung giải quyết bốn câu hỏi nghiên cứu (RQ) đã khóa trước thực nghiệm:

- **RQ1:** Chất lượng gợi ý và thứ hạng của sáu mô hình (`Popular`, `ItemKNN`, `ALS`, `BPR`, `MF-BCE`, `LightFM`) thay đổi thế nào khi chèn hồ sơ giả?
- **RQ2:** Sản phẩm mục tiêu xuất hiện trong Top-$K$ nhiều hơn bao nhiêu theo mô hình, kiểu chèn (`random`, `average`, `bandwagon`, `observed`) và độ phổ biến?
- **RQ3:** Lọc tương tác đáng ngờ có làm mất thông tin hữu ích, nhất là với người dùng ít lịch sử, so với loại ngẫu nhiên cùng số cặp hay không?
- **RQ4:** Các biện pháp giảm nhẹ (lọc cứng, giảm trọng số tin cậy và khử nhiễu hàm mất mát R-CE, T-CE) đánh đổi chất lượng sạch và khả năng chống đẩy hạng ra sao? Cơ chế điều chỉnh theo lịch sử và hỗ trợ nhãn ESAR V2 thể hiện thế nào trong nhánh thử cơ chế?

Phạm vi đo lường chính thức được thực hiện trên biến thể `all_0core` (3.329 người dùng *warm* trên tập kiểm tra `test`), tách biệt hoàn toàn với nhánh thử nghiệm tiền khả thi (pilot) và nhánh chẩn đoán cơ chế ESAR V2; phân tích độ nhạy theo ngưỡng sao (`ALL` so với `POS45` trên `validation`) và $K \in \{10, 20\}$ được trình bày rõ ràng theo đúng phạm vi đã khóa.

Đóng góp chính của nghiên cứu mang tính **đo lường thực nghiệm**: (1) xây dựng quy trình đánh giá chống rò rỉ thời gian kết hợp kiểm toán nhãn đánh giá rác thủ công (300 mẫu chính và 90 mẫu chéo, $\kappa = 0{,}626$); (2) định lượng tác động của bốn kịch bản chèn hồ sơ giả qua 300 lượt chạy Stage 2 trên sáu mô hình đại diện; và (3) đánh giá định lượng sự đánh đổi giữa chi phí chất lượng sạch ($C_d$) và lợi ích giảm đẩy hạng ($B_d$) của các phương pháp lọc, giảm trọng số và khử nhiễu R-CE/T-CE trên nền `MF-BCE`.

---

## Ghi chú tích hợp vào bài ACL

- **Từ khóa trích dẫn cần có trong BibTeX:** `shrestha2021empirical`, `ji2023critical` (đã có trong `report_ds300/references.bib`).
- **Số liệu kiểm chứng:** `353.035` đánh giá phân biệt, `347.901` cặp tương tác, `227.557` người dùng, `7.360` sản phẩm có đánh giá, mật độ `0,02077%`, `75,7%` người dùng có 1 tương tác, `88,0%` (`310.621`) đánh giá 5 sao (nguồn: `results/prep_summary.json`); `3.329` người dùng warm trên `test` ở `all_0core`; $\kappa = 0{,}626$ (phụ lục B1).
- **Giới hạn cần giữ nguyên:** Không tuyên bố "đề xuất mô hình mới"; nhấn mạnh đây là nghiên cứu đo lường và kiểm chứng thực nghiệm trên tập dữ liệu Tiki.
