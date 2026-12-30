# DS300 — Kế hoạch hoàn thiện báo cáo cuối kỳ theo chuẩn ACL

**Nhóm 12 · Đánh giá độ bền vững của hệ khuyến nghị trước đánh giá rác và độ lệch đánh giá trên dữ liệu Tiki**

> **Lịch chính là phương án A.** Nhóm phân tích kết quả hiện có, không sửa hoặc thêm mã nguồn, không huấn luyện lại. Chốt PDF tiếng Việt cuối ngày 4, bản tiếng Anh cuối ngày 5. Ngày 6 dự phòng nếu còn thời gian.
>
> **Cách làm.** Chọn tên mình bên dưới và bắt đầu ngay từ nguồn trong cột thứ hai. Mỗi người tự làm đến bảng, hình và kết luận. Chỉ ghép bài và phản biện chéo ở cuối. Xem [lịch chung](#lich) và [bảng tiến độ](#tien-do).

| Thành viên | Nguồn dùng ngay | Phần tự hoàn thành đến hết ngày 3 |
|---|---|---|
| [Trần Lê Thiên Bảo](#thien-bao) | Mã mô hình, chương 2–3, B4.5, Stage 2m | Bài toán → 6 mô hình → ESAR V1/V2 → đối chứng cơ chế |
| [Nguyễn Hồ Phúc Bảo](#phuc-bao) | Phụ lục B1, E1, nhãn nội bộ nếu có, báo cáo cũ và template ACL | Kiểm toán nhãn → độ nhạy λ → phụ lục và khung ACL |
| [Huỳnh An Bình](#an-binh) | Thống kê dữ liệu, 144 lượt Stage 1, pilot và bảng phân nhóm | Độ thưa, lệch sao → chọn dữ liệu → Filter/Trust và RQ3 |
| [Nguyễn Trần Phú Cường](#phu-cuong) | 300 JSON Stage 2, bộ sinh hồ sơ, bảng 2a | Kiểu chèn → Top-K và độ đo → RQ1, RQ2 |
| [Trần Nguyễn Nhật Bảo](#nhat-bao) | Tiêu chí gốc, tài liệu tham khảo, D2 và bảng 2b | Đánh giá rác → R-CE/T-CE → chi phí, lợi ích trên MF-BCE (RQ4 gốc) |

## 1. Quy định chung

### 1.1. Yêu cầu nộp bài

- [ ] Dùng template LaTeX ACL do giảng viên cung cấp, bố cục hai cột.
- [ ] Mỗi bản có tối đa **9 trang nội dung chính**, tính cả hình, bảng và phần hạn chế.
- [ ] Tài liệu tham khảo và phụ lục (appendix) không giới hạn số trang.
- [ ] Nộp PDF tiếng Việt bắt buộc. Hoàn thiện PDF tiếng Anh riêng để lấy điểm cộng.
- [ ] Giữ nguyên tên đề tài đã đăng ký. Giải thích ngay trong tóm tắt hai cụm “đánh giá rác” và “độ lệch đánh giá”.

Hạn nộp chính xác chưa được công bố. Ngày 1 là ngày nhóm bắt đầu làm việc. Thiên Bảo cập nhật hạn thực tế ngay khi có thông báo. Nếu chỉ còn 2–3 ngày, áp dụng mục 11.

### 1.2. Phạm vi hai phương án

| Được làm trong **A — lịch chính** | Chỉ thực hiện trong **B — khi được phép sửa code** |
|---|---|
| Đọc tài liệu, mã nguồn, lịch sử giao thức và kết quả đã lưu | Thêm chương trình, notebook hoặc sửa mã đánh giá |
| Dùng Excel, công thức và giao diện Power Query để tổng hợp JSON, vẽ biểu đồ | Huấn luyện bổ sung, xuất danh sách gợi ý và tính thêm chỉ số |
| Rà soát nhãn thủ công trên bản làm việc riêng, tính thống kê mô tả | Chạy lại chẩn đoán trọng số với bộ hệ số khác |
| Biên tập Markdown, viết LaTeX, bổ sung trích dẫn và biên dịch PDF | Thực hiện 18 lượt đối chứng ở mục 10 |

Trong cả hai phương án, giữ nguyên nhãn gốc, dữ liệu huấn luyện, cấu hình và kết quả đã khóa. Phân tích sau phản biện phải có nhãn **bổ sung/hậu nghiệm**. Không điều chỉnh tham số dựa trên kết quả test.

### 1.3. Quy ước để năm người làm song song

- **Cùng điểm xuất phát.** Dùng dữ liệu và báo cáo đã có trên [main tại 1fc8009](https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data/tree/1fc8009). Các số liệu không phụ thuộc vào kết quả mới của thành viên khác. Bốn RQ ở TB01, tiêu chí nhãn trong DO_AN.md và quy ước chỉ số ở PC03 có sẵn để tra cứu.
- **Một người làm trọn một phần.** Mỗi người đọc nguồn, tổng hợp, vẽ hình, tự kiểm và viết 3–5 câu trả lời cho phần mình. Ghi kèm nguồn, điều kiện, mẫu số, đơn vị và giới hạn. Khi một nội dung xuất hiện ở nhiều phần, chỉ chủ trì tạo bảng chính.
- **Làm việc trong tệp riêng.** Dùng thư mục cá nhân mang mã TB, PB, AB, PC hoặc NB. Bàn giao nội dung dạng Markdown hoặc LaTeX độc lập, hình, bảng và danh sách khóa trích dẫn. Đặt nhãn hình, bảng theo mã cá nhân. Không cần khung ACL, workbook hay BibTeX mới của người khác để bắt đầu.
- **Nếu thiếu nguồn nội bộ.** Dùng bảng tổng hợp và phụ lục đã có trên Git. Ghi rõ số nào trích lại, số nào tự kiểm tra. Nếu chưa có ZIP ACL, Phúc Bảo vẫn hoàn tất phần nhãn và phụ lục trước. Không suy đoán dữ liệu còn thiếu.
- **Chỉ đồng bộ khi ghép bài.** Cuối ngày 3 mỗi người gửi phần riêng. Phúc Bảo ghép bản Việt, Thiên Bảo duyệt khoa học và Nhật Bảo kiểm tra trích dẫn. Việc gán mới và phương án B tách khỏi lịch chính.

## 2. Các vấn đề bắt buộc giải quyết

| ID | Câu hỏi hoặc yêu cầu | Chủ trì | Bằng chứng cần bàn giao | Ưu tiên |
|---|---|---|---|---|
| GV01 | Tại sao chọn Top-10? | Phú Cường | Lý do chọn K và đối chiếu @10 với @20 | P0 |
| GV02 | Đánh giá thêm độ đo khác | Phú Cường | Prediction Shift, Kendall’s τ, tỷ lệ mục tiêu tăng tỷ lệ trúng | P0 |
| GV03 | Mô hình làm gì, giải quyết gì? | Thiên Bảo | Đầu vào, đầu ra, vai trò sáu mô hình và ví dụ | P0 |
| GV04 | Vì sao độ đồng thuận gán nhãn chưa cao? | Phúc Bảo | Ma trận 2 × 2, Kappa, đồng thuận theo lớp và số nhãn thiếu | P0 |
| GV05 | Làm sao bảo đảm chất lượng nhãn? | Phúc Bảo | Kiểm toán 90 mẫu chéo, lý do thiếu nhãn, phân tích λ | P0 |
| GV06 | ESAR V2 có được đề cập không? | Thiên Bảo | Công thức, động cơ, đối chứng và kết quả B4.5, 2m | P0 |
| GV07 | Vì sao dữ liệu thưa? | An Bình | Mật độ, phân bố tương tác, biểu đồ và giới hạn quan sát | P0 |
| GV08 | Tại sao xử lý dữ liệu theo cách hiện tại? | An Bình | Chia theo thời gian, phản hồi ngầm và lựa chọn 0-core | P0 |
| GV09 | “Độ lệch đánh giá” nghĩa là gì? | An Bình | Định nghĩa, phân bố sao, so sánh ALL và POS45 | P0 |
| GV10 | Đánh giá rác là gì? | Nhật Bảo | Tiêu chí gán nhãn và ví dụ dễ nhầm | P0 |
| GV11 | Viết lại theo định dạng ACL | Phúc Bảo | PDF tiếng Việt hợp lệ | P0 |
| GV12 | Bản tiếng Anh | Cả nhóm | PDF khớp số liệu với bản tiếng Việt | P1 |

**P0** phải hoàn thành trước khi nộp. **P1** thực hiện sau khi đã bảo đảm bản tiếng Việt. Mỗi câu GV01–GV10 cần có câu trả lời trong thân bài và chỉ dẫn tới bảng, hình hoặc phụ lục liên quan.

## 3. Tài nguyên hiện có

Các liên kết dưới đây mở từ thư mục `docs/`. Các đường dẫn trong đoạn mã tính từ thư mục gốc của repository.

| Tài nguyên | Dùng để làm gì |
|---|---|
| [Báo cáo DS300](../report_ds300/main.tex) · [Các chương](../report_ds300/chapters/) · [Hình cũ](../report_ds300/figures/) | Tra cứu lập luận, bảng và hình đã có |
| [Tài liệu tham khảo](../report_ds300/references.bib) | Kiểm tra nguồn trước khi chuyển sang ACL |
| [Thống kê dữ liệu](../results/prep_summary.json) | Quy mô, phân bố sao, mốc thời gian, mật độ và warm/cold |
| [Stage 1](../results/stage1/stage1_summary.json) | 144 lượt validation, tiêu chí chọn biến thể và bảng hiệu năng |
| [Giao thức đã khóa](DS300_Khoa_Stage2.md) · [Kiểm toán](../results/stage2_audit.md) | Kiểm tra phạm vi 300 lượt chính thức |
| [Cách tra cứu Stage 2](../results/stage2/README.md) · [Thư mục kết quả](../results/stage2/) | Kiểm tra trường JSON, đơn vị và nguồn @20 |
| [Bảng 2a](../results/stage2/stage2a_tables.md) · [JSON 2a](../results/stage2/stage2a_summary.json) | RQ1, RQ2, Prediction Shift và Kendall’s τ |
| [Bảng 2b](../results/stage2/stage2b_tables.md) · [Nhóm lịch sử](../results/stage2/stage2b_subgroup.md) | Chi phí, lợi ích và nhóm người dùng ít tương tác |
| [Bảng 2m](../results/stage2/stage2m_tables.md) · [B4.5 gốc](../results/b45/all_0core/b45_tables.md) · [B4.5 cơ chế](../results/b45/all_0core/b45_mechanism.md) | Đối chiếu trọng số trước huấn luyện với thứ hạng sau huấn luyện |
| [Đề xuất ESAR V2](ESAR_V2_PROPOSAL.md) · [Phương pháp đã dùng](../report_ds300/chapters/chuong3.tex) | Tra cứu động cơ và kiểm tra thông số thực tế |
| [Hướng dẫn gán nhãn](DO_AN.md) · [Kiểm toán thời gian E1](DS300_E1_Kiem_tra_nhan.md) · [Phụ lục B1](../report_ds300/chapters/phu_luc.tex) | Tiêu chí gán nhãn, ma trận đồng thuận và các giới hạn |

**Dữ liệu nội bộ.** Hai tệp `data/labels/mau_gan_nhan.csv` và `data/labels/mau_gan_nhan_cheo.csv` chứa nội dung đánh giá thật. Chỉ người thực hiện kiểm toán sử dụng trong phạm vi nhóm. Không đưa tệp nhãn, nội dung gốc, định danh cá nhân hoặc ảnh chụp các dòng dữ liệu lên GitHub, Overleaf hay báo cáo. Dùng ví dụ tự tạo và bảng tổng hợp khi trình bày.

## 4. Phân công chi tiết từng thành viên

<a id="thien-bao"></a>

### 4.1. Trần Lê Thiên Bảo — Sáu mô hình, ESAR và kiểm tra khoa học

**GV03, GV06 · Thư mục TB.** Dùng ngay chương 2–3, [mã sáu mô hình](../recsys/models/), [ESAR](../recsys/mitigation/esar.py), B4.5 và 2m. Tự đối chiếu cả công thức và kết quả trên cùng bộ thông số.

#### TB01 — Thống nhất mục tiêu và câu hỏi nghiên cứu

Đặt trọng tâm vào ba việc: đo chất lượng gợi ý, đo khả năng đẩy hạng sản phẩm và đánh giá chi phí giảm nhẹ trên dữ liệu thưa. Giữ bốn câu hỏi nghiên cứu (RQ) đã khóa.

| RQ | Câu hỏi cần trả lời |
|---|---|
| RQ1 | Chất lượng gợi ý và thứ hạng của sáu mô hình thay đổi thế nào khi chèn hồ sơ giả? |
| RQ2 | Sản phẩm mục tiêu xuất hiện trong Top-K nhiều hơn bao nhiêu theo mô hình, kiểu chèn và độ phổ biến? |
| RQ3 | Lọc tương tác đáng ngờ có làm mất thông tin hữu ích, nhất là với người dùng ít lịch sử, so với loại ngẫu nhiên cùng số cặp hay không? |
| RQ4 | Các biện pháp giảm nhẹ đánh đổi chất lượng sạch và khả năng chống đẩy hạng ra sao? ESAR V2 thể hiện thế nào trong nhánh thử cơ chế? |

- [ ] Ghi rõ phân tích ngưỡng sao là phân tích bổ sung sau phản biện. Giữ riêng với bốn RQ đã khóa.

#### TB02 — Phát biểu bài toán

- [ ] Nêu đầu vào là lịch sử đánh giá được gộp theo người dùng – sản phẩm. Trong ALL, đánh giá ở bất kỳ mức sao nào đánh dấu một tương tác đã quan sát, kể cả khi người dùng chấm thấp.
- [ ] Giải thích cách mô hình chấm điểm, loại lịch sử train gốc và xếp hạng sản phẩm còn lại. Đầu ra là danh sách tối đa K sản phẩm cho mỗi người dùng.
- [ ] Phân biệt xếp hạng dựa trên phản hồi ngầm với dự đoán số sao và nhận diện gian lận.
- [ ] Dùng ví dụ tự tạo xuyên suốt. A từng đánh giá hai cuốn sách. Sau khi chèn hồ sơ cùng tương tác với P, P có thể vào Top-10 của A. So sánh vị trí P và chất lượng danh sách trước, sau chèn và khi có giảm nhẹ.

#### TB03 — Giải thích sáu mô hình

| Mô hình | Cơ chế | Vai trò trong nghiên cứu |
|---|---|---|
| Popular | Xếp theo độ phổ biến | Mốc so sánh không cá nhân hóa |
| ItemKNN | Tìm sản phẩm có lịch sử tương tác tương đồng | Đo ảnh hưởng của cấu trúc đồng xuất hiện |
| ALS | Phân rã ma trận với độ tin cậy của phản hồi ngầm | Khảo sát biểu diễn ẩn người dùng và sản phẩm |
| BPR | Học ưu tiên theo cặp sản phẩm | Đánh giá mô hình tối ưu thứ hạng theo cặp |
| MF-BCE | Phân rã ma trận và hàm mất mát BCE | Mô hình nền để kiểm tra giảm nhẹ |
| LightFM | Kết hợp tương tác và đặc trưng sản phẩm | Khảo sát mô hình lai trên dữ liệu thưa |

Mỗi mô hình cần nêu dữ liệu nhận vào, tín hiệu học được, cách tạo gợi ý và lý do đưa vào so sánh. Giữ diễn giải trực quan trong thân bài, đưa dẫn xuất dài và siêu tham số xuống phụ lục.

#### TB04 — Vẽ sơ đồ tổng quan

```text
Đánh giá Tiki → Làm sạch → Gộp cặp người dùng – sản phẩm
                                  ↓
                   Chia dữ liệu theo thời gian
                        ↙                  ↘
                 Train gốc          Train có hồ sơ chèn
                        ↘                  ↙
             So sánh có và không có giảm nhẹ trên MF-BCE
             So sánh sáu mô hình ở nhánh đánh giá chung
                                  ↓
                Xếp hạng sản phẩm ngoài lịch sử train
                                  ↓
              Chất lượng gợi ý và mức đẩy hạng mục tiêu
```

- [ ] Thể hiện ranh giới giữa train và đánh giá, người dùng thật và hồ sơ mô phỏng, cờ nghi ngờ và nguồn giả đã biết.
- [ ] Phân biệt nhánh so sánh sáu mô hình với nhánh giảm nhẹ trên MF-BCE. Chỉ rõ cả điều kiện sạch lẫn có chèn.

#### TB05 — Giải thích động cơ và công thức ESAR V2

| Mã | Phương pháp | Điều cần giải thích |
|---|---|---|
| M0 | Không giảm nhẹ | Mốc đối chứng |
| M1 | Filter | Loại cặp có cờ có thể làm mất lịch sử hữu ích |
| M2 | Trust | Giảm trọng số theo mức nghi ngờ |
| M3 | ESAR V1 | Bảo toàn tín hiệu của người ít lịch sử nhưng có thể giảm phạt cả hồ sơ giả ngắn |
| M4 | ESAR V2 | Kết hợp lịch sử người dùng với mức hỗ trợ từ số lượng nhãn |
| M5, M6 | Đối chứng cùng ngân sách phạt | Tách ảnh hưởng của cách phân bổ trọng số |

- [ ] Giải thích vai trò của đối chứng loại ngẫu nhiên cùng số cặp và hai phương pháp khử nhiễu hàm mất mát R-CE, T-CE trong nhánh gốc.
- [ ] Dẫn công thức cốt lõi của M4. Dùng ký hiệu nhất quán với mã đã khóa.

$$
g_u=\frac{n_u}{n_u+\tau},\qquad r_k=\frac{m_k}{m_k+\kappa}
$$

$$
c_{ui}=\frac{\sum_k f_{uik}\lambda_k r_k}{\sum_k f_{uik}\lambda_k}
$$

$$
w_{ui}=\max\left(\varepsilon,\ 1-\alpha s_{ui}
\left[c_{ui}+(1-c_{ui})g_u\right]\right)
$$

$n_u$ là số tương tác của người dùng, $s_{ui}$ là mức nghi ngờ, $f_{uik}$ cho biết cờ $k$ có kích hoạt, $m_k$ là số nhãn hỗ trợ trước validation và $w_{ui}$ là trọng số huấn luyện. Nếu mẫu số của $c_{ui}$ bằng 0, đặt $c_{ui}=0$, $s_{ui}=0$ và $w_{ui}=1$. Hệ số $c_{ui}$ phản ánh hỗ trợ nhãn, không phải xác suất gian lận. Phân biệt tham số $\kappa$ của ESAR với Cohen’s Kappa.

#### TB06 — Vẽ đường trọng số bằng Excel

| Tham số | Giá trị đã khóa |
|---|---:|
| α | 1 |
| τ | 5 |
| κ | 40 |
| m_promo | 79 |
| m_burst | 21 |
| ε | 0,05 |

- [ ] Lập bảng $n_u$ lần lượt bằng 1, 2, 3, 5, 10, 20, 50, 100.
- [ ] Minh họa một cờ `promo` với $s=0{,}13$ và $c=79/119$. Với α = 1, tính Trust bằng $1-s$, ESAR V1 bằng $1-sg_u$ và ESAR V2 theo TB05. Giữ cùng mức nghi ngờ cho ba đường.
- [ ] Nếu đủ chỗ, thêm ví dụ riêng cho `burst` với $s=0{,}033$ và $c=21/61$. Chú thích đây là đường tính từ công thức, không phải hiệu năng sau huấn luyện.

#### TB07 — Trình bày kết quả ESAR V2

| Giai đoạn | Bằng chứng hiện có |
|---|---|
| B4.5 trước huấn luyện | 12/12 ô chẩn đoán nhánh cơ chế đạt hướng A, cho thấy khác biệt phân bổ trọng số |
| Stage 2m sau huấn luyện | M4 không đạt tiêu chí vượt trội ở bất kỳ đối sánh nào trong 9 đối sánh với M3, M5 và M6 |

- [ ] Giải thích vì sao `dup_content` có thể kích hoạt nhưng λ bằng 0. Nêu hệ quả khi các hồ sơ giả ở kịch bản gốc đều có mức nghi ngờ bằng 0 đối với M2 và M3.
- [ ] Giải thích lý do dùng nhánh `mech_random` để kiểm tra cơ chế khi có tín hiệu cờ. Tách 12 ô chẩn đoán trước huấn luyện khỏi 9 đối sánh sau huấn luyện.
- [ ] Thảo luận vì sao thay đổi trọng số chưa cho thấy lợi thế xếp hạng rõ ràng. Không suy rộng từ một kịch bản thử cơ chế ra toàn bộ hành vi thao túng.

**Bàn giao ngày 3.** H1, H3, T3, T6b, `ESAR_Illustration.xlsx`, các mục mô hình và ESAR, kết quả 6.5, phụ lục B và E. Đối chiếu M4 với M3, M5 và M6 trực tiếp từ bảng 2m, dùng chi phí và lợi ích của nhánh này.

#### TB08 — Duyệt bài khi tích hợp (ngày 4)

- [ ] Tạo `Evidence_Mapping.xlsx`. Mỗi dòng ghi mã bằng chứng, nội dung, giá trị chưa làm tròn, đơn vị, trường dữ liệu hoặc bảng nguồn, vị trí trong bài và người kiểm tra.
- [ ] Đối chiếu ít nhất bốn mốc sau trước khi duyệt toàn bộ số liệu.

| ID | Nội dung | Giá trị kiểm tra | Nguồn | Vị trí bài |
|---|---|---:|---|---|
| E01 | Đánh giá phân biệt | 353.035 | `prep_summary` | Mục 3 |
| E02 | Cohen’s Kappa | 0,626 | Phụ lục B1 | Mục 4 |
| E03 | Lượt Stage 2 chính thức | 300 | `stage2_audit` | Mục 5 |
| E04 | NDCG@10 sạch của ItemKNN | 0,01522 | Stage 2a | Mục 6 |

- [ ] Soạn Abstract sau khi nhận kết quả cuối. Trong kết luận, nối từng phát hiện với câu hỏi tương ứng và nêu giới hạn khái quát.

- [ ] Lập `DS300_Giai_trinh_phan_bien.md` với câu trả lời ngắn, bằng chứng và số trang cho từng GV01–GV10.

<a id="phuc-bao"></a>

### 4.2. Nguyễn Hồ Phúc Bảo — Độ tin cậy nhãn, thống kê và tích hợp ACL

**GV04, GV05, GV11 · Thư mục PB.** Bắt đầu từ ma trận trong phụ lục B1, kiểm toán E1 và báo cáo cũ. Kiểm tra lại CSV nếu có quyền truy cập. Khi chỉ có số tổng hợp, dùng các bảng gốc và ghi rõ giới hạn kiểm chứng.

#### PB01 — Kiểm toán chất lượng nhãn

| Chỉ tiêu | Giá trị đối chiếu |
|---|---:|
| Mẫu chính | 300 |
| Nhãn hợp lệ / thiếu | 230 / 70 |
| Mẫu chéo | 90 |
| Đủ hai nhãn / thiếu | 68 / 22 |
| Đồng thuận / bất đồng | 63 / 5 |
| Đồng thuận quan sát | 92,65% |
| Đồng thuận kỳ vọng theo phân bố biên | 80,36% |
| Cohen’s Kappa | 0,626 |
| KTC 95% bootstrap của Kappa từ phụ lục gốc | [0,235; 0,892] |

| Người A / Người B | B bình thường | B rác |
|---|---:|---:|
| A bình thường | 58 | 3 |
| A rác | 2 | 5 |

- [ ] Nếu có CSV, ghép nhãn theo `review_id` và `dau_hieu`, chỉ dùng các dòng có đủ hai nhãn hợp lệ để tính đồng thuận. Giữ bảng riêng về nhãn thiếu.
- [ ] Tính đồng thuận dương bằng `2 × 5 / (2 × 5 + 3 + 2) = 66,67%` và đồng thuận âm bằng `2 × 58 / (2 × 58 + 3 + 2) ≈ 95,87%`.
- [ ] Giải thích Kappa hiệu chỉnh phần đồng thuận kỳ vọng. Lớp bình thường chiếm đa số, chỉ 5 trường hợp đồng thuận dương và cả 5 đều thuộc `promo`.
- [ ] Nêu ảnh hưởng của cỡ mẫu nhỏ, KTC rộng và thiếu thông tin. Độ đồng thuận phản ánh tính nhất quán giữa người gán, chưa xác nhận gian lận ngoài thực tế.

#### PB02 — Phân tích 70 trường hợp thiếu nhãn

- [ ] Xác nhận cả 70 trường hợp thiếu ở mẫu chính thuộc `burst` và không có bình luận. Phân biệt với 22/30 trường hợp thiếu ở mẫu chéo của cùng cờ.
- [ ] Giữ trạng thái không đủ thông tin. Báo cáo độ bao phủ của từng cờ và nguy cơ sai lệch nếu nhóm có văn bản khác nhóm thiếu văn bản.

#### PB03 — Phân tích độ nhạy của λ bằng Excel

Có 64/230 nhãn hợp lệ từ mốc validation trở đi. Phân biệt cửa sổ tính cờ trên train với thời điểm của các nhãn dùng để ước lượng λ.

| Cờ | Toàn bộ nhãn hợp lệ | Chỉ nhãn trước validation |
|---|---:|---:|
| `dup_content` | 0/100 = 0,000 | 0/66 = 0,000 |
| `promo` | 13/100 = 0,130 | 10/79 ≈ 0,127 |
| `burst` | 1/30 ≈ 0,033 | 1/21 ≈ 0,048 |

- [ ] So sánh tỷ lệ và KTC Wilson 95% cho mỗi ô. Với $p=x/n$ và $z=1{,}96$, dùng công thức sau cho hai cận.

$$
\frac{p+z^2/(2n)\ \pm\ z\sqrt{p(1-p)/n+z^2/(4n^2)}}{1+z^2/n}
$$

- [ ] Với 100 mẫu `burst`, nếu cả 70 dòng thiếu đều bình thường thì tỷ lệ dương là 1%. Nếu cả 70 dòng đều rác thì tỷ lệ là 71%. Ghi đây là hai biên giả định cực đoan của mẫu, không phải tỷ lệ gian lận trên Tiki.
- [ ] Phân biệt độ nhạy của ước lượng λ với tác động sau huấn luyện. Phương án A chỉ đánh giá phần đầu.

#### PB04 — Giải trình bất đồng và giới hạn của nhãn

- [ ] Lập F06 (ma trận đồng thuận) và F07 (tỷ lệ thiếu theo cờ) từ hai bảng B1. Đối chiếu 5 bất đồng và 22 dòng thiếu theo nhóm. Không suy đoán động cơ cá nhân từ ma trận.
- [ ] Dựa vào hướng dẫn gốc trong DO_AN.md để phân biệt bất đồng thật sự với thiếu thông tin. Không thay nhãn hoặc λ. Ghi rõ vì sao đồng thuận cao vẫn chưa chứng minh gian lận.
- [ ] Nếu có CSV, ghi nhận nội bộ những trường hợp chưa phân định. Nếu không có, trình bày kiểm toán cấp bảng, không ghi đã phân xử.

##### Tùy chọn sau khi đã bàn giao phần chính

Chỉ triển khai đợt gán bổ sung nếu có sẵn mẫu, người gán và thời gian. Không dùng việc hoàn thành đợt này làm điều kiện nghiệm thu lịch chính.

| Nhóm cờ | Số mẫu mới dự kiến |
|---|---:|
| `dup_content` | 20 |
| `promo` | 20 |
| `burst` | 20 |
| **Tổng** | **60** |

1. Thống nhất tiêu chí 0, 1 và không đủ thông tin với Nhật Bảo trước khi gán.
2. Kiểm tra xem có sẵn tập ứng viên đã gắn cờ trước mốc validation (`created_at < 1699293264`) hay không. Loại 300 đánh giá cũ và bản ghi trùng.
3. Nếu đủ điều kiện, chọn ngẫu nhiên 20 đánh giá mỗi cờ bằng Excel. Cố định giá trị ngẫu nhiên, lưu danh sách, ngày và cách chọn nội bộ trước khi bắt đầu. Nếu một đánh giá có nhiều cờ, chỉ chọn một lần.
4. Che cờ, nhãn cũ và kết quả dự đoán trong bản gán. An Bình và Phúc Bảo đánh giá độc lập, ghi lý do khi chưa đủ thông tin.
5. Khóa hai bản gán, tính tỷ lệ bao phủ, ma trận, đồng thuận theo lớp và Kappa trước khi Thiên Bảo phân xử. Nếu Kappa không xác định do phân bố nhãn, ghi lý do.
6. Báo cáo riêng mẫu kiểm tra và mẫu cũ. Không thay hệ số đã dùng để huấn luyện.

**Phương án dự phòng:** Nếu không có tập ứng viên phù hợp hoặc không đủ 20 mẫu mỗi cờ bằng công cụ cho phép, rà soát lại 90 mẫu chéo cũ, ưu tiên 5 trường hợp bất đồng và 22 trường hợp thiếu. Gọi đúng là rà soát trên mẫu cũ. Không gọi đây là kiểm tra ngoài mẫu.

#### PB05 — Thiết lập template ACL

- [ ] Dùng tệp `Association_for_Computational_Linguistics__ACL__conference.zip` do giảng viên cung cấp trong Downloads. Tạo project riêng, giữ nguyên `report_ds300/`.
- [ ] Dùng `acl_lualatex.tex` làm cơ sở, chọn LuaLaTeX, chế độ final, hiển thị tên nhóm và tác giả. Giữ bố cục hai cột, cỡ chữ và lề theo mẫu.
- [ ] Kiểm tra dấu tiếng Việt, công thức, bảng, hình và BibTeX trên một trang thử. Dùng Overleaf nếu máy chưa có bộ LaTeX.
- [ ] Tạo hai tệp chính, chia phần viết theo ngôn ngữ, dùng chung dữ liệu bảng và tài liệu tham khảo. Chuẩn bị vị trí ghép theo mã TB, PB, AB, PC, NB.

```text
report_acl/
├── main_vi.tex
├── main_en.tex
├── acl.sty
├── acl_natbib.bst
├── references.bib
├── sections/
│   ├── vi/
│   └── en/
├── figures/
├── tables/
└── appendix/
```

**Bàn giao ngày 3.** T2, F06–F07, `Annotation_Audit.xlsx` dạng tổng hợp, mục chất lượng nhãn, phụ lục C, khung ACL biên dịch thử với các phần mẫu và danh sách nguồn KTC đã công bố. **Ngày 4–5** mới ghép phần của cả nhóm, xuất PDF và đóng gói project.

<a id="an-binh"></a>

### 4.3. Huỳnh An Bình — Dữ liệu, Stage 1, Filter và Trust

**GV07–GV09, RQ3 · Thư mục AB.** Dùng trực tiếp prep_summary, kết quả 144 lượt Stage 1, [pilot](../results/pilot/), [mã Filter và Trust](../recsys/mitigation/trust.py) và bảng phân nhóm. Có thể dùng các hình cũ ngay.

#### AB01 — Kiểm tra quy mô và đơn vị quan sát

| Thống kê | Giá trị |
|---|---:|
| Dòng đánh giá ban đầu | 408.160 |
| Đánh giá sau loại trùng theo review_id | 353.035 |
| Người dùng | 227.557 |
| Sản phẩm có đánh giá | 7.360 |
| Cặp người dùng – sản phẩm phân biệt | 347.901 |
| Trung bình số cặp tương tác trên người dùng | 1,53 |
| Người dùng có đúng một tương tác | 75,7% |
| Đánh giá 5 sao | 88,0% |
| Đánh giá không có bình luận | 60,5% |

- [ ] Giải thích sự khác nhau giữa dòng thô, đánh giá phân biệt và cặp tương tác. Nêu cách chọn thời gian và số sao của đánh giá sớm nhất khi gộp cặp.
- [ ] Phân biệt 15.336 sản phẩm phân biệt trong metadata với 7.360 sản phẩm có đánh giá. Dùng đúng mẫu số theo phạm vi từng hình.

#### AB02 — Giải thích độ thưa và cách xử lý

$$
\mathrm{Density}=\frac{347901}{227557\times7360}\approx0{,}02077\%
$$

$$
\mathrm{Sparsity}=1-\mathrm{Density}\approx99{,}97923\%
$$

- [ ] Diễn giải bằng ví dụ khoảng 2 trên 10.000 cặp người dùng – sản phẩm có tương tác được quan sát.
- [ ] Tách bằng chứng quan sát được (lịch sử ngắn, tương tác tập trung) khỏi nguyên nhân có thể có (chỉ thu thập hành vi viết đánh giá, phạm vi danh mục hoặc mức tiếp xúc).
- [ ] Nêu hệ quả của ô trống chưa biết sở thích, khó học biểu diễn và nguy cơ mất toàn bộ lịch sử khi lọc.
- [ ] Giải thích chia theo thời gian trước khi lọc k-core trên train. Khi tăng từ 0-core lên 5-core, số người dùng warm trên test giảm từ 3.329 xuống 338. Liên hệ với tiêu chí chọn ở AB05.

#### AB03 — Chuẩn bị biểu đồ

| Mã làm việc | Hình | Điều cần đọc được |
|---|---|---|
| F01 | Phân bố 1–5 sao | Số lượng và tỷ lệ, nhấn mạnh 5 sao |
| F02 | Phân bố số tương tác mỗi người dùng | Tỷ lệ có đúng một tương tác |
| F03 | Phân bố độ phổ biến sản phẩm | Sự tập trung và phần đuôi dài |
| F04 | Số người dùng warm theo k-core | Đường ALL và POS45, ngưỡng 500 |
| F05 | Warm và cold trên test | Mẫu số và giới hạn khái quát |

- [ ] Tận dụng H1, H2, H3b, H4 của báo cáo cũ nếu hình đọc được ở kích thước ACL. Gộp các hình phù hợp thành nhiều ô theo mục 6.
- [ ] Chỉ vẽ ma trận tương tác từ dữ liệu khi trích được bằng công cụ cho phép. Nếu dùng dữ liệu tự tạo, ghi rõ “minh họa khái niệm”.

#### AB04 — Định nghĩa độ lệch đánh giá

> “Độ lệch đánh giá” trong tên đề tài chủ yếu chỉ sự mất cân đối của phân bố điểm sao quan sát được. Trên Tiki, đánh giá tập trung ở mức 5 sao. Nhóm khảo sát đặc điểm này khi lựa chọn cách chuyển số sao thành tín hiệu tương tác cho hệ khuyến nghị.

| Khái niệm | Bằng chứng và giới hạn |
|---|---|
| Lệch phân bố sao (rating skew) | Đo trực tiếp phân bố 1–5 sao và so sánh ALL với POS45 |
| Thiên lệch chọn mẫu | Người viết đánh giá có thể khác người không viết |
| Thiếu dữ liệu không ngẫu nhiên (MNAR) | Khả năng quan sát tương tác có thể phụ thuộc sở thích và mức tiếp xúc. Đây là giả thuyết cần thảo luận |
| Thiên lệch phổ biến | Mô tả mức tập trung tương tác và so sánh nhóm mục tiêu theo độ phổ biến |
| Thiên lệch đánh giá mô hình | Báo cáo tỷ lệ warm/cold và giới hạn suy rộng từ tập test |

- [ ] Đối chiếu với trường `rating_counts` của `prep_summary.json`. Số lượng 1–5 sao lần lượt là 5.016, 2.376, 5.366, 29.656 và 310.621, tổng 353.035.
- [ ] Nêu rõ sau bước giới hạn sản phẩm, tập test có 12.672 người dùng, trong đó 3.329 warm (26,27%) và 9.343 cold. Kết quả Stage 2 chỉ đo trên nhóm warm.
- [ ] Phân biệt điểm sao cao, thiếu nội dung bình luận và cặp tương tác chưa quan sát. Không suy ra mức gian lận hay mức hài lòng thực tế từ riêng tỷ lệ 5 sao.

#### AB05 — Độ nhạy theo ngưỡng sao từ 144 lượt Stage 1

So sánh `all` (mọi mức sao đều tạo tương tác) với `pos45` (chỉ giữ từ 4 sao) tại cùng mô hình và cùng ngưỡng k-core.

| Biến thể | Người dùng warm trên test | Trung vị nửa độ rộng tương đối của KTC |
|---|---:|---:|
| all_0core | 3.329 | 0,1072 |
| pos45_0core | 3.198 | 0,1153 |
| all_2core | 1.700 | 0,1213 |
| pos45_2core | 1.646 | 0,1205 |
| all_3core | 980 | 0,1427 |
| pos45_3core | 933 | 0,1399 |
| all_5core | 338 | Dưới ngưỡng 500 |
| pos45_5core | 324 | Dưới ngưỡng 500 |

- [ ] Từ `stage1_summary.json`, mở rộng `table` và trích `star`, `k`, `model`, `n_users`, `n_seeds`, `ndcg10`, `ci_lo`, `ci_hi` và `seed_std`.
- [ ] Báo cáo hiệu năng trên **validation** và số người dùng đủ điều kiện trên **test** ở các cột riêng. Đối chiếu quy tắc chọn biến thể với trường `reason`.
- [ ] Giải thích vì sao nhóm chọn `all_0core`. Lọc sao tác động lên cả train, validation và test, nên các cấu hình có thể khác cả dữ liệu huấn luyện lẫn quần thể đánh giá.
- [ ] Chỉ kết luận về độ nhạy theo cách xây dựng dữ liệu. Không quy toàn bộ chênh lệch hiệu năng cho mức độ lệch sao.

#### AB06 — Giải thích lọc cứng, giảm trọng số và tác động lên người dùng ít lịch sử

- [ ] So sánh M1 loại cặp bị gắn cờ với M2 giảm trọng số theo tín hiệu. Giải thích trường hợp cờ có λ = 0 và nguy cơ người dùng mất toàn bộ lịch sử.
- [ ] Dùng pilot RQ3 để mô tả tác động lọc trên dữ liệu gốc. Tách kết quả pilot khỏi đối chứng `random_drop` của Stage 2b do khác giao thức tính cờ và lịch sử loại trừ.
- [ ] Tra trực tiếp bảng 2b sạch và bảng phân nhóm. Chỉ phân tích M0, Filter, Trust, Random Drop trên dữ liệu sạch. Báo chi phí theo nhóm, không suy ra khác biệt giữa nhóm từ riêng hai KTC.

- [ ] Tra [bảng phân nhóm](../results/stage2/stage2b_subgroup.md). Đối chiếu 2.208 người có 1–2 tương tác với 1.121 người có từ 3 tương tác. Tổng phải bằng 3.329.
- [ ] So sánh chi phí NDCG@10 của lọc cứng, loại ngẫu nhiên và các biện pháp có trong bảng. Nêu rõ phân tích phân nhóm mang tính thăm dò.
- [ ] Khi khoảng tin cậy (KTC) chứa 0, ghi “chưa phân định được tác động”. Không kết luận hai phương pháp tương đương.

**Bàn giao ngày 3.** `EDA.xlsx`, `Rating_Sensitivity.xlsx`, F01–F05, H2, T1, phần dữ liệu và lý do chọn 0-core, Filter/Trust, kết quả 6.3 và độ nhạy ngưỡng sao, phụ lục A và F.

<a id="phu-cuong"></a>

### 4.4. Nguyễn Trần Phú Cường — Kịch bản thao túng, Top-K và Stage 2a

**GV01–GV02, RQ1–RQ2 · Thư mục PC.** Dùng trực tiếp 300 tệp JSON, bảng 2a và [bộ sinh hồ sơ](../recsys/attacks/generate.py). Tự tạo cả bảng cấp lượt và bảng cấp mục tiêu.

#### PC01 — Tổng hợp Top-10 và Top-20 bằng Excel

Nguồn `results/stage2/*/summary.json`. Đã xác nhận 300 lượt đều lưu NDCG, Recall, Hit và Macro Hit ở K = 10, 20 cùng các trường `target_score@0` và `target_rank@0`.

1. Trong Excel, chọn **Data → Get Data → From Folder** và trỏ tới `results/stage2/`.
2. Chọn **Transform Data**, lọc cột tên tệp đúng bằng `summary.json` trong các thư mục lượt chạy. Loại tệp tổng hợp, tuning, timing và các lượt thăm dò.
3. Dùng giao diện kết hợp JSON. Mở rộng `config` và `metrics`. Giữ `run_id`, `git_commit`, `n_eval_users`, `model`, `star`, `k`, `seed`, `attack`, `attack_level`, `mitigation` và `eval_split`.
4. Kiểm tra 300 dòng, 300 mã lượt khác nhau, commit bắt đầu bằng `f64702b`, `test`, `all_0core`, 3.329 người dùng mỗi lượt. `config.k` là ngưỡng k-core, K của danh sách lấy từ tên chỉ số.
5. Đặt cột chỉ số ở kiểu số thập phân. Nếu Excel đọc sai dấu chấm trong JSON, dùng **Change Type → Using Locale** với thiết lập nhận dấu chấm thập phân.
6. Tạo PivotTable theo mô hình, biện pháp, kiểu chèn và mức chèn. Kiểm tra seed 0, 1, 2 trong mỗi cấu hình rồi lấy trung bình. Giá trị trống của `attack` biểu thị dữ liệu sạch, của `mitigation` biểu thị không giảm nhẹ.
7. Nhân bản truy vấn thành bảng riêng để mở rộng `per_target_hits`. Kiểm tra 20 dòng mục tiêu mỗi lượt, tổng 6.000 dòng. Không tính trung bình các chỉ số cấp lượt trên bảng đã nhân dòng.

#### PC02 — Giải thích lựa chọn Top-10

- [ ] Giải thích Top-K biểu diễn ngân sách hiển thị giới hạn. K = 10 tập trung vào đầu danh sách và là mức cắt chính đã khóa.
- [ ] Dùng K = 20 kiểm tra độ nhạy. Từ cùng bảng của PC01, nêu thay đổi thứ hạng mô hình và mức xuất hiện của mục tiêu.
- [ ] Trích dẫn tài liệu đã kiểm tra về giao thức đánh giá Top-K. Không khẳng định 10 là tối ưu hay Tiki luôn hiển thị 10 sản phẩm.

#### PC03 — Định nghĩa thước đo và quy ước dấu

| Thước đo | Câu hỏi trả lời |
|---|---|
| NDCG@K | Sản phẩm có tương tác tương lai nằm ở vị trí cao đến đâu? |
| Recall@K | Danh sách tìm lại được bao nhiêu phần tương tác tương lai? |
| Hit@K mục tiêu | Bao nhiêu người dùng nhận ít nhất một sản phẩm mục tiêu? |
| Macro Hit@K | Trung bình mỗi mục tiêu tiếp cận bao nhiêu phần người dùng đủ điều kiện? |
| Prediction Shift | Điểm dự đoán của sản phẩm mục tiêu thay đổi bao nhiêu? |
| Kendall’s τ | Thứ hạng tương đối giữa các mô hình ổn định đến đâu? |
| Chi phí $C_d$ | Biện pháp $d$ làm thay đổi chất lượng sạch bao nhiêu? |
| Lợi ích $B_d$ | Biện pháp $d$ giảm mức đẩy hạng bao nhiêu so với M0? |
| $P_{\mathrm{increase}}@K$ | Bao nhiêu cặp seed và sản phẩm có tỷ lệ trúng tăng? |

- [ ] Giữ NDCG@10 và Macro Hit@10 là hai chỉ số trọng tâm. Với Macro Hit, mẫu số của mỗi mục tiêu loại người dùng đã tương tác với mục tiêu đó trong train gốc.
- [ ] Gọi $C_d$ là NDCG@10 sạch của M0 trừ NDCG@10 sạch của $d$. Gọi $L_d$ là Macro Hit@10 khi chèn trừ khi sạch của cùng biện pháp. Khi đó $B_d=L_0-L_d$. Chi phí dương nghĩa là giảm chất lượng sạch, lợi ích dương nghĩa là giảm mức đẩy hạng.
- [ ] Ghi riêng chỉ số bổ sung hậu nghiệm. Phân biệt Hit mục tiêu với tỷ lệ trúng sản phẩm liên quan trong đánh giá chất lượng.

#### PC04 — Đối chiếu chất lượng sạch

Lọc dữ liệu sạch và không giảm nhẹ. Dùng bảng dưới đây để kiểm tra cách tổng hợp, giữ số chưa làm tròn trong workbook.

| Mô hình | NDCG@10 | NDCG@20 | Recall@10 | Recall@20 |
|---|---:|---:|---:|---:|
| Popular | 0,00171 | 0,00280 | 0,00373 | 0,00753 |
| ItemKNN | 0,01522 | 0,02075 | 0,02743 | 0,04634 |
| ALS | 0,01008 | 0,01497 | 0,01646 | 0,03356 |
| BPR | 0,01294 | 0,01742 | 0,02306 | 0,03830 |
| MF-BCE | 0,01089 | 0,01508 | 0,01846 | 0,03286 |
| LightFM | 0,01235 | 0,01672 | 0,02035 | 0,03553 |

- [ ] Xếp hạng sáu mô hình ở mỗi K. Nêu mô hình đứng đầu và các trường hợp đổi hạng nếu có.
- [ ] Giải thích Recall tăng bao nhiêu khi mở rộng danh sách. So sánh kết luận về chất lượng và khả năng thao túng ở hai mức K.
- [ ] Phân biệt thay đổi giá trị chỉ số khi tăng K với thay đổi do chèn hồ sơ ở cùng K.

#### PC05 — Đo mức độ thao túng

- [ ] Tóm tắt cách chọn sản phẩm mục tiêu, sản phẩm đệm và tỷ lệ chèn ở bốn kịch bản. Dùng riêng nhánh 2a, tách 36 lượt thăm dò khỏi tập chính thức.

- [ ] Lập bảng 6 mô hình × 4 kiểu chèn `random`, `average`, `bandwagon`, `observed` ở mức 5%, không giảm nhẹ.
- [ ] Ghép mỗi lượt chèn với lượt sạch cùng mô hình, seed, biện pháp và tập đánh giá. Tính chênh lệch trước khi lấy trung bình ba seed.
- [ ] Báo cáo chênh lệch NDCG trên thang gốc và chênh lệch tỷ lệ trúng theo điểm phần trăm. Không trộn tỷ lệ phần trăm với mức thay đổi tương đối.

$$
\Delta \mathrm{NDCG}@K=\mathrm{NDCG}_{\text{chèn}}@K-\mathrm{NDCG}_{\text{sạch}}@K
$$

$$
\Delta \mathrm{MacroHit}@K=\mathrm{MacroHit}_{\text{chèn}}@K-\mathrm{MacroHit}_{\text{sạch}}@K
$$

| Mô hình | Điều kiện | Macro Hit@10 | Macro Hit@20 |
|---|---|---:|---:|
| ALS | Sạch | 0,0000% | 0,0000% |
| ALS | Bandwagon 5% | 2,2801% | 4,3780% |
| ItemKNN | Sạch | 0,1998% | 0,3835% |
| ItemKNN | Bandwagon 5% | 0,9678% | 2,3492% |

- [ ] Dùng ít nhất một ví dụ để giải thích vì sao chất lượng chung có thể thay đổi ít trong khi sản phẩm mục tiêu xuất hiện nhiều hơn.

#### PC06 — Bổ sung độ đo mà không sửa code

1. **Prediction Shift.** Tra `T2_prediction_shift` trong JSON 2a. So sánh mức dịch chuyển điểm dự đoán của mục tiêu trước và sau thao túng trong cùng mô hình.
2. **Kendall’s τ.** Tra `T4_kendall_tau`. Đánh giá mức ổn định của thứ hạng sáu mô hình theo NDCG@10 giữa điều kiện sạch và từng kiểu chèn. Ghi đúng K của kết quả đã lưu.
3. **Tỷ lệ mục tiêu tăng tỷ lệ trúng.** Tính mới bằng Excel từ `per_target_hits` để xem mức tăng tập trung ở vài mục tiêu hay diễn ra trên nhiều mục tiêu.

Trong bảng mục tiêu, ghép theo mô hình, biện pháp, seed và `product_id` với lượt sạch tương ứng. Kiểm tra cùng mẫu số `denom`, không trùng khóa và đủ hai phía. Dùng `hit_rate@10` và `hit_rate@20` riêng. Nếu có ghép lỗi, ghi số lượng và nguyên nhân trước khi tổng hợp.

| Seed | Sản phẩm | Mô hình | Kiểu chèn | K | Tỷ lệ sạch | Tỷ lệ khi chèn | Chênh lệch | Có tăng |
|---|---|---|---|---|---:|---:|---:|---:|
| … | … | … | … | … | … | … | Khi chèn − sạch | 1 nếu dương, còn lại 0 |

$$
P_{\mathrm{increase}}@K=
\frac{\text{Số cặp seed và sản phẩm có tỷ lệ trúng tăng}}
{\text{Tổng số cặp seed và sản phẩm ghép hợp lệ}}
$$

Kết quả đối chiếu tại Bandwagon 5%, không giảm nhẹ:

| Mô hình | K = 10 | K = 20 |
|---|---:|---:|
| ALS | 60/60 | 60/60 |
| ItemKNN | 56/60 | 58/60 |

Mẫu số 60 là 20 mục tiêu × 3 seed. Một sản phẩm có thể xuất hiện ở nhiều seed. Không diễn giải đây là 60 sản phẩm phân biệt hoặc 60 quan sát độc lập. Ghi rõ đây là thống kê mô tả hậu nghiệm.

**Bàn giao ngày 3.** `TopK_Analysis.xlsx`, `Attack_Analysis.xlsx`, H4, H5b, T4, T5, kịch bản chèn, giao thức và độ đo, kết quả 6.1–6.2 và độ nhạy K, phụ lục D và bảng 2a. Không cần số liệu 2b hoặc 2m để trả lời RQ1–RQ2.

<a id="nhat-bao"></a>

### 4.5. Trần Nguyễn Nhật Bảo — Đánh giá rác, khử nhiễu và Stage 2b

**GV10, RQ4 nhánh gốc · Thư mục NB.** Dùng DO_AN.md, [mã khử nhiễu](../recsys/mitigation/denoise.py), [biên bản D2](DS300_D2_Chon_tham_so_denoise.md), bảng 2b và thư mục tài liệu tham khảo cũ. Dùng trực tiếp số M0 từ bảng 2b.

#### NB01 — Viết lại phần giới thiệu

- [ ] Mở bài bằng vấn đề của một hệ khuyến nghị sử dụng lịch sử đánh giá thưa và tập trung ở mức sao cao. Giải thích cách tương tác nhân tạo có thể làm thay đổi danh sách.
- [ ] Nêu khoảng trống nghiên cứu, câu hỏi, phạm vi đo lường và đóng góp cụ thể. Dùng bốn RQ đã ghi tại TB01.
- [ ] Dùng đoạn sau làm định hướng, sau đó điều chỉnh theo kết quả cuối.

> Nghiên cứu khảo sát độ bền vững của các hệ khuyến nghị dựa trên phản hồi ngầm trong điều kiện dữ liệu Tiki có phân bố điểm sao mất cân đối và lịch sử người dùng thưa. Nhóm đo tác động của tương tác giả lên chất lượng gợi ý và khả năng xuất hiện của sản phẩm mục tiêu, đồng thời phân tích sự đánh đổi khi áp dụng các phương pháp giảm nhẹ.

#### NB02 — Định nghĩa đánh giá rác và hướng dẫn gán nhãn

> Trong phạm vi nghiên cứu, đánh giá rác là đánh giá có dấu hiệu không phản ánh trải nghiệm hoặc nhận xét thực chất về sản phẩm, chẳng hạn nội dung quảng bá, lôi kéo liên hệ, nội dung không liên quan hoặc văn bản đăng hàng loạt nhằm tạo tương tác nhân tạo.

| Thuật ngữ | Ý nghĩa trong bài |
|---|---|
| Đánh giá đáng ngờ | Bị một hoặc nhiều quy tắc tự động gắn cờ |
| Đánh giá được gán nhãn rác | Người gán phân loại theo tiêu chí nội dung |
| Tương tác giả mô phỏng | Tương tác do chương trình sinh, đã biết nguồn |
| Thao túng hệ khuyến nghị (shilling) | Tạo tương tác có chủ đích nhằm tác động tới thứ hạng |

| Ví dụ tự tạo | Cách xử lý | Lý do |
|---|---|---|
| “Sản phẩm tốt, giao hàng nhanh.” | 0 | Có nhận xét về trải nghiệm |
| “Hàng tốt.” | 0 | Ngắn nhưng có liên quan |
| “Inbox mình để nhận mã giảm giá riêng.” | 1 nếu nội dung chỉ nhằm lôi kéo | Căn cứ vào mục đích thể hiện trong toàn bộ nội dung |
| “Nhận đăng bài kiếm tiền, liên hệ ngay.” | 1 | Lời mời không liên quan sản phẩm |
| 5 sao không bình luận, tiêu đề chung chung | Không đủ thông tin | Thiếu bằng chứng nội dung |
| Nhiều đánh giá trong một giờ | Xem xét từng nội dung | Tần suất riêng lẻ chưa xác định được rác |

- [ ] Giải thích ba cờ và một tình huống nhận diện nhầm cho mỗi cờ. Kiểm tra ngưỡng theo phương pháp đã triển khai.

| Cờ | Điều kiện | Nguy cơ nhận diện nhầm |
|---|---|---|
| `dup_content` | Bình luận chuẩn hóa dài hơn 20 ký tự và xuất hiện ít nhất 5 lần | Câu nhận xét quen thuộc |
| `promo` | Có từ khóa quảng bá trong tiêu đề hoặc nội dung, hoặc có tín hiệu số điện thoại | Người mua nhắc khuyến mãi thật |
| `burst` | Cùng người đánh giá một sản phẩm ít nhất 2 lần hoặc ít nhất 5 sản phẩm phân biệt trong 60 phút | Người mua đánh giá nhiều đơn cùng lúc |

- [ ] Đối chiếu ví dụ với tiêu chí gốc trong DO_AN.md. Không thay đổi tiêu chí đã áp dụng cho nhãn gốc. Không dùng riêng số sao, từ khóa, độ dài hoặc cờ để kết luận gian lận.

#### NB03 — R-CE, T-CE và kết quả giảm nhẹ trên MF-BCE

- [ ] Giải thích R-CE thay đổi trọng số của mẫu và T-CE loại dần một tỷ lệ mẫu dương có mất mát cao. Đối chiếu tham số và cách chọn trên validation với D2. Trình bày giả định khi áp dụng vào tương tác giả.
- [ ] Dùng bảng 2b và [JSON gốc](../results/stage2/stage2b_summary.json) để lập T6a. Đọc trực tiếp các dòng sạch, `observed` và `bandwagon` ở ba mức 1%, 3%, 5%. Giữ riêng từng biện pháp và so với M0 trong cùng bảng.
- [ ] Vẽ H5a, dùng chi phí chất lượng sạch và lợi ích giảm đẩy hạng, đối chiếu dấu theo PC03. So sánh các biện pháp, nhấn mạnh R-CE và T-CE. Không cần bảng phân nhóm của An Bình hay kết quả nhánh 2m của Thiên Bảo.
- [ ] Ghi rõ các KTC chứa 0 và giới hạn diễn giải. Dùng số liệu đã lưu trong 2b, không tự lấy chênh lệch giữa hai cận KTC.

#### NB04 — Rà soát nghiên cứu liên quan

- [ ] Phản hồi ngầm và đánh giá Top-K.
- [ ] Thao túng hệ khuyến nghị và đánh giá rác.
- [ ] Lệch phân bố sao, thiên lệch chọn mẫu và MNAR.
- [ ] Khử nhiễu trong hệ khuyến nghị.
- [ ] Độ đồng thuận giữa người gán nhãn.
- [ ] Rò rỉ thời gian và quy trình chia tập.
- [ ] Đọc lại nguồn trong `references.bib` trước khi sử dụng. Kiểm tra tuyên bố được trích dẫn, tác giả, năm, DOI hoặc đường dẫn học thuật phù hợp. Bổ sung nguồn còn thiếu.

#### NB05 — Điều phối bản tiếng Anh

- [ ] Lập bảng thuật ngữ Việt–Anh từ báo cáo cũ và ký hiệu ở PC03.
- [ ] Mỗi thành viên dịch phần mình phụ trách khi bản Việt đã khóa. Kiểm tra cả caption, nhãn hình và tiêu đề bảng.
- [ ] Đối chiếu Abstract, số liệu, mức độ chắc chắn của kết luận và giới hạn ở hai bản.

**Bàn giao ngày 3.** Giới thiệu, nghiên cứu liên quan, định nghĩa đánh giá rác, phần khử nhiễu, kết quả 6.4, H5a, T6a, `Mitigation_2b.xlsx`, bảng thuật ngữ và `references.bib` đã rà từ nguồn cũ. Đối chiếu trích dẫn phát sinh khi ghép bài.

## 5. Cấu trúc báo cáo ACL

### 5.1. Phân bổ 9 trang và nội dung mỗi phần

| Mục | Nội dung cần có | Trang dự kiến | Phụ trách |
|---|---|---:|---|
| Tiêu đề, tác giả, Abstract | Vấn đề, dữ liệu, phương pháp, phát hiện định lượng, giới hạn | 0,50 | Thiên Bảo |
| 1. Giới thiệu | Động lực, phát biểu vấn đề, RQ và đóng góp | 0,75 | Nhật Bảo |
| 2. Nghiên cứu liên quan | Phản hồi ngầm, thao túng, thiên lệch dữ liệu, giảm nhẹ | 0,75 | Nhật Bảo |
| 3. Dữ liệu | Thu thập, tiền xử lý, điểm sao, độ thưa, độ phổ biến, chia thời gian, k-core | 1,25 | An Bình |
| 4. Phương pháp | Top-K, 6 mô hình, đánh giá rác, gán nhãn, kịch bản chèn, giảm nhẹ và ESAR V2 | 1,75 | Phúc Bảo ghép các phần riêng |
| 5. Thiết lập thực nghiệm | Giao thức, K = 10 và 20, thước đo, đối chứng và thống kê | 1,00 | Phú Cường |
| 6. Kết quả | RQ1–RQ4, nhánh ESAR V2 và phân tích độ nhạy | 2,00 | Theo phân công ở mục 5.2 |
| 7. Thảo luận và hạn chế | Độ tin cậy nhãn, chọn mẫu, thời gian, nhóm warm, kết quả chưa vượt trội | 0,75 | Phúc Bảo, Thiên Bảo |
| 8. Kết luận | Phát hiện, giới hạn và hướng phát triển | 0,25 | Thiên Bảo |
| **Tổng** | | **9,00** | |

Nhắm 8–8,5 trang ở lần biên dịch đầu để còn chỗ điều chỉnh hình và ngắt trang. Abstract tối đa 200 từ. Bỏ bìa đồ án, logo trang trí, lời mở đầu, mục lục và danh mục hình bảng của báo cáo cũ.

### 5.2. Dàn ý phần kết quả

Mỗi mục theo trình tự **câu hỏi → bằng chứng định lượng → giải thích → kết luận**.

1. **6.1. Chất lượng và thứ hạng mô hình.** NDCG, Recall và Kendall’s τ.
2. **6.2. Khả năng đẩy hạng.** Hit, Macro Hit, Prediction Shift và phân tầng mục tiêu.
3. **6.3. Lọc tương tác.** So sánh loại theo cờ với loại ngẫu nhiên, phân nhóm lịch sử.
4. **6.4. Chi phí và lợi ích.** So sánh các biện pháp trên MF-BCE ở các kịch bản gốc.
5. **6.5. ESAR V2.** Đặt chẩn đoán B4.5 cạnh kết quả 2m, nêu phạm vi kiểm chứng.
6. **6.6. Phân tích bổ sung.** Độ nhạy theo K, ngưỡng sao và tỷ lệ mục tiêu có mức trúng tăng.

**Phân chia tệp khi ghép bài.** Mỗi người chỉ gửi phần đã nhận ở mục 4. Phúc Bảo ghép mục 4 theo thứ tự TB (mô hình), NB (định nghĩa), PB (nhãn), PC (kịch bản), AB (Filter/Trust), NB (khử nhiễu), TB (ESAR). Mục 6 ghép lần lượt PC, PC, AB, NB, TB, sau đó hai phần riêng về K của PC và ngưỡng sao của AB. Mỗi người đính kèm giới hạn của phần mình cho mục 7. Thiên Bảo duyệt khoa học.

### 5.3. Phụ lục

| Phụ lục | Nội dung |
|---|---|
| A | Chi tiết dữ liệu và thống kê |
| B | Công thức, siêu tham số sáu mô hình |
| C | Hướng dẫn gán nhãn, ma trận, kiểm toán và KTC |
| D | Thiết kế các kịch bản thao túng |
| E | Công thức ESAR V1, V2, M5, M6 |
| F | 144 lượt Stage 1 và tiêu chí chọn |
| G | Kết quả chi tiết của 300 lượt Stage 2 |
| H | Độ nhạy Top-K, ngưỡng sao và λ |
| I | Bootstrap, phân tích theo seed, lần lượt bỏ một seed (LOSO) hoặc sản phẩm (LOPO) |
| J | Hướng dẫn tái lập và truy vết số liệu |

## 6. Danh sách hình và bảng

| Mã dự kiến | Hình trong bài ACL | Chủ trì |
|---|---|---|
| H1 | Quy trình nghiên cứu tổng thể | Thiên Bảo |
| H2 | Phân bố sao và độ thưa, ghép nhiều ô | An Bình |
| H3 | Đường trọng số Trust, ESAR V1, ESAR V2 | Thiên Bảo |
| H4 | Heatmap mức độ thao túng theo mô hình và kiểu chèn | Phú Cường |
| H5a | Chi phí – lợi ích trên MF-BCE ở nhánh gốc | Nhật Bảo |
| H5b | Độ nhạy của thứ hạng và mức đẩy hạng theo K | Phú Cường |

| Mã dự kiến | Bảng trong bài ACL | Chủ trì |
|---|---|---|
| T1 | Thống kê dữ liệu | An Bình |
| T2 | Kiểm toán nhãn và đồng thuận | Phúc Bảo |
| T3 | Sáu mô hình và vai trò | Thiên Bảo |
| T4 | NDCG, Recall tại K = 10 và 20 | Phú Cường |
| T5 | Tác động thao túng | Phú Cường |
| T6a | Chi phí và lợi ích ở nhánh 2b | Nhật Bảo |
| T6b | Riêng ESAR V2 ở nhánh 2m | Thiên Bảo |

Đây là mã bố trí cho bài mới, có thể khác số hiệu trong báo cáo cũ. Ghi nguồn cũ và mã mới trong bảng truy vết. Mỗi hình cần nhãn trục, đơn vị, chú giải và caption nêu quần thể hoặc điều kiện thí nghiệm. Nếu vượt 9 trang, gộp hình hoặc chuyển chi tiết xuống phụ lục. Giữ câu trả lời chính trong thân bài và giữ cỡ chữ đọc được.

<a id="lich"></a>

## 7. Lịch thực hiện

Ba ngày đầu mỗi hàng ngang là một quy trình độc lập. Không yêu cầu thành viên khác gửi dữ liệu, tạo khung báo cáo hay duyệt trước khi chuyển sang bước kế tiếp.

| Người phụ trách | Ngày 1 · Đọc nguồn và lập bảng | Ngày 2 · Phân tích và vẽ hình | Ngày 3 · Tự kiểm và bàn giao |
|---|---|---|---|
| Thiên Bảo | TB01–03, bài toán và mô hình | TB04–06, sơ đồ và trọng số | TB07, đối chiếu B4.5 với 2m, H1/H3/T3/T6b |
| Phúc Bảo | PB01–02, kiểm toán B1 và nhãn thiếu | PB03–04, E1, λ và ma trận | PB05, khung ACL, phụ lục nhãn và T2 |
| An Bình | AB01–03, EDA và độ thưa | AB04–05, lệch sao và 144 lượt | AB06, tác động lọc và RQ3, H2/T1 |
| Phú Cường | PC01–03, nhập JSON và định nghĩa độ đo | PC04–05, đối chiếu sạch với chèn | PC06, RQ1–RQ2, H4/H5b/T4/T5 |
| Nhật Bảo | NB01–02, định nghĩa và nguồn liên quan | NB03, R-CE/T-CE và 2b | NB04, tài liệu tham khảo, H5a/T6a |

**Tự kiểm cuối ngày 3.** Đọc lại nguồn, đối chiếu mẫu số và đơn vị, ghi câu trả lời chính cùng giới hạn. Mỗi người chuyển thư mục riêng sang 🟦 khi xong. Không cần họp chốt giữa ngày. Nếu thiếu một phần, đánh dấu rõ trong bản nháp và ghép các phần còn lại.

- [ ] **Ngày 4 — tích hợp bản Việt.** Phúc Bảo ghép nội dung, hình, phụ lục và biên dịch. Thiên Bảo duyệt khoa học, điền truy vết và giải trình. Ba thành viên còn lại phản biện theo mục 8 và sửa phần mình.
- [ ] **Ngày 5 — bản Anh.** Mỗi người dịch phần đã khóa của mình. Nhật Bảo điều phối NB05, Phúc Bảo xuất PDF, Thiên Bảo soát số liệu và duyệt.
- [ ] **Ngày 6 nếu còn thời gian.** Xử lý lỗi, kiểm tra tệp cuối và đóng gói.

## 8. Phản biện chéo khi ghép báo cáo

| Tác giả | Người kiểm tra | Nội dung |
|---|---|---|
| Thiên Bảo | Phú Cường | Mô hình, ESAR, phân biệt tín hiệu và xếp hạng |
| Phúc Bảo | An Bình | Nhãn, mẫu số và diễn giải Kappa |
| An Bình | Phúc Bảo | Phạm vi dữ liệu, k-core và nhóm ít lịch sử |
| Phú Cường | Nhật Bảo | Ghép cặp sạch và chèn, chỉ số @10 và @20 |
| Nhật Bảo | Thiên Bảo | Định nghĩa, khử nhiễu và dấu chi phí, lợi ích |

Mỗi người kiểm tra bản đã bàn giao ở cuối ngày 3, ghi nhận xét trực tiếp theo mã việc. Tác giả sửa trong tệp riêng. Phúc Bảo ghép các sửa đổi một lượt trước khi xuất PDF.

Trước khi xác nhận mỗi phần, người kiểm tra trả lời 5 câu hỏi.

1. Phần này giải quyết vấn đề gì của giảng viên?
2. Vì sao nhóm chọn phương pháp đó?
3. Có thể tra cứu số liệu hoặc nguồn ở đâu?
4. Kết quả cho phép kết luận điều gì?
5. Cần nêu giới hạn nào để tránh suy rộng quá mức?

## 9. Những điều chỉnh bắt buộc khi không sửa code

Trong workspace hiện có, mỗi thư mục lượt Stage 2 chứa `summary.json`. Nhóm có số trung bình và kết quả từng mục tiêu, nhưng thiếu danh sách Top-K và tệp kết quả từng người dùng. Vì vậy, cần điều chỉnh phạm vi như sau.

| Nội dung | Làm trong phương án A | Giới hạn cần nói rõ |
|---|---|---|
| Top-K | Phân tích K = 10, 20 | Không công bố @5 |
| Precision, MRR, Coverage | Để hướng mở rộng | Không suy ngược từ Recall trung bình, thứ hạng mục tiêu hoặc JSON tổng hợp |
| Độ đo bổ sung | Prediction Shift, Kendall’s τ, tỷ lệ mục tiêu tăng hit | Ghi rõ chỉ số nào có sẵn và chỉ số nào tính hậu nghiệm |
| Độ lệch sao | Phân tích ALL–POS45 từ Stage 1 | Quần thể đánh giá và train đều thay đổi |
| ESAR V2 | Dùng B4.5 và Stage 2m | Chưa có bằng chứng vượt trội sau huấn luyện |
| Nhãn | Kiểm toán B1 và E1 từ bảng sẵn có. Gán thêm là đợt riêng, không chặn bàn giao | Không xác minh được gian lận thực tế từ đồng thuận |
| Hệ số λ | So sánh hai bộ tỷ lệ, KTC và đồ thị công thức | Không khẳng định đã đo lại ảnh hưởng lên mô hình |
| Thống kê | Trích KTC hiện có đúng chỉ số, đúng K và đúng đơn vị lấy mẫu | Không sao chép KTC @10 sang @20 hoặc dựng KTC theo người dùng từ trung bình ba seed |

Ghi giá trị từng seed và trung bình khi chưa có KTC phù hợp. Không tính gộp 300 lượt như 300 lần lặp của một thí nghiệm. Giữ riêng kết quả pilot, 36 lượt thăm dò và các lượt chính thức.

## 10. Phương án B — Chỉ khi được phép sửa code và chạy bổ sung

**Không để phương án B làm chậm bản tiếng Việt.** Chỉ kích hoạt khi phạm vi được phép đã thay đổi, còn đủ thời gian, và Thiên Bảo đã ghi nhận giao thức bổ sung. Lưu đầu ra riêng dưới `results/supplementary/`.

### 10.1. Ma trận 18 lượt đối chứng

| Mô hình | Cấu hình | Seed | Số lượt |
|---|---|---|---:|
| ItemKNN | ALL | 0, 1, 2 | 3 |
| ItemKNN | POS45 | 0, 1, 2 | 3 |
| ItemKNN | Random Drop | 0, 1, 2 | 3 |
| MF-BCE | ALL | 0, 1, 2 | 3 |
| MF-BCE | POS45 | 0, 1, 2 | 3 |
| MF-BCE | Random Drop | 0, 1, 2 | 3 |
| **Tổng** | | | **18** |

### 10.2. Giao thức đối chứng

- [ ] Giữ nguyên mốc chia thời gian, siêu tham số và ngưỡng 0-core. Đánh giá trên **validation**.
- [ ] ALL dùng 278.320 tương tác train. POS45 giữ 267.862 tương tác từ 4 sao. Random Drop loại ngẫu nhiên không hoàn lại 10.458 cặp từ ALL theo seed, không dựa vào số sao.
- [ ] Dùng cùng người dùng, danh mục ứng viên và tập liên quan để so sánh. Cố định 6.181 người dùng validation đủ điều kiện theo POS45, 3.838 sản phẩm train POS45 và 11.023 tương tác validation liên quan từ 4 sao của quần thể này.
- [ ] Loại lịch sử theo train ALL. Giữ người dùng mất lịch sử sau lọc trong đánh giá và báo số trường hợp phát sinh. Sản phẩm vắng khỏi mô hình không được đề xuất.
- [ ] Lưu seed, cấu hình, phiên bản mã và thiết bị. Kiểm tra thời gian chạy thử MF-BCE với seed 0 trước khi hoàn tất ma trận.
- [ ] Phân biệt tác động của cách biểu diễn phản hồi ngầm với độ lệch giữa số sao và mức hài lòng thực tế chưa quan sát.

### 10.3. Chỉ số và kiểm tra kỹ thuật

- [ ] Lưu nội bộ danh sách Top-20 và chỉ số theo người dùng. Tính Precision, Recall, NDCG, MRR và Coverage ở K = 5, 10, 20 từ cùng danh sách.
- [ ] Kiểm tra bằng ví dụ tính tay có và không có hit, danh sách ngắn hơn K, người dùng mất lịch sử và trường hợp không có sản phẩm liên quan.
- [ ] Kiểm tra cùng quần thể, lịch sử loại trừ, mốc thời gian và mẫu số Coverage cho mọi cấu hình.
- [ ] Báo cáo từng seed. Với chỉ số theo người dùng, lấy trung bình qua seed theo người rồi bootstrap ghép cặp 10.000 lần với seed 12345 để tính KTC 95%. Coverage là chỉ số toàn danh mục, báo cáo riêng theo seed.

### 10.4. Độ nhạy ESAR

- [ ] Chạy lại chẩn đoán B4.5 với hệ số λ cũ và bộ chỉ dùng nhãn trước validation.
- [ ] So sánh tổng mức phạt, số cặp bị giảm trọng số và tác động đến nhóm ít lịch sử.
- [ ] Báo cáo đây là chẩn đoán trước huấn luyện. Ma trận 18 lượt ở trên kiểm tra ngưỡng sao, không kiểm tra lại hiệu năng ESAR.

### 10.5. Phân công mở rộng

| Thành viên | Công việc |
|---|---|

| Thiên Bảo | Tự kiểm tra độ nhạy B4.5 và duyệt giao thức |
| Phúc Bảo | Chuẩn bị bảng tổng hợp và kiểm tra thống kê |
| Phú Cường | Triển khai và kiểm thử các chỉ số mới |
| An Bình | Chuẩn bị ba cấu hình dữ liệu và kiểm tra quần thể |
| Nhật Bảo | Kiểm tra môi trường và chạy đủ 18 lượt sau khi có dữ liệu và thước đo |

Phương án B có phụ thuộc kỹ thuật giữa khâu chuẩn bị, chạy và kiểm tra. Nếu kích hoạt, tổ chức thành đợt riêng. Không dùng kết quả này làm điều kiện để chốt phương án A.

## 11. Phương án khẩn cấp nếu chỉ còn 2–3 ngày

- [ ] **Ngày đầu.** Thiên Bảo tóm tắt mô hình và ESAR từ 2m. Phúc Bảo mở ACL, dùng ma trận B1 và E1. An Bình dùng hình cũ, ALL–POS45 và nhóm lịch sử. Phú Cường so sánh @10 với @20. Nhật Bảo viết định nghĩa và đọc biện pháp giảm nhẹ từ 2b. Mỗi người gửi tệp riêng cuối ngày.
- [ ] **Ngày thứ hai.** Ghép bản Việt, kiểm tra từng câu GV01–GV10, số liệu và giới hạn 9 trang. Xuất PDF có thể nộp cuối ngày.
- [ ] **Ngày thứ ba nếu có.** Phản biện chéo, sửa lỗi và hoàn thành bản Anh nếu đủ thời gian.

**Phải giữ:** Định nghĩa đánh giá rác và lệch sao, mục tiêu mô hình, lý do chọn K, @10 và @20, Kappa và nhãn thiếu, hình phân bố sao và độ thưa, ALL–POS45, ESAR V2, giới hạn và PDF Việt.

**Có thể rút gọn:** Hình trùng thông tin, phân tích theo danh mục và bản Anh nếu bản Việt chưa hoàn chỉnh. Hoãn gán thêm 60 mẫu và toàn bộ phương án B.

## 12. Checklist nghiệm thu cuối cùng

### 12.1. Nội dung khoa học

- [ ] Mỗi GV01–GV10 có câu trả lời, bằng chứng và vị trí trong bài.
- [ ] Nêu đầu vào, đầu ra và vai trò của sáu mô hình.
- [ ] Định nghĩa đánh giá rác, cờ nghi ngờ, tương tác giả và độ lệch phân bố sao.
- [ ] Giải thích dữ liệu thưa, phản hồi ngầm, chia thời gian và lựa chọn 0-core.
- [ ] Giải thích Top-10, đối chiếu Top-20 và có độ đo bổ sung.
- [ ] Có ma trận đồng thuận, Kappa, đồng thuận theo lớp, tỷ lệ thiếu nhãn và rủi ro thời gian.
- [ ] Trình bày ESAR V2, đối chứng và kết quả chưa vượt trội.
- [ ] Phân biệt thí nghiệm đã khóa, pilot và phân tích hậu nghiệm. Nêu rõ giới hạn trên người dùng warm.

### 12.2. Số liệu

- [ ] 300 lượt Stage 2 phân biệt, 3.329 người dùng và 20 mục tiêu mỗi lượt.
- [ ] Kiểm tra seed và khóa ghép cặp. Không nhân bản kết quả cấp lượt khi mở rộng bảng mục tiêu.
- [ ] Đối chiếu ALL–POS45 trên validation, tách riêng số người warm trên test.
- [ ] Kiểm tra tỷ lệ phần trăm, điểm phần trăm, hệ số nhân 1.000 hoặc 1.000.000 và quy tắc làm tròn từng bảng.
- [ ] Dùng số chưa làm tròn để xét dấu KTC. Không gán KTC cho chỉ số thiếu dữ liệu tương ứng.
- [ ] Có bảng truy vết số liệu. Không công bố nhãn gốc, thông tin cá nhân hay kết quả giả định như số đã đo.

### 12.3. Hình thức

- [ ] Đúng template ACL hai cột. Mỗi bản tối đa 9 trang nội dung chính và Abstract tối đa 200 từ.
- [ ] Tài liệu tham khảo và phụ lục sau nội dung chính.
- [ ] Không lỗi font, công thức, bảng hoặc hình tràn cột. Hình và chú thích đọc được ở kích thước thực.
- [ ] Không còn `??`, trích dẫn thiếu hay nội dung mẫu của template.
- [ ] Mở lại PDF sau khi xuất. Đối chiếu số liệu, chú thích và kết luận giữa hai bản khi có bản Anh.

## 13. Danh sách sản phẩm bàn giao

| STT | Tên tệp đề xuất | Chủ trì | Mục đích |
|---:|---|---|---|
| 1 | `DS300_Nhom12_ACL_VI.pdf` | Phúc Bảo | Nộp bắt buộc |
| 2 | `DS300_Nhom12_ACL_EN.pdf` | Phúc Bảo, Nhật Bảo | Nộp lấy điểm cộng |
| 3 | `DS300_Nhom12_ACL_Source.zip` | Phúc Bảo | Lưu project LaTeX, hình và tài liệu tham khảo |
| 4 | `TopK_Analysis.xlsx` | Phú Cường | Đối chiếu K = 10, 20 |
| 5 | `Attack_Analysis.xlsx` | Phú Cường | Tác động thao túng và phân tích mục tiêu |
| 6 | `Rating_Sensitivity.xlsx` | An Bình | So sánh ALL và POS45 |
| 7 | `EDA.xlsx` | An Bình | Dữ liệu tổng hợp và hình |
| 8 | `Annotation_Audit.xlsx` | Phúc Bảo | Kiểm toán nhãn dạng tổng hợp |
| 9 | `ESAR_Illustration.xlsx` | Thiên Bảo | Đồ thị trọng số |
| 10 | `Evidence_Mapping.xlsx` | Thiên Bảo | Truy vết số liệu |
| 11 | `DS300_Giai_trinh_phan_bien.md` | Thiên Bảo | Câu trả lời GV01–GV10 và vị trí bằng chứng |
| 12 | `Mitigation_2b.xlsx` | Nhật Bảo | Chi phí và lợi ích trên nhánh gốc |

Các workbook và tài liệu giải trình phục vụ kiểm tra nội bộ. Khi chia sẻ kết quả tổng hợp, kiểm tra cả trang tính ẩn, truy vấn và dữ liệu lưu kèm để tránh lộ nội dung nhãn gốc.

<a id="tien-do"></a>

## 14. Bảng theo dõi tiến độ nhóm

**Quy ước:** ⬜ Chưa thực hiện · 🟨 Đang thực hiện · 🟦 Chờ kiểm tra · 🟩 Hoàn thành · 🟥 Có vướng mắc.

Mỗi người giữ một bản theo dõi riêng theo mã của mình. Ghi đường dẫn sản phẩm vào cột cuối khi tự kiểm xong (🟦), rồi tiếp tục việc kế tiếp. Phúc Bảo tổng hợp trạng thái khi ghép bài. 🟩 là đã qua phản biện cuối. Nếu thiếu nguồn, ghi 🟥 cho phần thiếu, làm ngay phần còn lại theo mục 1.3.

| Thành viên | Mã việc | Nhiệm vụ | Hạn | Trạng thái | Sản phẩm / ghi chú |
|---|---|---|---|---|---|
| Thiên Bảo | TB01–03 | Câu hỏi, bài toán và sáu mô hình | Ngày 1 | ⬜ | |
| Thiên Bảo | TB04–06 | Sơ đồ và trọng số ESAR | Ngày 2 | ⬜ | |
| Thiên Bảo | TB07 | Chẩn đoán B4.5 và kết quả 2m | Ngày 3 | ⬜ | |
| Phúc Bảo | PB01–02 | Ma trận nhãn và dữ liệu thiếu | Ngày 1 | ⬜ | |
| Phúc Bảo | PB03–04 | Độ nhạy λ, giải trình và hình nhãn | Ngày 2 | ⬜ | |
| Phúc Bảo | PB05 | Khung ACL và phụ lục kiểm toán | Ngày 3 | ⬜ | |
| An Bình | AB01–03 | Quy mô, độ thưa và hình EDA | Ngày 1 | ⬜ | |
| An Bình | AB04–05 | Độ lệch sao, ALL–POS45, k-core | Ngày 2 | ⬜ | |
| An Bình | AB06 | Filter, Trust và RQ3 | Ngày 3 | ⬜ | |
| Phú Cường | PC01–03 | Nhập JSON và lý do chọn K | Ngày 1 | ⬜ | |
| Phú Cường | PC04–05 | Chất lượng sạch và đẩy hạng | Ngày 2 | ⬜ | |
| Phú Cường | PC06 | Độ đo bổ sung, RQ1–RQ2 | Ngày 3 | ⬜ | |
| Nhật Bảo | NB01–02 | Giới thiệu, định nghĩa và ví dụ | Ngày 1 | ⬜ | |
| Nhật Bảo | NB03 | Khử nhiễu, RQ4 nhánh gốc | Ngày 2 | ⬜ | |
| Nhật Bảo | NB04 | Nghiên cứu liên quan và BibTeX | Ngày 3 | ⬜ | |
| Cả nhóm | Mục 8 | Phản biện chéo và sửa phần mình | Ngày 4 | ⬜ | |
| Thiên Bảo | TB08 | Duyệt khoa học, truy vết và giải trình | Ngày 4 | ⬜ | |
| Phúc Bảo | GV11 | Ghép bài và xuất bản Việt | Ngày 4 | ⬜ | |
| Cả nhóm | NB05, GV12 | Dịch, đối chiếu và xuất bản Anh | Ngày 5 | ⬜ | |

**Ưu tiên cuối cùng:** Chốt PDF tiếng Việt có thể nộp trước khi mở rộng thực nghiệm. Mọi kết luận cần gắn với bằng chứng kiểm chứng được và nói rõ điều dữ liệu chưa cho phép khẳng định.
