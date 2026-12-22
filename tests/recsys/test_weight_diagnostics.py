"""Test phần kiểm tra đầu phiếu B4.5 trên dữ liệu giả."""
from __future__ import annotations

import pandas as pd
import pytest

from recsys import config
from recsys.attacks.generate import REVIEW_FLAG_COLUMNS
from recsys.experiments import weight_diagnostics as wd
from recsys.mitigation import flags as flags_mod
from recsys.mitigation import trust as trust_mod

T_VAL = 1_000


def _reviews(rows):
    """rows: (review_id, user_id, product_id, created_at)."""
    return pd.DataFrame(
        [(r, u, p, "", "", t, False) for r, u, p, t in rows], columns=list(REVIEW_FLAG_COLUMNS))


def _train(pairs):
    return pd.DataFrame(pairs, columns=["user_id", "product_id"])


def _flags(rows):
    return pd.DataFrame(rows, columns=["user_id", "product_id", *config.FLAG_NAMES])


def test_window_all_before_t_val_passes():
    out = wd.check_fake_window(_reviews([(-1, -1, 10, 1), (-2, -1, 11, T_VAL - 1)]), T_VAL)
    assert out == {"total": 2, "valid": 2, "invalid": 0, "ge_t_val": 0, "status": "Đạt"}


def test_window_stops_on_late_or_missing_time():
    fake = _reviews([(-1, -1, 10, 1), (-2, -1, 11, T_VAL), (-3, -2, 10, 1)])
    fake["created_at"] = fake["created_at"].astype("float64")
    fake.loc[2, "created_at"] = float("nan")
    out = wd.check_fake_window(fake, T_VAL)
    assert (out["valid"], out["invalid"], out["ge_t_val"], out["status"]) == (1, 1, 1, "Dừng")


def test_window_empty_is_not_verified():
    assert wd.check_fake_window(_reviews([]), T_VAL)["status"] == "Chưa kiểm chứng"


def test_missing_pair_is_counted_apart_from_all_flags_off():
    train = _train([(1, 10), (1, 11), (2, 10)])
    flags = _flags([(1, 10, False, False, False), (1, 11, False, True, False)])
    assert wd.count_missing_flags(train, flags) == {"n_pairs": 3, "missing": 1, "all_off": 1}


def test_duplicate_flag_key_stops():
    flags = _flags([(1, 10, False, False, False), (1, 10, True, False, False)])
    with pytest.raises(ValueError):
        wd.count_missing_flags(_train([(1, 10)]), flags)


def test_scopes_split_injected_pairs():
    train = _train([(1, 10), (-1, 99), (-1, 10)])
    frames = wd.scope_frames(train, pd.DataFrame({"product_id": [99]}))
    assert [len(frames[s]) for s in wd.SCOPES] == [1, 2, 1, 1]


def test_header_check_passes_and_ignores_future_and_is_fake():
    real = _reviews([(1, 1, 10, 5), (2, 1, 11, T_VAL + 5)])
    fake = _reviews([(-1, -1, 99, 6), (-2, -1, 10, 7)])
    train = _train([(1, 10), (-1, 99), (-1, 10)])
    train["is_fake"] = train["user_id"] < 0
    targets = pd.DataFrame({"product_id": [99]})
    out = wd.header_check(train, real, T_VAL, fake_reviews=fake, targets=targets)
    assert out["window"]["status"] == "Đạt"
    assert wd.passed(out)
    assert out["scopes"]["goc"] == {"n_pairs": 1, "missing": 0, "all_off": 1}
    flipped = train.assign(is_fake=~train["is_fake"])
    assert wd.header_check(flipped, real, T_VAL, fake_reviews=fake, targets=targets) == out


def test_header_check_reports_pair_only_seen_after_t_val():
    """Cặp train chỉ có review từ t_val trở đi thì không có bản ghi cờ."""
    real = _reviews([(1, 1, 10, 5), (2, 1, 11, T_VAL)])
    out = wd.header_check(_train([(1, 10), (1, 11)]), real, T_VAL)
    assert out["scopes"]["goc"]["missing"] == 1
    assert not wd.passed(out)


def test_header_check_computes_no_flags_when_window_fails(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("không được tính cờ")

    monkeypatch.setattr(wd, "pair_flags", boom)
    fake = _reviews([(-1, -1, 99, T_VAL)])
    out = wd.header_check(_train([(-1, 99)]), _reviews([(1, 1, 10, 5)]), T_VAL, fake_reviews=fake)
    assert out["scopes"] is None
    assert not wd.passed(out)


def test_header_check_runs_full_flag_chain_in_order(monkeypatch):
    calls = []
    for mod, name in [(flags_mod, "train_window"), (trust_mod, "flag_reviews"), (wd, "attach_flags")]:
        def spy(*a, _f=getattr(mod, name), _n=name, **k):
            calls.append(_n)
            return _f(*a, **k)

        monkeypatch.setattr(mod, name, spy)
    fake = _reviews([(-1, -1, 99, 6)])
    wd.header_check(_train([(1, 10), (-1, 99)]), _reviews([(1, 1, 10, 5)]), T_VAL, fake_reviews=fake)
    assert calls == ["flag_reviews", "train_window", "attach_flags"]


def test_locked_lambda_unchanged():
    assert config.TRUST_LAMBDA == {"dup_content": 0.0, "promo": 0.13, "burst": 0.033}
