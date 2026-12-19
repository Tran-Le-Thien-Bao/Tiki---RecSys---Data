# E1 · Kiểm tra nhãn B1 theo thời gian

**Đã đo trên dữ liệu thật ngày 19/12/2026** · Nhánh `Fukuba/pb-e1-time` · SHA nền `ea368c651f4d19d00f1f47d5916055c72f563380`

**64/230 nhãn hợp lệ (27,83%) thuộc các review được đăng từ mốc validation trở đi.** Cả ba cờ đều có nhãn thuộc giai đoạn này. Kết quả cần được nêu trong phần hạn chế của DS300 vì nhóm đã sử dụng mẫu B1 để ước lượng λ. Theo [phân công E1](DS300_Giao_viec_Buoc1.md#L136-L143), nhóm giữ nguyên nhãn, λ, ngưỡng cờ và seed.

## 1. Phạm vi và mốc thời gian

[Phân chia dữ liệu](../results/prep_summary.json#L42-L43) đặt `t_val = 1699293264` giây Unix, tương ứng 17:54:24 UTC ngày 06/11/2023 hay 00:54:24 ngày 07/11/2023 tại Việt Nam. E1 so sánh **thời điểm đăng review** với mốc này. Không dùng thời điểm người gán nhãn hoàn thành công việc.

- Nhóm trước mốc có `created_at < t_val`. Nhóm từ mốc trở đi có `created_at >= t_val`, bao gồm cả trường hợp bằng mốc. E1 không đọc tập test hay đánh giá mô hình.
- Đơn vị đếm là một dòng nhãn theo cờ. Chỉ giá trị số 0 hoặc 1 được tính là nhãn hợp lệ. Ô trống được đếm riêng, không quy về nhãn 0.
- [Công cụ E1](../scripts/pb_e1_label_time.py) nối trái theo `review_id`, giữ ID dạng chuỗi và kiểm tra quan hệ nhiều–một. CSV chỉ lấy `dau_hieu`, `review_id`, `nhan`. Parquet chỉ lấy `review_id` và `created_at`. Không dùng mẫu gán chéo.

## 2. Kết quả

### 2.1. Toàn bộ mẫu B1

| Cờ | Tổng dòng | Trước mốc | Từ mốc trở đi | Không rõ | Hợp lệ | Trống | Sai định dạng |
|---|---:|---:|---:|---:|---:|---:|---:|
| dup_content | 100 | 66 | 34 | 0 | 100 | 0 | 0 |
| promo | 100 | 79 | 21 | 0 | 100 | 0 | 0 |
| burst | 100 | 52 | 48 | 0 | 30 | 70 | 0 |
| **Tổng** | **300** | **197** | **103** | **0** | **230** | **70** | **0** |

Ba cột thời gian và ba cột chất lượng là hai cách phân nhóm cùng 300 dòng. Trong 103 dòng từ mốc trở đi có 39 ô nhãn trống. Cả 70 ô trống của mẫu đều thuộc cờ `burst`, gồm 31 trước mốc và 39 từ mốc trở đi.

### 2.2. Nhãn hợp lệ theo từng cờ

| Cờ | Hợp lệ trước mốc | Hợp lệ từ mốc trở đi | Hợp lệ không rõ mốc | Tổng hợp lệ | Tỷ lệ từ mốc trở đi |
|---|---:|---:|---:|---:|---:|
| dup_content | 66 | 34 | 0 | 100 | 34,00% |
| promo | 79 | 21 | 0 | 100 | 21,00% |
| burst | 21 | 9 | 0 | 30 | 30,00% |
| **Tổng** | **166** | **64** | **0** | **230** | **27,83%** |

Tỷ lệ dùng mẫu số là số nhãn hợp lệ biết thời gian của từng hàng. Hàng tổng chia tổng tử số cho tổng mẫu số. Với `burst`, 9/30 nhãn hợp lệ từ mốc trở đi tương ứng 30%, khác với 48/100 dòng mẫu từ mốc trở đi khi tính cả ô trống.

### 2.3. Đối chiếu với số liệu gán nhãn đã công bố trong dự án

| Cờ | Nhãn 1 / hợp lệ trước mốc | Nhãn 1 / hợp lệ từ mốc trở đi | Nhãn 1 / hợp lệ cả mẫu | λ đang dùng |
|---|---:|---:|---:|---:|
| dup_content | 0/66 | 0/34 | 0/100 | 0 |
| promo | 10/79 | 3/21 | 13/100 | 0,130 |
| burst | 1/21 | 0/9 | 1/30 | 0,033 |

Đối chiếu độc lập từ CSV và bảng thời gian cho kết quả cả mẫu khớp [số liệu B1 trong cấu hình](../recsys/config.py#L107-L110). [Cách tính λ](../recsys/mitigation/label_sample.py#L53-L61) lấy tỷ lệ nhãn 1 trong số nhãn hợp lệ của từng cờ. Các nhãn 0 từ mốc trở đi cũng tham gia mẫu số. Các số ở bảng này phục vụ kiểm tra nguồn và không thay thế hệ số đã khóa.

## 3. Kiểm tra nguồn và chất lượng phép nối

- Tệp Parquet từ thư mục Downloads có 353.035 dòng và 353.035 mã review phân biệt. Hai cột dùng để đối chiếu đều có kiểu `int64`, không có giá trị thiếu.
- Đối chiếu với 408.160 dòng `data/raw/reviews_anonymized.jsonl` của IE212 cho cùng 353.035 mã. Không có mã chỉ xuất hiện ở một phía, không có thời gian lệch kể cả ở dòng lặp. Tệp tóm tắt bản chia trên worktree và repo chính trùng nhau.
- CSV nhãn chính do An Bình cung cấp có 300 dòng và 300 mã phân biệt. Sau nối còn đủ 300 dòng. Số dòng ngoài danh mục, thiếu ID, không khớp, thời gian lỗi và thời gian mâu thuẫn đều bằng 0. Từng cờ có 0 khóa lặp và 0 khóa có nhãn hợp lệ xung đột. Không cờ nào bị treo kết luận.
- Kiểm tra độc lập theo từng cờ khớp cả hai bảng ở mục 2.1 và 2.2. Việc trùng số đếm với cấu hình và trùng khóa thời gian xác nhận dữ liệu phù hợp cho E1. Chưa có mã băm của CSV tại thời điểm ước lượng λ ban đầu để xác nhận từng byte của bản lịch sử.

## 4. Đoạn đề xuất cho phần hạn chế của báo cáo DS300

> Trong 230 nhãn thủ công hợp lệ của mẫu B1, 64 nhãn (27,83%) gắn với các review được đăng từ mốc validation trở đi. Tỷ lệ theo cờ trùng nội dung, quảng bá và dồn dập lần lượt là 34%, 21% và 30%. Do các hệ số tin cậy được ước lượng trên mẫu B1 toàn kỳ, bước ước lượng có sử dụng thông tin ngoài cửa sổ huấn luyện. Việc giới hạn dữ liệu tính cờ trước mốc validation vẫn để lại hạn chế này ở các hệ số đã cố định. Phép kiểm tra thời gian chưa định lượng ảnh hưởng đến chất lượng gợi ý hoặc khả năng chống tấn công.

Các tỷ lệ trên chỉ mô tả mẫu gán nhãn theo cờ. Không suy rộng thành tỷ lệ review gian lận của toàn bộ Tiki. Nếu nhóm muốn đo ảnh hưởng của lựa chọn cửa sổ thời gian, cần thống nhất một phép so sánh riêng trước khi đánh giá. Bước E1 chỉ kiểm tra và báo cáo.

## 5. Tái lập và kiểm thử

Chạy từ gốc worktree E1 với các tệp nguồn cục bộ ngoài Git. Thay đường dẫn nếu dữ liệu đặt ở vị trí khác. Công cụ in JSON tổng hợp cho hai bảng đầu. Bảng 2.3 và đối chiếu JSONL là các bước kiểm tra độc lập bổ sung.

```powershell
$labels = 'D:/Github/Tiki---RecSys---Data/data/labels/mau_gan_nhan.csv'
$reviews = Join-Path $HOME 'Downloads/reviews_clean.parquet'
python -B scripts/pb_e1_label_time.py --labels $labels --reviews $reviews --prep results/prep_summary.json
python -B -m pytest -q tests/recsys/test_pb_e1_label_time.py
```

- Lần đo thật dùng Python 3.14.6, pandas 3.0.1 và PyArrow 26.0.1. Công cụ kết thúc với mã 0. Dữ liệu nguồn được giữ tại chỗ.
- [Kiểm thử E1](../tests/recsys/test_pb_e1_label_time.py) đã qua 15 bài và 28 trường hợp con, bao gồm kiểm thử đầu cuối với CSV và Parquet giả lập. Các ca kiểm tra bao gồm xung đột nhãn hợp lệ, nhãn sai định dạng, ID có số 0 đầu, mốc UTC và múi giờ tương đương.
- Lần chạy toàn bộ pytest trên nhánh E1 trong môi trường riêng Python 3.12, NumPy 1.26.4 và PyArrow 18.1.0 đạt 152 bài cùng 28 trường hợp con. Ba bài Big Data bị bỏ qua do thiếu PySpark (2) và Transformers (1). Không có bài thất bại.

### Dấu kiểm tra SHA-256 của lần đo

| Nguồn | SHA-256 |
|---|---|
| `mau_gan_nhan.csv` | `5cb55c3929b5ced61c09973f3455fe345666ccb4203679f2d865454e14bd91d0` |
| `reviews_clean.parquet` | `f811a9831dfcc9c1942465688b05ecb8dab5fb965ab76305f295b8bca6dd1dd5` |
| `results/prep_summary.json` | `11dac0e767db75bb065d9a265cefce92dd3ee3ee64c8ab85fad0a20670b5ecfa` |
| `reviews_anonymized.jsonl` | `0504b1d6bfb7856d16d80eaddf4383a05f20195179d15a7ab1a8a9a08a9adb0c` |
| `scripts/pb_e1_label_time.py` | `2f11deaf7c019972fdac8d672215a9a9d3ed689fbd5fb07c1d3a96d34047d033` |
