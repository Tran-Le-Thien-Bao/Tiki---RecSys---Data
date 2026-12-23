# DS300 · Hướng dẫn chạy 300 lượt Stage 2

**Người chạy:** ___ · **Người giao:** Thiên Bảo · **Ngày lập:** 23/12/2026

Bạn chạy đúng danh sách đã khóa trong [DS300_Khoa_Stage2.md](DS300_Khoa_Stage2.md), rồi gửi lại **một file zip**. Bạn không cần sửa mã hay chọn tham số.

**Ba điều bắt buộc**
1. **Không sửa mã, tham số hay danh sách lượt**, kể cả khi thấy kết quả lạ. Có gì lạ thì báo Thiên Bảo.
2. **Mỗi seed của một nhóm chạy trọn trên một loại máy.** Nếu dùng hai nơi, chia theo seed như mục 6.
3. **Không đưa dữ liệu hay file zip kết quả lên GitHub hoặc nơi công khai.** Chỉ gửi qua kênh riêng của nhóm.

---

## 1. Cần chuẩn bị

| Thứ | Yêu cầu |
|---|---|
| Máy | Windows hoặc Linux, GPU NVIDIA từ 4 GB, RAM từ 8 GB, trống khoảng 10 GB ổ đĩa |
| Phần mềm | Git, Python 3.9 đến 3.12 |
| Dữ liệu | file `tiki_stage2_data.zip` (22 MB), Thiên Bảo gửi qua kênh riêng |

**Thời gian ước tính**

| Nhóm | Số lượt | RTX 3050 | Colab T4 | Chia: Colab seed 0, 1; RTX 3050 seed 2 |
|---|---:|---:|---:|---:|
| `gpu` (MF-BCE, BPR) | 240 | khoảng 8–10 giờ | khoảng 6–7 giờ | khoảng 4–5 giờ |
| `cpu` (Popular, ItemKNN, ALS, LightFM) | 60 | khoảng 1–3 giờ | không nên | chạy trên máy bạn |

Đây là số suy ra từ vài lượt đo trên validation, máy của bạn có thể nhanh hoặc chậm hơn. Hai nhóm chạy song song được.

## 2. Cài đặt (khoảng 15 phút)

Mở PowerShell ở nơi muốn đặt thư mục:

