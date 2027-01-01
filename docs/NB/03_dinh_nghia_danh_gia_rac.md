# 4.X. Định nghĩa đánh giá rác, bộ gắn cờ và hướng dẫn gán nhãn (NB02 · GV10)

> **Phụ trách:** Trần Nguyễn Nhật Bảo (`NB`) · **Giải quyết:** GV10 (*Đánh giá rác là gì?*) · **Vị trí ACL:** Mục 4 (Phương pháp, sau phần 6 mô hình của TB).

## 1. Định nghĩa và phân biệt thuật ngữ

Trong phạm vi nghiên cứu, **đánh giá rác** là đánh giá có dấu hiệu không phản ánh trải nghiệm hoặc nhận xét thực chất về sản phẩm, chẳng hạn nội dung quảng bá, lôi kéo liên hệ, nội dung không liên quan hoặc văn bản đăng hàng loạt nhằm tạo tương tác nhân tạo.

Để tránh nhầm lẫn giữa tín hiệu tự động, nhãn thủ công và dữ liệu mô phỏng, bài báo phân biệt bốn khái niệm sau (Bảng NB1):

| Thuật ngữ | Ý nghĩa trong bài |
|---|---|
| Đánh giá đáng ngờ | Đánh giá bị một hoặc nhiều quy tắc tự động gắn cờ |
| Đánh giá được gán nhãn rác | Đánh giá được người gán phân loại là `1` theo tiêu chí nội dung |
| Tương tác giả mô phỏng | Tương tác do chương trình sinh ra trong kịch bản kiểm thử, đã biết nguồn |
| Thao túng hệ khuyến nghị (shilling) | Hành vi tạo tương tác có chủ đích nhằm tác động tới thứ hạng sản phẩm |

*Bảng NB1: Phân biệt các thuật ngữ liên quan đến đánh giá rác và thao túng.*

## 2. Bộ gắn cờ tự động ba dấu hiệu và nguy cơ nhận diện nhầm

Hệ thống sử dụng ba quy tắc gắn cờ tự động trên tập huấn luyện (`created_at < t_val`, triển khai tại `recsys/mitigation/flags.py` và cấu hình cố định tại `recsys/config.py`). Một cặp `(user_id, product_id)` bị gắn cờ nếu có ít nhất một đánh giá thuộc cặp đó kích hoạt cờ tương ứng:

1. **`dup_content` (Nội dung trùng lặp):** Bình luận sau chuẩn hóa (chữ thường, cắt khoảng trắng đầu cuối, gộp khoảng trắng liên tiếp) có độ dài $> 20$ ký tự (`DUP_MIN_LEN = 20`) và xuất hiện $\ge 5$ lần (`DUP_MIN_COUNT = 5`).
2. **`promo` (Quảng bá / lôi kéo):** Tiêu đề hoặc nội dung sau chuẩn hóa chứa ít nhất một trong 9 từ khóa quảng bá đã chốt (`"săn sale"`, `"trả công"`, `"inbox"`, `"zalo"`, `"ib mình"`, `"liên hệ"`, `"kết bạn"`, `"nhận quà"`, `"mã giảm giá"`), hoặc có tín hiệu số điện thoại trước khi ẩn danh (`had_phone`, `PROMO_USE_PHONE = True`).
3. **`burst` (Tần suất đột biến):** Cùng một người dùng đánh giá cùng một sản phẩm $\ge 2$ lần (`BURST_SAME_PRODUCT_MIN = 2`), hoặc đánh giá $\ge 5$ sản phẩm phân biệt (`BURST_N_PRODUCTS = 5`) trong cửa sổ 60 phút (`BURST_WINDOW_MIN = 60`).

Mỗi quy tắc tự động đều có nguy cơ bắt nhầm các đánh giá hợp lệ (Bảng NB2):

| Cờ | Điều kiện kích hoạt (trong code đã khóa) | Nguy cơ nhận diện nhầm |
|---|---|---|
| `dup_content` | Bình luận chuẩn hóa dài $> 20$ ký tự và xuất hiện $\ge 5$ lần | Câu nhận xét quen thuộc, mẫu câu khen ngắn phổ biến của người mua thật |
| `promo` | Có từ khóa quảng bá trong tiêu đề/nội dung, hoặc có tín hiệu số điện thoại | Người mua nhắc đến khuyến mãi thật hoặc chia sẻ thông tin liên hệ bảo hành |
| `burst` | Cùng người dùng đánh giá một sản phẩm $\ge 2$ lần hoặc $\ge 5$ sản phẩm phân biệt trong 60 phút | Người mua nhận nhiều đơn hàng cùng lúc và đánh giá liên tiếp |

