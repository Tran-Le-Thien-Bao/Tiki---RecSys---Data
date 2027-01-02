# Danh sách khóa trích dẫn BibTeX sử dụng trong phần `TB`

**Chủ trì:** Trần Lê Thiên Bảo (`TB`)  
**Đối chiếu với:** `report_ds300/references.bib` (toàn bộ 19 khóa dưới đây đều **đã có sẵn và đã rà DOI/metadata** trong `report_ds300/references.bib`; Nhật Bảo và Phúc Bảo có thể dùng lại trực tiếp trong `report_acl/references.bib`).

| Khóa BibTeX | Công trình | Dùng ở tệp nào của `docs/TB/` | Nội dung được dẫn chiếu |
|---|---|---|---|
| `hu2008collaborative` | Hu, Koren & Volinsky (2008, ICDM) | `sec4_bai_toan_6_mo_hinh.tex`, `app_B_sau_mo_hinh.tex` | Bài toán phản hồi ngầm và mô hình phân rã ma trận `ALS` (phân biệt $1+\alpha r_{ui}$ gốc với $\alpha w_{ui}$ của `implicit`) |
| `rendle2009bpr` | Rendle et al. (2009, UAI) | `sec4_bai_toan_6_mo_hinh.tex`, `app_B_sau_mo_hinh.tex` | Mô hình học xếp hạng theo cặp `BPR` với lấy mẫu âm |
| `kula2015metadata` | Kula (2015, CBRecSys @ RecSys) | `sec4_bai_toan_6_mo_hinh.tex`, `app_B_sau_mo_hinh.tex` | Kiến trúc mô hình lai cộng tác – thuộc tính sản phẩm `LightFM` |
| `weston2011wsabie` | Weston, Bengio & Usunier (2011, IJCAI) | `sec4_bai_toan_6_mo_hinh.tex`, `app_B_sau_mo_hinh.tex` | Hàm mất mát xếp hạng xấp xỉ `WARP` dùng trong `LightFM` |
| `sarwar2001item` | Sarwar et al. (2001, WWW) | `sec4_bai_toan_6_mo_hinh.tex`, `app_B_sau_mo_hinh.tex` | Lọc cộng tác lân cận theo sản phẩm `ItemKNN` |
| `deshpande2004item` | Deshpande & Karypis (2004, ACM TOIS) | `sec4_bai_toan_6_mo_hinh.tex`, `app_B_sau_mo_hinh.tex` | Khuyến nghị Top-$N$ dựa trên lân cận sản phẩm |
| `ferraridacrema2019progress` | Ferrari Dacrema, Cremonesi & Jannach (2019, RecSys) | `sec4_bai_toan_6_mo_hinh.tex`, `app_B_sau_mo_hinh.tex` | Vai trò chuẩn cơ sở của `Popular` và `ItemKNN` trong đánh giá Top-$K$ |
| `bell2007improved` | Bell & Koren (2007, KDD Cup) | `sec4_giam_nhe_esar.tex`, `app_E_cong_thuc_esar.tex` | Tiền lệ hàm co theo cỡ mẫu dạng $n / (n + \tau)$ dùng cho $g_u$ của `ESAR` |
| `wang2021denoising` | Wang et al. (2021, WSDM) | `sec4_bai_toan_6_mo_hinh.tex`, `sec4_giam_nhe_esar.tex` | Hai đối chứng khử nhiễu hàm mất mát `R-CE` và `T-CE` trên nền `MF-BCE` |
| `meng2020splitting` | Meng et al. (2020, RecSys) | `sec4_bai_toan_6_mo_hinh.tex` | Ảnh hưởng của chiến lược chia tập đến thứ hạng mô hình |
| `ji2023critical` | Ji et al. (2023, ACM TOIS) | `sec4_bai_toan_6_mo_hinh.tex` | Chặn rò rỉ tương tác tương lai bằng chia thời gian toàn cục |
| `gusak2026fivecore` | Gusak & Frolov (2026, RecSys) | `sec4_bai_toan_6_mo_hinh.tex` | Tính không giao hoán giữa lọc $k$-core và chia theo thời gian |
| `lam2004shilling` | Lam & Riedl (2004, WWW) | Bối cảnh đối chiếu ở `TB07` | Tấn công chèn hồ sơ đẩy hạng (`random`, `average`) |
| `burke2015robust` | Burke, O'Mahony & Hurley (2015, RecSys Handbook) | Bối cảnh đối chiếu ở `TB07` | Tấn công `bandwagon` và độ đo `Hit Ratio`, `Prediction Shift` |
| `shrestha2021empirical` | Shrestha, Spezzano & Pera (2021, OHARS @ RecSys) | Bối cảnh đối chiếu ở `TB07` | Đối chiếu hệ quả lọc dữ liệu nghi ngờ trên hệ khuyến nghị |
| `zhang2023robust` | Zhang et al. (2026, ACM CSUR) | Bối cảnh đối chiếu ở `TB05` | Tổng quan hệ khuyến nghị bền vững và tái trọng số |
| `wang2024poisoning` | Wang et al. (2024, arXiv) | Bối cảnh đối chiếu ở `TB05` | Tổng quan tấn công đầu độc và phòng thủ hệ khuyến nghị |
| `lakens2022sample` | Lakens (2022, Collabra: Psychology) | Quy tắc diễn giải KTC chứa `0` ở `TB07` | Không đồng nhất KTC chứa `0` với sự tương đương của hai phương pháp |
| `morris2019using` | Morris, White & Crowther (2019, Stat. Med.) | Giới hạn `3` seed mô phỏng ở `TB07` | Phương pháp luận và giới hạn bất định của nghiên cứu mô phỏng ít lần lặp |
