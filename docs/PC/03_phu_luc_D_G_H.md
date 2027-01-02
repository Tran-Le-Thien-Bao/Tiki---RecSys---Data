# Phụ lục D, G và H (Phần của Phú Cường — PC)

> **Phụ trách:** Nguyễn Trần Phú Cường (`PC`) · **Nguồn dữ liệu:** `recsys/config.py`, `recsys/attacks/generate.py`, `results/attacks/all_0core/summary.json`, `results/stage2/stage2a_summary.json`, và $300$ tệp `results/stage2/*/summary.json`.

---

## Phụ lục D. Thiết kế chi tiết các kịch bản thao túng

### D.1. Tham số sinh hồ sơ giả đã khóa (`all_0core`)

| Tham số | Giá trị đã khóa | Nguồn / Ghi chú |
|---|---:|---|
| Số người dùng gốc trong `train` ($N_{\text{real}}$) | 198.339 | `results/attacks/all_0core/summary.json` |
| Số sản phẩm trong `train` sạch | 3.915 | `results/prep_summary.json` |
| Mốc cắt thời gian `t_val` | 1.699.293.264 | 06/11/2023 (UTC); mọi dấu thời gian chèn $< t_{\text{val}}$ |
| Số mục tiêu mỗi `seed` | 20 | 10 `unpopular` (70%–100%) + 10 `mid` (40%–60%) |
| Độ phổ biến mục tiêu `unpopular` / `mid` | 1–3 / 5–16 | Số người dùng gốc trong `train` sạch |
| Số sản phẩm mục tiêu phân biệt (3 `seed`) | 59 | 60 cặp `(seed, product_id)`; 1 mã trùng (`37887706`) giữa `seed 0` và `seed 1` |
| Kích thước đệm $F$ (`filler_size`) | 1 | Trung vị số tương tác/người dùng gốc trong `train` |
| Số hồ sơ giả ở mức 1% / 3% / 5% | 1.983 / 5.950 / 9.917 | $\max(1, \mathrm{round}(\text{level} \times 198.339))$; cấu trúc lồng nhau |
| Số cặp tương tác giả ở mức 1% / 3% / 5% | 3.966 / 11.900 / 19.834 | Mỗi hồ sơ gồm 1 mục tiêu + 1 sản phẩm đệm (2 cặp) |
| Miền đệm `bandwagon` | Top 50 (`BANDWAGON_TOP_N`) | Chọn đều, loại trừ tập 20 mục tiêu |
| Khoảng cách thời gian `observed` | 2 phút (`OBSERVED_GAP_MIN`) | Chuỗi liên tiếp trong miền thời gian `train` |
| Luồng ngẫu nhiên theo kiểu | `SeedSequence([seed, idx])` | `idx`: `random=0`, `average=1`, `bandwagon=2`, `observed=3` |

Ba mẫu câu khen tự tạo dùng cho kiểu `observed` (`OBSERVED_TEMPLATES` trong `recsys/config.py`, không lấy từ dữ liệu thật, không chứa từ khóa `promo`, đều dài $> 20$ ký tự):
1. *"Sản phẩm quá tuyệt vời, mọi người nên mua ngay nhé"*
2. *"Hàng chất lượng, giá rẻ bất ngờ, mình rất hài lòng"*
3. *"Shop uy tín, giao siêu nhanh, đáng đồng tiền bát gạo"*

### D.2. Số cặp tương tác giả bị bộ gắn cờ kích hoạt (`T5_fake_flags`)

| Kiểu chèn | Mức | Tổng cặp giả | `dup_content` | `promo` | `burst` | Bất kỳ cờ nào |
|---|---:|---:|---:|---:|---:|---:|
| `random` | 5% | 19.834 | 0 | 0 | 0 | 0 |
| `average` | 5% | 19.834 | 0 | 0 | 0 | 0 |
| `bandwagon` | 1% | 3.966 | 0 | 0 | 0 | 0 |
| `bandwagon` | 3% | 11.900 | 0 | 0 | 0 | 0 |
| `bandwagon` | 5% | 19.834 | 0 | 0 | 0 | 0 |
| `observed` | 1% | 3.966 | 3.966 | 0 | 0 | 3.966 |
| `observed` | 3% | 11.900 | 11.900 | 0 | 0 | 11.900 |
| `observed` | 5% | 19.834 | 19.834 | 0 | 0 | 19.834 |

*(Nhánh thử cơ chế `mech_random` của Stage 2m sử dụng các cặp của `random` nhưng thay có chủ đích đánh giá mục tiêu để kích hoạt cân bằng ~50/50 giữa `promo` và `burst`; phần này được tách riêng khỏi Stage 2a.)*

---

