# 1. Giới thiệu (NB01)

> **Phụ trách:** Trần Nguyễn Nhật Bảo (`NB`) · **Mục tiêu ACL:** Mục 1 (~0,75 trang).

## Bản nháp nội dung

Các hệ khuyến nghị thương mại điện tử dựa trên phản hồi ngầm (implicit feedback) thường vận hành trên dữ liệu rất thưa và có phân bố điểm sao mất cân đối. Tập dữ liệu Tiki trong nghiên cứu này có 353.035 đánh giá, tương ứng 347.901 cặp người dùng–sản phẩm; 75,7% người dùng chỉ có một tương tác và 88,0% đánh giá ở mức 5 sao. Trên dữ liệu như vậy, các tương tác nhân tạo — từ *đánh giá rác* (quảng bá, lôi kéo liên hệ, sao chép hàng loạt) hay từ hồ sơ giả được chèn có chủ đích (shilling) — có thể làm sai lệch tín hiệu đồng xuất hiện và thay đổi danh sách gợi ý Top-$K$.

Bên cạnh đó, *độ lệch đánh giá*, tức điểm 5 sao chiếm đa số và chỉ quan sát được những người có để lại đánh giá, đặt ra câu hỏi về cách chuyển điểm sao thành phản hồi ngầm. Trong các nghiên cứu gần với bài toán này, \citet{shrestha2021empirical} khảo sát tác động của đánh giá bị gắn cờ trên Yelp và Amazon bằng kiểm định chéo, với nhãn lấy từ bộ lọc nền tảng hoặc từ điểm sao kết hợp tỷ lệ phiếu hữu ích. Cách chia không theo thời gian có thể làm rò rỉ thông tin tương lai \cite{ji2023critical}. Trong phạm vi tài liệu đã khảo sát, nhóm chưa thấy nghiên cứu nào trên dữ liệu thương mại điện tử tiếng Việt đo đồng thời chất lượng gợi ý, khả năng đẩy hạng sản phẩm mục tiêu và sự đánh đổi của các biện pháp giảm nhẹ theo cách chia mốc thời gian toàn cục.

Nghiên cứu đo tác động của tương tác giả lên chất lượng gợi ý và khả năng xuất hiện của sản phẩm mục tiêu, đồng thời phân tích sự đánh đổi khi áp dụng các biện pháp giảm nhẹ. Bài báo trả lời bốn câu hỏi nghiên cứu (RQ) bằng 300 lượt chạy chính thức, theo danh sách cấu hình được khóa trước khi chạy:

- **RQ1:** Chất lượng gợi ý và thứ hạng của sáu mô hình (`Popular`, `ItemKNN`, `ALS`, `BPR`, `MF-BCE`, `LightFM`) thay đổi thế nào khi chèn hồ sơ giả?
- **RQ2:** Sản phẩm mục tiêu xuất hiện trong Top-$K$ nhiều hơn bao nhiêu theo mô hình, kiểu chèn (`random`, `average`, `bandwagon`, `observed`) và độ phổ biến?
- **RQ3:** Lọc tương tác đáng ngờ có làm mất thông tin hữu ích, nhất là với người dùng ít lịch sử, so với loại ngẫu nhiên cùng số cặp hay không?
- **RQ4:** Các biện pháp giảm nhẹ (lọc cứng, giảm trọng số tin cậy và khử nhiễu hàm mất mát R-CE, T-CE) đánh đổi chất lượng sạch và khả năng chống đẩy hạng ra sao? Cơ chế điều chỉnh theo lịch sử và hỗ trợ nhãn ESAR V2 thể hiện thế nào trong nhánh thử cơ chế?

Kết quả chính thức được đo trên 3.329 người dùng *warm* của tập kiểm tra. Nghiên cứu tiền khả thi (pilot) và 36 lượt thăm dò trên tập kiểm tra diễn ra trước khi khóa danh sách nên được tách riêng, không dùng làm kết quả chính thức.

