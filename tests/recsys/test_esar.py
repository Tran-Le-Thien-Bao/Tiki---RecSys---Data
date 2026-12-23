"""Test trọng số ESAR M3–M6 (docs/ESAR_V2_PROPOSAL.md mục 3, 4.2, 6) trên dữ liệu giả, không đọc data/."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from recsys import config
from recsys.experiments import stage2
from recsys.mitigation import esar
from recsys.mitigation.trust import apply_mitigation, trust_weight
from recsys.models.mf_bce import MFBCE
from recsys.schema import INTERACTION_COLUMNS, RunConfig

FLAGS = list(config.FLAG_NAMES)
LAM = {"dup_content": 0.0, "promo": 0.13, "burst": 0.033}
COUNTS = {"dup_content": 100, "promo": 100, "burst": 30}
BIG_LAM = {"dup_content": 0.5, "promo": 0.9, "burst": 0.6}   # đủ lớn để chạm sàn ε
P = {"tau": 5.0, "alpha": 1.0, "eps": 0.05}


def random_train(n_users: int = 60, n_items: int = 40, seed: int = 0) -> pd.DataFrame:
    """Lịch sử dài ngắn khác nhau, cờ ngẫu nhiên, dòng xáo trộn và index không liên tục."""
    rng = np.random.default_rng(seed)
    rows = [(u, int(p)) for u in range(n_users)
            for p in rng.choice(n_items, size=int(rng.integers(1, 12)), replace=False)]
    df = pd.DataFrame(rows, columns=["user_id", "product_id"])
    for name, rate in zip(FLAGS, (0.2, 0.3, 0.3)):
        df[name] = rng.random(len(df)) < rate
    df["is_fake"] = rng.random(len(df)) < 0.5
    return df.sample(frac=1.0, random_state=seed)


def all_weights(train: pd.DataFrame, lam=LAM, **kw) -> dict[str, np.ndarray]:
    p = {**P, **kw}
    return {
        "esar_v1": esar.esar_v1_weight(train, lam, **p),
        "esar_v2": esar.esar_v2_weight(train, lam, COUNTS, kappa=30.0, **p),
        "esar_m5": esar.budget_matched_trust_weight(train, lam, COUNTS, kappa=30.0, **p),
        "esar_m6": esar.fixed_interp_weight(train, lam, c0=0.5, **p),
    }


def set_confidence(monkeypatch: pytest.MonkeyPatch, value: float) -> None:
    """Ép c_ui = hằng số để kiểm tra biên của M4."""
    monkeypatch.setattr(esar, "evidence_confidence", lambda train, *a, **k: np.full(len(train), value))


# ---------------------------------------------------------------- thành phần
def test_n_u_dem_san_pham_khac_nhau_va_giu_thu_tu_dong():
    train = pd.DataFrame({"user_id": [7, 1, 7, -1, 7], "product_id": [10, 10, 11, 5, 10]}, index=[3, 3, 0, 9, 1])
    assert esar.user_history_counts(train).tolist() == [2, 1, 2, 1, 2]


def test_base_penalty_chan_tren_1_va_tu_choi_lambda_tam(monkeypatch):
    train = pd.DataFrame({"dup_content": [False, True], "promo": [True, True], "burst": [False, True]})
    assert esar.base_penalty(train, LAM) == pytest.approx([0.13, 0.163])
    assert esar.base_penalty(train, BIG_LAM) == pytest.approx([0.9, 1.0])
    monkeypatch.setattr(config, "TRUST_LAMBDA_IS_PROVISIONAL", True)
    with pytest.raises(RuntimeError):
        esar.base_penalty(train)


def test_confidence_tinh_tay():
    train = pd.DataFrame({"dup_content": [True, False, False, True], "promo": [False, True, False, True],
                          "burst": [False, False, True, True]})
    r_promo, r_burst = 100 / 130, 30 / 60
    both = (0.13 * r_promo + 0.033 * r_burst) / 0.163
    assert esar.evidence_confidence(train, LAM, COUNTS, 30.0) == pytest.approx([0.0, r_promo, r_burst, both])
    # Độ nhạy: chỉ dùng nhãn trước mốc t_val
    before = {"dup_content": 66, "promo": 79, "burst": 21}
    assert esar.evidence_confidence(train, LAM, before, 30.0)[1:3] == pytest.approx([79 / 109, 21 / 51])


def test_confidence_co_phat_nhung_khong_co_nhan_thi_bao_loi():
    train = random_train()
    for counts in ({**COUNTS, "burst": 0}, {**COUNTS, "burst": np.inf}, {"promo": 100}):
        with pytest.raises(ValueError, match="burst"):
            esar.evidence_confidence(train, LAM, counts, 30.0)
    # λ = 0 thì cờ không đóng góp mức phạt, thiếu nhãn không ảnh hưởng
    c = esar.evidence_confidence(train, LAM, {"promo": 100, "burst": 30}, 30.0)
    np.testing.assert_array_equal(c, esar.evidence_confidence(train, LAM, COUNTS, 30.0))


def test_tham_so_dung_ban_khoa_e1c():
    """Khóa E1c: α = 1, τ = 5, κ = 40, nhãn hợp lệ trước t_val; trùng hằng số chẩn đoán B4.5."""
    from recsys.experiments import b45_tables as b45

    assert (config.ESAR_ALPHA, config.ESAR_TAU, config.ESAR_KAPPA) == (1.0, 5.0, 40.0) == (b45.ALPHA, b45.TAU, b45.KAPPA)
    assert config.ESAR_LABEL_COUNTS == {"dup_content": 66, "promo": b45.M_PROMO, "burst": b45.M_BURST}
    assert config.ESAR_C0 is None and not config.ESAR_IS_PROVISIONAL


def test_khop_cong_thuc_chan_doan_b45():
    """Trọng số huấn luyện M3, M4, M6 trùng công thức B4.5 tính độc lập; M5 và M6 khớp ngân sách M4."""
    from recsys.experiments import b45_tables as b45

    rows = [(u, p, False, (u + p) % 3 == 0, (u * p) % 4 == 1) for u in range(12) for p in range(1 + u % 7)]
    train = pd.DataFrame(rows, columns=["user_id", "product_id", *FLAGS])
    ref, c0 = b45.add_weights(train)
    for name, col in (("esar_v1", "w3"), ("esar_v2", "w4"), ("esar_m6", "w6")):
        np.testing.assert_allclose(esar.esar_weight(train, name), ref[col], atol=1e-6)
    assert esar.esar_stats(train, "esar_m6")["c0"] == pytest.approx(c0)
    for name in ("esar_m5", "esar_m6"):
        stats = esar.esar_stats(train, name)
        assert abs(stats["budget_diff"]) < 1e-6 * len(train) and stats["target_budget"] > 0


# ---------------------------------------------------------------- biên toán học M3, M4
def test_bang_so_hoc_muc_3_2(monkeypatch):
    """n_u = 2, τ = 5, α = 1: đúng bảng mục 3.2, mỗi user mang một kiểu cờ."""
    kinds = [(True, False, False), (False, True, False), (False, False, True), (True, True, True)]
    rows = [(u, p, *k) for u, k in enumerate(kinds) for p in (1, 2)]
    train = pd.DataFrame(rows, columns=["user_id", "product_id", *FLAGS])
    set_confidence(monkeypatch, 0.0)
    c0 = esar.esar_v2_weight(train, LAM, COUNTS, kappa=30.0, **P)[::2]
    set_confidence(monkeypatch, 1.0)
    c1 = esar.esar_v2_weight(train, LAM, COUNTS, kappa=30.0, **P)[::2]
    assert c0 == pytest.approx([1.0, 0.9629, 0.9906, 0.9534], abs=5e-5)
    assert c1 == pytest.approx([1.0, 0.8700, 0.9670, 0.8370], abs=5e-5)
    assert c0 - c1 == pytest.approx([0.0, 0.0929, 0.0236, 0.1164], abs=5e-5)


@pytest.mark.parametrize("lam", [LAM, BIG_LAM])
def test_c0_khop_v1_va_c1_khop_trust(monkeypatch, lam):
    train = random_train()
    set_confidence(monkeypatch, 0.0)
    np.testing.assert_allclose(esar.esar_v2_weight(train, lam, COUNTS, kappa=30.0, **P),
                               esar.esar_v1_weight(train, lam, **P), atol=1e-7)
    set_confidence(monkeypatch, 1.0)
    np.testing.assert_allclose(esar.esar_v2_weight(train, lam, COUNTS, kappa=30.0, **P),
                               trust_weight(train, lam), atol=1e-7)


@pytest.mark.parametrize("lam", [LAM, BIG_LAM])
def test_thu_tu_trust_v2_v1(lam):
    train = random_train()
    w_trust = trust_weight(train, lam)
    w = all_weights(train, lam)
    assert np.all(w_trust <= w["esar_v2"] + 1e-7)
    assert np.all(w["esar_v2"] <= w["esar_v1"] + 1e-7)
    assert np.any(w_trust < w["esar_v2"]) and np.any(w["esar_v2"] < w["esar_v1"])


def test_chan_san_sau_noi_suy():
    """n_u = 5 = τ → g = 1/2; s = 1, α = 1.5, c = 1/2 → 1 − 1.5·0.75 < 0 → ε.
    Nếu nội suy hai trọng số đã chặn thì ra 0.5·0.05 + 0.5·0.25 = 0.15."""
    train = pd.DataFrame({"user_id": [1] * 5, "product_id": range(5),
                          "dup_content": False, "promo": True, "burst": False})
    w = esar.fixed_interp_weight(train, {"promo": 1.0}, c0=0.5, tau=5.0, alpha=1.5, eps=0.05)
    assert w == pytest.approx([0.05] * 5)


# ---------------------------------------------------------------- tính chất chung M3–M6
@pytest.mark.parametrize("lam", [LAM, BIG_LAM])
@pytest.mark.parametrize("alpha", [0.0, 1.0, 1.5])
def test_kieu_mien_gia_tri_va_s0_cho_w1(lam, alpha):
    train = random_train()
    unpunished = esar.base_penalty(train, lam) == 0
    assert unpunished.any()
    for name, w in all_weights(train, lam, alpha=alpha).items():
        assert w.dtype == np.float32 and w.shape == (len(train),), name
        assert np.isfinite(w).all() and w.min() >= 0.05 and w.max() <= 1.0, name
        assert np.all(w[unpunished] == 1.0), name


def test_dao_thu_tu_dong_thi_trong_so_dao_theo():
    train = random_train()
    perm = np.random.default_rng(1).permutation(len(train))
    base, shuffled = all_weights(train), all_weights(train.iloc[perm])
    for name in base:
        np.testing.assert_allclose(shuffled[name], base[name][perm], atol=1e-7, err_msg=name)


def test_khong_doc_is_fake():
    train = random_train()
    base = all_weights(train)
    for other in (train.assign(is_fake=~train["is_fake"]), train.drop(columns="is_fake")):
        for name, w in all_weights(other).items():
            np.testing.assert_array_equal(w, base[name], err_msg=name)


def test_train_rong_va_train_khong_co_co():
    train = random_train()
    empty = train.iloc[:0]
    for name, w in all_weights(empty).items():
        assert w.shape == (0,) and w.dtype == np.float32, name
    assert esar.budget_matched_c0(empty, LAM, COUNTS, tau=5.0, kappa=30.0) == 0.0

    clean = train.assign(**{c: False for c in FLAGS})
    for name, w in all_weights(clean).items():
        assert np.all(w == 1.0), name


def test_tham_so_khong_hop_le():
    train = random_train()
    for bad in ({"tau": 0.0}, {"tau": -1.0}, {"alpha": -0.1}, {"alpha": np.nan}, {"eps": 0.0}):
        with pytest.raises(ValueError):
            esar.esar_v1_weight(train, LAM, **{**P, **bad})
    with pytest.raises(ValueError):
        esar.evidence_confidence(train, LAM, COUNTS, 0.0)
    with pytest.raises(ValueError):
        esar.fixed_interp_weight(train, LAM, c0=1.1, **P)


# ---------------------------------------------------------------- M5
@pytest.mark.parametrize("lam, tau, alpha, floored", [
    (LAM, 5.0, 1.0, False), (BIG_LAM, 5.0, 1.0, False), (BIG_LAM, 0.1, 1.0, True), (BIG_LAM, 5.0, 1.5, True)])
def test_m5_khop_ngan_sach_m4(lam, tau, alpha, floored):
    train = random_train()
    p = {**P, "tau": tau, "alpha": alpha}
    w4 = esar.esar_v2_weight(train, lam, COUNTS, kappa=30.0, **p)
    w5, st = esar.budget_matched_trust_weight_with_stats(train, lam, COUNTS, kappa=30.0, **p)
    b4 = np.sum(1.0 - w4.astype(float))
    assert b4 > 0
    assert st["target_budget"] == pytest.approx(b4, abs=1e-4)
    assert np.sum(1.0 - w5.astype(float)) == pytest.approx(b4, abs=1e-4)
    assert abs(st["budget_diff"]) < 1e-9
    assert 0 < st["beta"] <= alpha
    assert bool((w5 <= np.float32(0.05)).any()) is floored
    if not floored:
        assert st["beta"] == pytest.approx(b4 / esar.base_penalty(train, lam).sum(), abs=1e-5)
    np.testing.assert_array_equal(w5, esar.budget_matched_trust_weight(train, lam, COUNTS, kappa=30.0, **p))


def test_m5_ngan_sach_bang_0():
    train = random_train()
    for df, alpha in ((train.assign(**{c: False for c in FLAGS}), 1.0), (train, 0.0)):
        w, st = esar.budget_matched_trust_weight_with_stats(df, LAM, COUNTS, kappa=30.0, **{**P, "alpha": alpha})
        assert np.all(w == 1.0)
        assert st == {"beta": 0.0, "target_budget": 0.0, "actual_budget": 0.0, "budget_diff": 0.0}


# ---------------------------------------------------------------- M6
def test_m6_khop_m4_khi_c_hang():
    """Chỉ có cờ promo → c_ui = 100/130 ở mọi cặp chịu phạt → M6 với đúng hằng số đó trùng M4."""
    train = random_train().assign(burst=False)
    w4 = esar.esar_v2_weight(train, LAM, COUNTS, kappa=30.0, **P)
    np.testing.assert_allclose(esar.fixed_interp_weight(train, LAM, c0=100 / 130, **P), w4, atol=1e-7)
    assert esar.budget_matched_c0(train, LAM, COUNTS, tau=5.0, kappa=30.0) == pytest.approx(100 / 130)


def test_budget_matched_c0_khop_ngan_sach_khi_chua_cham_san():
    train = random_train()
    c0 = esar.budget_matched_c0(train, LAM, COUNTS, tau=5.0, kappa=30.0)
    assert 0.5 < c0 < 100 / 130   # nằm giữa r_burst và r_promo
    w4 = esar.esar_v2_weight(train, LAM, COUNTS, kappa=30.0, **P).astype(float)
    w6 = esar.fixed_interp_weight(train, LAM, c0=c0, **P).astype(float)
    assert np.sum(1 - w6) == pytest.approx(np.sum(1 - w4), abs=1e-4)
    assert not np.allclose(w4, w6, atol=1e-4)


# ---------------------------------------------------------------- tích hợp
def test_apply_mitigation_dung_tham_so_config():
    train = random_train()
    expected = {
        "esar_v1": esar.esar_v1_weight(train),
        "esar_v2": esar.esar_v2_weight(train),
        "esar_m5": esar.budget_matched_trust_weight(train),
        "esar_m6": esar.fixed_interp_weight(train),
    }
    assert set(expected) == set(esar.ESAR_MITIGATIONS)
    for name, w_exp in expected.items():
        out, w = apply_mitigation(train, name)
        assert out is train
        np.testing.assert_array_equal(w, w_exp, err_msg=name)
        model = MFBCE(factors=4, epochs=1, batch_size=64).fit(out, sample_weight=w, seed=0)
        assert np.isfinite(model.score([0, 1])).all(), name


def test_esar_params_chi_ghi_tham_so_co_anh_huong():
    assert all(esar.esar_params(m) is None for m in (None, "filter", "trust", "tce", "rce"))
    assert "kappa" not in esar.esar_params("esar_v1") and "c0" not in esar.esar_params("esar_v2")
    assert {"kappa", "label_counts"} <= set(esar.esar_params("esar_m5"))
    assert "c0" in esar.esar_params("esar_m6")


@pytest.fixture
def stage2_kwargs(tmp_path: Path) -> dict:
    """Bộ dữ liệu giả nhỏ trên đĩa cho stage2.run_config; một phần review chứa từ khóa promo."""
    rng = np.random.default_rng(0)
    pairs = [(u, int(p)) for u in range(80) for p in 1000 + rng.choice(60, size=4, replace=False)]
    ts = 1_700_000_000 + np.arange(len(pairs)) * 7200
    train = pd.DataFrame(pairs, columns=["user_id", "product_id"])
    train = train.assign(ts=ts, rating=5, n_reviews=1, is_fake=False).astype(INTERACTION_COLUMNS)
    t_val = int(ts.max()) + 1
    seen = set(pairs)
    val = pd.DataFrame([(u, next(p for p in range(1000, 1060) if (u, p) not in seen and p in set(train["product_id"])))
                        for u in range(20)], columns=["user_id", "product_id"])
    val = val.assign(ts=t_val + 10, rating=5, n_reviews=1, is_fake=False).astype(INTERACTION_COLUMNS)
    reviews = pd.DataFrame({
        "review_id": np.arange(len(train)), "user_id": train["user_id"], "product_id": train["product_id"],
        "title": "", "content": [f"nhắn zalo {i}" if i % 3 == 0 else f"ổn {i}" for i in range(len(train))],
        "created_at": train["ts"], "had_phone": False,
    })
    sp_dir = tmp_path / "splits" / "all_0core"
    sp_dir.mkdir(parents=True)
    train.to_parquet(sp_dir / "train.parquet", index=False)
    val.to_parquet(sp_dir / "val.parquet", index=False)
    val.to_parquet(sp_dir / "test.parquet", index=False)
    reviews.to_parquet(tmp_path / "reviews.parquet", index=False)
    return {"root": tmp_path / "results", "t_val": t_val, "splits_dir": tmp_path / "splits",
            "attacks_dir": tmp_path / "attacks", "reviews_path": tmp_path / "reviews.parquet",
            "products_path": tmp_path / "khong_co.parquet"}


def esar_cfg(mitigation: str | None, **kw) -> RunConfig:
    return RunConfig(stage="stage2", model="mf_bce", seed=0, mitigation=mitigation,
                     params={"factors": 4, "epochs": 1}, **kw)


@pytest.mark.parametrize("attack, level", [(None, 0.0), ("observed", 0.05)])
@pytest.mark.parametrize("mitigation", esar.ESAR_MITIGATIONS)
def test_stage2_run_config_ca_4_bien_phap(stage2_kwargs, mitigation, attack, level):
    cfg = esar_cfg(mitigation, attack=attack, attack_level=level)
    res = stage2.run_config(cfg, **stage2_kwargs)
    assert np.isfinite(res["metrics"]["ndcg@10"])
    saved = json.loads((stage2_kwargs["root"] / "stage2" / cfg.run_id / "summary.json").read_text(encoding="utf-8"))
    assert saved["mitigation_params"] == esar.esar_params(mitigation)
    assert saved["config"]["mitigation"] == mitigation
    stats = saved["mitigation_stats"]
    if mitigation == "esar_m5":
        assert stats["target_budget"] > 0 and abs(stats["budget_diff"]) < 1e-9
    elif mitigation == "esar_m6":
        assert 0 <= stats["c0"] <= 1 and abs(stats["budget_diff"]) < 1e-4
    else:
        assert stats is None


def test_stage2_truyen_dung_trong_so_vao_mo_hinh(stage2_kwargs, monkeypatch):
    """sample_weight tới fit() phải là trọng số ESAR và có cặp bị phạt thật (w < 1)."""
    got = {}
    real_fit = MFBCE.fit

    def spy(self, train, **kw):
        got.update(train=train, w=kw["sample_weight"])
        return real_fit(self, train, **kw)

    monkeypatch.setattr(MFBCE, "fit", spy)
    stage2.run_config(esar_cfg("esar_v2"), **stage2_kwargs)
    assert (got["w"] < 1).any()
    np.testing.assert_array_equal(got["w"], esar.esar_v2_weight(got["train"]))


def test_stage2_doi_tham_so_esar_thi_chay_lai(stage2_kwargs, monkeypatch):
    cfg = esar_cfg("esar_v1")
    assert not stage2.run_config(cfg, **stage2_kwargs).get("skipped")
    assert stage2.run_config(cfg, **stage2_kwargs)["skipped"] is True
    monkeypatch.setattr(config, "ESAR_C0", 0.9)      # không ảnh hưởng V1
    assert stage2.run_config(cfg, **stage2_kwargs)["skipped"] is True
    monkeypatch.setattr(config, "ESAR_TAU", 2.0)
    res = stage2.run_config(cfg, **stage2_kwargs)
    assert not res.get("skipped") and res["mitigation_params"]["tau"] == 2.0


def test_stage2_chan_test_khi_tham_so_con_tam(stage2_kwargs, monkeypatch):
    monkeypatch.setattr(config, "ESAR_IS_PROVISIONAL", True)
    with pytest.raises(RuntimeError, match="còn tạm"):
        stage2.run_config(esar_cfg("esar_v2", eval_split="test"), **stage2_kwargs)
    # Biện pháp khác không bị ảnh hưởng; ESAR chạy được sau khi chốt (test.parquet ở đây là dữ liệu giả)
    stage2.run_config(esar_cfg("trust", eval_split="test"), **stage2_kwargs)
    monkeypatch.setattr(config, "ESAR_IS_PROVISIONAL", False)
    stage2.run_config(esar_cfg("esar_v2", eval_split="test"), **stage2_kwargs)


def test_danh_sach_chay_theo_khoa_e1c():
    """2b chỉ thêm M3; M4–M6 chỉ có ở phần 2m (72 lượt với 3 seed), không trùng lượt nào của 2a, 2b."""
    part = {p: stage2.stage2_configs(p, seeds=(0, 1, 2)) for p in ("2a", "2b", "2m")}
    assert {c.mitigation for c in part["2b"]} & set(esar.ESAR_MITIGATIONS) == {"esar_v1"}
    assert len(part["2m"]) == 72
    assert {c.attack for c in part["2m"]} == {None, "mech_random"}
    assert len({c.run_id for cs in part.values() for c in cs}) == sum(map(len, part.values()))
