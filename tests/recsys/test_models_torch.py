"""Unit test cho 3 mô hình B2: MFBCE, BPR, LightFMModel (dùng dữ liệu giả, không đọc data/)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import scipy.sparse as sp
import torch
import torch.nn.functional as F

from bigdata.runner import available_models
from recsys.models._torch_mf import sample_negatives
from recsys.models.bpr import BPR, weighted_bpr
from recsys.models.lightfm_model import LightFMModel, build_item_feature_matrix
from recsys.models.mf_bce import MFBCE, weighted_bce


@pytest.fixture
def toy_item_features() -> pd.DataFrame:
    """Đặc trưng sản phẩm giả cho 4/5 sản phẩm trong toy_interactions (sp 14 cố tình thiếu để test fallback)."""
    return pd.DataFrame({
        "product_id": [10, 11, 12, 13],
        "category": ["sach", "sach", "dien_tu", "gia_dung"],
        "brand_name": ["NXB A", None, "Sony", ""],
    })


def _make_model(cls):
    if cls is MFBCE:
        return MFBCE(factors=8, lr=1e-2, epochs=2, batch_size=4)
    if cls is BPR:
        return BPR(factors=8, lr=1e-2, epochs=2, batch_size=4)
    return LightFMModel(no_components=8, loss="warp", epochs=2)


# 1. Chạy được + đúng shape
@pytest.mark.parametrize("model_cls", [MFBCE, BPR, LightFMModel])
def test_models_fit_and_score_shape(model_cls, toy_interactions, toy_item_features):
    m = _make_model(model_cls).fit(toy_interactions, item_features=toy_item_features, seed=0)
    scores = m.score([1, 2, 3], [10, 11, 12, 13])
    assert scores.shape == (3, 4)
    assert np.all(np.isfinite(scores))


# 2. Tất định: cùng seed giống hệt, khác seed thì khác
@pytest.mark.parametrize("model_cls", [MFBCE, BPR, LightFMModel])
def test_models_deterministic_seed(model_cls, toy_interactions, toy_item_features):
    m1 = _make_model(model_cls).fit(toy_interactions, item_features=toy_item_features, seed=7)
    m2 = _make_model(model_cls).fit(toy_interactions, item_features=toy_item_features, seed=7)
    m3 = _make_model(model_cls).fit(toy_interactions, item_features=toy_item_features, seed=99)

    s1 = m1.score([1, 2, 3])
    s2 = m2.score([1, 2, 3])
    s3 = m3.score([1, 2, 3])

    np.testing.assert_array_equal(s1, s2)
    assert not np.array_equal(s1, s3)


# 3. Loại sản phẩm đã xem
@pytest.mark.parametrize("model_cls", [MFBCE, BPR, LightFMModel])
def test_models_recommend_excludes_seen(model_cls, toy_interactions, toy_item_features):
    m = _make_model(model_cls).fit(toy_interactions, item_features=toy_item_features, seed=0)
    recs = m.recommend([1, 2, 3], k=3)
    for u in (1, 2, 3):
        seen = set(toy_interactions.loc[toy_interactions["user_id"] == u, "product_id"])
        assert set(recs[u]).isdisjoint(seen)
        assert len(recs[u]) > 0


# 4. Dùng đúng trọng số w ở hàm loss (MF-BCE & BPR)
def test_weighted_bce_loss_behavior():
    logits = torch.tensor([1.2, -0.8, 0.5, -1.5], dtype=torch.float32)
    labels = torch.tensor([1.0, 1.0, 0.0, 0.0], dtype=torch.float32)

    # w = 1 cho mọi mẫu -> bằng BCE chuẩn
    ones = torch.ones_like(logits)
    assert torch.allclose(
        weighted_bce(logits, labels, ones),
        F.binary_cross_entropy_with_logits(logits, labels, reduction="mean"),
    )

    # w = 0 cho mẫu dương đầu -> mẫu đó đóng góp đúng 0 (bất kể logit của nó đổi bao nhiêu)
    w_zero_first = torch.tensor([0.0, 1.0, 1.0, 1.0], dtype=torch.float32)
    logits_alt = logits.clone()
    logits_alt[0] = -10.0
    assert torch.allclose(
        weighted_bce(logits, labels, w_zero_first),
        weighted_bce(logits_alt, labels, w_zero_first),
    )

    # Mẫu âm luôn giữ trọng số 1 dù truyền giá trị khác ở vị trí âm
    w_neg_changed = torch.tensor([1.0, 1.0, 0.0, 5.0], dtype=torch.float32)
    assert torch.allclose(
        weighted_bce(logits, labels, w_neg_changed),
        weighted_bce(logits, labels, ones),
    )


def test_weighted_bpr_loss_behavior():
    pos = torch.tensor([0.9, -0.4, 0.2], dtype=torch.float32)
    neg = torch.tensor([-0.2, 0.7, -0.5], dtype=torch.float32)

    # w = 1 -> bằng BPR chuẩn
    ones = torch.ones_like(pos)
    expected = -F.logsigmoid(pos - neg).mean()
    assert torch.allclose(weighted_bpr(pos, neg, ones), expected)

    # w = 0 cho cặp đầu -> cặp đầu đóng góp đúng 0
    w_zero_first = torch.tensor([0.0, 1.0, 1.0], dtype=torch.float32)
    pos_alt = pos.clone()
    pos_alt[0] = -9.0
    assert torch.allclose(
        weighted_bpr(pos, neg, w_zero_first),
        weighted_bpr(pos_alt, neg, w_zero_first),
    )


# 5. Mẫu âm: đúng neg_per_pos và lặp lại theo seed
def test_sample_negatives_shape_and_seed():
    R = sp.csr_matrix(
        ([1.0, 1.0, 1.0], ([0, 0, 1], [0, 1, 2])),
        shape=(2, 10),
        dtype=np.float32,
    )
    u_pos = np.array([0, 0, 1], dtype=np.int64)
    n1 = sample_negatives(u_pos, R, n_items=10, neg_per_pos=4, rng=np.random.default_rng(12))
    n2 = sample_negatives(u_pos, R, n_items=10, neg_per_pos=4, rng=np.random.default_rng(12))
    assert n1.shape == (3, 4)
    assert np.all((n1 >= 0) & (n1 < 10))
    np.testing.assert_array_equal(n1, n2)


# 6. LightFM: hỗ trợ user mới (cold), uses_weight=False, xử lý đặc trưng thiếu
def test_lightfm_cold_user_and_features(toy_interactions, toy_item_features):
    m = LightFMModel(no_components=8, loss="bpr", epochs=2)
    assert m.supports_cold is True
    assert m.uses_weight is False

    m.fit(toy_interactions, item_features=toy_item_features, seed=0)
    cold_scores = m.score([99999])
    assert cold_scores.shape == (1, len(m.item_ids))
    assert np.all(np.isfinite(cold_scores))
    cold_recs = m.recommend([99999], k=3)
    assert len(cold_recs[99999]) == 3

    # Kiểm tra ma trận đặc trưng: sp 14 không có trong bảng -> chỉ có 1 đặc trưng định danh (tổng hàng = 1)
    feat_mat = build_item_feature_matrix(m.item_ids, toy_item_features)
    idx_14 = m.item_index[14]
    idx_11 = m.item_index[11]  # có mặt trong bảng nhưng brand_name=None -> gán "unknown" -> tổng hàng = 3
    assert int(feat_mat[idx_14].sum()) == 1
    assert int(feat_mat[idx_11].sum()) == 3


# 7. Đăng ký runner Spark đủ 6 mô hình
def test_runner_available_models_has_all_six():
    models = set(available_models())
    assert {"popular", "itemknn", "als", "bpr", "mf_bce", "lightfm"}.issubset(models)

# 8. MF-BCE hỗ trợ cả loss='tce' và loss='rce' (B5/D1)
def test_mfbce_denoise_loss_interface(toy_interactions):
    m_tce = MFBCE(
        factors=4,
        epochs=2,
        batch_size=4,
        loss="tce",
        loss_params={"drop_rate": 0.2, "num_gradual": 4, "exponent": 1.0},
    )
    m_tce.fit(toy_interactions, seed=0)
    scores_tce = m_tce.score([1, 2])
    assert scores_tce.shape == (2, len(m_tce.item_ids))
    assert np.isfinite(scores_tce).all()

    m_rce = MFBCE(factors=4, epochs=2, batch_size=4, loss="rce", loss_params={"beta": 1.0})
    m_rce.fit(toy_interactions, seed=0)
    scores = m_rce.score([1, 2])
    assert scores.shape == (2, len(m_rce.item_ids))
    assert np.isfinite(scores).all()
    with pytest.raises(ValueError):
        MFBCE(loss="unknown_loss")