Đóng góp của nghiên cứu mang tính **đo lường thực nghiệm**, gồm: (1) một quy trình đánh giá chia theo mốc thời gian toàn cục, kèm kiểm toán thủ công 300 đánh giá bị gắn cờ; (2) phép đo tác động của bốn kiểu chèn hồ sơ giả lên sáu mô hình; và (3) phép so sánh chi phí và lợi ích của các biện pháp giảm nhẹ trên `MF-BCE`, có đối chứng loại ngẫu nhiên cùng số cặp.

---

## Ghi chú tích hợp vào bài ACL

- **Từ khóa trích dẫn cần có trong BibTeX:** `shrestha2021empirical`, `ji2023critical` (đã có trong `report_ds300/references.bib`).
- **Số liệu kiểm chứng và nguồn truy vết:**
  - Từ `results/prep_summary.json`: `353.035` đánh giá phân biệt, `347.901` cặp tương tác, `227.557` người dùng, `7.360` sản phẩm có đánh giá, mật độ tính trực tiếp $347.901/(227.557 \times 7.360) \approx 0{,}02077\%$, `88,0%` (`310.621/353.035`) đánh giá 5 sao, `3.329` người dùng *warm* trên `test` ở `all_0core`.
  - Tỷ lệ **`75,7%` người dùng có đúng một tương tác** (toàn mẫu trước khi chia tập): **không nằm trong `results/prep_summary.json`**, mà được đếm lại từ dữ liệu thô trong phần EDA của An Bình (`docs/AB/01_du_lieu.md`, Bảng T1) và ghi nhận tại `docs/DO_AN.md` (mục 3.1), `report_ds300/chapters/chuong1.tex`, `chuong3.tex`.
  - Kiểm toán nhãn và rò rỉ thời gian: `300` mẫu chính (`230` hợp lệ / `70` trống thuộc `burst`), `90` mẫu chéo thuộc `300` mẫu chính (`68` cặp đủ hai nhãn, `63` đồng thuận, $\kappa = 0{,}626$, KTC 95% bootstrap $[0{,}235;\; 0{,}892]$; nguồn: `report_ds300/chapters/phu_luc.tex` Phụ lục B1, `docs/DO_AN.md`); `64/230` nhãn hợp lệ (`27,83%`) đăng từ mốc `validation` (`t_val = 1699293264`) trở đi (nguồn: `docs/DS300_E1_Kiem_tra_nhan.md`).
  - Phân rã `300` lượt Stage 2 chính thức (`90` lượt 2a + `138` lượt bổ sung 2b + `72` lượt 2m = `300`; commit khóa `f64702b`): nguồn `docs/DS300_Khoa_Stage2.md` (mục 3) và `results/stage2_audit.md`.
- **Chi tiết đã rút khỏi thân bài, chuyển sang mục thiết lập hoặc phụ lục:**
  - Quy trình: chỉ lọc $k$-core và tính cờ trên cửa sổ huấn luyện (`created_at < t_val`); cố định tập `test` và lịch sử loại trừ gốc.
  - `90` lượt Stage 2a: sáu mô hình, dữ liệu sạch và 4 kiểu chèn ở mức 5%, 3 seed, 20 mục tiêu.
  - `138` lượt bổ sung Stage 2b: `126` lượt cho 6 biện pháp/đối chứng và `12` lượt `M0` ở mức 1%, 3% của `observed`, `bandwagon`; ghép với `9` lượt `M0` dùng chung từ 2a thành bảng `147` lượt.
  - `72` lượt Stage 2m (`ESAR V2`): `63` lượt `mech_random` và `9` lượt sạch `M4–M6`, tách khỏi nhánh chính.
  - 36 lượt thăm dò được cách ly tại `results/stage2_tham_do/`. Phân tích `ALL` so với `POS45` thực hiện trên `validation`; kết quả được báo cáo ở $K \in \{10, 20\}$.
- **Giới hạn cần giữ nguyên:** Không tuyên bố "đề xuất mô hình mới"; không tuyên bố quy trình hoàn toàn không rò rỉ (giữ rõ hạn chế `64/230` nhãn từ mốc `validation` trở đi khi ước lượng $\lambda_k$ toàn kỳ theo E1 và `36` lượt thăm dò mở `test` sớm đã cách ly); nhấn mạnh đây là nghiên cứu đo lường và kiểm chứng thực nghiệm trên tập dữ liệu Tiki.
