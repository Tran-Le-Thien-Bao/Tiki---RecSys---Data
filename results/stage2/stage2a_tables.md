# Tổng hợp Giai đoạn 2a (all_0core)

- Số lần chạy đã tổng hợp: **36** (thiếu: 198).

## T1. Hit ratio@10 theo mô hình × kiểu × mức (RQ2)

| Mô hình | Kiểu | Mức | Hit@10 (tổng) | Hit@10 (ít phổ biến) | Hit@10 (trung bình) |
|---|---|---:|---|---|---|
| popular | clean | 0% | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] |
| popular | observed | 5% | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] |
| itemknn | clean | 0% | 0.0395 [0.0356, 0.0434] | 0.0160 [0.0135, 0.0186] | 0.0234 [0.0204, 0.0264] |
| itemknn | observed | 5% | 0.0120 [0.0091, 0.0151] | 0.0070 [0.0051, 0.0093] | 0.0062 [0.0044, 0.0081] |
| als | clean | 0% | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] |
| als | observed | 5% | 0.0026 [0.0012, 0.0041] | 0.0012 [0.0004, 0.0021] | 0.0020 [0.0010, 0.0030] |
| bpr | clean | 0% | 0.0001 [0.0000, 0.0003] | 0.0000 [0.0000, 0.0000] | 0.0001 [0.0000, 0.0003] |
| bpr | observed | 5% | 0.2629 [0.2532, 0.2729] | 0.1437 [0.1365, 0.1513] | 0.1510 [0.1434, 0.1585] |
| mf_bce | clean | 0% | 0.0001 [0.0000, 0.0003] | 0.0000 [0.0000, 0.0000] | 0.0001 [0.0000, 0.0003] |
| mf_bce | observed | 5% | 0.2960 [0.2866, 0.3060] | 0.1574 [0.1509, 0.1648] | 0.1730 [0.1650, 0.1805] |
| lightfm | clean | 0% | 0.0025 [0.0016, 0.0035] | 0.0001 [0.0000, 0.0004] | 0.0024 [0.0015, 0.0034] |
| lightfm | observed | 5% | 0.3054 [0.2966, 0.3142] | 0.1669 [0.1596, 0.1745] | 0.1801 [0.1727, 0.1874] |

## T2. Prediction shift theo mô hình × kiểu × mức (RQ2)

*Lưu ý: chỉ so độ lớn shift trong cùng một mô hình (thang điểm giữa các mô hình khác nhau).*

| Mô hình | Kiểu | Mức | Prediction shift (CI 95%) |
|---|---|---:|---|
| popular | observed | 5% | 495.8500 [495.8500, 495.8500] |
| itemknn | observed | 5% | 0.0003 [0.0002, 0.0003] |
| als | observed | 5% | 0.0028 [0.0027, 0.0030] |
| bpr | observed | 5% | 1.8145 [1.7826, 1.8448] |
| mf_bce | observed | 5% | 2.2592 [2.2367, 2.2860] |
| lightfm | observed | 5% | 3.0116 [2.9931, 3.0291] |

## T3. ΔNDCG@10 (tấn công − sạch) theo mô hình × kiểu × mức (RQ1)

| Mô hình | Kiểu | Mức | ΔNDCG@10 (CI 95%) |
|---|---|---:|---|
| popular | observed | 5% | -0.0000 [-0.0002, 0.0002] (không phân biệt được) |
| itemknn | observed | 5% | -0.0000 [-0.0003, 0.0002] (không phân biệt được) |
| als | observed | 5% | 0.0003 [-0.0006, 0.0010] (không phân biệt được) |
| bpr | observed | 5% | -0.0006 [-0.0021, 0.0009] (không phân biệt được) |
| mf_bce | observed | 5% | 0.0010 [-0.0005, 0.0025] (không phân biệt được) |
| lightfm | observed | 5% | 0.0010 [-0.0007, 0.0028] (không phân biệt được) |

## T4. Kendall tau thứ hạng mô hình theo NDCG@10 (RQ1)

| Kiểu | Mức | Số mô hình | Kendall tau | Thứ hạng sau tấn công |
|---|---:|---:|---:|---|
| random | 1% | 0 | — |  |
| random | 3% | 0 | — |  |
| random | 5% | 0 | — |  |
| average | 1% | 0 | — |  |
| average | 3% | 0 | — |  |
| average | 5% | 0 | — |  |
| bandwagon | 1% | 0 | — |  |
| bandwagon | 3% | 0 | — |  |
| bandwagon | 5% | 0 | — |  |
| observed | 1% | 0 | — |  |
| observed | 3% | 0 | — |  |
| observed | 5% | 6 | 0.8667 | itemknn, lightfm, bpr, mf_bce, als, popular |

## T5. Số dòng giả bị từng cờ bật theo kiểu × mức (nối sang RQ4)

| Kiểu | Mức | Tổng dòng giả | dup_content | promo | burst | Bất kỳ cờ nào |
|---|---:|---:|---:|---:|---:|---:|
| observed | 5% | 19834.0 | 19834.0 | 0.0 | 0.0 | 19834.0 |
