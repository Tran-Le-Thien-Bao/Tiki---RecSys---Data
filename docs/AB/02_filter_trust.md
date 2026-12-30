# Filter và Trust (AB06, RQ3)

> Bản nháp. Phần trả lời RQ3 đã đối chiếu với chương 4 và 5 của báo cáo DS300.

## Phần cho mục 4: hai cách xử lý tương tác bị gắn cờ

Ba cờ `dup_content`, `promo`, `burst` đánh dấu tương tác đáng ngờ; cờ không phải bằng chứng gian lận.

- **M1 (Filter, lọc cứng):** bỏ mọi cặp có ít nhất một cờ.
- **M2 (Trust, giảm trọng số):** giữ cặp, gán trọng số $w=\max(0{,}05,\;1-\min(1,\sum_k\lambda_k f_k))$, với $\lambda$ = 0 (`dup_content`), 0,130 (`promo`), 0,033 (`burst`).
- **Đối chứng Random Drop:** bỏ ngẫu nhiên đúng số cặp mà M1 bỏ.

Vì $\lambda_{\text{dup\_content}}=0$, cặp chỉ có cờ `dup_content` vẫn bị M1 xóa nhưng M2 giữ nguyên trọng số 1. Trên train sạch, M1 bỏ 6.999/278.320 cặp (2,51%) và làm 2.350 người dùng train (1,18%) mất toàn bộ lịch sử. Random Drop bỏ cùng số cặp nhưng làm 3.905–3.942 người (1,97–1,99%) mất hết lịch sử qua ba seed.

## 6.3. Lọc tương tác có làm mất thông tin hữu ích không?

### Bằng chứng từ pilot (thăm dò, validation)

Pilot chỉ lọc `dup_content` ∪ `promo` (**không** lọc `burst`), tính cờ trên toàn kỳ và chưa loại theo lịch sử gốc. Vì vậy, kết quả này không được gộp với Stage 2b.

| Bản dữ liệu | Mô hình | ΔNDCG@10 ×10⁻³ [KTC 95%] | Jaccard@10 |
|---|---|---|---:|
| all_0core | Popular | −0,87 [−1,26; −0,50] | 0,826 |
| all_0core | ItemKNN | −0,82 [−1,51; −0,23] | 0,892 |
| all_0core | ALS | −0,92 [−2,50; 0,58] | 0,342 |
| all_2core | Popular | −0,53 [−1,16; 0,07] | 0,818 |
| all_2core | ItemKNN | −0,45 [−1,47; 0,58] | 0,874 |
| all_2core | ALS | −0,84 [−3,00; 1,36] | 0,451 |

Ở `all_0core`, pilot bỏ 2.234 cặp train và làm 968 người dùng mất toàn bộ lịch sử. Jaccard thấp của ALS gần mức thay đổi khi chỉ đổi seed (0,362), nên không thể quy toàn bộ cho việc lọc.

### Bằng chứng từ Stage 2b (MF-BCE, test, dữ liệu sạch)

Chi phí $C_d$ = NDCG@10 của M0 − NDCG@10 của biện pháp $d$, đơn vị ×10⁻³. Chi phí dương là giảm chất lượng.

**Bảng T-AB2** (nhãn `tab:AB-chiphi`)

| Biện pháp | Toàn bộ (3.329) | 1–2 tương tác (2.208) | Từ 3 tương tác (1.121) |
|---|---|---|---|
| Filter | −0,400 [−1,818; 1,200] | −0,846 [−2,537; 0,873] | 0,479 [−2,247; 3,355] |
| Random Drop | −0,581 [−2,217; 1,131] | −0,267 [−2,147; 1,652] | −1,200 [−4,759; 2,609] |
| Trust | −0,018 [−0,153; 0,120] | 0,038 [−0,144; 0,239] | −0,128 [−0,285; −0,003] |

M0 là mốc so sánh: NDCG@10 sạch trên toàn bộ là 0,0109, 0,00933 ở nhóm 1–2 và 0,01395 ở nhóm từ 3. Nguồn: `results/stage2/stage2b_tables.md`, `stage2b_subgroup.md`.

Khi so trực tiếp, hiệu NDCG@10 (Filter trừ Random Drop) là −0,18 ×10⁻³, KTC [−1,72; 1,35].

### Trả lời RQ3

1. Trên test, chưa phân định được tác động của Filter lên chất lượng sạch: KTC chứa 0 ở toàn bộ và ở cả hai nhóm.
2. Chưa thấy lợi thế của việc chọn cặp theo cờ so với chọn ngẫu nhiên. Điều này không chứng minh hai cách tương đương.
3. Ở nhóm 1–2 tương tác, chưa phân định được tác động của cả ba biện pháp.
4. Ở nhóm từ 3 tương tác, Trust có chi phí âm với KTC nằm dưới 0, nhưng độ lớn rất nhỏ (khoảng 0,13 ×10⁻³).
5. Pilot cho thấy NDCG@10 giảm ở Popular và ItemKNN trên `all_0core`; Stage 2b khác pilot về mô hình, tập cờ và tập đánh giá, nên không thể đối chiếu trực tiếp hai kết quả.

## Giới hạn (đưa vào mục 7)

- Phân tích phân nhóm mang tính thăm dò, không hiệu chỉnh đa so sánh, chưa kiểm định trực tiếp khác biệt giữa hai nhóm.
- Chỉ số trên dữ liệu sạch chỉ đo người warm; người mất toàn bộ lịch sử train vẫn cần được lưu ý khi diễn giải.
- Cờ chưa được xác nhận là gian lận; $\lambda$ được ước lượng từ mẫu nhãn nhỏ, có 64/230 nhãn từ sau mốc validation.
