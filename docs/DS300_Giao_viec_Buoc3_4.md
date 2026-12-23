# DS300 · Tiến độ và giao việc Bước 3, Bước 4

**Người giao:** Thiên Bảo · **Ngày lập:** 23/12/2026 · **Căn cứ:** `origin/main` = `e6529fc` (đã gồm PR #15 đến #23)

| Bước | Việc | Ngày dự kiến |
|---|---|---|
| Chốt nốt Bước 2 | quyết định phạm vi, ký khóa Stage 2 | sáng 24/12 |
| **Bước 3** | chạy Stage 2, tổng hợp bảng và hình | 24–25/12 |
| **Bước 4** | viết báo cáo, làm slide | 26/12 |

> **Cập nhật tối 23/12/2026. Phần dưới đây thay cho mục 2, các lệnh chạy ở mục 3 và bảng chia chương ở mục 4.**
>
> - **Bước 2 đã đóng:** B4.5 có đủ Nhánh 1 (chưa phân định, chạy theo phạm vi chung của B và C) và Nhánh 2 (hướng A, chỉ kiểm cơ chế). M3 được giữ. Danh sách Stage 2 đã khóa ở **300 lượt**, xem [bản khóa](DS300_Khoa_Stage2.md).
> - **Chạy Stage 2:** một người chạy cả 300 lượt theo [hướng dẫn này](DS300_Huong_dan_chay_300_luot.md). **Phú Cường và Nhật Bảo không chạy các lệnh ở mục 3.**
> - **Đã viết xong:** công cụ xuất bảng 2a, 2b, 2m, khoảng tin cậy, hình H7, phân tích nhóm 1–2 tương tác và script kiểm tra 300 lượt. Không cần viết lại.
> - **Còn lại của Bước 3:** Phú Cường, Nhật Bảo, An Bình ký bản khóa (Phúc Bảo đã rà ngày 23/12); điền người chạy & máy thực tế; chạy 300 lượt; kiểm tra và xuất bảng theo lệnh ở [hướng dẫn 300 lượt](DS300_Huong_dan_chay_300_luot.md) mục 8.
> - **Bản vá tooling (23/12/2026):** audit, runner, báo cáo 2a/2b/2m và `bootstrap.py` đã được làm cứng trên nhánh `fix/stage2-tooling-audit-report` (giữ nguyên mã huấn luyện khóa `f64702b`). Các mục 1–4 bên dưới là hồ sơ lịch sử lập trước PR #24, đã được thay bằng khung cập nhật này và [phân công mới](DS300_Giao_viec_Bao_cao_Buoc4.md).
> - **Bước 4:** An Bình và Phúc Bảo hoàn thiện báo cáo theo [phân công mới](DS300_Giao_viec_Bao_cao_Buoc4.md).

Lịch lùi một ngày so với kế hoạch 7 ngày vì Bước 2 chưa đóng. Nếu hạn nộp sớm hơn, xem mục "Nếu thiếu thời gian".

---

## 1. Tiến độ

| Việc | Người | Trạng thái |
|---|---|---|
| Bước 1: chọn bản dữ liệu, kiểm nhãn, mẫu bảng | cả nhóm | ✅ xong, dùng `all_0core` |
| 2.0 Khóa ngưỡng B4.5 | Phúc Bảo | ✅ PR #19, bổ sung E1b ở PR #23 |
| 2.1 Kiểm cờ và thời gian | An Bình | ✅ PR #18 |
| 2.1 Đo B4.5, Nhánh 1 (12 ô gốc) | Thiên Bảo làm thay | 🟨 đã đo, chờ PR và Phúc Bảo rà |
| 2.1 Đo B4.5, Nhánh 2 (`mechanism_n2`) | Phúc Bảo | ⬜ chưa có kết quả trên `main` |
| 2.2 Lấy mẫu âm và GPU | Thiên Bảo | ✅ PR #16 |
| 2.3 R-CE, T-CE và tham số | Nhật Bảo | ✅ PR #15, #20, #22 |
| 2.4 Vá `stage2.py`, `random_drop` | Phú Cường | ✅ PR #17 |
| 2.5 Khóa danh sách Stage 2 | Phú Cường, Nhật Bảo | 🟨 có bản nháp, chưa ký |
| Stage 2 chính thức | Phú Cường, Nhật Bảo | ⬜ chưa chạy |

**Kết quả B4.5, Nhánh 1:**
- Trọng số tin cậy không giảm trọng số của hồ sơ giả nào. Toàn bộ mức phạt rơi vào người dùng gốc.
- Hướng A bị loại. Kết quả nằm giữa B và C nên luật khóa ghi "Chưa phân định". B và C có cùng danh sách lượt chạy.
- M3 đạt đủ 5 điều kiện giữ lại.

**Vấn đề đã biết:** 36 lượt 2a ở PR #21 chạy trên test trước khi khóa và ghi `git_commit = "unknown"`. Các lượt này chỉ là kết quả thăm dò, phải chạy lại.

---

## 2. Chốt nốt Bước 2 (sáng 24/12)

**Chưa xong đủ 5 dòng này thì không ai chạy test.**

| # | Việc | Người |
|---|---|---|
| 1 | Chọn phương án trong [Biên bản B4.5](DS300_E2_Mau_B45.md#biên-bản-b45--23122026), mục 5. Xác nhận đã duyệt ngưỡng ở PR #19 | **Thiên Bảo** hoặc **Phúc Bảo** |
| 2 | Rà `recsys/experiments/b45_tables.py` với E1b. **Không viết lại Nhánh 1.** Nếu đã có số riêng thì đối chiếu hai bản | **Phúc Bảo** |
| 3 | Đưa M3 vào `main` bằng một PR nhỏ: τ = 5, α = 1, không dò tham số. Không xong trong sáng 24/12 thì bỏ M3 | **Thiên Bảo** |
| 4 | Chạy lượt kiểm 36 cấu hình trên **validation**, từ bản `git clone` | **Phú Cường** |
| 5 | Sửa và ký [bản khóa Stage 2](DS300_Khoa_Stage2.md), ghi commit khóa | **Phú Cường, Nhật Bảo** ký; **An Bình, Phúc Bảo** rà |

---

## 3. Bước 3: chạy Stage 2 và tổng hợp (24–25/12)

**Quy tắc chung:**
1. Mọi lượt chạy từ **đúng commit khóa**, bằng `git clone` rồi `git checkout <commit khóa>`. Thấy `git_commit = "unknown"` thì dừng.
2. Test chạy **một lần**. Chỉ chạy lại lượt bị lỗi, ghi lý do. Không đổi tham số, kiểu hay mức tấn công sau khi thấy số.
3. File `.parquet` không lên Git. Chuyển cho nhau qua kênh riêng của nhóm; không chuyển nội dung review.
4. Trên Colab, chép `results/stage2/` sang Drive sau mỗi lệnh để không mất khi ngắt phiên.

### Phú Cường: 2a, sáu mô hình không phòng thủ
- **Nhánh:** `feat/stage2a-final` · **Hạn chạy:** tối 24/12 · **Hạn bảng:** chiều 25/12
- **Trước khi chạy:** chuyển 36 lượt test cũ cùng `stage2a_summary.json`, `stage2a_tables.md`, `h6_hit_ratio.png` sang `results/stage2_tham_do/`. Không xóa.
- **Chạy 90 lượt** (GPU khoảng 0,7 giờ, CPU khoảng 3,2 giờ, hai máy song song):
  ```bash
  python -m recsys.experiments.stage2 --part 2a --models bpr mf_bce --levels 0 0.05 --seeds 0 1 2 --eval-split test --device cuda
  python -m recsys.experiments.stage2 --part 2a --models popular itemknn als lightfm --levels 0 0.05 --seeds 0 1 2 --eval-split test --device cpu
  ```
- **Gửi ngay cho Nhật Bảo** 15 lượt `mf_bce` để dùng chung M0.
- **Sửa `stage2_report.py`:** thêm `macro_hit@10` làm chỉ số chính, giữ `hit@10` theo người làm chỉ số phụ. Sau đó xuất bảng và hình 2a.
- **Xong khi:** đủ 90 lượt, `summary.json` đều có commit khóa, bảng 2a không thiếu lượt.

### Nhật Bảo: 2b, các biện pháp trên MF-BCE
- **Nhánh:** `feat/stage2b-final` · **Hạn chạy:** tối 24/12 · **Hạn bảng:** chiều 25/12
- **Chạy 117 lượt** (GPU khoảng 2,9 giờ; có M3 là 138 lượt, khoảng 3,4 giờ):
  ```bash
  python -m recsys.experiments.stage2 --part 2b --attacks clean observed bandwagon --seeds 0 1 2 --eval-split test --device cuda
  python -m recsys.experiments.stage2 --part 2a --models mf_bce --attacks observed bandwagon --levels 0.01 0.03 --seeds 0 1 2 --eval-split test --device cuda
  ```
- **Viết phần tổng hợp 2b** trong `recsys/experiments/stage2b_report.py`, có test trên dữ liệu giả. Hiện `stage2_report.py` chỉ làm được 2a. Viết trong lúc chờ máy chạy. Mỗi biện pháp cần:
  - **Chi phí:** NDCG@10 của M0 trừ của biện pháp, trên dữ liệu sạch.
  - **Lợi ích:** mức tăng `macro_hit@10` của M0 trừ mức tăng của biện pháp.
  - So M1 với `random_drop`, và M3 với M2 nếu có M3.
  - Số cặp bị lọc hoặc giảm trọng số.
- **Xong khi:** đủ lượt, dùng chung M0 đúng commit, có bảng theo từng seed và trung bình.

### Phúc Bảo: Nhánh 2 của B4.5 và phân tích thống kê
- **Nhánh:** `feat/B45-mechanism` (Nhánh 2), `feat/stage2-stats` (thống kê) · **Hạn:** Nhánh 2 trưa 24/12, thống kê tối 25/12
- **Nhánh 2:** cài `mechanism_n2` theo E1b mục 8.3, dùng lại hàm trong `b45_tables.py`.
  - Ghi rõ đây là hồ sơ giả **được dựng để làm bật cờ**, chỉ kiểm cơ chế, không phải tấn công thực tế.
  - Dù Nhánh 2 ra A, **không tự thêm M4–M6 vào Stage 2**. Báo trưởng nhóm.
- **Thống kê:** dùng `paired_bootstrap` có sẵn. Tính khoảng tin cậy 95% theo người cho NDCG@10, theo sản phẩm mục tiêu cho `macro_hit@10`. Báo riêng nhóm người 1–2 tương tác, ghi là thăm dò.
- **Hình chính:** chi phí (trục ngang) so với lợi ích (trục dọc) của từng biện pháp.
- **Xong khi:** mỗi so sánh có số người hoặc số mục tiêu, mức chênh và khoảng tin cậy.

### An Bình: kiểm tra chất lượng
- **Nhánh:** `chore/stage2-audit` · **Hạn:** tối 25/12
- Viết script nhỏ đọc mọi `summary.json`, kiểm: đủ số lượt theo bản khóa, cùng commit khóa, đúng thiết bị, đúng tham số, không trùng, không thiếu, `eval_split = test`.
- Chạy lại 4 lượt CPU trên máy khác (`popular`, `itemknn`, sạch và `observed` 5%, seed 0) và so số. Chạy trong bản clone riêng để không ghi đè kết quả của Phú Cường.
- Đối chiếu số trong bảng 2a, 2b với `summary.json`, chọn ngẫu nhiên ít nhất 10 ô.
- **Xong khi:** có `docs/DS300_Kiem_tra_Stage2.md` ghi kết quả từng mục và chỗ lệch.

### Thiên Bảo: duyệt và giữ phiên bản
- Duyệt và merge PR. Từ lúc ký khóa đến khi chạy xong, **không merge thay đổi vào mã huấn luyện, tấn công, đánh giá hay `config.py`**.
- Tối 25/12: chốt bảng và hình được dùng trong báo cáo.

### Điều kiện xong Bước 3
- [ ] Đủ 207 lượt (228 nếu có M3), cùng một commit khóa.
- [ ] Có bảng 2a, bảng 2b, khoảng tin cậy, hình chi phí và lợi ích.
- [ ] Có kết quả Nhánh 2, hoặc ghi rõ là bỏ.
- [ ] Biên bản kiểm tra của An Bình không còn lỗi chặn.
- [ ] `pytest -q` qua.

---

## 4. Bước 4: báo cáo và slide (26/12)

Có thể viết trước Chương 1, 2, 3 trong lúc chờ máy chạy. Phân công dựa trên người đã làm phần đó.

| Chương | Nội dung | Người viết |
|---|---|---|
| 1. Giới thiệu | bối cảnh, bốn câu hỏi nghiên cứu, đóng góp | **Nhật Bảo** (cập nhật bản giữa kỳ) |
| 2. Cơ sở lý thuyết | sáu mô hình, thước đo, bootstrap | **Phú Cường** |
| | tấn công, khử nhiễu, nghiên cứu liên quan | **Nhật Bảo** |
| 3. Dữ liệu và phương pháp | dữ liệu, chia theo thời gian, gán nhãn, bộ gắn cờ, trọng số tin cậy | **An Bình** |
| | thiết kế tấn công, đánh giá, danh sách Stage 2 | **Phú Cường** |
| | R-CE, T-CE, `random_drop`, M3 | **Nhật Bảo** |
| 4. Kết quả | Stage 1 và nhãn tay | **An Bình** |
| | pilot (RQ3), B4.5, khoảng tin cậy | **Phúc Bảo** |
| | 2a: mô hình nào dễ bị đẩy hạng (RQ1, RQ2) | **Phú Cường** |
| | 2b: biện pháp nào giảm được, chi phí bao nhiêu (RQ4) | **Nhật Bảo** |
| 5. Thảo luận, hạn chế, kết luận | tổng hợp từ Chương 4 | **Phúc Bảo** |
| Hình thức | gộp file, đánh số bảng hình, trích dẫn | **An Bình** |
| Duyệt cuối và nộp | | **Thiên Bảo** |

**Lịch ngày 26/12:** trưa nộp bản nháp từng phần, chiều đọc chéo (Phú Cường với Nhật Bảo, An Bình với Phúc Bảo), tối Thiên Bảo duyệt.

**Slide:** mỗi người làm slide cho phần mình viết, theo mẫu slide seminar của nhóm. **Phú Cường** gộp.

### Bắt buộc có trong phần hạn chế
1. Test đã bị mở sớm ngày 22/12 với 36 lượt thăm dò.
2. B4.5 chưa phân định theo ngưỡng khóa trước. Phân tích chi phí trên người gốc là thăm dò.
3. 64/230 nhãn dùng để ước lượng λ (27,83%) thuộc review từ mốc validation trở đi. Cờ `burst` chỉ có 30/100 dòng gán được nhãn.
4. Trọng số tin cậy không chạm tới hồ sơ giả trong mô phỏng, nên không được viết là "phát hiện được tài khoản giả".
5. Chỉ có 3 seed, 20 sản phẩm mục tiêu mỗi seed, một nền tảng. Hồ sơ giả là mô phỏng.
6. Nếu có M3: chưa tách được tác dụng của việc chia lại mức phạt với việc giảm tổng mức phạt.

### Quy tắc viết
- Mọi số lấy từ file kết quả đã chốt, ghi đường dẫn nguồn trong PR. Không dùng số của 36 lượt thăm dò trong bảng chính.
- Đây là nghiên cứu **đo lường**, không viết "đề xuất mô hình mới". Kết quả âm vẫn trình bày đầy đủ.
- Khoảng tin cậy chứa 0 thì viết "chưa thấy khác biệt rõ", không viết "bằng nhau".
- Không đưa nội dung review hay mã người dùng vào báo cáo, slide.

### Điều kiện xong Bước 4
- [ ] Đủ 5 chương, mỗi câu hỏi nghiên cứu có câu trả lời kèm số và khoảng tin cậy.
- [ ] Có đủ các hạn chế ở trên.
- [ ] Số trong báo cáo, slide và file kết quả khớp nhau.
- [ ] Mỗi người trả lời được câu hỏi về phần mình.

---

## 5. Nếu thiếu thời gian, cắt theo thứ tự

1. Nhánh 2 `mechanism_n2`.
2. M3 (bớt 21 lượt).
3. Mức 1% và 3% ở 2b. Khi đó 2b còn 45 lượt, tổng còn 135 lượt (chưa có M3).

Quyết định cắt **trước khi chạy test**. Không cắt: 2a, `random_drop`, 3 seed, khoảng tin cậy, phần hạn chế.

## 6. Báo cáo hằng ngày

Mỗi tối nhắn nhóm 3 dòng: đã xong gì (kèm link PR), đang vướng gì, ngày mai làm gì. Vướng quá 2 giờ thì báo ngay.
