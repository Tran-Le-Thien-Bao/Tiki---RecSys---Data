# Chương 4. Kết quả thực nghiệm

Khi loại các tương tác bị gắn cờ khỏi tập huấn luyện, Popular và ItemKNN thay đổi trung bình khoảng một sản phẩm trong mỗi danh sách 10 gợi ý. Điểm NDCG@10 của cả hai mô hình giảm nhẹ trên bản chia 0-core. Kết quả gán nhãn thủ công giúp giải thích vì sao việc lọc có thể làm mất cả những tương tác hữu ích.

## 4.1. Thiết kế thí nghiệm thăm dò

Câu hỏi nghiên cứu RQ3 đặt ra là liệu việc loại các tương tác đáng ngờ trong dữ liệu Tiki có làm thay đổi danh sách gợi ý và chất lượng xếp hạng hay không. Nhóm so sánh Popular, ItemKNN và ALS trên hai phiên bản của cùng tập huấn luyện. Phiên bản gốc giữ toàn bộ tương tác. Phiên bản lọc loại mỗi cặp người dùng–sản phẩm có ít nhất một đánh giá bị gắn cờ nội dung trùng lặp (`dup_content`) hoặc quảng bá (`promo`). Dấu hiệu đánh giá dồn dập (`burst`) chỉ được khảo sát riêng.

Nhóm sử dụng tất cả mức sao, cố định hạt giống ngẫu nhiên (seed) bằng 0 và thực hiện thí nghiệm trên hai bản chia. Ở 0-core, nhóm giữ nguyên tập huấn luyện. Ở 2-core, nhóm lặp lại việc loại người dùng và sản phẩm có dưới hai tương tác trong tập huấn luyện cho đến khi tất cả đều đạt ngưỡng. Trong từng bản chia, hai phiên bản dùng chung tập xác thực và cùng nhóm người dùng có lịch sử trong tập huấn luyện gốc. Số người được đánh giá lần lượt là 6.447 và 3.206.

**Bảng 4.1. Các dấu hiệu trên 353.035 đánh giá và 347.901 cặp người dùng–sản phẩm**

| Dấu hiệu | Số đánh giá | Số cặp |
|---|---:|---:|
| Nội dung trùng lặp (`dup_content`) | 2.200 | 2.138 |
| Quảng bá (`promo`) | 688 | 678 |
| Đánh giá dồn dập (`burst`) | 14.594 | 9.460 |
| `dup_content` ∪ `promo` | — | 2.810 |

Sáu cặp mang cả hai cờ nên hợp của hai luật gồm 2.138 + 678 − 6 = 2.810 cặp (0,81%). Thống kê cho hợp hai luật chỉ có ở cấp cặp. Trong tập huấn luyện, nhóm loại 2.234/278.320 cặp ở 0-core (0,80%) và 1.321/121.541 cặp ở 2-core (1,09%).

## 4.2. Kiểm tra bộ gắn cờ bằng nhãn thủ công

Nhóm lấy ngẫu nhiên 100 đánh giá cho mỗi dấu hiệu. Người gán nhãn thứ nhất đánh dấu 1 nếu nội dung là rác hoặc không phản ánh trải nghiệm sản phẩm, 0 nếu là nhận xét bình thường và để trống khi thiếu căn cứ. Với mỗi luật, hệ số λ là tỷ lệ nhãn 1 trên số dòng có nhãn hợp lệ của người thứ nhất. Người thứ hai gán nhãn độc lập cho 30 dòng trong mỗi nhóm để kiểm tra mức đồng thuận.

**Bảng 4.2. Độ chính xác của từng luật và kết quả gán nhãn chéo**

| Dấu hiệu | Nhãn 1 / số dòng hợp lệ của người thứ nhất | λ | Cả hai có nhãn | Bất đồng |
|---|---:|---:|---:|---:|
| `dup_content` | 0/100 | 0,000 | 30 | 1 |
| `promo` | 13/100 | 0,130 | 30 | 3 |
| `burst` | 1/30 | 0,033 | 8 | 1 |

Trong nhóm `burst`, 70/100 đánh giá thiếu nội dung để đối chiếu. Ước lượng 1/30 có khoảng tin cậy Wilson 95% từ 0,6% đến 16,7%. Khoảng này chỉ mô tả các đánh giá có thể đọc được. Việc thiếu nội dung ở phần lớn mẫu khiến kết quả khó khái quát cho toàn bộ nhóm `burst`.

### Mức đồng thuận theo Cohen’s Kappa

