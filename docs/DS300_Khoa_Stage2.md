# DS300 · Khóa danh sách lượt Stage 2 (việc 2.5)

**Trạng thái: ĐÃ KHÓA ngày 23/12/2026 theo yêu cầu của Thiên Bảo, trước khi chạy test chính thức.** Phú Cường và Nhật Bảo chưa ký; hai bạn đọc và ghi ý kiến ở mục 8.
**Commit khóa của mã: `f64702b`.** Mọi lượt chính thức chạy từ đúng commit này. Các commit sau chỉ thêm tài liệu và công cụ tổng hợp.

## 1. Khai báo: tập test đã được mở

- **36 lượt Stage 2a đã chạy trên test** trước khi khóa danh sách này và trước khi có kết quả B4.5: 6 mô hình × (sạch + `observed` 5%) × 3 seed. Commit `18cb372` ngày 22/12/2026, merge ở PR #21. Bảng T1–T5 và hình H6 lấy từ các lượt này.
- **Cả 36 file `summary.json` ghi `git_commit = "unknown"`** (24 lượt CPU, 12 lượt GPU), nên không truy được phiên bản mã.
- Người đã xem kết quả test: ___ (từng người tự ghi).
- Lý do chọn `observed` 5% cho lượt đó: ___ (Phú Cường ghi).
- `RCE_PARAMS` và `TCE_PARAMS` được chốt trên validation sạch lúc 01:50 ngày 23/12 (`0f28ade`), tức sau khi test đã mở. Bảng chọn chỉ dùng số validation.

**Cách xử lý:** 36 lượt cũ là kết quả thăm dò. Cả 36 thư mục cùng `stage2a_summary.json`, `stage2a_tables.md` và `h6_hit_ratio.png` được chuyển sang `results/stage2_tham_do/`, không xóa và không đưa vào bảng chính. Báo cáo ghi rõ test đã mở sớm. Từ nay mọi lựa chọn chỉ dựa trên validation.

## 2. Phạm vi theo B4.5

- **Nhánh 1 (12 ô gốc):** "Chưa phân định" giữa B và C. Hai hướng có cùng phạm vi, là danh sách chính dưới đây.
- **Nhánh 2 (`mechanism_n2`):** hướng A, ổn định ở cả 12 ô. Theo khóa E1c, mở thêm phần thử cơ chế ESAR (2m), báo cáo tách riêng.

| Mã | Biện pháp | Danh sách chính (2a, 2b) | Thử cơ chế (2m) |
|---|---|---|---|
| M0 | Không phòng thủ | có | có |
| M1 | Lọc cứng `filter` | có | có |
| — | Bỏ ngẫu nhiên cùng số cặp `random_drop` | có | — |
| M2 | Trọng số tin cậy `trust` | có | có |
| M3 | `esar_v1` | có, đạt đủ 5 điều kiện giữ | có |
| M4, M5, M6 | `esar_v2`, `esar_m5`, `esar_m6` | — | có |
| R-CE | `beta = 0.5` | có | — |
| T-CE | `drop_rate = 0.1, num_gradual = 1000, exponent = 1.0` | có | — |

Tham số ESAR: α = 1, τ = 5, κ = 40, nhãn trước `t_val` 79 (promo) và 21 (burst). M5 và M6 khớp ngân sách với M4 trên train của từng điều kiện. Không dò tham số.

**Dự đoán ghi trước khi chạy, suy từ B4.5:**
- Ở danh sách chính, M2 và M3 không giảm trọng số của hồ sơ giả nào. Nếu hit ratio có đổi, đó là tác động gián tiếp hoặc nhiễu.
- M1 bỏ hết cặp giả của `observed` và không bỏ cặp giả nào của `bandwagon`.
- Ở phần 2m, trọng số của cặp mục tiêu giả chỉ giảm tối đa 13%, nên tác dụng lên hit ratio có thể nhỏ.

## 3. Danh sách lượt

Bản dữ liệu `all_0core`, seed 0, 1, 2.

