"""Test phép đo B4.5 theo ngưỡng đã khóa (docs/DS300_E2_Mau_B45.md) trên dữ liệu giả."""
from __future__ import annotations

from fractions import Fraction

import numpy as np
import pandas as pd
import pytest

from recsys import config
from recsys.experiments import b45_tables as b45


def frame(rows) -> pd.DataFrame:
    """Dòng: user_id, product_id, dup_content, promo, burst."""
    df = pd.DataFrame(rows, columns=["user_id", "product_id", *b45.FLAGS])
    return df.astype({c: bool for c in b45.FLAGS})


def base_metrics(**kw) -> dict:
    """Ô không có tín hiệu trên hồ sơ chèn, có mức phạt trên người gốc: nhãn B."""
    m = {"F": Fraction(0), "J": Fraction(0), "R": Fraction(1, 1000), "S": Fraction(1), "D": 0.0, "n_c_levels": 2,
         "n_c_levels_tgt": 0, "n_diff_m4_m6_tgt": 0, "equivalent": False, "n_diff_m4_m6": 5, "h_F_profile": None, "h_F_product": None, "h_D_profile": 0.01, "h_D_product": 0.01,
         "h_R": 0.01, "H_val_aff": 100, "H_val_aff_short": 50, "all_zero": False}
    return {**m, **kw}


# ---------------------------------------------------------------- trọng số
def test_trong_so_tinh_tay():
    f, c0 = b45.add_weights(frame([(1, 1, 0, 1, 0), (1, 2, 0, 0, 1), (2, 1, 0, 1, 1), (3, 1, 1, 0, 0)]))
    rp, rb = 79 / 119, 21 / 61
    c = [rp, rb, (130 * rp + 33 * rb) / 163]
    g = [2 / 7, 2 / 7, 1 / 6]
    s = [0.13, 0.033, 0.163]
    room = [si * (1 - gi) for si, gi in zip(s, g)]
    assert c0 == pytest.approx(sum(r * ci for r, ci in zip(room, c)) / sum(room))
    assert f["q"].tolist() == [130, 33, 163, 0]
    for col, a in (("w2", [1, 1, 1]), ("w3", g), ("w4", [gi + (1 - gi) * ci for gi, ci in zip(g, c)]),
                   ("w6", [gi + (1 - gi) * c0 for gi in g])):
        assert f[col].tolist() == pytest.approx([1 - si * ai for si, ai in zip(s, a)] + [1.0], abs=1e-7), col


def test_khong_phat_thi_c0_none_va_moi_trong_so_bang_1():
    f, c0 = b45.add_weights(frame([(1, 1, 1, 0, 0), (2, 1, 0, 0, 0)]))
    assert c0 is None and (f[["w2", "w3", "w4", "w6"]] == 1).all().all()


def test_c_hang_thi_m4_bang_m6():
    f, _ = b45.add_weights(frame([(u, p, 0, p == 1, 0) for u in range(5) for p in range(u + 1)]))
    np.testing.assert_allclose(f["w4"], f["w6"], atol=1e-12)


def test_lambda_khac_ban_khoa_thi_dung(monkeypatch):
    monkeypatch.setattr(config, "TRUST_LAMBDA", {"dup_content": 0.1, "promo": 0.13, "burst": 0.033})
    with pytest.raises(b45.GateError):
        b45.add_weights(frame([(1, 1, 0, 1, 0)]))


def test_dem_theo_delta_va_nan():
    d = b45.DELTA
    assert b45.count_diff(pd.Series([0.0, d * 0.99, d, d * 1.01])) == 1
    with pytest.raises(b45.GateError):
        b45.count_diff(pd.Series([0.0, np.nan]))


def test_ty_so_va_h_mau_so_0():
    assert b45.ratio(1, 0) is None and b45.concentration(pd.Series([0.0, 0.0])) is None
    assert b45.concentration(pd.Series(dtype=float)) is None
    assert b45.concentration(pd.Series([1.0, 3.0])) == 0.75


# ---------------------------------------------------------------- R chính xác và nhãn
def test_r_moi_nguoi_mot_phieu_va_dung_bang_b():
    """Một người bị phạt burst ở cặp duy nhất và 99 người không bị phạt → R đúng bằng b."""
    f, _ = b45.add_weights(frame([(u, 1, 0, 0, u == 0) for u in range(100)]))
    r, per_user = b45.mean_user_penalty(f)
    assert r == b45.B_MIN and len(per_user) == 100
    assert b45.decide(base_metrics(R=r)) == "B"
    # người có lịch sử dài không chi phối
    g, _ = b45.add_weights(frame([(0, p, 0, 0, 1) for p in range(9)] + [(1, 1, 0, 0, 0)]))
    assert b45.mean_user_penalty(g)[0] == Fraction(33, 2000)


