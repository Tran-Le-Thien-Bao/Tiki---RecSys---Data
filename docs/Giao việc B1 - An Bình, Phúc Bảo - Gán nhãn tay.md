# Giao việc B1: Gán nhãn tay → chốt λ

**Người làm:** Huỳnh An Bình (300 dòng) · Nguyễn Hồ Phúc Bảo (90 dòng, gán chéo)
**Hạn:** 12/12/2026 · **Thời gian ước tính:** 300 dòng khoảng 1–2 giờ, 90 dòng khoảng 30 phút
**Đặc tả liên quan:** `docs/DO_AN.md` mục 4.5.4 (bộ gắn cờ), 4.5.5 (trọng số tin cậy)

---

## 0. Việc này nằm ở đâu trong dự án

```mermaid
flowchart LR
    X["Đã xong<br/>làm sạch dữ liệu · metric<br/>3 mô hình · bộ gắn cờ · pilot"]:::done
    B0["B0. Dọn nền"]
    B1["B1. GÁN NHÃN TAY → chốt λ<br/>⬅ CÁC BẠN Ở ĐÂY"]:::here
    B2["B2. Cài BPR, MF-BCE, LightFM"]
    B3["B3. Giai đoạn 1<br/>chọn bản dữ liệu"]
    B4["B4. Sinh dữ liệu tấn công"]
    B5["B5. Cài 3 biện pháp"]
    B6["B6. Giai đoạn 2<br/>thí nghiệm chính"]
    B7["B7. Big data IE212"]
    B8["B8. Báo cáo cuối kỳ"]
    X --> B1
    X --> B2 --> B3 --> B4
    B1 --> B4
    B1 --> B5
    B4 --> B6
    B5 --> B6
    B7 -.-> B6
    B6 --> B8
    B0 -.-> B2
    classDef done fill:#d4edda,stroke:#2e7d32;
    classDef here fill:#fff3cd,stroke:#e0a800,stroke-width:3px;
```

**Bước B1 đang chặn B4 và B5.** Theo quy tắc chống đánh giá vòng tròn (`docs/DO_AN.md` mục 4.3, quy tắc 5), hệ số λ phải được chốt **trước** khi nhóm sinh dữ liệu tấn công. Chưa có nhãn thì nửa sau của đồ án chưa làm được. Toàn bộ lộ trình xem ở `docs/Lộ trình dự án.md`.

---

## 1. Việc này để làm gì

Bộ gắn cờ là **3 luật tự động** đánh dấu review "nghi là rác". Luật thì có thể bắt nhầm. Các bạn đọc thử một mẫu review bị gắn cờ và trả lời một câu hỏi duy nhất: **review này có thật sự là rác không?**

Từ nhãn của các bạn, nhóm tính được hai con số:

| Con số | Tính từ | Nghĩa |
|---|---|---|
| **λ (lambda)** của từng luật | 300 dòng của An Bình | Luật đó đúng bao nhiêu %. Ví dụ, trong 100 review bị cờ `promo` có 70 review là rác thì λ_promo = 0,70. |
| **kappa** | 90 dòng chung của hai bạn | Hai người chấm có giống nhau không. Kappa ≥ 0,6 nghĩa là tiêu chí đủ rõ và nhãn đáng tin. |

λ được đưa vào công thức **trọng số tin cậy**: luật càng hay đúng thì tương tác bị luật đó gắn cờ càng bị giảm trọng số khi huấn luyện mô hình. Vì vậy nhãn của các bạn ảnh hưởng trực tiếp đến kết quả RQ4.

---

## 2. Ai làm gì

| Người | File | Số dòng | Ghi chú |
|---|---|---|---|
| **An Bình** | `data/labels/mau_gan_nhan.csv` | 300 (100 dòng mỗi luật, đã trộn thứ tự) | Dùng để tính λ |
| **Phúc Bảo** | `data/labels/mau_gan_nhan_cheo.csv` | 90 (30 dòng mỗi luật) | 90 dòng này **nằm trong** 300 dòng của An Bình. Dùng để tính kappa. |

