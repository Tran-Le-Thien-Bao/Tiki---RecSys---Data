"""Thống kê độ phủ thu thập từ dữ liệu thô. Chỉ xuất số tổng hợp, không xuất mã hay nội dung đánh giá.

Chạy:  python scripts/crawl_coverage.py   → results/crawl_coverage.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from recsys import config

OUT = config.RESULTS_DIR / "crawl_coverage.json"
MIN_DECLARED = 1000


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def duplicates(reviews: pd.DataFrame) -> dict:
    """Tách dòng trùng `review_id`: trong cùng một đợt đọc hay giữa các đợt đọc của cùng sản phẩm.

    Tệp thô ghi nối tiếp theo từng sản phẩm, nên mỗi khối dòng liên tiếp cùng `product_id` là một đợt đọc.
    """
    block = (reviews["product_id"] != reviews["product_id"].shift()).cumsum()
    total = int(reviews["review_id"].duplicated().sum())
    within = int(pd.DataFrame({"b": block, "r": reviews["review_id"]}).duplicated().sum())
    return {"duplicate_rows": total, "duplicate_rows_within_one_pass": within,
            "duplicate_rows_across_passes": total - within}


def coverage(reviews: pd.DataFrame, products: pd.DataFrame, min_declared: int = MIN_DECLARED) -> dict:
    """So số đánh giá sàn công bố (`review_count`) với số lấy được, trước và sau khi lọc trùng `review_id`."""
    prod = products.drop_duplicates("product_id", keep="first")
    unique = reviews.drop_duplicates("review_id", keep="first").groupby("product_id").size()
    raw = reviews.groupby("product_id").size()
    got = prod["product_id"].map(unique).fillna(0).astype(int)
    big = prod["review_count"] >= min_declared
    return {
        "products_crawled_at": [_iso(prod["crawled_at"].min()), _iso(prod["crawled_at"].max())],
        "latest_review_created_at": _iso(reviews["created_at"].max()),
        "products_per_category": {k: int(v) for k, v in prod["category"].value_counts().items()},
        "min_declared": min_declared,
        "n_products_declared_ge_min": int(big.sum()),
        "n_of_those_fully_collected": int((got[big] >= prod.loc[big, "review_count"]).sum()),
        "unique_reviews_of_those": {"median": float(got[big].median()), "max": int(got[big].max())},
        "max_unique_reviews_any_product": int(unique.max()),
        "max_raw_rows_any_product": int(raw.max()),
        "n_products_with_exactly_1000_raw_rows": int((raw == 1000).sum()),
        **duplicates(reviews),
    }


def empty_titles(reviews: pd.DataFrame, sample: pd.DataFrame) -> dict:
    """Tiêu đề của các đánh giá không có bình luận: số giá trị khác nhau theo mức sao, và đối chiếu mẫu `burst`."""
    def empty(df: pd.DataFrame) -> pd.DataFrame:
        return df[df["content"].fillna("").astype(str).str.strip() == ""]

    rev = empty(reviews.drop_duplicates("review_id", keep="first"))
    titles = rev["title"].fillna("").astype(str).str.strip()
    by_star = titles.groupby(rev["rating"])
    top = by_star.agg(lambda s: s.value_counts().index[0])
    burst = empty(sample[sample["dau_hieu"] == "burst"])
    match = burst["title"].fillna("").astype(str).str.strip() == burst["rating"].astype(int).map(top)
    return {
        "n_empty_reviews": int(len(rev)),
        "n_distinct_titles_by_star": {str(k): int(v) for k, v in by_star.nunique().items()},
        "share_of_top_title_by_star": {str(k): round(float(v), 4) for k, v in
                                       by_star.agg(lambda s: s.value_counts(normalize=True).iloc[0]).items()},
        "burst_sample_empty": int(len(burst)),
        "burst_sample_title_is_top_title_of_star": int(match.sum()),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Độ phủ thu thập của dữ liệu thô")
    ap.add_argument("--raw-dir", type=Path, default=config.DATA_DIR / "raw")
    ap.add_argument("--labels", type=Path, default=config.DATA_DIR / "labels" / "mau_gan_nhan.csv")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    reviews = pd.read_json(args.raw_dir / "reviews_anonymized.jsonl", lines=True, convert_dates=False)
    products = pd.read_json(args.raw_dir / "products.jsonl", lines=True, convert_dates=False)
    report = {"coverage": coverage(reviews, products),
              "empty_titles": empty_titles(reviews, pd.read_csv(args.labels))}
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