def test_nhan_a():
    a = base_metrics(F=Fraction(1, 100), J=Fraction(1, 100), D=0.02, h_F_profile=0.05, h_F_product=0.1)
    assert b45.decide(a) == "A"
    for bad in ({"h_F_product": 0.11}, {"h_F_profile": None}, {"D": 0.009}, {"D": None}, {"n_c_levels": 1},
                {"n_diff_m4_m6": 0}, {"h_D_profile": 0.2}):
        assert b45.decide({**a, **bad}) == "Chưa phân định", bad


def test_nhan_b_va_cac_dieu_kien():
    assert b45.decide(base_metrics()) == "B"
    for bad in ({"H_val_aff": 33}, {"H_val_aff_short": 24}, {"h_R": 0.2}, {"S": Fraction(1, 2)}, {"J": b45.B_MIN}):
        assert b45.decide(base_metrics(**bad)) == "Chưa phân định", bad


def test_nhan_c():
    low = Fraction(1, 10_000)
    assert b45.decide(base_metrics(R=low, D=0.001)) == "C"
    assert b45.decide(base_metrics(R=low, D=0.5)) == "C"       # E1b: D của cặp gốc không chặn C ở Nhánh 1
    assert b45.decide(base_metrics(J=b45.B_MIN, D=0.0)) == "Chưa phân định"
    zero = base_metrics(R=Fraction(0), S=None, D=None, n_c_levels=0, all_zero=True, h_R=None)
    assert b45.decide(zero) == "C"


def test_nhanh_2_them_dieu_kien_tren_muc_tieu():
    a = base_metrics(F=Fraction(1, 100), J=Fraction(1, 100), D=0.02, h_F_profile=0.05, h_F_product=0.1)
    ok = {**a, "n_c_levels_tgt": 2, "n_diff_m4_m6_tgt": 3}
    assert b45.decide(ok, mechanism=True) == "A"
    for bad in ({"n_c_levels_tgt": 1}, {"n_diff_m4_m6_tgt": 0}):
        assert b45.decide({**ok, **bad}, mechanism=True) == "Chưa phân định"
    low = base_metrics(R=Fraction(1, 10_000), D=0.5)
    assert b45.decide(low, mechanism=True) == "Chưa phân định"
    assert b45.decide({**low, "equivalent": True}, mechanism=True) == "C"
    assert b45.decide({**low, "D": 0.001}, mechanism=True) == "C"


def test_dem_muc_c_tach_qua_delta():
    d = b45.DELTA
    assert b45.count_levels(pd.Series([0.3, 0.3 + d / 2, 0.6])) == 2
    assert b45.count_levels(pd.Series([0.3, 0.3])) == 1 and b45.count_levels(pd.Series(dtype=float)) == 0


def test_do_nhay_doi_nhan_thi_chua_phan_dinh():
    r = b45.B_MIN * Fraction(3, 2)      # đạt ở ×0,5 và ×1, trượt ở ×2
    got = b45.label_cell(base_metrics(R=r))
    assert got["by_factor"] == {"0.5": "B", "1.0": "B", "2.0": "C"} and got["label"] == "Chưa phân định"


def test_quyet_dinh_m3():
    m = {"n_diff_m3_m2": 9, "eta_sparse": 0.2, "dbar_s": 0.02, "mad_g": 0.06, "H32": 34}
    assert all(b45.decide_m3(m).values())
    assert not all(b45.decide_m3(m, {"mad_g": 2.0}).values())
    for bad in ({"H32": 33}, {"eta_sparse": None}, {"n_diff_m3_m2": 0}):
        assert not all(b45.decide_m3({**m, **bad}).values())


# ---------------------------------------------------------------- chốt toàn cục
def cells(labels: dict[str, list[str]], seed: int = 0, **kw) -> dict:
    return {f"{a}_{lv:g}_s{seed}": {"gate0": True, "label": x, "by_factor": {"1.0": x}, "blocked_by_h": False, **kw}
            for a, ls in labels.items() for lv, x in zip(config.ATTACK_LEVELS, ls)}