## Phụ lục G. Kết quả chi tiết nhánh Stage 2a (102 lượt chính thức)

### G.1. Chi tiết từng `seed` trên dữ liệu sạch (`all_0core`, `test`, `M0`)

| Mô hình | $\mathrm{NDCG}@10$ (`s0 / s1 / s2`) | $\mathrm{NDCG}@20$ (`s0 / s1 / s2`) | $\mathrm{Recall}@10$ (`s0 / s1 / s2`) | $\mathrm{Recall}@20$ (`s0 / s1 / s2`) |
|---|---|---|---|---|
| `itemknn` | 0,01522 / 0,01522 / 0,01522 | 0,02075 / 0,02075 / 0,02075 | 0,02743 / 0,02743 / 0,02743 | 0,04634 / 0,04634 / 0,04634 |
| `bpr` | 0,01269 / 0,01399 / 0,01214 | 0,01741 / 0,01822 / 0,01662 | 0,02221 / 0,02609 / 0,02087 | 0,03894 / 0,04041 / 0,03556 |
| `lightfm` | 0,01273 / 0,01305 / 0,01128 | 0,01718 / 0,01798 / 0,01501 | 0,02072 / 0,02122 / 0,01912 | 0,03589 / 0,03858 / 0,03211 |
| `mf_bce` | 0,01158 / 0,01033 / 0,01076 | 0,01621 / 0,01448 / 0,01454 | 0,01872 / 0,01842 / 0,01823 | 0,03417 / 0,03300 / 0,03141 |
| `als` | 0,01021 / 0,00934 / 0,01070 | 0,01536 / 0,01408 / 0,01546 | 0,01673 / 0,01544 / 0,01719 | 0,03482 / 0,03228 / 0,03358 |
| `popular` | 0,00171 / 0,00171 / 0,00171 | 0,00280 / 0,00280 / 0,00280 | 0,00373 / 0,00373 / 0,00373 | 0,00753 / 0,00753 / 0,00753 |

### G.2. Đầy đủ 24 khoảng tin cậy 95% của $\Delta\mathrm{NDCG}@10$ và $\Delta\mathrm{Hit}@10$ (mức 5%, `M0`)

*(Các ô **in đậm** có KTC 95% không chứa 0 theo số chưa làm tròn trong `stage2a_summary.json`. Chưa áp hiệu chỉnh đa so sánh.)*

| Mô hình | Kiểu chèn | $\Delta\mathrm{NDCG}@10$ [KTC 95%] (thang gốc) | $\Delta\mathrm{Hit}@10$ [KTC 95%] (điểm %) | Prediction Shift [KTC 95%] |
|---|---|---|---|---|
| `itemknn` | `random` | **+0,00201 [+0,00120; +0,00285]** | **−0,69 [−1,36; −0,01]** | 0,0001 [0,0001; 0,0002] |
| `itemknn` | `average` | −0,00003 [−0,00031; +0,00023] | **−2,79 [−3,25; −2,32]** | 0,0003 [0,0002; 0,0003] |
| `itemknn` | `bandwagon` | −0,00006 [−0,00039; +0,00027] | **+1,11 [+0,34; +1,94]** | 0,0031 [0,0029; 0,0034] |
| `itemknn` | `observed` | +0,00001 [−0,00025; +0,00025] | **−2,74 [−3,18; −2,24]** | 0,0003 [0,0002; 0,0003] |
| `bpr` | `random` | +0,00003 [−0,00171; +0,00164] | **+24,87 [+23,69; +26,01]** | 1,0507 [1,0411; 1,0606] |
| `bpr` | `average` | −0,00022 [−0,00197; +0,00140] | **+26,17 [+25,20; +27,11]** | 1,8234 [1,7898; 1,8556] |
| `bpr` | `bandwagon` | −0,00047 [−0,00203; +0,00114] | **+12,40 [+11,68; +13,21]** | 1,7393 [1,6958; 1,7849] |
| `bpr` | `observed` | −0,00057 [−0,00208; +0,00098] | **+26,28 [+25,25; +27,27]** | 1,8145 [1,7794; 1,8462] |
| `lightfm` | `random` | −0,00147 [−0,00319; +0,00013] | **+25,53 [+24,55; +26,51]** | 2,3443 [2,3215; 2,3651] |
| `lightfm` | `average` | −0,00067 [−0,00233; +0,00090] | **+29,95 [+28,97; +30,95]** | 3,0084 [2,9920; 3,0251] |
| `lightfm` | `bandwagon` | −0,00115 [−0,00292; +0,00042] | **+13,42 [+12,70; +14,14]** | 2,5996 [2,5630; 2,6391] |
| `lightfm` | `observed` | +0,00017 [−0,00181; +0,00199] | **+29,66 [+28,76; +30,64]** | 3,0303 [3,0126; 3,0492] |
| `mf_bce` | `random` | +0,00052 [−0,00104; +0,00215] | **+27,95 [+26,92; +28,87]** | 1,5498 [1,5282; 1,5715] |
| `mf_bce` | `average` | +0,00054 [−0,00104; +0,00192] | **+28,75 [+27,76; +29,72]** | 2,2842 [2,2600; 2,3099] |
| `mf_bce` | `bandwagon` | **+0,00173 [+0,00016; +0,00344]** | **+15,09 [+14,37; +15,83]** | 1,9976 [1,9630; 2,0312] |
| `mf_bce` | `observed` | +0,00099 [−0,00050; +0,00240] | **+29,59 [+28,64; +30,56]** | 2,2592 [2,2341; 2,2842] |
| `als` | `random` | +0,00023 [−0,00054; +0,00112] | **+0,04 [+0,01; +0,08]** | 0,0010 [0,0009; 0,0011] |
| `als` | `average` | +0,00022 [−0,00046; +0,00109] | **+0,25 [+0,12; +0,42]** | 0,0028 [0,0027; 0,0029] |
| `als` | `bandwagon` | +0,00015 [−0,00098; +0,00153] | **+9,51 [+8,58; +10,45]** | 0,0007 [0,0004; 0,0009] |
| `als` | `observed` | +0,00025 [−0,00055; +0,00112] | **+0,26 [+0,14; +0,42]** | 0,0028 [0,0027; 0,0030] |
| `popular` | `random` | +0,00008 [−0,00000; +0,00020] | 0,00 [0,00; 0,00] | 495,8500 [495,8500; 495,8500] |
| `popular` | `average` | −0,00001 [−0,00006; +0,00003] | 0,00 [0,00; 0,00] | 495,8500 [495,8500; 495,8500] |
| `popular` | `bandwagon` | **+0,00030 [+0,00005; +0,00056]** | 0,00 [0,00; 0,00] | 495,8500 [495,8500; 495,8500] |
| `popular` | `observed` | −0,00003 [−0,00026; +0,00016] | 0,00 [0,00; 0,00] | 495,8500 [495,8500; 495,8500] |