**Gán độc lập:** hai bạn **không xem file của nhau và không bàn từng review với nhau** cho đến khi cả hai đã xong. Nếu bàn trước thì kappa mất ý nghĩa. Muốn hỏi về tiêu chí chung thì hỏi Thiên Bảo, không hỏi nhau.

---

## 3. Quy tắc bảo mật (bắt buộc)

Hai file chứa **nội dung review thật** của người dùng Tiki.

1. **Không gửi file ra ngoài nhóm.** Không đưa lên Google Drive công khai, không đưa lên GitHub.
2. **Không chụp màn hình, không chép nội dung review** vào chat, báo cáo, slide hay PR.
3. **Không dán nội dung review vào ChatGPT, Gemini hay bất kỳ công cụ AI nào**, kể cả chỉ để hỏi "câu này có phải rác không".
4. Khi trao đổi chỉ nói theo số dòng hoặc `review_id`, ví dụ: "dòng 57 mình không chắc".
5. Xong việc thì giữ file trên máy, gửi lại cho Thiên Bảo qua kênh riêng của nhóm.

---

## 4. Chuẩn bị file

1. Nhận file từ Thiên Bảo qua kênh riêng (thư mục `data/` không có trên GitHub).
2. Mở bằng **Excel**.
   - Nếu chữ tiếng Việt bị lỗi, hoặc mọi thứ dồn vào một cột A: đóng file, mở Excel trống, chọn **Data → From Text/CSV**, chọn file, đặt *File Origin* = **65001: Unicode (UTF-8)**, *Delimiter* = **Comma**, rồi bấm **Load**.
3. **Thêm cột `ghi_chu`** nếu file chưa có: gõ `ghi_chu` vào ô tiêu đề ngay sau cột `nguoi_gan`.
4. Mẹo cho dễ đọc: chọn cột `content` → **Wrap Text**, cho cột rộng ra. Chọn **View → Freeze Top Row** để giữ dòng tiêu đề khi cuộn.

---

## 5. Các cột trong file

| Cột | Nội dung | Được sửa? |
|---|---|---|
| `dau_hieu` | Luật đã gắn cờ review này: `dup_content`, `promo` hoặc `burst` (giải thích ở mục 7) | Không |
| `review_id` | Mã review (7–8 chữ số) | **Không** (lệnh tính λ và kappa ghép dòng theo mã này) |
| `rating` | Số sao 1–5 | Không |
| `title` | Tiêu đề. Phần lớn là câu Tiki tự đặt theo số sao nên ít thông tin. | Không |
| `content` | Nội dung review. SĐT và email đã được thay bằng `[sdt]`, `[email]`. | Không |
| `nhan` | **Điền 1, 0 hoặc để trống** | **Có** |
| `nguoi_gan` | Tên của bạn (điền mọi dòng đã gán) | **Có** |
| `ghi_chu` | Lý do khi để trống hoặc khi phân vân | **Có** |

Không xóa dòng, không thêm dòng, không đổi tên cột. Sắp xếp lại thứ tự dòng thì không sao.

---

## 6. Tiêu chí gán

| Nhãn | Khi nào |
|---|---|
| **1 = rác** | Review **không phản ánh nhận xét thật về sản phẩm**: quảng cáo, kêu gọi liên hệ (zalo, inbox, [sdt]…), văn mẫu dán hàng loạt để nhận xu hoặc quà, nội dung không liên quan đến sản phẩm. |
| **0 = bình thường** | Nhận xét thật về sản phẩm hoặc việc mua hàng, **kể cả khi rất ngắn hoặc giống câu của người khác** ("giao nhanh, hàng tốt"). |
| **để trống** | Không đủ thông tin để quyết định, hoặc phân vân thật sự. **Bắt buộc ghi lý do** ở `ghi_chu`. |

