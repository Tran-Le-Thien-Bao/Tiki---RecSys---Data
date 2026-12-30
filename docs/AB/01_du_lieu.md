# 3. Dữ liệu (AB01–AB05)

> Bản nháp. Các đoạn nhận định đã được duyệt.

## 3.1. Thu thập và làm sạch

Dữ liệu được thu thập từ các trang sản phẩm công khai của Tiki trong ba ngày 14–16/10/2026 (UTC), bằng mã nội bộ không công khai; thư mục `crawler/` trong kho mã không phải công cụ đã tạo ra bộ dữ liệu này. Nhóm tự chọn chín danh mục. Trong mỗi danh mục, sản phẩm được lấy theo thứ tự mặc định của sàn, và mỗi sản phẩm chỉ được đọc một số trang đánh giá đầu. Đây không phải mẫu ngẫu nhiên: cả 107 sản phẩm mà sàn công bố có từ 1.000 đánh giá trở lên đều thu được ít hơn số công bố.

Tên hiển thị được xóa, mã người dùng được thay bằng mã số, số điện thoại và email trong văn bản được che. Đánh giá trùng `review_id` bị loại (giữ bản ghi đầu), nên còn lại 353.035 trong số 408.160 dòng.

Ba đơn vị đếm khác nhau:

- **Dòng thô** là một dòng trong tệp thu thập, có thể lặp do đọc chồng trang.
- **Đánh giá phân biệt** là một `review_id`.
- **Cặp tương tác** là một cặp người dùng – sản phẩm. Khi một cặp có nhiều đánh giá, thời gian và số sao được lấy từ đánh giá sớm nhất (nếu trùng thời điểm thì lấy `review_id` nhỏ hơn). Có 3.717 cặp như vậy.

Metadata có 15.336 sản phẩm phân biệt, trong đó chỉ 7.360 sản phẩm có đánh giá. Các thống kê tương tác trong bài dùng mẫu số 7.360.

**Bảng T1. Thống kê dữ liệu** (nhãn `tab:AB-T1`)

| Thống kê | Giá trị |
|---|---:|
| Dòng đánh giá thô | 408.160 |
| Đánh giá phân biệt | 353.035 |
| Người dùng | 227.557 |
| Sản phẩm có đánh giá / trong metadata | 7.360 / 15.336 |
| Cặp người dùng – sản phẩm | 347.901 |
| Cặp trung bình mỗi người dùng | 1,53 |
| Người dùng có đúng một tương tác | 75,7% |
| Đánh giá 5 sao | 88,0% |
| Đánh giá không có bình luận | 60,5% |
| Mật độ ma trận | 0,02077% |

Nguồn: `results/prep_summary.json`; tỷ lệ một tương tác và không bình luận được đếm lại từ dữ liệu thô. Khoảng thời gian: 09/2014–10/2026.

## 3.2. Độ thưa (GV07)

Độ thưa ở đây là độ thưa của ma trận người dùng × sản phẩm trên toàn bộ dữ liệu, trước khi chia train, validation và test. Ma trận có 227.557 hàng, 7.360 cột (các sản phẩm có đánh giá) và 347.901 ô có dữ liệu:

$$\mathrm{Density}=\frac{347901}{227557\times 7360}\approx 0{,}02077\%,\qquad \mathrm{Sparsity}=1-\mathrm{Density}\approx 99{,}97923\%$$

Như vậy, trong 10.000 cặp người dùng – sản phẩm có thể có, chỉ khoảng 2 cặp được quan sát. Tính theo từng người, mỗi người dùng trung bình chỉ tương tác với 1,53 trong số 7.360 sản phẩm, và 75,7% người dùng chỉ có đúng một tương tác. Ở phía sản phẩm, tương tác tập trung mạnh: 10% sản phẩm phổ biến nhất chiếm 77,3% số cặp, trong khi trung vị mỗi sản phẩm chỉ có 4 cặp và 1.775 sản phẩm có đúng một cặp (Hình H2, F02, F03).

Một phần nguyên nhân nằm ở bản chất của dữ liệu đánh giá. Không phải người mua nào cũng viết đánh giá, và việc viết hay không là do họ tự chọn [@hu2009jshaped; @marlin2009collaborative]. Những lần xem hoặc mua không kèm đánh giá vì thế không xuất hiện trong ma trận. Cách thu thập cũng góp phần: nhóm lấy dữ liệu theo sản phẩm trong chín danh mục, nên lịch sử của một người ở các sản phẩm nằm ngoài mẫu bị thiếu. Ngoài ra, mỗi sản phẩm chỉ được đọc một số trang đánh giá đầu, khiến các sản phẩm phổ biến có ít tương tác hơn so với trên sàn. Nhóm chưa đo được mức đóng góp của từng yếu tố.

