# TB05 · Động cơ, Hệ thống đối chứng và Công thức ESAR V2 (kèm Phụ lục E)

**Chủ trì:** Trần Lê Thiên Bảo (`TB`) · **Giải quyết:** phần phương pháp của `GV06` (P0)  
**Nguồn đối chiếu trực tiếp:** `recsys/mitigation/esar.py`, `recsys/mitigation/trust.py`, `recsys/mitigation/denoise.py`, `recsys/config.py` (dòng 104–122, 149–151), `docs/ESAR_V2_PROPOSAL.md`, `docs/DS300_E2_Mau_B45.md`, `results/stage2/mf_bce__all_0core__s*__test*esar_m*/summary.json`.

---

## 1. Thế lưỡng nan trên dữ liệu thưa và hệ thống các phương pháp giảm nhẹ trên `MF-BCE`

Trên dữ liệu Tiki, $75{,}7\%$ người dùng chỉ có đúng một tương tác toàn kỳ (trung vị số sản phẩm mỗi người trên tập huấn luyện sạch `all_0core` bằng $1$). Khi triển khai phòng thủ dựa trên cờ quy tắc trên cùng nền mô hình `MF-BCE`, nhóm đối mặt với hai rủi ro đối lập:
1. **Rủi ro xóa trắng lịch sử người dùng thật:** Lọc cứng (`M1`) loại bỏ mọi cặp có ít nhất một cờ kích hoạt ($6.999/278.320$ cặp gốc, làm $2.350$ người dùng huấn luyện mất toàn bộ lịch sử), trong khi tỷ lệ nghi nhiễu theo nhãn thủ công của các cờ khá thấp ($\lambda_{\text{dup}} = 0$, $\lambda_{\text{promo}} = 0{,}130$, $\lambda_{\text{burst}} = 0{,}033$).
2. **Rủi ro bảo vệ nhầm hồ sơ giả ngắn:** Nếu giảm nhẹ mức phạt đồng loạt cho mọi tài khoản ít tương tác như `ESAR V1` (`M3`), hệ thống bảo toàn được tín hiệu của người dùng thật lịch sử ngắn ($n_u \in \{1, 2\}$), nhưng lại đồng thời làm yếu mức phạt trên chính các hồ sơ giả mô phỏng vốn cũng rất ngắn ($n_u = 2$ trên `all_0core`).

Để bóc tách từng cơ chế mà không quy nhầm hiệu ứng, nghiên cứu đặt toàn bộ các phương pháp và đối chứng trên cùng nền kiến trúc `MF-BCE` ($d=64$, $40$ epoch, $4$ mẫu âm/dương):

### Bảng tổng hợp các phương pháp giảm nhẹ và đối chứng trên `MF-BCE`