Trong 90 dòng gán chéo, 68 dòng có nhãn 0 hoặc 1 từ cả hai người. Hai người đồng ý ở 63/68 dòng (92,6%). Trong 5 dòng bất đồng, 3 dòng thuộc `promo`, 1 thuộc `dup_content` và 1 thuộc `burst`.

Hệ số Cohen’s Kappa hiệu chỉnh phần đồng thuận có thể xuất hiện do ngẫu nhiên. Nhóm tính κ = (Pₒ − Pₑ) / (1 − Pₑ), trong đó Pₒ là tỷ lệ đồng ý quan sát được và Pₑ là tỷ lệ đồng ý kỳ vọng theo phân bố nhãn riêng của mỗi người. **κ = 0,626** vượt ngưỡng 0,60 mà nhóm đặt trước. Hai người áp dụng tiêu chí đủ nhất quán để nhóm sử dụng nhãn trong thí nghiệm. Độ chính xác của các luật tự động vẫn thấp vì phần lớn đánh giá bị gắn cờ trong mẫu có nhãn 0.

Với các hệ số đã chốt, một cặp chỉ mang cờ `dup_content` giữ nguyên trọng số 1. Nếu đồng thời có cả ba cờ, trọng số thấp nhất là 1 − (0 + 0,130 + 0,033) = 0,837, xấp xỉ 0,84. Các trọng số này dùng cho phương án giảm trọng số ở giai đoạn sau. Thí nghiệm trong chương này loại hẳn các cặp thỏa điều kiện lọc ở mục 4.1.

## 4.3. Thay đổi chất lượng xếp hạng và danh sách gợi ý

Nhóm tính ΔNDCG@10 bằng điểm sau lọc trừ điểm gốc trên từng người dùng, sau đó lấy trung bình. Giá trị âm biểu thị mức giảm chất lượng xếp hạng. Jaccard@10 là số sản phẩm chung chia cho số sản phẩm khác nhau trong hợp của hai danh sách, không xét thứ tự. Các khoảng tin cậy (KTC) 95% được ước lượng bằng 1.000 lần lấy mẫu lại người dùng, giữ cặp kết quả trước và sau lọc của mỗi người.

**Bảng 4.3. Kết quả trên tập xác thực. Chỉ cột ΔNDCG@10 dùng đơn vị 10⁻³.**

| Bản chia | Mô hình | NDCG@10 gốc | NDCG@10 lọc | ΔNDCG@10 [KTC 95%] | Jaccard@10 [KTC 95%] |
|---|---|---:|---:|---:|---:|
| 0-core | Popular | 0,0024 | 0,0016 | −0,87 [−1,26; −0,50] | 0,826 [0,825; 0,827] |
| 0-core | ItemKNN | 0,0247 | 0,0239 | −0,82 [−1,51; −0,23] | 0,892 [0,889; 0,896] |
| 0-core | ALS | 0,0176 | 0,0167 | −0,92 [−2,50; +0,58] | 0,342 [0,337; 0,348] |
| 2-core | Popular | 0,0089 | 0,0084 | −0,53 [−1,16; +0,07] | 0,818 [0,817; 0,819] |
| 2-core | ItemKNN | 0,0328 | 0,0323 | −0,45 [−1,47; +0,58] | 0,874 [0,869; 0,880] |
| 2-core | ALS | 0,0290 | 0,0281 | −0,84 [−3,00; +1,36] | 0,451 [0,445; 0,457] |

![Chênh lệch NDCG@10 và độ trùng lặp của hai danh sách gợi ý ở 0-core và 2-core](../results/figures/h5_pilot.png)

*Hình 4.1. Biểu đồ trái thể hiện ΔNDCG@10 và KTC 95%. Biểu đồ phải thể hiện Jaccard@10. Đường ngang đứt nét đánh dấu ngưỡng 0,90 và các đoạn chấm trên cột ALS biểu thị kết quả khi chỉ đổi seed.*

NDCG@10 trung bình giảm ở cả sáu cấu hình. Chỉ Popular và ItemKNN ở 0-core có KTC của chênh lệch nằm hoàn toàn dưới 0. Với bốn cấu hình còn lại, khoảng này chứa 0 nên dữ liệu chưa đủ để phân biệt mức thay đổi với 0. Chênh lệch trong bảng được tính trước khi làm tròn hai cột điểm.

