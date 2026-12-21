"""Test A3 + thiết bị (Bước 2, mục 2.2): mẫu âm vector hóa, exclude_history, device (dữ liệu giả, không đọc data/)."""
from __future__ import annotations

import numpy as np
import pytest
import scipy.sparse as sp
import torch

from recsys.models._torch_mf import NEG_MAX_TRIES, _is_seen, positive_keys, resolve_device, sample_negatives
from recsys.models.bpr import BPR
from recsys.models.mf_bce import MFBCE
from recsys.models.popular import Popular


def _old_sample_negatives(u_pos, R, n_items, neg_per_pos, rng):
    """Bản cũ trước A3 (lấy lại đúng 1 lần) để đối chiếu luồng ngẫu nhiên."""
    neg = rng.integers(0, n_items, size=(len(u_pos), neg_per_pos), dtype=np.int64)
    u_rep = np.repeat(u_pos, neg_per_pos)
    j_flat = neg.ravel()
    seen = np.asarray(R[u_rep, j_flat]).ravel() != 0
    if seen.any():
        j_flat[seen] = rng.integers(0, n_items, size=int(seen.sum()), dtype=np.int64)
        neg = j_flat.reshape(len(u_pos), neg_per_pos)
    return neg


def _random_R(n_users=50, n_items=30, density=0.3, seed=0) -> sp.csr_matrix:
    rng = np.random.default_rng(seed)
    dense = (rng.random((n_users, n_items)) < density).astype(np.float32)
    dense[0, :] = 1.0  # user 0 đã xem mọi sản phẩm
    return sp.csr_matrix(dense)


# ---------------------------------------------------------------- mẫu âm
def test_is_seen_matches_csr_lookup():
    R = _random_R()
    rng = np.random.default_rng(1)
    u = rng.integers(0, R.shape[0], size=2000)
    j = rng.integers(0, R.shape[1], size=2000)
    expected = np.asarray(R[u, j]).ravel() != 0
    np.testing.assert_array_equal(_is_seen(positive_keys(R), u, j, R.shape[1]), expected)


def test_positive_keys_bo_qua_so_0_luu_tuong_minh():
    R = sp.csr_matrix((np.array([1.0, 0.0], dtype=np.float32), (np.array([0, 1]), np.array([2, 3]))), shape=(2, 5))
    keys = positive_keys(R)
    np.testing.assert_array_equal(keys, np.array([0 * 5 + 2]))


def test_max_tries_1_giong_ban_cu():
    """max_tries=1 phải cho đúng kết quả bản cũ cùng seed → thay đổi chỉ đến từ các vòng lấy lại thêm."""
    R = _random_R()
    u_pos = np.random.default_rng(3).integers(1, R.shape[0], size=200).astype(np.int64)
    old = _old_sample_negatives(u_pos, R, R.shape[1], 4, np.random.default_rng(9))
    new = sample_negatives(u_pos, R, R.shape[1], 4, np.random.default_rng(9), max_tries=1)
    np.testing.assert_array_equal(old, new)


def test_lay_lai_nhieu_vong_het_trung():
    R = _random_R(density=0.5)
    u_pos = np.random.default_rng(4).integers(1, R.shape[0], size=500).astype(np.int64)
    neg = sample_negatives(u_pos, R, R.shape[1], 4, np.random.default_rng(5), max_tries=200)
    u_rep = np.repeat(u_pos, 4)
    assert not _is_seen(positive_keys(R), u_rep, neg.ravel(), R.shape[1]).any()


def test_mac_dinh_10_vong_it_trung_hon_ban_cu():
    R = _random_R(density=0.5)
    u_pos = np.random.default_rng(6).integers(1, R.shape[0], size=2000).astype(np.int64)
    keys, u_rep = positive_keys(R), np.repeat(u_pos, 4)
    old = _old_sample_negatives(u_pos, R, R.shape[1], 4, np.random.default_rng(7))
    new = sample_negatives(u_pos, R, R.shape[1], 4, np.random.default_rng(7))
    assert NEG_MAX_TRIES == 10
    assert _is_seen(keys, u_rep, new.ravel(), R.shape[1]).sum() < _is_seen(keys, u_rep, old.ravel(), R.shape[1]).sum()


def test_user_xem_het_san_pham_khong_treo():
    R = _random_R()
    u_pos = np.zeros(64, dtype=np.int64)  # user 0 đã xem mọi sản phẩm
    neg = sample_negatives(u_pos, R, R.shape[1], 4, np.random.default_rng(0))
    assert neg.shape == (64, 4)
    assert np.all((neg >= 0) & (neg < R.shape[1]))