Độ thưa kéo theo ba hệ quả. Một ô trống chỉ cho biết ta chưa quan sát được sở thích, không có nghĩa là người dùng không thích sản phẩm đó. Với người chỉ có một tương tác, mô hình có rất ít tín hiệu để học biểu diễn. Việc lọc dù chỉ một tương tác cũng có thể xóa toàn bộ lịch sử của họ.

## 3.3. Phản hồi ngầm và chia theo thời gian (GV08)

Mỗi cặp có đánh giá được coi là một tương tác đã quan sát. Theo cách này, mô hình dự đoán người dùng sẽ tương tác với sản phẩm nào, không dự đoán số sao.

Dữ liệu được chia bằng hai mốc thời gian chung: train trước 06/11/2023, validation đến trước 02/12/2024, test từ mốc đó (UTC). Lọc k-core được thực hiện **sau** khi chia và chỉ trên train, để thông tin tương lai không quyết định ai được giữ lại [@meng2020splitting; @ji2023critical; @gusak2026fivecore]. Sản phẩm không có trong train bị loại khỏi validation và test.

Trong `all_0core`, test có 12.672 người dùng: 3.329 warm (26,27%) và 9.343 cold (Hình F05). Mọi kết quả Stage 2 chỉ đo trên nhóm warm. Tăng ngưỡng lên 5-core làm số người warm trên test giảm từ 3.329 xuống 338 (Hình F04).

## 3.4. Độ lệch đánh giá (GV09)

"Độ lệch đánh giá" trong tên đề tài chủ yếu chỉ sự mất cân đối của phân bố điểm sao quan sát được: 1–5 sao lần lượt có 5.016, 2.376, 5.366, 29.656 và 310.621 đánh giá trên tổng 353.035 (Hình F01).

| Khái niệm | Trong nghiên cứu này |
|---|---|
| Lệch phân bố sao | Đo trực tiếp phân bố 1–5 sao; so ALL với POS45 |
| Thiên lệch chọn mẫu | Người viết đánh giá có thể khác người không viết; không đo được |
| Thiếu dữ liệu không ngẫu nhiên (MNAR) | Giả thuyết: khả năng quan sát phụ thuộc sở thích và mức tiếp xúc [@marlin2009collaborative; @steck2010training; @schnabel2016recommendations] |
| Thiên lệch phổ biến | 10% sản phẩm đầu chiếm 77,3% số cặp; mục tiêu chèn được chia nhóm theo độ phổ biến |
| Thiên lệch đánh giá mô hình | Chỉ đo người warm (26,27%), nên không suy rộng cho người mới |

Điểm sao cao, bình luận trống và cặp chưa quan sát là ba việc khác nhau. Tỷ lệ 88,0% đánh giá 5 sao không cho biết mức gian lận hay mức hài lòng thực tế.

## 3.5. Độ nhạy theo ngưỡng sao và lý do chọn 0-core

`all` coi mọi mức sao là tương tác; `pos45` chỉ giữ các cặp từ 4 sao trở lên, áp dụng cho cả train, validation và test.

| Biến thể | Warm trên test | Trung vị nửa độ rộng tương đối của KTC (validation) |
|---|---:|---:|
| all_0core | 3.329 | 0,1072 |
| pos45_0core | 3.198 | 0,1153 |
| all_2core | 1.700 | 0,1213 |
| pos45_2core | 1.646 | 0,1205 |
| all_3core | 980 | 0,1427 |
| pos45_3core | 933 | 0,1399 |
| all_5core | 338 | loại (dưới 500) |
| pos45_5core | 324 | loại (dưới 500) |

Quy tắc chọn: yêu cầu ít nhất 500 người warm trên test; nếu trung vị của hai biến thể chênh nhau dưới 10% thì chọn bản nhiều người warm trên test hơn. `all_0core` (0,1072) và `pos45_0core` (0,1153) chênh dưới 10%, nên chọn `all_0core` với 3.329 người.

**NDCG@10 trên validation ở 0-core** (nhãn `tab:AB-sao`)

| Mô hình | ALL (6.447 người) | POS45 (6.181 người) |
|---|---:|---:|
| Popular | 0,00244 | 0,00237 |
| ItemKNN | 0,02472 | 0,02566 |
| ALS | 0,01771 | 0,01754 |
| BPR | 0,01871 | 0,02017 |
| MF-BCE | 0,01748 | 0,01778 |
| LightFM | 0,01687 | 0,01780 |

ItemKNN đứng đầu và Popular đứng cuối ở cả hai cách. Thứ tự các mô hình ở giữa có thay đổi. Vì train và quần thể đánh giá đều khác nhau, chênh lệch giữa hai cột chỉ phản ánh độ nhạy theo cách xây dựng dữ liệu, không phải tác động riêng của độ lệch sao.

## Giới hạn (đưa vào mục 7)

- Mẫu thu thập không ngẫu nhiên, gồm chín danh mục tự chọn.
- Chỉ quan sát được hành vi viết đánh giá.
- Kết quả chỉ áp dụng cho người warm và sản phẩm đã có trong train.