Ở 0-core, Popular giữ lại trung bình 9,04 sản phẩm trong top 10, còn ItemKNN giữ lại 9,34. Ở 2-core, hai con số tương ứng là 9,00 và 9,24. Như vậy, khoảng 7–10% sản phẩm thay đổi. Chẳng hạn, hai danh sách có 9 sản phẩm chung trên tổng cộng 11 sản phẩm khác nhau sẽ có Jaccard bằng 9/11 ≈ 0,818 dù chỉ thay một sản phẩm trong mười.

## 4.4. Hai kiểm tra bổ sung

**Độ nhạy của ALS với seed.** Khi giữ nguyên dữ liệu gốc và đổi seed từ 0 sang 1, Jaccard@10 của ALS đạt 0,362 ở 0-core và 0,409 ở 2-core. Các giá trị này gần với 0,342 và 0,451 khi lọc. Riêng ở 2-core, chỉ đổi seed đã làm NDCG@10 thay đổi −3,33 × 10⁻³, với KTC 95% [−5,80; −1,01] × 10⁻³. Dao động do khởi tạo có thể giải thích phần lớn mức trùng lặp thấp của ALS. Cần lặp lại trên nhiều seed để tách ảnh hưởng của việc lọc.

**Người dùng mất toàn bộ lịch sử.** Ở 0-core, 968 người dùng mất mọi tương tác huấn luyện sau lọc. Chỉ 25 người trong số đó xuất hiện trong tập xác thực. Khi loại 25 người này khỏi cả hai phiên bản, ItemKNN trên 6.422 người còn lại vẫn có ΔNDCG@10 bằng −0,75 × 10⁻³, với KTC 95% [−1,45; −0,12] × 10⁻³ và Jaccard@10 bằng 0,896. Mức giảm vẫn xuất hiện ở những người còn lịch sử.

## 4.5. Thảo luận và quyết định giữ RQ3

Trong 100 đánh giá trùng nội dung, người gán nhãn không xác định được trường hợp nào là rác. Với cờ quảng bá, chỉ 13/100 đánh giá được gán nhãn rác. Kết quả này gợi ý rằng phần lớn tương tác bị loại có thể đến từ những đánh giá thật. Mức giảm nhẹ của NDCG@10 **khớp với giả thuyết** mô hình mất một phần tín hiệu hữu ích khi lọc. Mẫu nhãn được lấy theo từng luật ở cấp đánh giá, còn phép lọc áp dụng cho hợp hai luật ở cấp cặp người dùng–sản phẩm. Vì vậy, thí nghiệm chưa xác định được tỷ lệ chính xác các cặp bị loại nhầm hay nguyên nhân trực tiếp của mức giảm.

**Nhóm giữ RQ3** theo tiêu chí định trước. Chỉ cần KTC 95% của ΔNDCG@10 không chứa 0 hoặc Jaccard@10 trung bình dưới 0,90. Popular và ItemKNN đều có Jaccard@10 dưới ngưỡng ở cả hai bản chia và đồng thời thỏa tiêu chí về NDCG@10 ở 0-core. Hai mô hình này cho kết quả tất định nên quyết định giữ RQ3 vẫn có cơ sở khi loại ALS khỏi lập luận.

### Nguồn số liệu và cách tính

- [Kết quả thí nghiệm](../results/pilot/pilot_summary.json) gồm các mục `flags`, `configs`, `als_noise_floor` và `sensitivity_excluding_users_losing_all_history`. Số sản phẩm giữ lại trong top 10 lấy từ [tổng hợp của nhóm, mục 3.3](DO_AN.md).
- [Kết quả gán nhãn B1, mục 7.2 của B7](Giao%20việc%20B7%20-%20Phúc%20Bảo%20-%20Big%20data%20IE212.md) và [cấu hình hệ số λ](../recsys/config.py) cung cấp số liệu cho mục 4.2. [Chương trình tính λ và κ](../recsys/mitigation/label_sample.py) ghép nhãn theo dấu hiệu và mã đánh giá, chỉ giữ các dòng có nhãn hợp lệ.

<details>
<summary>Đối chiếu kết quả gán nhãn B1</summary>

Các trường dưới đây được trình bày lại từ số liệu tổng hợp đã chốt ở B1 theo định dạng của chương trình. Repo chưa lưu bản in gốc của hai lệnh.

`python -m recsys.mitigation.label_sample lambda`

```text
{'burst': {'n_da_gan': 30, 'precision': 0.033}, 'dup_content': {'n_da_gan': 100, 'precision': 0.0}, 'promo': {'n_da_gan': 100, 'precision': 0.13}}
```

`python -m recsys.mitigation.label_sample kappa`

```text
{'n': 68, 'dong_y': 0.926, 'kappa': 0.626}
```

</details>
