# CLAUDE.md — Đồ án hệ khuyến nghị sản phẩm Tiki

Tài liệu này hướng dẫn Claude Code làm việc trong repo. Đọc hết trước khi viết code.

## 1. Dự án

Hệ thống gợi ý sản phẩm dựa trên đánh giá (rating + nội dung review) thu thập từ Tiki.
Một sản phẩm chung, nộp cho 3 môn:

| Môn | Phần việc chính | Thư mục |
|---|---|---|
| IE212 – Công nghệ dữ liệu lớn | Cào dữ liệu, lưu trữ, ETL bằng Spark, phân tích, benchmark | `crawler/`, `bigdata/` |
| DS300 – Hệ khuyến nghị | Baseline, CF, content-based, hybrid, đánh giá | `recsys/` |
| IE104 – Internet và công nghệ web | API + giao diện web + dashboard | `web/` |

Yêu cầu của giảng viên: **dữ liệu phải là dữ liệu Việt Nam**.

## 2. Cấu trúc repo

```
.
├── CLAUDE.md
├── README.md
├── requirements.txt
├── .env.example           # biến môi trường mẫu, KHÔNG chứa giá trị thật
├── crawler/
│   ├── tiki_client.py     # get_json, retry, giới hạn tốc độ
│   ├── privacy.py         # pseudo(), scrub()
│   ├── products.py        # list_products()
│   ├── reviews.py         # crawl_reviews(), clean()
│   └── run_crawl.py       # CLI: python -m crawler.run_crawl --categories ...
├── bigdata/               # Spark jobs, docker-compose (Kafka, Spark, MinIO)
├── recsys/                # mô hình, đánh giá, notebook thử nghiệm
├── web/                   # backend FastAPI + frontend
├── analysis/
│   └── report.py          # thống kê độ thưa, k-core
├── data/                  # KHÔNG commit (đã có trong .gitignore)
│   ├── raw/               # reviews.jsonl, products.csv, *.done
│   ├── processed/         # interactions.csv, parquet
│   └── splits/            # train / val / test
├── docs/
│   └── schema.md          # schema các file dữ liệu
└── tests/
```

Nếu repo chưa có cấu trúc này, tạo theo đúng sơ đồ trên. File gốc `tiki_crawler.py` (bản Colab) là tham chiếu, cần tách thành các module trong `crawler/`.

## 3. Quy tắc bắt buộc khi cào dữ liệu

Các quy tắc này **không được nới lỏng**, kể cả khi người dùng muốn cào nhanh hơn.

1. **Tốc độ:** tối thiểu 1,5 giây + ngẫu nhiên 0–1 giây giữa hai request. Một luồng duy nhất. Không chạy song song, không dùng async để tăng tốc.
2. **User-Agent** phải ghi rõ mục đích nghiên cứu và email liên hệ, lấy từ biến môi trường `CRAWLER_CONTACT`.
3. **Dừng ngay** khi gặp HTTP 401/403 hoặc khi nhận HTML thay vì JSON. Không vượt captcha, không đổi IP, không dùng proxy xoay vòng, không giả User-Agent trình duyệt.
4. **429 và 5xx:** chờ theo `Retry-After`, nếu không có thì backoff `5 * 2**i` giây, tối đa 4 lần.
5. Chỉ gọi các endpoint ở mục 4. Không gọi các đường dẫn bị `robots.txt` chặn, đặc biệt `/api/v2/me/`, `/api/v2/reviews/writable`, `/customer/*`.
6. **Chạy tiếp được:** mỗi sản phẩm cào xong ghi ID vào file `.done`; chạy lại thì bỏ qua sản phẩm đã xong.
7. Ghi ra file theo từng trang (append JSONL), không giữ toàn bộ trong RAM.

## 4. API Tiki đã kiểm tra (ngày 12/10/2026)

| Endpoint | Trạng thái | Ghi chú |
|---|---|---|
| `GET /api/v2/categories?include=children` | **HTTP 400** | Không dùng. Lấy ID danh mục từ URL: `tiki.vn/<slug>/c1789` → `1789` |
| `GET /api/v2/products?category=<id>&limit=40&page=<n>` | 200 | Trường dùng: `id`, `name`, `brand_name`, `price`, `rating_average`, `review_count`, `seller_id`; `paging.last_page` |
| `GET /api/v2/reviews?product_id=<id>&limit=20&page=<n>&include=contribute_info` | 200 | Trường dùng: `id`, `product_id`, `customer_id`, `rating`, `created_at` (unix giây), `title`, `content`, `thank_count`, `created_by.purchased`, `created_by.contribute_info.summary.total_review`; `paging.last_page` |

Nhận xét đã ghi nhận: trong 40 sản phẩm đầu của danh mục 1789 chỉ có 4 sản phẩm có từ 20 review trở lên. Cần cào nhiều danh mục, ưu tiên ngành hàng mua lặp lại (sách, mỹ phẩm, đồ gia dụng).

API có thể thay đổi. Trước mỗi đợt cào lớn, chạy `python -m crawler.run_crawl --smoke` (gọi 1 danh mục, 1 sản phẩm, 1 trang) để kiểm tra lại tên trường.

## 5. Quyền riêng tư

