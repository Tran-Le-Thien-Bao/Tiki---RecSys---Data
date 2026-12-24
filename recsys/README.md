# recsys: phần Hệ khuyến nghị (DS300)

Đo độ bền vững của các mô hình gợi ý trước review rác và độ lệch 5 sao trên dữ liệu Tiki,
và so sánh các biện pháp giảm nhẹ. Tình trạng và đặc tả: `docs/DO_AN.md`. Kết quả: `report_ds300/main.pdf`.

## Cấu trúc

| Thư mục / file | Nội dung | Đặc tả (`docs/DO_AN.md`) |
|---|---|---|
| `config.py` | mọi tham số: đường dẫn, mốc cắt, K, seed, ngưỡng gắn cờ, λ, ε (đã chốt) | mục 4.3 |
| `schema.py` | quy ước bảng tương tác và kết quả; `RunConfig` | mục 4.5 |
| `prep/` | lọc trùng, nhị phân hóa, chia theo thời gian, k-core trên train, warm/cold | mục 4.5.1 |
| `models/` | Popular, ItemKNN, ALS (`implicit`); BPR, MF-BCE, LightFM (cài bằng PyTorch) | mục 4.5.2 |
| `evaluation/` | metric, bootstrap, lưu kết quả | mục 4.5.3 |
| `mitigation/` | `flags.py` (gắn cờ), `label_sample.py` (nhãn tay → λ), `trust.py` (trọng số tin cậy), `esar.py` (M3–M6), `denoise.py` (T-CE, R-CE) | mục 4.5.4–4.5.6 |
| `attacks/` | `generate.py` (4 kiểu tấn công × 3 mức), `mechanism.py` (kịch bản thử cơ chế) | mục 4.5.7 |
| `experiments/` | `pilot.py`, `stage1.py`, `stage2.py`; bảng và hình: `stage2_report.py`, `stage2b_report.py`, `b45_tables.py` | mục 4.6 |
| `notebooks/` | `figures.py`: hình h1–h5; notebook Colab cho giai đoạn 1 | |

## Lệnh

Cài đặt theo `README.md` ở thư mục gốc. Trừ `pytest`, các lệnh dưới đây cần dữ liệu của nhóm trong `data/`. Chạy lại sẽ ghi đè tệp cũ trong `results/`.

```powershell
pytest -q

# Chuẩn bị dữ liệu và Pilot (RQ3)
python -m recsys.prep.build_interactions --star all pos45 --k 0 2 3 5
python -m recsys.experiments.pilot --k 0 2
python scripts/pilot_history_check.py

# Nhãn tay: λ và độ đồng thuận
python -m recsys.mitigation.label_sample lambda
python -m recsys.mitigation.label_sample kappa

# Giai đoạn 1: 144 lượt trên validation, rồi chọn bản dữ liệu
python -m bigdata.runner --suite stage1 --mode sequential --results-dir results
python -m recsys.experiments.stage1

# Hình h1–h5
python -m recsys.notebooks.figures
```

**Giai đoạn 2 (300 lượt trên test).** Danh sách lượt và commit khóa: [DS300_Khoa_Stage2.md](../docs/DS300_Khoa_Stage2.md). Cách chạy, kiểm toán và tạo lại bảng, hình H6–H7: [DS300_Huong_dan_chay_300_luot.md](../docs/DS300_Huong_dan_chay_300_luot.md) (lệnh tổng hợp ở mục 8). Tra cứu số liệu theo từng bảng của báo cáo: [results/stage2/README.md](../results/stage2/README.md).