| Mã | Phương pháp | Quy tắc can thiệp trên tập huấn luyện | Vai trò khoa học cần giải thích | Phạm vi chạy |
|---|---|---|---|---|
| **M0** | Không giảm nhẹ (`none`) | Giữ nguyên mọi cặp tương tác, $w_{ui} = 1$, mất mát BCE chuẩn. | Mốc đối chứng gốc cho cả chất lượng sạch ($\text{NDCG@10}$) và mức đẩy hạng mục tiêu ($L_0$). | `2a`, `2b`, `2m` |
| **M1** | Lọc cứng (`filter`) | Loại bỏ mọi cặp có $\bigvee_k f_{uik} = 1$ (kể cả khi $\lambda_k = 0$); phần còn lại $w_{ui} = 1$. | Đo hiệu quả cắt bỏ hoàn toàn cặp có cờ và chi phí mất lịch sử hữu ích trên dữ liệu thưa. | `2b`, `2m` |
| **—** | Loại ngẫu nhiên (`random_drop`) | Loại ngẫu nhiên đều theo `seed` đúng bằng số cặp $n_{\text{drop}}$ mà `M1` xóa trên cùng điều kiện. | **Đối chứng quy mô cho `M1`:** tách tác động thực của quy tắc gắn cờ khỏi hiệu ứng giảm kích thước mẫu huấn luyện. | `2b` |
| **M2** | Trọng số tin cậy (`trust`) | Giữ mọi cặp; nhân mẫu dương với $w_{ui} = \max(\varepsilon, 1 - s_{ui})$. | Phạt mềm đồng nhất theo điểm nghi ngờ $s_{ui}$, không xét độ dài lịch sử $n_u$. | `2b`, `2m` |
| **M3** | `ESAR V1` (`esar_v1`) | $w_{ui} = \max(\varepsilon, 1 - \alpha s_{ui} g_u)$ với $g_u = n_u / (n_u + \tau)$. | Bảo toàn tín hiệu của người ít lịch sử ($g_u$ nhỏ khi $n_u$ nhỏ), nhưng cũng giảm phạt cả hồ sơ giả ngắn. | `2b`, `2m` |
| **R-CE, T-CE** | Khử nhiễu hàm mất mát | Không đọc cờ quy tắc; `R-CE` nhân trọng số mềm $p_t^\beta$ / $(1-p_t)^\beta$ ($\beta=0{,}5$); `T-CE` cắt dần tối đa $10\%$ mẫu dương có BCE cao nhất. | **Hai đối chứng khử nhiễu tự học từ văn liệu**~\cite{wang2021denoising} ở nhánh chính: kiểm tra giả định “tương tác nhiễu có mất mát cao” có còn đúng với hồ sơ chèn có chủ đích hay không. | `2b` |
| **M4** | `ESAR V2` (`esar_v2`) | Nội suy hệ số điều chỉnh $a_{ui} = c_{ui} + (1 - c_{ui})g_u$ từ độ dài lịch sử $g_u$ và hỗ trợ nhãn $c_{ui}$. | Kết hợp bảo vệ người ít lịch sử với mức độ hỗ trợ từ số lượng nhãn trước validation của quy tắc kích hoạt. | `2m` |
| **M5** | Trust cùng ngân sách (`esar_m5`) | $w_{ui} = \max(\varepsilon, 1 - \beta s_{ui})$ sao cho $\sum(1 - w_{ui}^{\text{M5}}) = \sum(1 - w_{ui}^{\text{M4}})$. | **Đối chứng cường độ:** tách lợi ích phân bổ theo lịch sử/nhãn của `M4` khỏi việc giảm tổng mức phạt so với `M2`. | `2m` |
| **M6** | Nội suy cố định (`esar_m6`) | Thay $c_{ui}$ bằng hằng số $c_0$ khớp cùng tổng ngân sách phạt với `M4` trên từng tập huấn luyện. | **Đối chứng độ phân biệt của $c_{ui}$:** kiểm tra việc thay đổi $c_{ui}$ theo từng quy tắc cờ có tốt hơn dùng một hệ số nội suy cố định $c_0$ hay không. | `2m` |

---

## 2. Công thức cốt lõi của `ESAR V2` (`M4`) theo đúng mã đã khóa

Xét tập huấn luyện trước lọc của điều kiện đang xét (đã gắn ba cột cờ `dup_content`, `promo`, `burst` tính nghiêm ngặt trong cửa sổ thời gian $< t_{\text{val}}$, tuyệt đối không đọc nhãn mô phỏng `is_fake` hay dấu của `user_id`). Với mỗi cặp tương tác dương $(u, i)$:

- **Độ dài lịch sử và hệ số co lịch sử:** Gọi $n_u \ge 1$ là số sản phẩm phân biệt (`nunique(product_id)`) của người dùng $u$ trong tập huấn luyện đang xét. Lấy cảm hứng từ hàm co kích thước mẫu của Bell và Koren~\cite{bell2007improved} và cấu trúc tái trọng số có điều tiết kiểu PAD, hệ số theo độ dài lịch sử được định nghĩa bởi:
  $$g_u = \frac{n_u}{n_u + \tau}, \qquad (\tau > 0).$$
