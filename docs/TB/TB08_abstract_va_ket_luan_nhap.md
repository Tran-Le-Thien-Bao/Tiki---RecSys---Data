# TB08 · Bản nháp Tiêu đề, Tóm tắt (Abstract ≤ 200 từ) và Kết luận (Mục 8) cho Báo cáo ACL

**Chủ trì:** Trần Lê Thiên Bảo (`TB`)  
**Ghi chú sử dụng:** Bản nháp này được soạn dựa trên toàn bộ số liệu $300$ lượt Stage 2 đã khóa (`f64702b`), tuân thủ nghiêm ngặt quy định Mục 1.1 và Mục 5.1 của kế hoạch: (i) giữ nguyên tên đề tài đã đăng ký; (ii) giải thích ngay trong tóm tắt hai cụm *“đánh giá rác”* và *“độ lệch đánh giá”*; (iii) độ dài Abstract **dưới 200 từ**; và (iv) phần Kết luận (~0,25 trang) nối trực tiếp từng phát hiện với bốn câu hỏi nghiên cứu `RQ1`–`RQ4` kèm giới hạn khái quát. Ở **Ngày 4**, Thiên Bảo rà lần cuối sau khi Phúc Bảo ghép xong các mục của cả nhóm.

---

## 1. Tên đề tài đã đăng ký (Giữ nguyên)

- **Tiếng Việt:** **Đánh giá độ bền vững của hệ khuyến nghị trước đánh giá rác và độ lệch đánh giá trên dữ liệu Tiki**
- **Tiếng Anh (dự kiến cho bản P1 Ngày 5):** *Evaluating Recommender System Robustness to Spam Reviews and Rating Skew on Tiki Data*

---

## 2. Tóm tắt (Abstract — 197 từ đơn tiếng Việt, đạt chặt chuẩn ≤ 200 từ)

> Nghiên cứu khảo sát độ bền vững của hệ khuyến nghị Top-$K$ phản hồi ngầm trên $353.035$ đánh giá Tiki rất thưa ($99{,}98\%$ ô trống), trước *đánh giá rác* (bình luận quảng bá, đăng lặp hoặc không phản ánh trải nghiệm thực nhằm tạo tương tác giả) và *độ lệch đánh giá* (phân bố sao mất cân đối khi $88{,}0\%$ đạt $5$ sao). Qua $144$ lượt chọn dữ liệu theo thời gian và $300$ lượt kiểm tra trên $3.329$ người dùng *warm* (`all_0core`), nhóm so sánh sáu mô hình dưới bốn kiểu chèn hồ sơ và đánh giá các biện pháp giảm nhẹ cùng `ESAR V2` trên `MF-BCE`. Ở mức chèn $5\%$, `NDCG@10` ít đổi, nhưng mục tiêu vào Top-$10$ của $29{,}60\%$ người dùng (`MF-BCE`, `observed`) và tăng $2{,}28$ điểm phần trăm `Macro Hit@10` (`ALS`, `bandwagon`). Lọc cứng theo cờ chặn đẩy hạng khi khớp mẫu câu nhưng phản tác dụng khi hồ sơ giả tắt cờ; `T-CE` chỉ giảm khoảng $7\%$ mức đẩy hạng, còn `ESAR V2` không vượt `ESAR V1` hay hai đối chứng đồng ngân sách ở cả $9$ đối sánh. Kết quả giới hạn trên người dùng *warm* và kịch bản mô phỏng.

---

## 3. Mục 8 — Kết luận (khoảng 0,25 trang hai cột ACL)

Trên dữ liệu phản hồi ngầm rất thưa và lệch mạnh về mức $5$ sao của Tiki (`all_0core`, $3.329$ người dùng *warm*), nghiên cứu cung cấp bằng chứng định lượng cho cả bốn câu hỏi nghiên cứu đã khóa:
- **RQ1 (Chất lượng và thứ hạng mô hình):** Chèn $5\%$ hồ sơ giả chưa làm giảm rõ rệt `NDCG@10` chung ($21/24$ KTC $95\%$ chứa $0$; `ItemKNN` giữ hạng nhất ở mọi kịch bản), nhưng làm xáo trộn thứ hạng các mô hình phía sau dưới kịch bản đệm tập trung `bandwagon` (`Kendall's τ = 0,733`).
- **RQ2 (Mức đẩy hạng mục tiêu):** Sản phẩm mục tiêu vẫn thâm nhập mạnh vào danh sách Top-$K$ dù chỉ số chất lượng chung ổn định: các mô hình lấy mẫu âm (`BPR`, `MF-BCE`, `LightFM`) nhạy cảm trên cả bốn kiểu chèn, trong khi `ALS` chỉ bị đẩy mạnh dưới `bandwagon` (`+2,28` điểm phần trăm `Macro Hit@10`, tăng trên `60/60` cặp seed–mục tiêu).
- **RQ3 (Chi phí lọc tương tác đáng ngờ):** Trên tập kiểm tra sạch, lọc cứng theo ba cờ quy tắc (`6.999` cặp, làm `2.350` người dùng huấn luyện mất lịch sử) chưa cho thấy lợi thế `NDCG@10` so với loại ngẫu nhiên cùng số cặp, cả trên toàn tập lẫn nhóm thăm dò $1$–$2$ tương tác.
- **RQ4 (Đánh đổi giảm nhẹ và `ESAR V2`):** Lọc cứng phụ thuộc hoàn toàn vào sự trùng khớp quy tắc với mẫu hồ sơ giả (hiệu quả trên `observed`, phản tác dụng trên `bandwagon`); khử nhiễu mất mát `T-CE` chỉ giảm khoảng $7\%$ mức đẩy hạng ở mức $5\%$ trong khi `R-CE` làm tăng hiện diện mục tiêu; và trên nhánh thử cơ chế `mech_random`, dù `ESAR V2` tạo khác biệt phân bổ trọng số ở cả $12/12$ ô chẩn đoán trước huấn luyện, phương pháp không vượt qua `ESAR V1` hay hai đối chứng đồng ngân sách ở cả $9$ đối sánh sau huấn luyện.

**Giới hạn và hướng mở rộng:** Các kết luận chỉ giới hạn trên quần thể người dùng *warm*, sản phẩm đã biết trong tập huấn luyện, ba seed mô phỏng và bộ ba cờ bề mặt có $\lambda_k \le 0{,}130$. Hướng phát triển tiếp theo là kiểm định trên tập giữ kín độc lập với bộ ước lượng điểm đáng ngờ đa tín hiệu (chuỗi thời gian, đồ thị đồng tương tác cho đánh giá không bình luận) kèm giao thức đối chứng đồng ngân sách trọn vòng.
