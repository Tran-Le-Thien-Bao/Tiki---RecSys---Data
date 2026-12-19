"""Test bộ gắn cờ trên dữ liệu giả."""
from __future__ import annotations

import pandas as pd
import pytest

from recsys.mitigation.flags import (
    combine_train_reviews,
    flag_burst,
    flag_dup_content,
    flag_promo,
    flag_reviews,
    flags_by_pair,
    train_window,
)


def _rev(rows):
    df = pd.DataFrame(rows, columns=["review_id", "user_id", "product_id", "title", "content", "created_at"])
    df["had_phone"] = False
    return df


def test_dup_content_threshold():
    long_ = "Sản phẩm rất tốt giao hàng nhanh"          # > 20 ký tự
    rows = [(i, i, 1, "", long_ if i < 5 else "khác " * 6, 0) for i in range(6)]
    rows.append((99, 99, 1, "", "  SẢN PHẨM rất tốt   giao hàng nhanh ", 0))   # chuẩn hóa trùng
    rows.append((100, 100, 1, "", "ngắn", 0))
    f = flag_dup_content(_rev(rows))
    assert f.iloc[:5].all() and f.iloc[6] and not f.iloc[5] and not f.iloc[7]


def test_promo_keyword_and_phone():
    df = _rev([(1, 1, 1, "", "Ib mình qua ZALO nhé", 0), (2, 2, 1, "", "hàng đẹp", 0), (3, 3, 1, "", "hàng đẹp", 0)])
    df.loc[2, "had_phone"] = True
    assert flag_promo(df).tolist() == [True, False, True]


def test_burst_same_product_and_window():
    rows = [(1, 1, 10, "", "", 0), (2, 1, 10, "", "", 100)]                       # cùng sp 2 lần
    rows += [(10 + i, 2, 20 + i, "", "", i * 60) for i in range(5)]               # 5 sp trong 4 phút
    rows += [(20 + i, 3, 30 + i, "", "", i * 3600 * 5) for i in range(5)]         # 5 sp rải rác
    f = flag_burst(_rev(rows), same_product_min=2, n_products=5, window_min=60)
    assert f.iloc[:2].all() and f.iloc[2:7].all() and not f.iloc[7:].any()


def test_flags_by_pair_any():
    rf = flag_reviews(_rev([(1, 1, 10, "", "zalo", 0), (2, 1, 10, "", "ok", 5), (3, 2, 10, "", "ok", 0)]))
    pf = flags_by_pair(rf).set_index(["user_id", "product_id"])
    assert pf.loc[(1, 10), "promo"] and pf.loc[(1, 10), "burst"] and not pf.loc[(2, 10)].any()


def test_train_window_keeps_strictly_before_t_val():
    df = _rev([(1, 1, 10, "", "ok", 999), (2, 2, 11, "", "ok", 1000), (3, 3, 12, "", "ok", 1001)])
    win = train_window(df, t_val=1000)
    assert win["review_id"].tolist() == [1]


def test_flag_reviews_time_window_blocks_future_leakage():
    t_val = 10_000
    long_text = "San pham rat tot giao hang nhanh gon"  # > 20 ky tu
    # Truoc t_val: chi co 3 ban sao (chua dat nguong dup=5), user 10 chi co 3 sp trong 30p (chua dat burst=5)
    base_rows = [
        (1, 1, 100, "", long_text, 1000),
        (2, 2, 101, "", long_text, 2000),
        (3, 3, 102, "", long_text, 3000),
        (4, 10, 201, "", "ok", 9000),
        (5, 10, 202, "", "ok", 9300),
        (6, 10, 203, "", "ok", 9600),
    ]
    # Review tuong lai (>= t_val): du de kich hoat dup_content (them 2 ban sao),
    # burst cung san pham (user 1 danh gia lai sp 100) va burst 5 sp trong 60p (user 10 them 2 sp)
    future_rows = [
        (7, 4, 103, "", long_text, 10_000),
        (8, 5, 104, "", long_text, 10_500),
        (9, 1, 100, "", "ib minh zalo", 11_000),
        (10, 10, 204, "", "ok", 10_000),
        (11, 10, 205, "", "ok", 10_200),
    ]
    df_base = _rev(base_rows)
    df_with_future = _rev(base_rows + future_rows)

    # Khong cat cua so -> bi ro ri tuong lai (ca 3 co deu bi bat nguoc lai)
    leaked = flag_reviews(df_with_future).set_index("review_id")
    assert leaked.loc[1, "dup_content"] and leaked.loc[1, "burst"] and leaked.loc[4, "burst"]

    # Co t_val -> review tuong lai khong lam thay doi co cua train
    rf_base = flag_reviews(df_base, t_val=t_val)
    rf_future = flag_reviews(df_with_future, t_val=t_val)
    pd.testing.assert_frame_equal(rf_base, rf_future)
    assert not rf_future[["dup_content", "promo", "burst"]].any().any()


def test_combine_train_reviews_merges_fake_and_asserts_before_t_val():
    t_val = 5000
    real = _rev([(1, 1, 10, "", "ok", 1000), (2, 2, 11, "", "ok", 6000)])
    fake_ok = _rev([(-1, -1, 10, "", "ok", 4999)])
    combined = combine_train_reviews(real, t_val=t_val, fake_reviews=fake_ok)
    assert combined["review_id"].tolist() == [1, -1]

    fake_bad = _rev([(-2, -1, 10, "", "ok", 5000)])
    with pytest.raises(AssertionError):
        combine_train_reviews(real, t_val=t_val, fake_reviews=fake_bad)

    with pytest.raises(ValueError):
        flag_reviews(real, t_val=None, fake_reviews=fake_ok)
