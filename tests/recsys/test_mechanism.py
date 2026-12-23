"""Test bộ sinh cơ chế mechanism_n2 trên dữ liệu giả."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from recsys import config
from recsys.attacks.generate import generate_attack
from recsys.attacks.mechanism import MECHANISM_TYPES, generate_any, generate_mechanism
from recsys.mitigation.trust import attach_flags, pair_flags
from recsys.schema import INTERACTION_COLUMNS

T0 = 1_600_000_000


@pytest.fixture
def train() -> pd.DataFrame:
    """1000 người, mỗi người 1 sản phẩm trong 60 sản phẩm."""
    rows = [(u, 100 + u % 60, T0 + u, 5, 1, False) for u in range(1000)]
    return pd.DataFrame(rows, columns=list(INTERACTION_COLUMNS)).astype(INTERACTION_COLUMNS)


@pytest.fixture
def targets() -> pd.DataFrame:
    return pd.DataFrame({"product_id": [110, 111, 112, 113], "group": ["unpopular"] * 2 + ["mid"] * 2, "popularity": 1})


@pytest.mark.parametrize("attack", MECHANISM_TYPES)
def test_co_bat_dung_nhom(train, targets, attack):
    atk = generate_mechanism(train, targets, attack, 0.05, 0)
    base = generate_attack(train, targets, attack.removeprefix("mech_"), 0.05, 0)
    keys = ["user_id", "product_id", "ts"]
    pd.testing.assert_frame_equal(atk.interactions[keys], base.interactions[keys])
    assert atk.reviews["review_id"].is_unique and (atk.reviews["review_id"] < 0).all()

    real = pd.DataFrame({"review_id": range(len(train)), "user_id": train["user_id"], "product_id": train["product_id"],
                         "title": "", "content": "", "created_at": train["ts"], "had_phone": False})
    f = attach_flags(atk.interactions, pair_flags(real, t_val=T0 + 10**6, fake_reviews=atk.reviews))
    on_tgt = f["product_id"].isin(targets["product_id"])
    group = ((config.FAKE_USER_ID_START - f["user_id"]) // len(targets)) % 2
    assert (f["promo"] == (on_tgt & (group == 0))).all()
    assert (f["burst"] == (on_tgt & (group == 1))).all()
    assert (f["n_reviews"] == np.where(f["burst"], 2, 1)).all()
    assert (f.groupby("user_id")["product_id"].nunique() == 2).all()


def test_long_nhau_can_bang_va_tat_dinh(train, targets):
    small, big = (generate_mechanism(train, targets, "mech_random", lv, 0) for lv in (0.01, 0.05))
    n = len(small.interactions)
    pd.testing.assert_frame_equal(small.interactions, big.interactions.iloc[:n])
    assert abs(big.info["n_promo_profiles"] - big.info["n_burst_profiles"]) <= len(targets)
    again = generate_any(train, targets, "mech_random", 0.05, 0)
    pd.testing.assert_frame_equal(big.reviews, again.reviews)
    with pytest.raises(ValueError):
        generate_mechanism(train, targets, "random", 0.05, 0)