- **Hệ số hỗ trợ số lượng nhãn của từng quy tắc cờ:** Gọi $m_k$ là số nhãn thủ công hợp lệ ($\in \{0, 1\}$) nằm **trước mốc xác thực $t_{\text{val}}$** của quy tắc cờ $k$, và $\kappa > 0$ là hằng số làm trơn số lượng mẫu (số nhãn tại đó mức hỗ trợ đạt $1/2$):
  $$r_k = \frac{m_k}{m_k + \kappa}.$$
- **Mức phạt cơ sở và hệ số hỗ trợ bằng chứng cấp cặp:** Gọi $f_{uik} \in \{0, 1\}$ là chỉ báo cờ $k$ kích hoạt trên cặp $(u, i)$ và $\lambda_k \in [0, 1]$ là tỷ lệ nghi nhiễu theo mẫu nhãn B1 đã khóa của cờ $k$. Điểm nghi ngờ cơ sở dùng chung với `M2 (Trust)` là $s_{ui} = \min\!\left(1,\, \sum_k f_{uik}\lambda_k\right)$. Khi tổng đóng góp phạt dương ($\sum_k f_{uik}\lambda_k > 0$), hệ số hỗ trợ nhãn $c_{ui} \in [0, 1]$ là trung bình có trọng số của các $r_k$ theo phần đóng góp phạt:
  $$c_{ui} = \frac{\sum_k f_{uik}\lambda_k r_k}{\sum_k f_{uik}\lambda_k}.$$
- **Trọng số huấn luyện `ESAR V2` (`M4`):** Với cường độ can thiệp $\alpha \ge 0$ và sàn trọng số $\varepsilon \in (0, 1]$, trọng số mẫu dương đưa vào hàm mất mát BCE có trọng số của `MF-BCE` là:
  $$w_{ui} = \max\!\left(\varepsilon,\ 1 - \alpha s_{ui}\left[c_{ui} + (1 - c_{ui})g_u\right]\right).$$

### Các quy tắc biên và lưu ý khái niệm bắt buộc nêu rõ trong bài
1. **Trường hợp mẫu số bằng $0$:** Nếu $\sum_k f_{uik}\lambda_k = 0$ (cặp không bật cờ nào, hoặc chỉ bật cờ `dup_content` vốn có $\lambda_{\text{dup}} = 0$), mã triển khai đặt $c_{ui} = 0$; khi đó $s_{ui} = 0$ và trọng số trả về đúng $w_{ui} = 1$. Ngoài ra, mã nguồn kiểm tra chặn lỗi (`ValueError`) nếu tồn tại bất kỳ cờ nào có $\lambda_k > 0$ nhưng thiếu nhãn hợp lệ ($m_k \le 0$), không cho phép gán ngầm $r_k = 0$.
2. **Bản chất của $c_{ui}$:** Hệ số $c_{ui}$ chỉ phản ánh **mức độ hỗ trợ về cỡ mẫu nhãn theo quy tắc cờ** (*rule-level label support* trước $t_{\text{val}}$), **không phải** xác suất gian lận đã hiệu chỉnh của từng đánh giá hay từng tài khoản riêng lẻ. Khi quy tắc có nhiều nhãn hợp lệ đứng sau ($c_{ui}$ lớn, như `promo` với $m_{\text{promo}} = 79 \implies r_{\text{promo}} = 79/119 \approx 0{,}6639$), `M4` giữ lại phần lớn mức phạt ngay cả trên hồ sơ ngắn ($n_u = 2$); khi quy tắc có ít nhãn hợp lệ ($c_{ui}$ nhỏ, như `burst` với $m_{\text{burst}} = 21 \implies r_{\text{burst}} = 21/61 \approx 0{,}3443$), `M4` nghiêng nhiều hơn về hệ số bảo vệ lịch sử ngắn $g_u$ của `M3`.
3. **Phân biệt hai ký hiệu $\kappa$:** Hằng số $\kappa = 40$ trong công thức $r_k = m_k / (m_k + \kappa)$ là **tham số thiết kế làm trơn số lượng nhãn của ESAR**, hoàn toàn khác với hệ số đồng thuận gán nhãn chéo **Cohen's Kappa** ($\hat{\kappa}_{\text{Cohen}} = 0{,}626$ đo trên $68$ mẫu chéo ở mục kiểm toán nhãn).