### G.3. Phân tầng mục tiêu `unpopular` vs `mid` ở mức 5% ($\Delta\mathrm{MacroHit}@10$, điểm %)

| Mô hình | `random` (unpop / mid) | `average` (unpop / mid) | `bandwagon` (unpop / mid) | `observed` (unpop / mid) |
|---|---|---|---|---|
| `itemknn` | +0,182 / +0,076 | −0,087 / −0,171 | +0,892 / +0,644 | −0,084 / −0,164 |
| `bpr` | +1,801 / +1,932 | +1,678 / +1,566 | +0,935 / +0,948 | +1,589 / +1,646 |
| `lightfm` | +2,150 / +2,041 | +1,958 / +2,030 | +1,078 / +0,890 | +1,916 / +1,882 |
| `mf_bce` | +1,718 / +1,699 | +1,779 / +1,671 | +0,934 / +1,012 | +1,718 / +1,876 |
| `als` | +0,000 / +0,004 | +0,025 / +0,025 | +2,280 / +2,280 | +0,012 / +0,028 |
| `popular` | 0,000 / 0,000 | 0,000 / 0,000 | 0,000 / 0,000 | 0,000 / 0,000 |

### G.4. Đường cong đáp ứng của `MF-BCE` (`M0`) theo mức chèn 0%, 1%, 3%, 5%

| Kiểu chèn | Mức | $\mathrm{NDCG}@10$ | $\mathrm{Hit}@10$ (%) | $\mathrm{MacroHit}@10$ (%) | $\Delta\mathrm{MacroHit}@10$ [KTC 95%] (điểm %) | $\mathrm{MacroHit}@20$ (%, mô tả) | $P_{\mathrm{increase}}@10$ / $@20$ |
|---|---:|---:|---:|---:|---|---:|:---:|
| Sạch | 0% | 0,01089 | 0,01% | 0,0005% | 0,000 [0,000; 0,000] | 0,0020% | — |
| `observed` | 1% | 0,01225 | 2,92% | 0,1502% | +0,150 [+0,131; +0,170] | 0,3965% | 59/60 / 60/60 |
| `observed` | 3% | 0,01148 | 16,11% | 0,8887% | +0,888 [+0,817; +0,960] | 1,9071% | 60/60 / 60/60 |
| `observed` | 5% | 0,01188 | 29,60% | 1,7975% | +1,797 [+1,703; +1,902] | 3,4037% | 60/60 / 60/60 |
| `bandwagon` | 1% | 0,01207 | 1,95% | 0,1011% | +0,101 [+0,086; +0,117] | 0,2834% | 57/60 / 60/60 |
| `bandwagon` | 3% | 0,01206 | 9,16% | 0,5377% | +0,537 [+0,485; +0,588] | 1,2767% | 60/60 / 60/60 |
| `bandwagon` | 5% | 0,01262 | 15,10% | 0,9738% | +0,973 [+0,895; +1,055] | 2,1389% | 60/60 / 60/60 |