1. **Băm mã người dùng ngay lúc cào** bằng HMAC-SHA256 (cắt 16 ký tự hex). File dữ liệu không bao giờ được chứa `customer_id` gốc.
2. Khóa băm đọc từ đường dẫn trong biến môi trường `HMAC_KEY_PATH`, nằm **ngoài repo và ngoài thư mục `data/`**. Nếu chưa có thì tạo bằng `secrets.token_bytes(32)`.
3. **Không lưu:** tên, `full_name`, ảnh đại diện, `region`, `purchased_at`, ảnh review.
4. Trong `title` và `content`: che số điện thoại thành `[sdt]` và email thành `[email]` (hàm `scrub()`).
5. Dashboard và báo cáo chỉ hiển thị số liệu tổng hợp, không hiển thị review của một người dùng cụ thể kèm mã băm.
6. Không commit `data/`, khóa, file `.env`. Kiểm tra `.gitignore` trước mỗi commit.

## 6. Schema dữ liệu

`data/raw/reviews.jsonl` (mỗi dòng một review):

| Trường | Kiểu | Ghi chú |
|---|---|---|
| review_id | int | khóa, dùng để lọc trùng |
| product_id | int | |
| user | str(16) | HMAC của customer_id |
| rating | int 1–5 | |
| created_at | int | unix timestamp (giây) |
| title, content | str | đã scrub |
| thank_count | int | |
| purchased | bool | đã mua hàng xác thực |
| user_total_review | int | tổng review toàn sàn của người dùng (công khai) |

`data/raw/products.csv`: `id, name, brand, price, rating_average, review_count, category`.

Mọi thay đổi schema phải cập nhật `docs/schema.md` trong cùng commit.

## 7. Thứ tự công việc

Làm lần lượt; chỉ chuyển bước khi bước trước đạt điều kiện "xong khi".

| # | Việc | Xong khi |
|---|---|---|
| 1 | Tách `tiki_crawler.py` thành các module ở `crawler/`, thêm CLI và `--smoke` | `--smoke` chạy được, in ra 1 sản phẩm và 1 trang review |
| 2 | Viết test cho `clean`, `pseudo`, `scrub`, `category_id`, `k_core` (không gọi mạng, dùng dữ liệu giả) | `pytest` qua hết |
| 3 | Cào thử 1–2 danh mục, chạy `analysis/report.py` | Có báo cáo: số review, số user, số user có ≥2/3/5/10 sản phẩm, kích thước sau 5-core |
| 4 | Dừng lại, báo kết quả cho người dùng để chọn danh mục | Người dùng xác nhận danh sách danh mục |
| 5 | Cào toàn bộ danh mục đã chọn | Tất cả sản phẩm có trong `.done` |
| 6 | ETL bằng Spark → Parquet ở `data/processed/` | Số dòng sau ETL khớp sau lọc trùng |
| 7 | Chia train/val/test **theo thời gian** (`created_at`), không chia ngẫu nhiên | Không có review nào ở test xảy ra trước review ở train của cùng user |
| 8 | Baseline: Popularity, ItemKNN; sau đó ALS/BPR, content-based (PhoBERT trên review/tên sản phẩm), hybrid | Bảng Precision@K, Recall@K, NDCG@K, coverage cho mọi mô hình |
| 9 | API FastAPI + web + dashboard | Demo: chọn người dùng mẫu → xem gợi ý và lý do |

Ở bước 4, **phải dừng và hỏi người dùng** trước khi cào quy mô lớn.

## 8. Quy ước code

- Python 3.10+, có type hint, docstring tiếng Việt ngắn gọn.
- Cấu hình (đường dẫn, độ trễ, email liên hệ) đặt trong `.env`/biến môi trường hoặc tham số CLI, không hard-code.
- Dùng `logging` thay cho `print` trong `crawler/`; ghi log ra `data/raw/crawl.log`.
- Hàm gọi mạng tách riêng khỏi hàm xử lý để test được không cần mạng.
- Trước khi báo xong một bước: chạy `pytest` và lệnh kiểm tra của bước đó, dán kết quả thật vào câu trả lời. Không báo con số chưa chạy.

## 9. Lệnh thường dùng

```bash
pip install -r requirements.txt
cp .env.example .env                     # rồi điền CRAWLER_CONTACT, HMAC_KEY_PATH, DATA_DIR

python -m crawler.run_crawl --smoke
python -m crawler.run_crawl --categories https://tiki.vn/dien-thoai-may-tinh-bang/c1789 --max-product-pages 3 --min-reviews 5 --limit-products 100
python -m analysis.report data/raw/reviews.jsonl
pytest -q
```

`.env.example`:

```
CRAWLER_CONTACT=mssv@gm.uit.edu.vn
HMAC_KEY_PATH=~/.secrets/tiki_hmac.key
DATA_DIR=./data
CRAWL_DELAY=1.5
```

## 10. Những điều không được làm

- Không tăng tốc độ cào, không chạy nhiều luồng, không vượt chặn (mục 3).
- Không lưu hoặc in ra `customer_id` gốc, tên, ảnh, khu vực của người dùng.
- Không commit dữ liệu, khóa băm, `.env`.
- Không chia dữ liệu ngẫu nhiên cho đánh giá mô hình.
- Không bịa số liệu kết quả; mọi con số trong báo cáo phải từ lần chạy thật.