---

## 3. Phụ lục E — Dẫn xuất đại số và đặc tả đầy đủ `ESAR V1`, `V2`, `M5`, `M6`

*(Phần này đặt tại **Phụ lục E** của bài ACL — không tính vào giới hạn 9 trang nội dung chính.)*

### E.1. Quan hệ nội suy đại số giữa `M2`, `M3` và `M4`
Đặt hệ số điều chỉnh $a_{ui} \in [0, 1]$ trong công thức tổng quát $w_{ui} = \max(\varepsilon,\ 1 - \alpha s_{ui} a_{ui})$:
- **M2 (`trust`, khi $\alpha = 1$):** $a_{ui}^{\text{M2}} = 1 \implies w_{\text{raw}}^{\text{M2}} = 1 - \alpha s_{ui}$.
- **M3 (`esar_v1`):** $a_{ui}^{\text{M3}} = g_u = \dfrac{n_u}{n_u + \tau} \implies w_{\text{raw}}^{\text{M3}} = 1 - \alpha s_{ui} g_u$.
- **M4 (`esar_v2`):** $a_{ui}^{\text{M4}} = c_{ui} + (1 - c_{ui})g_u = \dfrac{n_u + c_{ui}\tau}{n_u + \tau}$.

Trước bước chặn sàn $\varepsilon$, trọng số chưa cắt của `M4` chính là tổ hợp lồi tuyến tính giữa `M2` và `M3` theo hệ số hỗ trợ nhãn $c_{ui}$:
$$w_{\text{raw}}^{\text{M4}} = 1 - \alpha s_{ui}\bigl[c_{ui} + (1 - c_{ui})g_u\bigr] = c_{ui}\,w_{\text{raw}}^{\text{M2}} + (1 - c_{ui})\,w_{\text{raw}}^{\text{M3}}.$$
Phép chặn sàn $\max(\varepsilon, \cdot)$ được thực hiện **sau** bước nội suy (`np.clip(..., eps, 1.0)` trong `recsys/mitigation/esar.py`). Với bộ tham số đã khóa ($\alpha = 1$, $\varepsilon = 0{,}05$, $\lambda_{\text{dup}} = 0$, $\lambda_{\text{promo}} = 0{,}130$, $\lambda_{\text{burst}} = 0{,}033$), điểm nghi ngờ tối đa là $s_{\max} = 0{,}163$, nên trọng số nhỏ nhất có thể là $1 - 0{,}163 = 0{,}837 > \varepsilon = 0{,}05$ (không có cặp nào chạm sàn $\varepsilon$). Do $0 \le g_u < 1$ và $0 \le c_{ui} \le 1$, với mọi cặp $(u, i)$ ta luôn có bất đẳng thức thứ tự điểm:
$$w_{ui}^{\text{M2}} \le w_{ui}^{\text{M4}} \le w_{ui}^{\text{M3}} \le 1.$$
Độ nhạy cục bộ của trọng số `M4` theo mức hỗ trợ nhãn trong miền chưa chạm sàn là:
$$\frac{\partial w_{ui}^{\text{M4}}}{\partial c_{ui}} = -\alpha s_{ui}\frac{\tau}{n_u + \tau},$$
cho thấy hiệu ứng điều tiết của $c_{ui}$ mạnh nhất ở các hồ sơ ngắn ($n_u$ nhỏ) và triệt tiêu dần khi $n_u \gg \tau$.