**Không dùng những điều sau để kết luận là rác.** Đặc tả đã cấm dùng chúng làm dấu hiệu (`docs/DO_AN.md` mục 4.5.4):
- Review 5★: phần lớn review trên Tiki là 5★, bản thân 5★ không phải rác.
- Review ngắn hoặc chung chung.
- Số sao "không khớp" với nội dung, ví dụ khen mà cho 3★.
- Viết sai chính tả, không dấu, viết tắt.

Khi phân vân, tự hỏi: *"Người viết có đang nói về trải nghiệm thật với sản phẩm hoặc đơn hàng này không?"* Có thì gán **0**. Rõ ràng là không thì gán **1**.

---

## 7. Hướng dẫn theo từng luật

*Các ví dụ dưới đây do nhóm tự đặt để minh họa, không lấy từ dữ liệu.*

### `dup_content`: cùng một nội dung (dài hơn 20 ký tự) xuất hiện từ 5 lần trở lên trong toàn bộ dữ liệu
Đây là luật dễ bắt nhầm nhất, vì nhiều người thật cũng viết giống nhau.

| Ví dụ | Nhãn | Vì sao |
|---|---|---|
| "Sản phẩm tốt, giao hàng nhanh, đóng gói cẩn thận" | **0** | Câu khen phổ biến, nhiều người thật cùng viết |
| "Sách đẹp, giấy tốt, sẽ ủng hộ shop dài dài" | **0** | Như trên |
| "Đánh giá 5 sao để nhận xu nha mọi người" | **1** | Viết để nhận thưởng, không nói gì về sản phẩm |
| "aaaaaaaaaaaaaaaaaaaaaaaa" hoặc chuỗi ký tự vô nghĩa | **1** | Viết cho đủ độ dài, không phải nhận xét |
| Một đoạn văn dài, giống hệt từng chữ ở nhiều sản phẩm khác loại | **1** | Văn mẫu dán hàng loạt |

### `promo`: có từ khóa quảng cáo (`săn sale`, `trả công`, `inbox`, `zalo`, `ib mình`, `liên hệ`, `kết bạn`, `nhận quà`, `mã giảm giá`) hoặc có số điện thoại
Từ khóa có thể xuất hiện trong review thật, nên phải đọc cả câu.

| Ví dụ | Nhãn | Vì sao |
|---|---|---|
| "Ai cần mua sỉ ib zalo [sdt] giá tốt" | **1** | Quảng cáo, kêu gọi liên hệ |
| "Kết bạn với mình để nhận quà nhé" | **1** | Không nói về sản phẩm |
| "Mua dịp săn sale nên giá rẻ, sách mới tinh" | **0** | Nhận xét thật, chỉ tình cờ có từ khóa |
| "Bị giao thiếu, liên hệ shop thì được gửi bù ngay" | **0** | Trải nghiệm thật với đơn hàng |
| "Dùng mã giảm giá được giảm sâu, hàng chuẩn" | **0** | Như trên |

### `burst`: cùng một người review cùng một sản phẩm từ 2 lần trở lên, hoặc review từ 5 sản phẩm trở lên trong vòng 60 phút
Luật này dựa trên **hành vi**, không dựa vào chữ. Trong file các bạn không thấy được hành vi đó, chỉ thấy từng review riêng lẻ. Cứ chấm theo tiêu chí chung ở mục 6.

| Ví dụ | Nhãn | Vì sao |
|---|---|---|
| "Truyện hay, nét vẽ đẹp, con mình rất thích" | **0** | Người mua cả bộ truyện rồi review liền nhiều tập là chuyện bình thường |
| Nội dung nói về một sản phẩm khác hẳn (review sách mà khen nồi chiên) | **1** | Không liên quan sản phẩm |
| Quảng cáo hoặc văn mẫu (như hai bảng trên) | **1** | |

---

## 8. Review không có nội dung