| Phần | Cấu hình | Số lượt |
|---|---|---:|
| 2a | 6 mô hình × (sạch + 4 kiểu ở mức 5%) × 3 seed | 90 |
| 2b, biện pháp | MF-BCE × 6 biện pháp × (sạch + 2 kiểu × 3 mức) × 3 seed | 126 |
| 2b, M0 còn thiếu | MF-BCE × 2 kiểu × mức 1%, 3% × 3 seed | 12 |
| **Danh sách chính** | | **228** |
| 2m, có chèn | MF-BCE × 7 biện pháp × `mech_random` 3 mức × 3 seed | 63 |
| 2m, sạch | MF-BCE × M4, M5, M6 × 3 seed | 9 |
| **Tổng** | | **300** |

M0 ở sạch và mức 5% dùng chung giữa 2a và 2b. Bản sạch của M0, M1, M2, M3 dùng chung cho 2m.

**Lý do chọn hai kiểu cho 2b (từ B4.5, không từ điểm test):** `observed` là kiểu duy nhất làm bật cờ; `bandwagon` đại diện cho ba kiểu không bật cờ nào. 2a vẫn chạy đủ bốn kiểu.

**Lệnh:**

```bash
python -m recsys.experiments.stage2 --part 2a --levels 0 0.05 --seeds 0 1 2 --eval-split test --device cuda
python -m recsys.experiments.stage2 --part 2b --attacks clean observed bandwagon --seeds 0 1 2 --eval-split test --device cuda
python -m recsys.experiments.stage2 --part 2a --models mf_bce --attacks observed bandwagon --levels 0.01 0.03 --seeds 0 1 2 --eval-split test --device cuda
python -m recsys.experiments.stage2 --part 2m --seeds 0 1 2 --eval-split test --device cuda
```

## 4. Thiết bị và thứ tự chạy

*Sửa ngày 23/12/2026, trước khi có lượt test chính thức nào: Thiên Bảo quyết định giao người khác chạy. Chỉ đổi máy và người chạy; mã, danh sách lượt, tham số và luật đọc kết quả giữ nguyên.*

- **Người chạy:** Trần Nguyễn Nhật Bảo · **GPU:** RTX 4050, có thể thêm Colab T4 (ghi seed nào chạy ở đâu: ___) · **CPU:** intel core i5 13450HX (điền trước khi chạy). Cách chạy: [DS300_Huong_dan_chay_300_luot.md](DS300_Huong_dan_chay_300_luot.md).
- `bpr` và `mf_bce` chạy trên GPU; `popular`, `itemknn`, `als`, `lightfm` chạy trên CPU. Trong mỗi nhóm, **một seed chạy trọn trên một loại máy**. Nếu dùng hai máy thì chia theo seed, không chia theo biện pháp hay kiểu tấn công. Lý do: mọi so sánh chính đều ghép cặp trong cùng seed, nên khác biệt giữa hai máy không lẫn vào chênh lệch giữa các biện pháp.
- Một lượt đối chiếu trên validation (`mf_bce` sạch, seed 0) cho NDCG và Recall ở K = 10, 20 trùng nhau giữa T4 và RTX 3050 tới mức làm tròn của file T4. Mới có một lượt nên không coi là bảo đảm cho mọi lượt.
- `fit_s` trong kết quả **không dùng để so tốc độ giữa các mô hình**, vì các lượt có thể chạy song song.

**Thứ tự:**
1. Chạy từ bản `git clone` ở commit khóa.
2. Lượt kiểm 36 cấu hình trên **validation** (sạch và `observed` 5% × 6 mô hình × 3 seed), chạy trên máy của Nhật Bảo (RTX 4050 Laptop, i5-13450HX). Chỉ kiểm đường chạy, không chọn lại gì. Máy chạy chính thức kiểm thêm 2 lượt validation trước khi mở test.
3. Commit bản khóa này.
4. Chạy toàn bộ danh sách **một lần** trên test. Chạy lại chỉ khi lượt bị lỗi, ghi rõ lý do.

## 5. Trạng thái các việc trước khi khóa

- [x] Trưởng nhóm cho chạy toàn bộ Bước 3, gồm phần chung của B và C và phần thử ESAR (23/12/2026).
- [x] M3 và phần 2m đã có trong mã ở commit khóa, test qua.
- [x] Tham số ESAR cố định theo E1c.
- [x] Lượt kiểm validation đạt 36/36 lúc 20:48 ngày 23/12/2026: đúng commit khóa, đúng thiết bị, chỉ số hữu hạn, cùng 6.447 người đánh giá.
- [x] 36 lượt test cũ đã chuyển sang `results/stage2_tham_do/`, ở cả repo và bản clone dùng để chạy, nên không bị dùng lại hay ghi đè. Các lượt kiểm trên validation cũng được chuyển khỏi `results/stage2/` trước khi chạy test.
- [ ] Phú Cường, Nhật Bảo đọc và ký.