def test_chot_toan_cuc():
    allof = lambda x: {a: [x] * 3 for a in config.ATTACK_TYPES}  # noqa: E731
    assert b45.overall(cells(allof("C")), (0,))["direction"] == "C"
    assert b45.overall(cells(allof("B")), (0,))["direction"] == "B"
    mixed = {**allof("C"), "random": ["A", "A", "C"], "average": ["B", "B", "B"]}
    assert b45.overall(cells(mixed), (0,))["direction"] == "A"
    assert b45.overall(cells({**allof("C"), "random": ["B", "C", "C"]}), (0,))["direction"] == "Hoãn"
    broken = cells(allof("B"))
    broken["random_0.01_s0"] = {"gate0": False, "reason": "x"}
    assert b45.overall(broken, (0,))["direction"] == "Hoãn"


def test_nhieu_seed_can_2_tren_3():
    allof = lambda x: {a: [x] * 3 for a in config.ATTACK_TYPES}  # noqa: E731
    u = "Chưa phân định"
    ok = {**cells(allof("B"), 0), **cells(allof("B"), 1), **cells(allof(u), 2)}
    assert b45.overall(ok, (0, 1, 2))["direction"] == "B"
    bad = {**cells(allof("B"), 0), **cells(allof(u), 1), **cells(allof(u), 2)}
    assert b45.overall(bad, (0, 1, 2))["direction"] == "Hoãn"


def test_kieu_bat_thuong():
    allof = {a: ["B"] * 3 for a in config.ATTACK_TYPES}
    assert b45.abnormal_types(cells(allof), 0) == []
    assert b45.abnormal_types(cells({**allof, "random": ["B", "C", "C"]}), 0) == ["random"]
    assert b45.abnormal_types(cells(allof, by_factor={"0.5": "B", "1.0": "C"}), 0) == list(config.ATTACK_TYPES)


# ---------------------------------------------------------------- bảng
def test_bang_5_mat_lich_su_va_cong_0():
    clean, _ = b45.add_weights(frame([(1, 1, 0, 0, 0), (2, 1, 1, 0, 0), (3, 1, 0, 0, 0), (3, 2, 0, 0, 0), (3, 3, 1, 0, 0)]))
    after = clean.copy()
    after.loc[after["user_id"] == 1, "dup_content"] = True   # dup lan từ hồ sơ chèn, λ_dup = 0
    rows, u = b45.table5(clean, after)
    short, mid = rows[0], rows[1]
    assert (short["users"], short["flag_changed"], short["lost_clean"], short["lost_attack"], short["newly_lost"]) == (2, 1, 1, 2, 1)
    assert (mid["users"], mid["G"], mid["lost_attack"]) == (1, 3, 0)
    assert u == 0 and all(r["w2_changed"] == 0 for r in rows)
    with pytest.raises(b45.GateError):
        b45.table5(clean, after.assign(w2=after["w2"] - 1e-5))
    with pytest.raises(b45.GateError):
        b45.table5(clean, after.iloc[1:])


def test_chi_so_o_dem_dung_pham_vi():
    clean_rows = [(1, 1, 0, 1, 0), (1, 2, 0, 0, 0), (2, 1, 1, 0, 0), (3, 1, 0, 0, 0)]
    clean, _ = b45.add_weights(frame(clean_rows))
    cell, _ = b45.add_weights(frame(clean_rows + [(-1, 7, 0, 1, 0), (-1, 2, 0, 0, 0), (-2, 7, 0, 0, 0), (-2, 1, 0, 0, 0)]))
    m = b45.cell_metrics(cell, clean, {7}, val_users={1, 2})
    assert m["F"] == Fraction(130, 2000) and m["J"] == Fraction(130, 4000) and m["S"] == Fraction(1, 2)
    assert m["R"] == Fraction(130, 2000) / 3
    assert (m["H_val_aff_m1"], m["H_val_aff_m2"], m["H_val_aff_both"], m["H_val_aff"], m["H_val_aff_short"]) == (2, 1, 1, 2, 2)
    assert m["h_F_profile"] == 1.0 and m["n_c_levels"] == 1 and m["D"] == pytest.approx(0, abs=1e-12)
    # tổng theo phạm vi trong bảng 2 và 3 khớp nhau
    frames = b45.scope_frames(cell, pd.DataFrame({"product_id": [7]}))
    t2 = {r["scope"]: r for r in b45.table2(frames)}
    for scope, r in t2.items():
        part = [x for x in b45.table3(frames) if x["scope"] == scope and x["method"] == "M2"]
        assert sum(x["pairs"] for x in part) == r["pairs"] and sum(x["penalty"] for x in part) == pytest.approx(r["penalty"])
    assert t2["chen_toan_bo"]["pairs"] == t2["chen_muc_tieu"]["pairs"] + t2["chen_dem"]["pairs"]