*Bảng NB2: Điều kiện kích hoạt ba cờ nghi ngờ và tình huống nhận diện nhầm.*

## 3. Tiêu chí gán nhãn thủ công và ví dụ minh họa

Do bộ gắn cờ chỉ là luật heuristic, nhóm tiến hành gán nhãn thủ công trên **300 mẫu đánh giá chính** (100 mẫu mỗi cờ; 230 nhãn hợp lệ và 70 ô trống thuộc `burst`), trong đó **90 mẫu gán chéo độc lập là tập con thuộc 300 mẫu chính** (30 mẫu đầu mỗi cờ; 68 cặp đủ hai nhãn hợp lệ, đạt $\kappa = 0{,}626$) theo hướng dẫn gốc trong `DO_AN.md`:
- **`1` (rác):** nội dung quảng cáo, kêu gọi liên hệ (Zalo, inbox…), văn mẫu dán hàng loạt để nhận xu/quà, hoặc nội dung không liên quan sản phẩm.
- **`0` (bình thường):** nhận xét thật về trải nghiệm hoặc chất lượng sản phẩm, kể cả khi ngắn hoặc có nội dung phổ biến.
- **Không đủ thông tin (để trống):** đánh giá thiếu bình luận hoặc không đủ bằng chứng nội dung để kết luận.

Nhằm bảo mật dữ liệu gốc của người dùng, Bảng NB3 trình bày các ví dụ **tự tạo** minh họa ranh giới phân loại (không trích nội dung thật từ tập dữ liệu):

| Ví dụ tự tạo | Cách xử lý | Lý do |
|---|---|---|
| “Sản phẩm tốt, giao hàng nhanh.” | `0` (bình thường) | Có nhận xét trực tiếp về trải nghiệm mua hàng |
| “Hàng tốt.” | `0` (bình thường) | Ngắn nhưng vẫn liên quan đến sản phẩm |
| “Inbox mình để nhận mã giảm giá riêng.” | `1` nếu nội dung chỉ nhằm lôi kéo | Căn cứ vào mục đích thể hiện trong toàn bộ nội dung |
| “Nhận đăng bài kiếm tiền, liên hệ ngay.” | `1` (rác) | Lời mời chào không liên quan đến sản phẩm |
| 5 sao không bình luận, tiêu đề chung chung | Không đủ thông tin | Thiếu bằng chứng nội dung để xác định |
| Nhiều đánh giá trong một giờ | Xem xét từng nội dung | Tần suất riêng lẻ chưa đủ kết luận là rác |

*Bảng NB3: Ví dụ tự tạo minh họa tiêu chí gán nhãn đánh giá rác.*

**Nguyên tắc diễn giải:** Không sử dụng riêng lẻ số sao, từ khóa, độ dài văn bản hay trạng thái gắn cờ để kết luận một đánh giá là gian lận ngoài thực tế. Trong mẫu kiểm toán thủ công toàn kỳ B1 (xem Mục 4.X của Phúc Bảo), độ chính xác (precision) của ba cờ lần lượt là $\lambda_{\text{dup\_content}} = 0/100 = 0{,}000$, $\lambda_{\text{promo}} = 13/100 = 0{,}130$ và $\lambda_{\text{burst}} = 1/30 \approx 0{,}033$ (70/100 mẫu `burst` không có bình luận nên giữ trạng thái không đủ thông tin; lưu ý kiểm toán E1 xác định 64/230 nhãn hợp lệ — 27,83% — thuộc các đánh giá đăng từ mốc `validation` trở đi, nên các hệ số $\lambda_k$ đã khóa còn mang hạn chế thời gian của mẫu toàn kỳ). Điều này cho thấy phần lớn các đánh giá bị gắn cờ tự động trên tập dữ liệu thực tế vẫn có thể là nhận xét thông thường, củng cố nhu cầu đối chứng tác động lọc cứng với loại ngẫu nhiên (RQ3) và các phương pháp giảm trọng số hoặc khử nhiễu hàm mất mát (RQ4).
