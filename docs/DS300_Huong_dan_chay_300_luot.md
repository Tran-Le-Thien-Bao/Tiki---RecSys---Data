# DS300 · Hướng dẫn chạy 300 lượt Stage 2

**Người chạy:** ___ · **Người giao:** Thiên Bảo · **Ngày lập:** 23/12/2026

Bạn chạy đúng danh sách đã khóa trong [DS300_Khoa_Stage2.md](DS300_Khoa_Stage2.md), rồi gửi lại **một file zip**. Bạn không cần sửa mã hay chọn tham số.

**Ba điều bắt buộc**
1. **Không sửa mã, tham số hay danh sách lượt**, kể cả khi thấy kết quả lạ. Có gì lạ thì báo Thiên Bảo.
2. **Mỗi nhóm lượt chạy trọn trên một máy.** Không chạy nửa nhóm GPU ở máy này, nửa ở máy khác.
3. **Không đưa dữ liệu hay file zip kết quả lên GitHub hoặc nơi công khai.** Chỉ gửi qua kênh riêng của nhóm.

---

## 1. Cần chuẩn bị

| Thứ | Yêu cầu |
|---|---|
| Máy | Windows hoặc Linux, GPU NVIDIA từ 4 GB, RAM từ 8 GB, trống khoảng 10 GB ổ đĩa |
| Phần mềm | Git, Python 3.9 đến 3.12 |
| Dữ liệu | file `tiki_stage2_data.zip` (22 MB), Thiên Bảo gửi qua kênh riêng |

**Thời gian ước tính**

| Nhóm | Số lượt | Colab T4 | RTX 3050 Laptop |
|---|---:|---:|---:|
| `gpu` (MF-BCE, BPR) | 240 | khoảng 6–7 giờ | khoảng 8–10 giờ |
| `cpu` (Popular, ItemKNN, ALS, LightFM) | 60 | không nên | khoảng 1–3 giờ |

Đây là số suy ra từ vài lượt đo trên validation, máy của bạn có thể nhanh hoặc chậm hơn. Hai nhóm chạy song song được.

## 2. Cài đặt (khoảng 15 phút)

Mở PowerShell ở nơi muốn đặt thư mục:

```powershell
git clone -b feat/B45-diagnostics https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data.git tiki-stage2
cd tiki-stage2
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126
pip install "numpy>=1.26,<2" pandas scipy pyarrow scikit-learn implicit threadpoolctl tqdm matplotlib
python -c "import torch; print(torch.cuda.is_available())"
```

Dòng cuối phải in `True`. Nếu in `False`: cập nhật driver NVIDIA rồi cài lại torch bằng đúng lệnh trên.

Trên Linux, thay dòng kích hoạt bằng `source .venv/bin/activate`.

**Giải nén `tiki_stage2_data.zip`** vào thư mục `tiki-stage2`, sao cho có đủ:

```
data/splits/all_0core/train.parquet
data/splits/all_0core/val.parquet
data/splits/all_0core/test.parquet
data/processed/reviews_clean.parquet
data/processed/products.parquet
```

## 3. Kiểm tra trước khi chạy (khoảng 5 phút)

```powershell
python scripts/stage2_chay_chinh_thuc.py chuan-bi
```

Lệnh này tạo thư mục `stage2_run` nằm cạnh `tiki-stage2`, chứa mã ở đúng commit khóa `f64702b`. Sau đó nó kiểm dữ liệu và chạy thử hai lượt trên validation.

Chỉ đi tiếp khi thấy dòng **`CHUẨN BỊ XONG`**. Thấy chữ `DỪNG` thì làm theo thông báo, không rõ thì chụp màn hình gửi Thiên Bảo.

Trước khi sang mục 4, điền tên và máy của bạn vào mục 4 của [bản khóa](DS300_Khoa_Stage2.md), hoặc nhắn Thiên Bảo điền giúp.

## 4. Chạy

Mở **hai** cửa sổ PowerShell trong `tiki-stage2`, cửa sổ nào cũng kích hoạt `.venv`.

```powershell
# Cửa sổ 1
python scripts/stage2_chay_chinh_thuc.py chay --nhom gpu

# Cửa sổ 2
python scripts/stage2_chay_chinh_thuc.py chay --nhom cpu
```

