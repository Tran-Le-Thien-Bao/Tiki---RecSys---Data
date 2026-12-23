# DS300 · Khóa danh sách lượt Stage 2 (việc 2.5)

**Trạng thái: BẢN NHÁP, chưa có hiệu lực.** Chờ trưởng nhóm quyết định ở [Biên bản B4.5](DS300_E2_Mau_B45.md#biên-bản-b45--23122026), rồi Phú Cường và Nhật Bảo sửa, ký; An Bình và Phúc Bảo rà.
Lập ngày 23/12/2026, đối chiếu `main` `e6529fc`.

## 1. Khai báo: tập test đã được mở

- **36 lượt Stage 2a đã chạy trên test** trước khi khóa danh sách này và trước khi có kết quả B4.5: 6 mô hình × (sạch + `observed` 5%) × 3 seed. Commit `18cb372` ngày 22/12/2026, merge ở PR #21. Bảng T1–T5 và hình H6 lấy từ các lượt này.
- **Cả 36 file `summary.json` ghi `git_commit = "unknown"`** (24 lượt CPU, 12 lượt GPU), nên không truy được phiên bản mã.
- Người đã xem kết quả test: ___ (từng người tự ghi).
- Lý do chọn `observed` 5% cho lượt đó: ___ (Phú Cường ghi).
- `RCE_PARAMS` và `TCE_PARAMS` được chốt trên validation sạch lúc 01:50 ngày 23/12 (`0f28ade`), tức sau khi test đã mở. Bảng chọn chỉ dùng số validation.

**Cách xử lý đề xuất:** 36 lượt cũ là kết quả thăm dò. Chuyển cả 36 thư mục cùng `stage2a_summary.json`, `stage2a_tables.md` và `h6_hit_ratio.png` sang thư mục riêng, không xóa và không đưa vào bảng chính. Báo cáo ghi rõ test đã mở sớm. Từ nay mọi lựa chọn chỉ dựa trên validation.

## 2. Phạm vi theo B4.5

B4.5 cho kết quả **"Chưa phân định"** giữa B và C. Danh sách dưới đây là phạm vi chung của hai hướng, **chỉ dùng được nếu trưởng nhóm chọn Phương án 1** trong biên bản. Nhánh 2 `mechanism_n2` (E1b) chỉ đo trọng số, không thêm lượt huấn luyện nào vào danh sách này.

| Mã | Biện pháp | Trạng thái |
|---|---|---|
| M0 | Không phòng thủ | chạy |
| M1 | Lọc cứng `filter` | chạy |
| — | Bỏ ngẫu nhiên cùng số cặp `random_drop` | chạy, đối chứng của M1 |
| M2 | Trọng số tin cậy `trust` | chạy |
| M3 | Trọng số theo độ dài lịch sử | đạt đủ 5 điều kiện giữ, **chưa có trong `main`** (mục 5) |
| M4–M6 | Các biến thể ESAR còn lại | bỏ |
| R-CE | `beta = 0.5` | chạy |
| T-CE | `drop_rate = 0.1, num_gradual = 1000, exponent = 1.0` | chạy |

**Dự đoán ghi trước khi chạy, suy từ B4.5:**
- M2 không giảm trọng số của hồ sơ giả nào. Nếu hit ratio có đổi, đó là tác động gián tiếp hoặc nhiễu, không phải do phát hiện được hồ sơ giả.
- M1 bỏ hết cặp giả của `observed` và không bỏ cặp giả nào của `bandwagon`.

## 3. Danh sách lượt

Bản dữ liệu `all_0core`, seed 0, 1, 2.

| Phần | Cấu hình | Số lượt |
|---|---|---:|
| 2a | 6 mô hình × (sạch + 4 kiểu ở mức 5%) × 3 seed | 90 |
| 2b, biện pháp | MF-BCE × 5 biện pháp × (sạch + 2 kiểu × 3 mức) × 3 seed | 105 |
| 2b, M0 còn thiếu | MF-BCE × 2 kiểu × mức 1%, 3% × 3 seed | 12 |
| **Tổng, chưa có M3** | | **207** |
| M3, nếu kịp | MF-BCE × 7 điều kiện × 3 seed | 21 |
| **Tổng, có M3** | | **228** |

M0 ở sạch và mức 5% dùng chung với 2a (9 lượt), chỉ được dùng chung khi cùng commit, thiết bị và tham số. Con số 291 trước đây tính cho hướng A với 10 biện pháp nên không còn áp dụng.

**Lý do chọn hai kiểu cho 2b (từ B4.5, không từ điểm test):**
- `observed` là kiểu duy nhất làm bật cờ, nên là trường hợp M1 có tác dụng trực tiếp.
- `bandwagon` đại diện cho ba kiểu không bật cờ nào. Kiểu này ghép sản phẩm mục tiêu với sản phẩm phổ biến.
- 2a vẫn chạy đủ bốn kiểu.

**Lệnh** (đổi `--eval-split` theo mục 4):

```bash
python -m recsys.experiments.stage2 --part 2a --levels 0 0.05 --seeds 0 1 2 --eval-split val --device cuda
python -m recsys.experiments.stage2 --part 2b --attacks clean observed bandwagon --seeds 0 1 2 --eval-split val --device cuda
python -m recsys.experiments.stage2 --part 2a --models mf_bce --attacks observed bandwagon --levels 0.01 0.03 --seeds 0 1 2 --eval-split val --device cuda
```

Khi chia máy, thêm `--models` để tách nhóm GPU và nhóm CPU ở lệnh đầu. Máy không có GPU thì dùng `--device cpu` cho bốn mô hình CPU.

## 4. Thiết bị, thời gian và thứ tự chạy

| Mô hình | Thiết bị cố định | Giây mỗi lượt |
|---|---|---:|
| `popular` | CPU | 0,30 |
| `itemknn` | CPU | 1,08 |
| `als` | CPU | 18,77 |
| `lightfm` | CPU | 742,21 |
| `bpr` | GPU T4 | 88,83 |
| `mf_bce` | GPU T4 | 87,98 |

Nguồn: [timing_check_hybrid_val.json](../results/stage2/timing_check_hybrid_val.json), đo trên validation. Mỗi mô hình chỉ chạy trên một loại thiết bị.

| Phần việc | GPU | CPU | Tổng |
|---|---:|---:|---:|
| 207 lượt | 3,60 giờ | 3,18 giờ | 6,77 giờ |
| 228 lượt | 4,11 giờ | 3,18 giờ | 7,29 giờ |
| Lượt kiểm 36 lượt trên validation | 0,29 giờ | 1,27 giờ | 1,57 giờ |

Thời gian chỉ tính huấn luyện, chưa tính sinh dữ liệu, chấm điểm và chạy lỗi. Hai nhóm máy chạy song song được.

**Thứ tự:**
1. `git clone` repo rồi chạy từ bản clone, để `summary.json` có mã commit thật. Dừng nếu thấy `"unknown"`.
2. **Lượt kiểm trên validation:** chạy lại 36 cấu hình cũ với `--eval-split val`. Chỉ để kiểm đường chạy, không chọn lại tham số.
   ```bash
   python -m recsys.experiments.stage2 --part 2a --attacks clean observed --levels 0 0.05 --seeds 0 1 2 --eval-split val --device cuda
   ```
3. Merge xong mọi thay đổi mã huấn luyện (gồm M3 nếu giữ), ký bản này, ghi commit khóa: ___. Mọi lượt test chạy từ đúng commit này, nếu khác thì M0 không dùng chung được.
4. Chạy toàn bộ danh sách **một lần** trên test. Chạy lại chỉ khi lượt bị lỗi, ghi rõ lý do.

## 5. Việc cần xong trước khi khóa

- [ ] **Trưởng nhóm** chọn phương án trong biên bản B4.5.
- [ ] **M3:** đưa riêng phần M3 vào `main` bằng một PR nhỏ, thêm vào danh sách 2b và cờ `--mitigations`. Đề xuất cố định τ = 5, α = 1 như cấu hình chính của B4.5, không dò tham số. Nếu không kịp thì bỏ M3 và ghi vào hạn chế.
- [ ] **Phú Cường và Nhật Bảo** xác nhận hai kiểu ở 2b, 3 seed và thiết bị.
- [ ] **Chuyển 36 lượt test cũ cùng bảng, hình đi kèm** (mục 1) sang thư mục riêng trước khi chạy test chính thức, vì trùng tên lượt.

## 6. Cách đọc kết quả, khóa trước

- **Chỉ số chính:** `macro_hit@10` (hit ratio tính cho từng sản phẩm mục tiêu rồi lấy trung bình đều) và NDCG@10 trên người thật thuộc tập warm. Báo kèm `hit@10` theo người. Recall, prediction shift, Jaccard@10 và K = 20 là chỉ số phụ.
- **Chi phí:** NDCG@10 của M0 trừ của biện pháp, trên dữ liệu sạch. **Lợi ích:** mức tăng hit ratio của M0 trừ mức tăng của biện pháp, cùng seed và cùng mục tiêu.
- Báo từng seed, trung bình và khoảng tin cậy 95% ghép cặp, theo người cho NDCG và theo sản phẩm mục tiêu cho `macro_hit@10`. Mỗi seed chỉ có 20 mục tiêu và chỉ có 3 seed, nên không khái quát ra mọi seed. Khoảng tin cậy chứa 0 không có nghĩa là hai biện pháp tương đương.
- So M1 với `random_drop` trước khi quy tác dụng cho bộ gắn cờ.
- Nhóm người 1–2 tương tác báo riêng, ghi là thăm dò.
- Kết quả âm vẫn được báo cáo.

## 7. Hạn chế phải ghi trong báo cáo

- Test đã mở sớm (mục 1).
- 64/230 nhãn dùng để ước lượng λ (27,83%) thuộc review từ mốc validation trở đi.
- B4.5 chưa phân định theo ngưỡng khóa trước; phần chi phí trên người gốc là thăm dò.
- M3 giảm cả tổng mức phạt lẫn cách chia mức phạt. Không có M5 nên so M3 với M2 không tách được hai phần này.
- Thiết bị khác nhau giữa các nhóm mô hình, nên không so thời gian chạy giữa hai nhóm.

## 8. Xác nhận

| Vai trò | Người | Ngày | Ghi chú |
|---|---|---|---|
| Quyết định phạm vi | Thiên Bảo | ___ | ___ |
| Khóa danh sách | Phú Cường | ___ | ___ |
| Khóa danh sách | Nhật Bảo | ___ | ___ |
| Rà | An Bình | ___ | ___ |
| Rà | Phúc Bảo | ___ | ___ |
