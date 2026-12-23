"""Test lọc cứng và trọng số tin cậy trên dữ liệu giả."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from recsys import config
from recsys.mitigation.trust import apply_mitigation, attach_flags, hard_filter, pair_flags, random_drop, trust_weight
from recsys.models.itemknn import ItemKNN

LAM = {"dup_content": 0.0, "promo": 0.13, "burst": 0.033}


def make_train() -> pd.DataFrame:
    """5 cặp: không cờ, dup_content, burst, promo, promo + burst."""
    return pd.DataFrame({"user_id": [5, 1, 4, 2, 3], "product_id": [10, 11, 10, 11, 12],
                         "is_fake": [False, True, False, True, False]})


def make_flags() -> pd.DataFrame:
    """Không có dòng cho cặp (5, 10); thứ tự khác train."""
    return pd.DataFrame({"user_id": [3, 2, 4, 1], "product_id": [12, 11, 10, 11],
                         "dup_content": [False, False, False, True],
                         "promo": [True, True, False, False],
                         "burst": [True, False, True, False]})


def flagged_train() -> pd.DataFrame:
    return attach_flags(make_train(), make_flags())


def test_attach_flags_giu_so_dong_va_thu_tu():
    train = make_train()
    out = attach_flags(train, make_flags())
    assert len(out) == 5
    pd.testing.assert_frame_equal(out[train.columns], train)
    assert not out.loc[0, list(config.FLAG_NAMES)].any()
    assert all(out[c].dtype == bool for c in config.FLAG_NAMES)


def test_hard_filter_bo_dong_co_co():
    out = hard_filter(flagged_train())
    assert out["user_id"].tolist() == [5]
    assert hard_filter(flagged_train(), ("promo",))["user_id"].tolist() == [5, 1, 4]


def test_trust_weight_bang_tren():
    w = trust_weight(flagged_train(), lam=LAM)
    assert w.dtype == np.float32
    assert w == pytest.approx([1.0, 1.0, 0.967, 0.87, 0.837], abs=1e-6)


def test_trust_weight_san_eps():
    train = pd.DataFrame({"dup_content": [True], "promo": [True], "burst": [True]})
    w = trust_weight(train, lam={"dup_content": 1, "promo": 1, "burst": 1}, eps=0.05)
    assert w == pytest.approx([0.05], abs=1e-6)


def test_trust_tu_choi_lambda_tam(monkeypatch):
    monkeypatch.setattr(config, "TRUST_LAMBDA_IS_PROVISIONAL", True)
    with pytest.raises(RuntimeError):
        trust_weight(flagged_train())


def test_khong_doc_is_fake():
    a = flagged_train()
    b = a.assign(is_fake=~a["is_fake"])
    assert hard_filter(a)["user_id"].tolist() == hard_filter(b)["user_id"].tolist()
    assert np.array_equal(trust_weight(a, lam=LAM), trust_weight(b, lam=LAM))


def test_apply_mitigation():
    train = flagged_train()
    for name in (None, "tce", "rce"):
        out, w = apply_mitigation(train, name)
        assert out is train and w is None
    out, w = apply_mitigation(train, "filter")
    assert len(out) == 1 and w is None
    out_rd, w_rd = apply_mitigation(train, "random_drop", seed=0)
    assert len(out_rd) == len(out) and w_rd is None
    out, w = apply_mitigation(train, "trust")
    assert out is train and isinstance(w, np.ndarray) and len(w) == len(train)
    with pytest.raises(ValueError):
        apply_mitigation(train, "abc")


def test_random_drop_matches_filter_count_and_reproducible():
    train = flagged_train()
    f_out = hard_filter(train)
    rd_a = random_drop(train, seed=7)
    rd_b = random_drop(train, seed=7)
    assert len(rd_a) == len(f_out)
    pd.testing.assert_frame_equal(rd_a, rd_b)
    # Không đọc cột is_fake
    rd_flipped = random_drop(train.assign(is_fake=~train["is_fake"]), seed=7)
    assert rd_a["user_id"].tolist() == rd_flipped["user_id"].tolist()


def test_w_dua_vao_mo_hinh():
    train = flagged_train()
    w = trust_weight(train, lam=LAM)
    model = ItemKNN().fit(train, sample_weight=w)
    assert np.sort(model.R.data) == pytest.approx(np.sort(w), abs=1e-6)


def test_them_review_sau_t_val_khong_doi_co_va_trong_so_train():
    """A2: thêm review sau t_val không được làm thay đổi cờ, lọc cứng hay trọng số tin cậy của train."""
    t_val = 10_000
    long_text = "San pham chat luong rat tot giao hang nhanh"
    real_before = pd.DataFrame(
        [
            (1, 1, 100, "", long_text, 1000, False),
            (2, 2, 101, "", long_text, 2000, False),
            (3, 3, 102, "", long_text, 3000, False),
            (4, 10, 201, "", "hang dep", 9000, False),
            (5, 10, 202, "", "ib minh zalo", 9200, False),
        ],
        columns=["review_id", "user_id", "product_id", "title", "content", "created_at", "had_phone"],
    )
    future = pd.DataFrame(
        [
            (6, 4, 103, "", long_text, 10_000, False),
            (7, 5, 104, "", long_text, 10_100, False),
            (8, 1, 100, "", "lien he zalo", 10_200, True),
            (9, 10, 203, "", "ok", 10_050, False),
            (10, 10, 204, "", "ok", 10_100, False),
            (11, 10, 205, "", "ok", 10_150, False),
        ],
        columns=real_before.columns,
    )
    fake_valid = pd.DataFrame(
        [(-1, -1, 100, "", long_text, 4000, False)],
        columns=real_before.columns,
    )
    train = pd.DataFrame({
        "user_id": [1, 2, 3, 10, 10, -1],
        "product_id": [100, 101, 102, 201, 202, 100],
        "is_fake": [False, False, False, False, False, True],
    })

    pf_base = pair_flags(real_before, t_val=t_val, fake_reviews=fake_valid)
    pf_with_future = pair_flags(
        pd.concat([real_before, future], ignore_index=True),
        t_val=t_val,
        fake_reviews=fake_valid,
    )
    pd.testing.assert_frame_equal(pf_base, pf_with_future)

    tr_base = attach_flags(train, pf_base)
    tr_future = attach_flags(train, pf_with_future)
    pd.testing.assert_frame_equal(tr_base, tr_future)

    w_base = trust_weight(tr_base, lam=LAM)
    w_future = trust_weight(tr_future, lam=LAM)
    assert np.array_equal(w_base, w_future)
    pd.testing.assert_frame_equal(hard_filter(tr_base), hard_filter(tr_future))

    # Review giả có created_at >= t_val phải bị chặn bởi assert
    fake_future = fake_valid.assign(created_at=t_val)
    with pytest.raises(AssertionError):
        pair_flags(real_before, t_val=t_val, fake_reviews=fake_future)