- Máy có RAM 8 GB hoặc thấy giật thì chạy lần lượt: xong `gpu` rồi mới `cpu`.
- Cắm sạc, mở nắp máy, không tắt cửa sổ. Script giữ máy không tự ngủ, nhưng gập nắp thì máy vẫn có thể ngủ.
- Xem tiến độ bất cứ lúc nào: `python scripts/stage2_chay_chinh_thuc.py tinh-trang`

**Bị ngắt, mất điện hoặc báo lỗi:** gõ lại đúng lệnh cũ. Lượt đã xong được bỏ qua. Ghi lại lúc nào bị ngắt và vì sao để đưa vào báo cáo.

**Không xóa hay chạy lại một lượt vì thấy số xấu.** Test chỉ chạy một lần.

## 5. Đóng gói và gửi lại

```powershell
python scripts/stage2_chay_chinh_thuc.py dong-goi
```

Phải thấy **`300/300 lượt đạt, 0 lỗi`**. File cần gửi là `stage2_ket_qua.zip`, nằm cạnh thư mục `tiki-stage2`.

Gửi Thiên Bảo qua kênh riêng, kèm tin nhắn:

```
Đã chạy xong 300/300 lượt.
Máy: <GPU>, <CPU>
Bắt đầu: ... Kết thúc: ...
Có bị ngắt không, lúc nào, vì sao: ...
```

Giữ thư mục `stage2_run` cho đến khi Thiên Bảo xác nhận đã nhận đủ.

## 6. Nếu dùng Google Colab

Colab chỉ nên dùng cho nhóm `gpu`; nhóm `cpu` chạy trên máy cá nhân. Colab có thể ngắt giữa chừng nên cần chép dự phòng sang Drive. Phiên sau phải được cấp **đúng loại GPU cũ**; nếu khác, script sẽ dừng, bạn ngắt phiên và xin lại. *Script chưa được thử trên Colab, nên chạy hết mục 3 trước khi để máy chạy lâu.*

Giải nén `tiki_stage2_data.zip` vào thư mục `MyDrive/tiki` trên Drive riêng (không chia sẻ thư mục này), để có `MyDrive/tiki/data/...` như mục 2. Chọn Runtime → T4 GPU, rồi chạy:

```python
from google.colab import drive; drive.mount('/content/drive')
%cd /content
!git clone -b feat/B45-diagnostics https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data.git tiki-stage2
%cd tiki-stage2
!pip install -q "numpy>=1.26,<2" implicit threadpoolctl
!python scripts/stage2_chay_chinh_thuc.py chuan-bi --nhom gpu --data /content/drive/MyDrive/tiki/data
!python scripts/stage2_chay_chinh_thuc.py chay --nhom gpu --sao-luu /content/drive/MyDrive/tiki/ket_qua
```

Bị ngắt thì chạy lại toàn bộ các dòng trên; script lấy lại lượt đã xong từ Drive. Bản dự phòng được chép sau mỗi lệnh nhỏ (6 đến 21 lượt), nên có thể mất phần đang chạy dở của lệnh đó.

**Khi hai nhóm chạy ở hai máy**, mỗi máy đóng gói phần của mình bằng `dong-goi --van-gui` rồi gửi cả hai file zip. Khi đó script báo thiếu lượt của nhóm kia là bình thường.

## 7. Lỗi thường gặp

| Thông báo | Cách xử lý |
|---|---|
| `PyTorch không thấy GPU NVIDIA` | Cập nhật driver, cài lại torch theo mục 2 |
| `CUDA out of memory` | Đóng trò chơi, trình duyệt, ứng dụng dùng GPU rồi gõ lại lệnh |
| `khác dữ liệu của nhóm` | Xin lại đúng file đó, không tự tạo lại |
| `không đứng ở commit khóa` hoặc `đã bị sửa` | Báo Thiên Bảo, không tự sửa |
| `Máy hoặc thư viện khác lần chạy trước` | Quay lại đúng máy và môi trường ban đầu |
| PowerShell chặn `Activate.ps1` | Chạy `Set-ExecutionPolicy -Scope Process Bypass` trong cửa sổ đó rồi thử lại |