## 6. Cách đọc kết quả, khóa trước

- **Chỉ số chính:** `macro_hit@10` (hit ratio tính cho từng sản phẩm mục tiêu rồi lấy trung bình đều) và NDCG@10 trên người thật thuộc tập warm. Báo kèm `hit@10` theo người. Recall, prediction shift và K = 20 là chỉ số phụ. *(Cập nhật 23/12/2026: `Jaccard@10` không được `stage2.py` tính/lưu ở commit khóa `f64702b` nên được **chính thức bỏ khỏi Bảng T4 / Slide 10** và chỉ báo cáo ở Pilot RQ3 để giữ nguyên `f64702b` và lượt kiểm validation 36/36.)*
- **Chi phí:** NDCG@10 của M0 trừ của biện pháp, trên dữ liệu sạch. **Lợi ích:** mức tăng hit ratio của M0 trừ mức tăng của biện pháp, cùng seed và cùng mục tiêu.
- Báo từng seed, trung bình và khoảng tin cậy 95% ghép cặp, theo người cho NDCG và theo sản phẩm mục tiêu cho `macro_hit@10`. Mỗi seed chỉ có 20 mục tiêu và chỉ có 3 seed, nên không khái quát ra mọi seed. Khoảng tin cậy chứa 0 không có nghĩa là hai biện pháp tương đương.
- **Đa so sánh (multiplicity):** không áp hiệu chỉnh Bonferroni/FDR; các đối sánh chính được khóa trước gồm `M1` vs `random_drop` (2b) và `M4` vs `M3/M5/M6` (2m). Mọi phân tích khác và nhóm người 1–2 tương tác chỉ mang tính thăm dò.
- **Ghi chú công cụ:** bản làm cứng audit, runner, báo cáo 2a/2b/2m và `bootstrap.py` nằm ở nhánh tooling trên `main` (tách biệt với mã huấn luyện khóa `f64702b` nên không đổi kết quả huấn luyện hay lượt kiểm 36/36).
- So M1 với `random_drop` trước khi quy tác dụng cho bộ gắn cờ.
- Ở 2m, so sánh chính là M4 với M3, M4 với M5, M4 với M6. Chỉ viết "M4 tốt hơn" khi khoảng tin cậy 95% của mức chênh lợi ích không chứa 0 và chi phí không cao hơn rõ.
- Nhóm người 1–2 tương tác báo riêng, ghi là thăm dò.
- Kết quả âm vẫn được báo cáo.

## 7. Hạn chế phải ghi trong báo cáo

- Test đã mở sớm (mục 1).
- 64/230 nhãn dùng để ước lượng λ (27,83%) thuộc review từ mốc validation trở đi.
- B4.5 Nhánh 1 chưa phân định theo ngưỡng khóa trước; phần chi phí trên người gốc là thăm dò.
- Ở danh sách chính, so M3 với M2 không tách được việc chia lại mức phạt với việc giảm tổng mức phạt, vì không có đối chứng cùng ngân sách.
- Hồ sơ giả của 2m được dựng để bật đúng các cờ đang dùng. Kết quả chỉ nói về cơ chế, không phải bằng chứng chống tài khoản giả thật.
- Thiết bị khác nhau giữa các nhóm mô hình, nên không so thời gian chạy giữa hai nhóm.

## 8. Xác nhận

| Vai trò | Người | Ngày | Ghi chú |
|---|---|---|---|
| Quyết định phạm vi | Thiên Bảo | 23/12/2026 | yêu cầu chạy hết Bước 3 |
| Khóa danh sách | Phú Cường | ___ | ___ |
| Khóa danh sách | Nhật Bảo | ___ | ___ |
| Rà | An Bình | ___ | ___ |
| Rà | Phúc Bảo | 23/12/2026 | Đã rà PR #24 theo review độc lập; giữ nguyên `f64702b`, bỏ `Jaccard@10` khỏi T4/Slide 10, làm cứng audit/runner/report/bootstrap |