```powershell
git clone https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data.git tiki-stage2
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

- Script chạy lần lượt seed 0, 1, 2.
- Máy có RAM 8 GB hoặc thấy giật thì chạy lần lượt: xong `gpu` rồi mới `cpu`.
- Cắm sạc, mở nắp máy, không tắt cửa sổ. Script giữ máy không tự ngủ, nhưng gập nắp thì máy vẫn có thể ngủ.
- Xem tiến độ bất cứ lúc nào: `python scripts/stage2_chay_chinh_thuc.py tinh-trang`

**Khi bị ngắt hoặc mất điện**, gõ lại đúng lệnh cũ. Công cụ kiểm tra cấu trúc các tệp trước khi dùng lại kết quả. Nếu có cảnh báo tệp hỏng hoặc thiếu cột, giữ bản gốc, cô lập riêng thư mục lượt lỗi và ghi lý do trước khi chạy lại. Nếu thiếu tệp môi trường, khôi phục bản gốc từ máy đã chạy trước khi tiếp tục.

**Không xóa hay chạy lại một lượt vì thấy số xấu.** Test chỉ chạy một lần.

## 5. Đóng gói và gửi lại

```powershell
python scripts/stage2_chay_chinh_thuc.py dong-goi
```

Phải thấy **`300/300 lượt đạt, 0 lỗi`**. File cần gửi là `stage2_ket_qua_300_luot.zip`, nằm cạnh thư mục `tiki-stage2`.

Gửi Thiên Bảo qua kênh riêng, kèm tin nhắn:

```
Đã chạy xong 300/300 lượt.
Máy: <GPU>, <CPU>, seed nào chạy ở đâu nếu dùng hai nơi
Bắt đầu: ... Kết thúc: ...
Có bị ngắt không, lúc nào, vì sao: ...
```

Giữ thư mục `stage2_run` cho đến khi Thiên Bảo xác nhận đã nhận đủ.

## 6. Muốn nhanh hơn, hoặc máy không chạy được: dùng thêm Google Colab

Bỏ qua mục này nếu máy bạn chạy ổn.

**Chia theo seed, không chia theo biện pháp.** Mỗi seed của nhóm `gpu` có 80 lượt và phải chạy trọn trên một loại máy. Các phép so sánh đều nằm trong cùng một seed, nên chia kiểu này vẫn công bằng.

| Cách | Máy bạn | Colab T4 |
|---|---|---|
| Chạy cả hai nơi | `chay --nhom gpu --seed 2` và `chay --nhom cpu` | `chay --nhom gpu --seed 0 1` |
| Máy không chạy được GPU | `chay --nhom cpu` | `chay --nhom gpu` |

Ví dụ trên máy bạn: `python scripts/stage2_chay_chinh_thuc.py chay --nhom gpu --seed 2`. Đừng để hai nơi chạy cùng một seed.

Nếu máy bạn đang chạy dở một seed mà muốn chuyển seed đó sang Colab, nhắn Thiên Bảo trước.

**Trên Colab.** Giải nén `tiki_stage2_data.zip` vào thư mục `MyDrive/tiki` trên Drive riêng (không chia sẻ thư mục này), để có `MyDrive/tiki/data/...` như mục 2. Chọn Runtime → T4 GPU, rồi chạy:

```python
from google.colab import drive; drive.mount('/content/drive')
%cd /content
!git clone https://github.com/Tran-Le-Thien-Bao/Tiki---RecSys---Data.git tiki-stage2
%cd tiki-stage2
!pip install -q torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126
!pip install -q "numpy>=1.26,<2" pandas scipy pyarrow scikit-learn implicit threadpoolctl
!python scripts/stage2_chay_chinh_thuc.py chuan-bi --nhom gpu --data /content/drive/MyDrive/tiki/data
!python scripts/stage2_chay_chinh_thuc.py chay --nhom gpu --seed 0 1 --sao-luu /content/drive/MyDrive/tiki/ket_qua
```

- *Script chưa được thử trên Colab.* Phải thấy `CHUẨN BỊ XONG` rồi mới chạy dòng cuối.
- Giữ tab mở. Bị ngắt thì chạy lại toàn bộ các dòng trên. Kết quả được chép sang Drive sau từng lượt nên chỉ mất lượt đang chạy dở.
- Nếu phiên sau được cấp GPU khác loại, script sẽ dừng. Khi đó ngắt phiên và xin lại T4.

**Gộp hai nơi.** Trên Colab, đóng gói rồi chép file zip về máy bạn:

```python
!python scripts/stage2_chay_chinh_thuc.py dong-goi --van-gui
!cp /content/stage2_ket_qua_*.zip /content/drive/MyDrive/tiki/
```

Lệnh này báo thiếu lượt của máy kia, đó là bình thường. Trên máy bạn, gộp vào rồi làm mục 5:

```powershell
python scripts/stage2_chay_chinh_thuc.py gop đường_dẫn_file_zip
```

Giữ nguyên ZIP do lệnh `dong-goi` tạo, kể cả khi dùng `--van-gui`. Mỗi gói cần có `manifest.json` và tệp `moi_truong_<nhóm>_s<seed>.json` cho từng nhóm và seed có trong gói. Lệnh `gop` đối chiếu tất cả gói với nhau và với kết quả trên máy trước khi ghi. Hai seed khác nhau có thể dùng máy khác nhau. GPU và CPU được kiểm tra riêng.

## 7. Lỗi thường gặp

| Thông báo | Cách xử lý |
|---|---|
| `PyTorch không thấy GPU NVIDIA` | Cập nhật driver, cài lại torch theo mục 2 |
| `CUDA out of memory` | Đóng trò chơi, trình duyệt, ứng dụng dùng GPU rồi gõ lại lệnh |
| `khác dữ liệu của nhóm` | Xin lại đúng file đó, không tự tạo lại |
| `không đứng ở commit khóa` hoặc `đã bị sửa` | Báo Thiên Bảo, không tự sửa |
| `Máy hoặc thư viện khác lần chạy trước` | Quay lại đúng máy và môi trường ban đầu |
| Thiếu hoặc sai `manifest.json` | Đóng gói lại trên máy nguồn và chuyển lại ZIP nguyên vẹn |
| Thiếu hoặc xung đột `moi_truong_*.json` | Đối chiếu máy và seed đã phân công, lấy lại tệp môi trường gốc. Không tự sửa thông tin máy |
| `group_hit_mismatch` hoặc `group_mean_mismatch` | Đối chiếu các tệp của lượt được báo với bản gốc cùng máy. Không sửa tay chỉ số |
| PowerShell chặn `Activate.ps1` | Chạy `Set-ExecutionPolicy -Scope Process Bypass` trong cửa sổ đó rồi thử lại |

## 8. Lệnh kiểm toán và tổng hợp sau khi nhận đủ 300 lượt

Sau khi giải nén `stage2_ket_qua_300_luot.zip` vào `results/` của repo chính (trên nhánh `main` đã có bản vá tooling), chạy lần lượt:

```powershell
python scripts/stage2_audit.py --root results --official-300
python -m recsys.experiments.stage2_report --root results --official --expected-commit f64702be47a78904669279d9865187b28a1b2c16
python -m recsys.experiments.stage2b_report --root results --eval-split test --seeds 0 1 2 --attacks observed bandwagon --levels 0.01 0.03 0.05 --mitigations filter random_drop trust esar_v1 rce tce --expected-commit f64702be47a78904669279d9865187b28a1b2c16
python -m recsys.experiments.stage2b_report --root results --eval-split test --seeds 0 1 2 --attacks mech_random --levels 0.01 0.03 0.05 --mitigations filter trust esar_v1 esar_v2 esar_m5 esar_m6 --name stage2m --expected-commit f64702be47a78904669279d9865187b28a1b2c16
python scripts/stage2_subgroup.py --root results --eval-split test --seeds 0 1 2 --mitigations filter random_drop trust esar_v1 rce tce --expected-commit f64702be47a78904669279d9865187b28a1b2c16
```

Mọi lệnh trên đều **fail-closed** (mã thoát khác 0 nếu thiếu lượt, lệch commit hoặc có `NaN` ở `ndcg@10`, `hit@10`, `macro_hit@10`, `hit_rate@10`; riêng `target_score@0` của *prediction shift* chỉ ghép trên các cặp `(user, seed)` cùng hữu hạn và ghi rõ số cặp bị loại trong JSON). Riêng `stage2_audit.json`/`.md` được ghi trực tiếp tại `results/stage2_audit.*`.