def test_pos_keys_tinh_san_cho_cung_ket_qua():
    R = _random_R()
    u_pos = np.arange(1, 40, dtype=np.int64)
    a = sample_negatives(u_pos, R, R.shape[1], 3, np.random.default_rng(2))
    b = sample_negatives(u_pos, R, R.shape[1], 3, np.random.default_rng(2), pos_keys=positive_keys(R))
    np.testing.assert_array_equal(a, b)


# ---------------------------------------------------------------- exclude_history
def test_exclude_history_user_mat_het_lich_su(toy_interactions):
    """User 2 bị lọc hết tương tác → Popular coi là cold; exclude_history vẫn phải loại sp 10, 13 đã xem."""
    full = toy_interactions[toy_interactions["user_id"] > 0]
    filtered = full[full["user_id"] != 2]
    history = {int(u): set(map(int, g)) for u, g in full.groupby("user_id")["product_id"]}

    m = Popular().fit(filtered, seed=0)
    cu = m.recommend([2], k=5)
    assert 10 in cu[2]  # hành vi cũ: không biết user 2 đã xem 10
    moi = m.recommend([2], k=5, exclude_history=history)
    assert set(moi[2]).isdisjoint({10, 13})
    assert len(moi[2]) == len(m.item_ids) - len({10, 13} & set(m.item_ids))


def test_exclude_history_none_giu_hanh_vi_cu(toy_interactions):
    train = toy_interactions[toy_interactions["user_id"] > 0]
    m = Popular().fit(train, seed=0)
    assert m.recommend([1, 2, 3, 99], k=3) == m.recommend([1, 2, 3, 99], k=3, exclude_history=None)


def test_exclude_history_bo_qua_sp_khong_co_trong_train(toy_interactions):
    train = toy_interactions[toy_interactions["user_id"] > 0]
    m = Popular().fit(train, seed=0)
    recs = m.recommend([4], k=5, exclude_history={4: {10, 999999}})
    assert 10 not in recs[4] and len(recs[4]) > 0


def test_stage2_dung_duong_chinh_khi_co_exclude_history(toy_interactions):
    """Có A3 thì stage2 gọi thẳng recommend(exclude_history=...): mọi user (kể cả user 2 mất hết lịch sử) không nhận lại sp đã xem."""
    from recsys.experiments import stage2

    full = toy_interactions[toy_interactions["user_id"] > 0]
    filtered = full[full["user_id"] != 2]
    hist = stage2._build_exclude_history(full)
    m = Popular().fit(filtered, seed=0)
    users = [1, 2, 3, 4]
    direct = stage2._recommend_with_history(m, users, k=5, exclude_history=hist)
    for u in users:
        assert set(direct[u]).isdisjoint(hist[u])


# ---------------------------------------------------------------- device
def test_resolve_device():
    assert resolve_device("cpu").type == "cpu"
    assert resolve_device("auto").type == ("cuda" if torch.cuda.is_available() else "cpu")
    with pytest.raises(ValueError):
        resolve_device("tpu")


@pytest.mark.parametrize("cls", [MFBCE, BPR])
def test_device_sai_ten_bao_loi_ngay(cls):
    with pytest.raises(ValueError):
        cls(device="gpu")


@pytest.mark.skipif(torch.cuda.is_available(), reason="máy có GPU")
@pytest.mark.parametrize("cls", [MFBCE, BPR])
def test_cuda_khong_co_gpu_bao_loi_khi_fit(cls, toy_interactions):
    with pytest.raises(RuntimeError):
        cls(factors=4, epochs=1, batch_size=4, device="cuda").fit(toy_interactions, seed=0)


@pytest.mark.parametrize("cls", [MFBCE, BPR])
def test_device_cpu_mac_dinh_va_ghi_device_used(cls, toy_interactions):
    a = cls(factors=8, lr=1e-2, epochs=2, batch_size=4).fit(toy_interactions, seed=3)
    b = cls(factors=8, lr=1e-2, epochs=2, batch_size=4, device="cpu").fit(toy_interactions, seed=3)
    assert a.device == "cpu" and a.device_used == "cpu" and b.device_used == "cpu"
    np.testing.assert_array_equal(a.score([1, 2, 3]), b.score([1, 2, 3]))


@pytest.mark.skipif(not torch.cuda.is_available(), reason="cần GPU CUDA")
@pytest.mark.parametrize("cls", [MFBCE, BPR])
def test_cuda_chay_duoc_va_tat_dinh(cls, toy_interactions):
    a = cls(factors=8, lr=1e-2, epochs=2, batch_size=4, device="cuda").fit(toy_interactions, seed=3)
    b = cls(factors=8, lr=1e-2, epochs=2, batch_size=4, device="cuda").fit(toy_interactions, seed=3)
    assert a.device_used == "cuda"
    np.testing.assert_array_equal(a.score([1, 2, 3]), b.score([1, 2, 3]))