### E.2. Ba mức $c_{ui}$ hữu hiệu và lý do chọn cấu hình chẩn đoán khóa E1c
Theo khóa E1c (`docs/DS300_E2_Mau_B45.md` mục 9), nhóm giữ cố định $\alpha = 1{,}0$, $\tau = 5{,}0$ (điểm giữa $g_5 = 0{,}5$ ngăn cách nhóm lịch sử $\le 5$ và $> 5$), $\kappa = 40{,}0$ cùng số đếm nhãn hợp lệ trước $t_{\text{val}}$ là $m_{\text{dup}} = 66$, $m_{\text{promo}} = 79$, $m_{\text{burst}} = 21$ (không dò siêu tham số trên validation hay test). Lưu ý rằng hiệu hai hệ số hỗ trợ $r_{\text{promo}}(\kappa) - r_{\text{burst}}(\kappa) = \frac{79}{79+\kappa} - \frac{21}{21+\kappa}$ đạt cực đại giải tích tại $\kappa^* = \sqrt{79 \times 21} \approx 40{,}73$; mốc tròn $\kappa = 40$ đạt $99{,}993\%$ biên độ phân tách cực đại này nhằm tạo điều kiện thuận lợi để kiểm định xem sự phân biệt mức hỗ trợ nhãn có mang lại lợi ích hay không. Vì $\lambda_{\text{dup}} = 0$, trên toàn bộ dữ liệu chỉ tồn tại đúng **ba mức $c_{ui}$ hữu hiệu** ở các cặp chịu phạt ($s_{ui} > 0$):

| Tổ hợp cờ có $\lambda_k > 0$ | Điểm nghi ngờ $s_{ui}$ | Công thức $c_{ui}$ | Giá trị chính xác $c_{ui}$ | Trọng số tại $n_u = 2$ ($\text{M2} / \text{M3} / \text{M4}$) |
|---|---:|---|---:|---|
| Chỉ `promo` | `0,130` | $r_{\text{promo}} = \dfrac{79}{79 + 40}$ | $\dfrac{79}{119} \approx 0{,}663866$ | `0,8700` / `0,9629` / `0,9012` |
| Chỉ `burst` | `0,033` | $r_{\text{burst}} = \dfrac{21}{21 + 40}$ | $\dfrac{21}{61} \approx 0{,}344262$ | `0,9670` / `0,9906` / `0,9825` |
| Đồng thời `promo` + `burst` | `0,163` | $\dfrac{0{,}130 \cdot \frac{79}{119} + 0{,}033 \cdot \frac{21}{61}}{0{,}163}$ | $\approx 0{,}599173$ | `0,8370` / `0,9534` / `0,8837` |

### E.3. Công thức hai đối chứng đồng ngân sách phạt `M5` và `M6`
Vì $w_{ui}^{\text{M4}} \ge w_{ui}^{\text{M2}}$, tổng mức giảm trọng số (ngân sách phạt trên mẫu dương) của `M4` luôn nhỏ hơn của `M2` và lớn hơn của `M3`. Để cô lập tác động của **cách phân bổ mức phạt** khỏi tác động của **tổng cường độ can thiệp**, trên từng tập huấn luyện $\mathcal{D}$ của mỗi điều kiện trong nhánh Stage 2m, nhóm tính tổng ngân sách phạt mục tiêu của `M4` ở độ chính xác `float64`:
$$B_4(\mathcal{D}) = \sum_{(u, i) \in \mathcal{D}} \left(1 - w_{ui}^{\text{M4}}\right).$$

1. **Đối chứng `M5` (`esar_m5` — Trust đồng ngân sách, không phân biệt độ dài lịch sử $n_u$):**
   Đặt $w_{ui}^{\text{M5}} = \max(\varepsilon,\ 1 - \beta s_{ui})$ với hệ số thu phóng toàn cục $\beta \ge 0$ sao cho $\sum_{(u,i)\in\mathcal{D}} \min(1 - \varepsilon,\, \beta s_{ui}) = B_4(\mathcal{D})$.
   - Nếu $B_4(\mathcal{D}) = 0$, đặt $\beta = 0$.
   - Khi $B_4(\mathcal{D}) > 0$ và chưa có cặp nào chạm sàn ($\beta \max s_{ui} \le 1 - \varepsilon$, luôn thỏa trong cấu hình đã khóa vì $s_{\max} = 0{,}163$), nghiệm đóng chính xác là:
     $$\beta = \frac{B_4(\mathcal{D})}{\sum_{(u, i) \in \mathcal{D}} s_{ui}}.$$
   - Trong trường hợp tổng quát có cặp chạm sàn $\varepsilon$, vế trái là hàm liên tục đơn điệu tăng theo $\beta$ trên $[0, \alpha]$, được mã nguồn giải bằng phương pháp chia đôi (`_BISECT_STEPS = 200` bước) đạt sai số ngân sách tới hạn máy (`float64`).

