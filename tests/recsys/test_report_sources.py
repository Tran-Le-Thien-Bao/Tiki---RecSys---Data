"""Test hai script sinh số liệu bổ sung cho báo cáo DS300, dùng dữ liệu giả."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_coverage_counts_unique_reviews_and_missing_products():
    mod = _load("crawl_coverage")
    reviews = pd.DataFrame({"review_id": [1, 1, 2, 3], "product_id": [10, 10, 10, 20], "created_at": [5, 5, 6, 7]})
    products = pd.DataFrame({"product_id": [10, 20, 30], "review_count": [5, 1, 9], "category": ["a", "a", "b"],
                             "crawled_at": [100, 200, 300]})
    out = mod.coverage(reviews, products, min_declared=5)
    assert out["n_products_declared_ge_min"] == 2          # sản phẩm 10 và 30
    assert out["n_of_those_fully_collected"] == 0
    assert out["unique_reviews_of_those"] == {"median": 1.0, "max": 2}   # 2 và 0 đánh giá
    assert out["max_raw_rows_any_product"] == 3
    assert (out["duplicate_rows_within_one_pass"], out["duplicate_rows_across_passes"]) == (1, 0)
    assert out["products_crawled_at"] == ["1970-01-01 00:01:40 UTC", "1970-01-01 00:05:00 UTC"]


def test_duplicates_split_by_reading_pass():
    mod = _load("crawl_coverage")
    reviews = pd.DataFrame({"product_id": [1, 1, 1, 2, 1, 1], "review_id": [10, 11, 11, 20, 11, 12]})
    assert mod.duplicates(reviews) == {"duplicate_rows": 2, "duplicate_rows_within_one_pass": 1,
                                       "duplicate_rows_across_passes": 1}


def test_empty_titles_compares_sample_with_top_title_of_same_star():
    mod = _load("crawl_coverage")
    reviews = pd.DataFrame({"review_id": range(5), "rating": [5, 5, 5, 4, 4], "title": ["A", "A", "B", "C", "D"],
                            "content": ["", None, " ", "", "có chữ"]})
    sample = pd.DataFrame({"dau_hieu": ["burst", "burst", "burst", "promo"], "rating": [5, 5, 4, 5],
                           "title": ["A", "B", "C", "A"], "content": ["", "", "", ""]})
    out = mod.empty_titles(reviews, sample)
    assert out["n_empty_reviews"] == 4
    assert out["n_distinct_titles_by_star"] == {"4": 1, "5": 2}
    assert (out["burst_sample_empty"], out["burst_sample_title_is_top_title_of_star"]) == (3, 2)


@pytest.mark.filterwarnings("ignore")
def test_pilot_history_check_never_recommends_original_history():
    mod = _load("pilot_history_check")
    train = pd.DataFrame([(u, i) for u in range(1, 9) for i in (1, 2, 3 + u % 3)], columns=["user_id", "product_id"])
    train["rating"], train["ts"] = 5, 1
    val = pd.DataFrame({"user_id": [1, 2, 3], "product_id": [3, 3, 4], "rating": 5, "ts": 2})
    flagged = pd.DataFrame({"user_id": [1, 2], "product_id": [1, 1]})
    out = mod.compare(train, val, flagged, {"popular": mod.MODELS["popular"]})
    r = out["models"]["popular"]
    assert out["train_pairs_removed"] == 2
    assert r["loai_lich_su_sau_loc"]["users_with_seen_item_in_top10"] == 2
    assert r["loai_lich_su_goc"]["users_with_seen_item_in_top10"] == 0