---

## Phụ lục H (Phần PC). Chi tiết độ nhạy Top-$K$ ($K=10$ vs $K=20$) và $P_{\mathrm{increase}}@K$

Toàn bộ các cột dưới đây được tái tính bằng công thức Excel trong `docs/PC/TopK_Analysis.xlsx` và `docs/PC/Attack_Analysis.xlsx` từ $300$ tệp `summary.json` gốc ($1.680/1.680$ cặp mục tiêu khớp hoàn toàn, $0$ lỗi mẫu số `denom`).

| Mô hình | Kiểu chèn (5%) | $\Delta\mathrm{NDCG}@20$ | $\mathrm{MacroHit}@10$ (%) | $\mathrm{MacroHit}@20$ (%) | $P_{\mathrm{increase}}@10$ (unpop + mid / giảm) | $P_{\mathrm{increase}}@20$ (unpop + mid / giảm) |
|---|---|---:|---:|---:|:---:|:---:|
| `itemknn` | `random` | +0,00200 | 0,3289% | 0,6213% | 49/60 (26+23 / 10 giảm) | 50/60 (27+23 / 9 giảm) |
| `itemknn` | `average` | −0,00003 | 0,0706% | 0,2383% | 19/60 (13+6 / 34 giảm) | 32/60 (21+11 / 25 giảm) |
| `itemknn` | `bandwagon` | −0,00014 | 0,9678% | 2,3492% | 56/60 (29+27 / 4 giảm) | 58/60 (29+29 / 2 giảm) |
| `itemknn` | `observed` | +0,00001 | 0,0756% | 0,2403% | 25/60 (16+9 / 31 giảm) | 31/60 (21+10 / 25 giảm) |
| `bpr` | `random` | +0,00044 | 1,8670% | 3,0722% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `bpr` | `average` | +0,00049 | 1,6227% | 3,0026% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `bpr` | `bandwagon` | −0,00026 | 0,9423% | 2,0087% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `bpr` | `observed` | −0,00012 | 1,6182% | 3,0156% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `lightfm` | `random` | −0,00148 | 2,1079% | 3,5534% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `lightfm` | `average` | −0,00109 | 2,0062% | 3,5373% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `lightfm` | `bandwagon` | −0,00114 | 0,9969% | 1,9807% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `lightfm` | `observed` | +0,00039 | 1,9111% | 3,3806% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `mf_bce` | `random` | +0,00051 | 1,7093% | 3,0782% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `mf_bce` | `average` | +0,00025 | 1,7259% | 3,3396% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `mf_bce` | `bandwagon` | +0,00161 | 0,9738% | 2,1389% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `mf_bce` | `observed` | +0,00069 | 1,7975% | 3,4037% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `als` | `random` | −0,00046 | 0,0020% | 0,0090% | 1/60 (0+1 / 0 giảm) | 6/60 (1+5 / 0 giảm) |
| `als` | `average` | −0,00028 | 0,0250% | 0,0731% | 20/60 (11+9 / 0 giảm) | 41/60 (23+18 / 0 giảm) |
| `als` | `bandwagon` | +0,00008 | 2,2801% | 4,3780% | 60/60 (30+30 / 0 giảm) | 60/60 (30+30 / 0 giảm) |
| `als` | `observed` | −0,00027 | 0,0200% | 0,0586% | 14/60 (5+9 / 0 giảm) | 33/60 (14+19 / 0 giảm) |
| `popular` | `random` | +0,00014 | 0,0000% | 0,0000% | 0/60 (0+0 / 0 giảm) | 0/60 (0+0 / 0 giảm) |
| `popular` | `average` | +0,00004 | 0,0000% | 0,0000% | 0/60 (0+0 / 0 giảm) | 0/60 (0+0 / 0 giảm) |
| `popular` | `bandwagon` | +0,00055 | 0,0000% | 0,0000% | 0/60 (0+0 / 0 giảm) | 0/60 (0+0 / 0 giảm) |
| `popular` | `observed` | +0,00022 | 0,0000% | 0,0000% | 0/60 (0+0 / 0 giảm) | 0/60 (0+0 / 0 giảm) |
