# Hệ khuyến nghị sản phẩm Tiki

Đồ án chung cho IE212 (Big Data), DS300 (Hệ khuyến nghị).

| Cần gì | Xem ở đâu |
|---|---|
| Chạy lại phần DS300 | [recsys/README.md](recsys/README.md) |
| Báo cáo DS300 | [report_ds300/main.pdf](report_ds300/main.pdf) |
| Phần IE212 | [bigdata/README.md](bigdata/README.md) |
| Tình trạng, đặc tả và quy tắc bắt buộc | [docs/DO_AN.md](docs/DO_AN.md) |
| Quy trình nhóm | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Cài đặt

Cần Python 3.11 hoặc 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt -r requirements-recsys.txt
pytest -q                       # dữ liệu giả, không gọi mạng, không cần thư mục data/
```

## Dữ liệu

Dữ liệu thô không có trong repo. Thành viên nhóm nhận `reviews_anonymized.jsonl` và `products.jsonl` qua kênh riêng rồi đặt vào `data/raw/`.

Nhóm thu thập bộ dữ liệu này bằng mã nội bộ, không công khai. Thư mục `crawler/` không phải công cụ đã tạo ra bộ dữ liệu.

## Thư mục `crawler/` (tham khảo)

Đồ án không cào thêm dữ liệu. Kết quả của bộ cào này (`reviews.jsonl`, `products.csv`) khác định dạng mà `recsys/` đọc vào. Muốn chạy thử thì tạo `.env` trước:

```bash
copy .env.example .env          # Linux/macOS: cp .env.example .env
```

- `CRAWLER_CONTACT`: email sinh viên thật (ghi vào User-Agent).
- `HMAC_KEY_PATH`: đường dẫn khóa băm, **ngoài repo** (vd `~/.secrets/tiki_hmac.key`). Lần chạy đầu sẽ tự tạo. Mất khóa thì mã người dùng ở lần cào sau sẽ không khớp với lần trước.
- `DATA_DIR`: mặc định `./data`.

```bash
python -m crawler.run_crawl --smoke         # kiểm tra API: 1 danh mục, 1 sản phẩm, 1 trang review
python -m crawler.run_crawl --categories https://tiki.vn/dien-thoai-may-tinh-bang/c1789 \
    --max-product-pages 3 --min-reviews 5 --limit-products 100
python -m analysis.report data/raw/reviews.jsonl
```

Dừng giữa chừng (Ctrl+C) rồi chạy lại cùng lệnh sẽ tiếp tục từ sản phẩm chưa xong.
Nếu log báo `BỊ CHẶN` (exit code 2): dừng lại, không thử vượt chặn.