2. **Đối chứng `M6` (`esar_m6` — Nội suy theo $g_u$ với hằng số $c_0$ đồng ngân sách, không phân biệt quy tắc cờ):**
   Giữ nguyên thành phần độ dài lịch sử $g_u$ của `M4`, nhưng thay $c_{ui}$ thay đổi theo quy tắc bằng một hằng số duy nhất $c_0 \in [0, 1]$ cho mọi cặp trong $\mathcal{D}$:
   $$w_{ui}^{\text{M6}} = \max\!\left(\varepsilon,\ 1 - \alpha s_{ui}\bigl[c_0 + (1 - c_0)g_u\bigr]\right).$$
   Với `config.ESAR_C0 = None`, hằng số $c_0$ được giải đóng để khớp đúng tổng ngân sách phạt $B_4(\mathcal{D})$ trong miền chưa chạm sàn:
   $$c_0(\mathcal{D}) = \frac{\sum_{(u, i) \in \mathcal{D}} s_{ui}(1 - g_u)c_{ui}}{\sum_{(u, i) \in \mathcal{D}} s_{ui}(1 - g_u)}$$
   (nếu mẫu số bằng $0$ thì trả $c_0 = 0$).

### E.4. Bảng thống kê ngân sách thực tế đã lưu trong `summary.json` của Stage 2m
Dưới đây là thông số khớp ngân sách thực tế trích từ trường `mitigation_stats` trong các tệp `results/stage2/mf_bce__all_0core__s*__test*esar_m*/summary.json` (trùng khớp trên cả $3$ seed $\{0, 1, 2\}$ ở từng mức chèn do số cặp giả bật `promo` và `burst` ở $n_u = 2$ được chia tất định theo chỉ số hồ sơ):

| Điều kiện dữ liệu (`all_0core`) | Tổng cặp huấn luyện $|\mathcal{D}|$ | Ngân sách phạt $B_4(\mathcal{D})$ (`float64`) | Hệ số $\beta$ của `M5` | Sai lệch ngân sách `M5` (`float64`) | Hằng số $c_0$ của `M6` | Sai lệch ngân sách `M6` *(sau ép `float32`)* |
|---|---:|---:|---:|---:|---:|---:|
| Sạch (`clean`) | `278.320` | `167,392325` | `0,686476` | $-2{,}84 \times 10^{-14}$ | `0,462521` | $-2{,}24 \times 10^{-5}$ |
| `mech_random` `1%` | `282.286` | `283,424929` | `0,697606` | `0,0` | `0,524302` | $-3{,}13 \times 10^{-5}$ |
| `mech_random` `3%` | `290.220` | `513,882797` | `0,704670` | `0,0` | `0,559535` | $-1{,}23 \times 10^{-4}$ |
| `mech_random` `5%` | `298.154` | `744,340665` | `0,707398` | $+1{,}14 \times 10^{-13}$ | `0,572179` | $+5{,}41 \times 10^{-5}$ |

*(Ghi chú kỹ thuật: `esar_stats` của `M6` đối chiếu tổng phạt của mảng trọng số sau khi đã ép kiểu `float32` dùng cho PyTorch với `target_budget` ở `float64`, nên ghi nhận sai số làm tròn tích lũy cỡ $10^{-5}\text{--}10^{-4}$ trên gần $3 \times 10^5$ cặp; ở độ chính xác `float64` trong kiểm toán B4.5, $|B_4 - B_6| / B_2 = 0 < 10^{-6}$.)*