**70 trong 100 dòng `burst`** (và 22 trong 30 dòng `burst` ở file gán chéo) **không có nội dung**, chỉ có số sao và tiêu đề tự động. Các dòng này không có gì để đọc nên không thể biết là rác hay không.

**Cách làm:** **để trống `nhan`**, ghi `ghi_chu` = `khong co noi dung`. **Không** đoán 0 hay 1 theo số sao.

λ của `burst` khi đó sẽ tính trên các dòng có nội dung, và nhóm sẽ ghi điều này vào phần hạn chế của báo cáo.

---

## 9. Lưu file

1. **File → Save As**, chọn định dạng **CSV UTF-8 (Comma delimited) (\*.csv)**, giữ nguyên tên file.
   - **Không** chọn "CSV (Comma delimited)" thường, vì định dạng đó làm hỏng chữ tiếng Việt.
   - **Không** lưu thành `.xlsx`.
2. Kiểm tra: mở file bằng **Notepad**. Dòng đầu phải là:
   ```
   dau_hieu,review_id,rating,title,content,nhan,nguoi_gan,ghi_chu
   ```
   Nếu các cột cách nhau bằng dấu `;` thay vì dấu `,` thì máy bạn đang dùng định dạng vùng Việt Nam. **Đừng tự sửa tay**, cứ gửi file và báo cho Thiên Bảo.
3. Nên lưu giữa chừng nhiều lần.

---

## 10. Sau khi xong

| Bước | Ai | Làm gì |
|---|---|---|
| 1 | An Bình | Gửi `mau_gan_nhan.csv` cho Thiên Bảo, **hoặc** tự chạy (nếu máy đã cài môi trường): `python -m recsys.mitigation.label_sample lambda`, rồi dán kết quả vào nhóm |
| 2 | Phúc Bảo | Gửi `mau_gan_nhan_cheo.csv`. Khi **cả hai** đã xong thì chạy `python -m recsys.mitigation.label_sample kappa` và dán kết quả. |
| 3 | Thiên Bảo | Kiểm tra kappa. Nếu ≥ 0,6: chép λ vào `recsys/config.py` (`TRUST_LAMBDA`), đặt `TRUST_LAMBDA_IS_PROVISIONAL = False`. Bước B1 xong. |

Kết quả lệnh chỉ là số tổng hợp (số dòng đã gán, precision, kappa), không chứa nội dung review, nên dán vào nhóm được.

**Nếu kappa < 0,6:**
1. Hai bạn gặp nhau (không chụp màn hình), xem lại các dòng chấm khác nhau, thống nhất tiêu chí.
2. Ghi tiêu chí bổ sung vào mục 7 của file này.
3. An Bình rà lại 300 dòng theo tiêu chí mới, rồi chạy lại `lambda`.
4. Báo cáo ghi **cả kappa trước khi thống nhất**. Không được chỉ báo con số sau.

---

## 11. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Mở file thấy chữ lỗi (Ã¡, á»…) | Mở lại theo mục 4, bước 2 |
| Mọi thứ nằm trong cột A | Như trên, chọn *Delimiter* = Comma |
| Lệnh báo lỗi `UnicodeDecodeError` | File bị lưu sai định dạng: lưu lại theo mục 9 |
| `lambda` báo số dòng đã gán ít hơn thực tế | Ô `nhan` có ký tự lạ (`1.0`, `x`, `có`). Chỉ được điền đúng `0` hoặc `1`. |
| `kappa` ra `{'n': 0}` | Một trong hai file chưa có nhãn, hoặc `review_id` đã bị sửa |

---

## 12. Xong khi

- [ ] An Bình: 300 dòng đã có `nhan` (0 hoặc 1) hoặc để trống kèm `ghi_chu`; mọi dòng có `nguoi_gan`.
- [ ] Phúc Bảo: 90 dòng như trên, gán độc lập.
- [ ] Đã có kết quả lệnh `lambda` và `kappa`, kappa ≥ 0,6 (hoặc đã làm theo quy trình "kappa < 0,6").