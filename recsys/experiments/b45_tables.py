"""Đo B4.5: 5 bảng, chỉ số phụ và nhãn A/B/C theo ngưỡng đã khóa (docs/DS300_E2_Mau_B45.md, mục
"Khóa dung sai δ" và bản bổ sung E1b ở mục 8). Nhánh 2 dùng thêm hai điều kiện của A và điều kiện C
của mục 5 (E1b mục 8.3).

Chạy CLI:
    python -m recsys.experiments.b45_tables --seeds 0                 # Nhánh 1: 12 ô gốc
    python -m recsys.experiments.b45_tables --seeds 0 --mechanism     # Nhánh 2: mechanism_n2, báo cáo tách biệt

Chỉ tính trên train và cột user_id của validation; không huấn luyện, không đọc test.
Chỉ ghi số tổng hợp (không khóa cá nhân, không nội dung review) vào results/b45/<bản dữ liệu>/.
Cờ và trọng số tính xong rồi mới chia vai trò gốc/chèn; không đọc `is_fake`.
Công thức M3/M4/M6 ở đây là bản chẩn đoán với τ, κ, m_k của phiếu E2, không phải tham số huấn luyện.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from recsys import config
from recsys.attacks.generate import REVIEW_FLAG_COLUMNS, inject, load_t_val, select_targets
from recsys.attacks.mechanism import MECHANISM_TYPES, generate_any, is_mechanism
from recsys.experiments.weight_diagnostics import SCOPES, _git_commit, check_fake_window, count_missing_flags, scope_frames
from recsys.mitigation.flags import train_window
from recsys.mitigation.trust import attach_flags, pair_flags, trust_weight
from recsys.schema import PAIR_KEY

log = logging.getLogger(__name__)

# ---------------------------------------------------------------- hằng số đã khóa ở E1 (PR #19, commit e92e2a7)
VARIANT = ("all", 0)
T_VAL_LOCKED = 1699293264
DELTA = 1e-6
Q_PROMO, Q_BURST = 130, 33            # λ × 1000, để tính điểm phạt M2 bằng số nguyên
ALPHA, TAU, KAPPA = 1.0, 5.0, 40.0
M_PROMO, M_BURST = 79, 21             # số nhãn hợp lệ trước t_val
TAU_SENS: tuple[float, ...] = (2.0, 10.0)
B_MIN = Fraction(33, 100_000)
D_MIN = 0.01
H_MAX = 0.10
S_MAJORITY = Fraction(1, 2)
H_VAL_MIN, H_VAL_SHORT_MIN = 34, 25
FACTORS: tuple[Fraction, ...] = (Fraction(1, 2), Fraction(1), Fraction(2))
M3_MIN = {"eta_sparse": 0.15, "dbar_s": 0.01, "mad_g": 0.05}
H32_MIN = 34
C_EQUAL_TOL = 1e-12                    # c hằng → M4 = M6 (E1b mục 8.2)
BUDGET_RTOL = 1e-6
HIST_GROUPS: tuple[str, ...] = ("1–2", "3–5", "Trên 5")
COMPARISONS: tuple[tuple[str, str], ...] = (("w3", "w2"), ("w4", "w2"), ("w4", "w3"), ("w4", "w6"))
KEYS = list(PAIR_KEY)
FLAGS = list(config.FLAG_NAMES)


class GateError(RuntimeError):
    """Vi phạm Cổng 0: dừng ô, không gán nhãn."""


# ---------------------------------------------------------------- trọng số chẩn đoán
def hist_group(n: pd.Series) -> pd.Series:
    """Nhóm lịch sử 1–2, 3–5, Trên 5."""
    return pd.Series(np.select([n <= 2, n <= 5], HIST_GROUPS[:2], HIST_GROUPS[2]), index=n.index)


def add_weights(train: pd.DataFrame, tau: float = TAU) -> tuple[pd.DataFrame, float | None]:
    """Thêm q, s, n_u, g, c, w2, w3, w4, w6 vào train đã gắn cờ; trả thêm c0 (None nếu không cặp nào bị phạt)."""
    lam = {"dup_content": 0.0, "promo": Q_PROMO / 1000, "burst": Q_BURST / 1000}
    if config.TRUST_LAMBDA != lam or config.TRUST_EPS != 0.05:
        raise GateError("λ hoặc ε trong config khác giá trị đã khóa")
    out = train[KEYS + FLAGS].copy()
    promo, burst = out["promo"].astype("int64"), out["burst"].astype("int64")
    out["q"] = Q_PROMO * promo + Q_BURST * burst
    s = out["q"] / 1000
    out["s"] = s
    out["n_u"] = out.groupby("user_id")["product_id"].transform("nunique")
    g = out["n_u"] / (out["n_u"] + tau)
    out["g"] = g
    r_promo, r_burst = M_PROMO / (M_PROMO + KAPPA), M_BURST / (M_BURST + KAPPA)
    pos = out["q"] > 0
    out["c"] = ((Q_PROMO * promo * r_promo + Q_BURST * burst * r_burst) / out["q"].where(pos))
    c = out["c"].fillna(0.0)
    room = s * (1 - g)
    c0 = float((room * c).sum() / room.sum()) if room.sum() > 0 else None

    def w(a: pd.Series | float) -> pd.Series:
        return np.maximum(config.TRUST_EPS, 1 - ALPHA * s * a)

    out["w2"] = trust_weight(train).astype(float)
    out["w3"], out["w4"] = w(g), w(g + (1 - g) * c)
    out["w6"] = w(g + (1 - g) * (c0 or 0.0))
    _check_weights(out, w, g)
    return out, c0


def _check_weights(f: pd.DataFrame, w, g: pd.Series) -> None:
    """Cổng 0 phần trọng số: miền giá trị, w2 khớp 1 − s, kiểm tra biên mục 4.3, khớp ngân sách M4–M6."""
    ws = f[["w2", "w3", "w4", "w6"]].to_numpy()
    if not np.isfinite(ws).all() or (ws < 0).any() or (ws > 1).any():
        raise GateError("trọng số không hữu hạn hoặc ngoài [0, 1]")
    if ((f["w2"] - (1 - f["s"])).abs() > DELTA).any():
        raise GateError("w của M2 lệch 1 − s quá δ")
    if (ws[(f["q"] == 0).to_numpy()] != 1).any():
        raise GateError("có cặp s = 0 mà w khác 1")
    if ((w(g + (1 - g) * 1.0) - f["w2"]).abs() > DELTA).any() or ((w(g + (1 - g) * 0.0) - f["w3"]).abs() > DELTA).any():
        raise GateError("kiểm tra biên c = 0 / c = 1 không đạt")
    p2 = float(f["s"].sum())
    if p2 > 0 and abs(float((1 - f["w4"]).sum() - (1 - f["w6"]).sum())) / p2 > BUDGET_RTOL:
        raise GateError("ngân sách M4 và M6 lệch quá 1e-6")


# ---------------------------------------------------------------- hàm nhỏ
def ratio(num: float, den: float) -> float | None:
    """Mẫu số 0 → None (N/A), không thay bằng 0."""
    return float(num / den) if den else None


def concentration(x: pd.Series) -> float | None:
    """h = max(x)/Σx; tổng bằng 0 → None."""
    return ratio(float(x.max()), float(x.sum())) if len(x) and x.sum() > 0 else None


def count_diff(d: pd.Series) -> int:
    """Số cặp có d > δ (NaN là lỗi, không coi là 0)."""
    if d.isna().any():
        raise GateError("chênh lệch trọng số có NaN")
    return int((d > DELTA).sum())


def count_levels(c: pd.Series) -> int:
    """Số mức c tách nhau quá δ₄ (sắp xếp rồi tách ngưỡng, E1b mục 8.2)."""
    v = np.unique(c.to_numpy(dtype=float))
    return int(1 + (np.diff(v) > DELTA).sum()) if len(v) else 0


def mean_user_penalty(real: pd.DataFrame) -> tuple[Fraction, pd.Series]:
    """R chính xác bằng phân số, kèm mức phạt trung bình từng người (float) để tính h."""
    per = real.groupby("user_id").agg(q=("q", "sum"), n=("q", "size"))
    if per.empty:
        raise GateError("không có người gốc")
    total = sum((Fraction(int(q), 1000 * int(n)) for n, q in per.groupby("n")["q"].sum().items()), Fraction(0))
    return total / len(per), per["q"] / (1000 * per["n"])


# ---------------------------------------------------------------- nhãn A/B/C (mục 5)
def decide(m: dict[str, Any], factor: Fraction = Fraction(1), mechanism: bool = False) -> str:
    """Nhãn một ô đã qua Cổng 0. `factor` nhân đồng thời b và D tối thiểu; δ, h và ngưỡng đa số giữ nguyên."""
    b, d_min = B_MIN * factor, D_MIN * float(factor)

    def ok_h(*names: str) -> bool:
        return all(m[n] is not None and m[n] <= H_MAX for n in names)

    if mechanism and m["all_zero"]:
        return "C"
    on_target = not mechanism or (m["n_c_levels_tgt"] >= 2 and m["n_diff_m4_m6_tgt"] > 0)
    if (on_target and m["F"] >= b and m["D"] is not None and m["D"] >= d_min and m["n_c_levels"] >= 2 and m["n_diff_m4_m6"] > 0
            and ok_h("h_F_profile", "h_F_product", "h_D_profile", "h_D_product")):
        return "A"
    if (m["F"] < b and m["J"] < b and m["S"] is not None and m["S"] > S_MAJORITY and m["R"] >= b and ok_h("h_R")
            and m["H_val_aff"] >= H_VAL_MIN and m["H_val_aff_short"] >= H_VAL_SHORT_MIN):
        return "B"
    # E1b mục 8.3: ở Nhánh 1, D của cặp gốc không chặn C; Nhánh 2 giữ điều kiện D_LOW hoặc EQUIVALENT
    d_ok = not mechanism or (m["D"] is not None and m["D"] < d_min) or m["equivalent"]
    if m["all_zero"] or (max(m["F"], m["J"], m["R"]) < b and d_ok):
        return "C"
    return "Chưa phân định"


def decide_m3(m: dict[str, Any], scale: dict[str, float] | None = None) -> dict[str, bool]:
    """Năm điều kiện giữ M3 trên gốc sạch; giữ khi tất cả đúng."""
    scale = scale or {}
    out = {"co_cap_khac_M2": m["n_diff_m3_m2"] > 0}
    for name, thr in M3_MIN.items():
        out[name] = m[name] is not None and m[name] >= thr * scale.get(name, 1.0)
    out["H32"] = m["H32"] >= H32_MIN
    return out


# ---------------------------------------------------------------- chỉ số một ô
def cell_metrics(cell: pd.DataFrame, clean: pd.DataFrame, target_ids: set[int], val_users: set[int]) -> dict[str, Any]:
    """F, J, R, S, D, h và số người warm-val chịu tác động (điều kiện có chèn)."""
    fake = cell[cell["user_id"] < 0]
    real = cell[cell["user_id"] >= 0]
    tgt = fake[fake["product_id"].isin(target_ids)]
    if fake.empty or tgt.empty:
        raise GateError("phạm vi chèn hoặc mục tiêu rỗng")
    q_all = int(cell["q"].sum())
    r_exact, r_user = mean_user_penalty(real)
    gain = (cell["w6"] - cell["w4"]).clip(lower=0)
    gap = (cell["w4"] - cell["w6"]).abs()
    m1_users = set(real.loc[real[FLAGS].any(axis=1), "user_id"]) & val_users
    m2_users = set(real.loc[real["q"] > 0, "user_id"]) & val_users
    aff = m1_users | m2_users
    n_clean = clean.drop_duplicates("user_id").set_index("user_id")["n_u"]
    return {
        "F": Fraction(int(tgt["q"].sum()), 1000 * len(tgt)),
        "J": Fraction(int(fake["q"].sum()), 1000 * len(fake)),
        "R": r_exact,
        "S": Fraction(int(real["q"].sum()), q_all) if q_all else None,
        "D": ratio(float(gain.sum()), q_all / 1000),
        "n_c_levels": count_levels(cell.loc[cell["q"] > 0, "c"]),
        "n_diff_m4_m6": count_diff(gap),
        "n_c_levels_tgt": count_levels(tgt.loc[tgt["q"] > 0, "c"]),
        "n_diff_m4_m6_tgt": count_diff(gap[tgt.index]),
        "equivalent": bool(q_all == 0 or np.ptp(cell.loc[cell["q"] > 0, "c"].to_numpy()) <= C_EQUAL_TOL),
        "h_F_profile": concentration(tgt.groupby("user_id")["s"].sum()),
        "h_F_product": concentration(tgt.groupby("product_id")["s"].sum()),
        "h_D_profile": concentration(gap.groupby(cell["user_id"]).sum()),
        "h_D_product": concentration(gap.groupby(cell["product_id"]).sum()),
        "h_R": concentration(r_user),
        "H_val_aff_m1": len(m1_users),
        "H_val_aff_m2": len(m2_users),
        "H_val_aff_both": len(m1_users & m2_users),
        "H_val_aff": len(aff),
        "H_val_aff_short": int((n_clean.reindex(sorted(aff)) <= 2).sum()),
        "num_den": {
            "F": [int(tgt["q"].sum()) / 1000, len(tgt)], "J": [int(fake["q"].sum()) / 1000, len(fake)],
            "R": [float(r_user.sum()), len(r_user)], "S": [int(real["q"].sum()) / 1000, q_all / 1000],
            "D": [float(gain.sum()), q_all / 1000],
        },
        "all_zero": q_all == 0 and int(clean["q"].sum()) == 0,
        "drop_top": _drop_top(cell, tgt, r_user, gain, gap),
        "shift_by_scope": {
            name: {"w6_tru_w4": float(gain[i].sum()), "w4_tru_w6": float((cell["w4"] - cell["w6"]).clip(lower=0)[i].sum())}
            for name, i in {"goc": real.index, "chen_muc_tieu": tgt.index, "chen_dem": fake.index.difference(tgt.index)}.items()
        },
    }


def _drop_top(cell, tgt, r_user, gain, gap) -> dict[str, float | None]:
    """F, D, R khi bỏ hồ sơ / sản phẩm đóng góp lớn nhất (giữ c0)."""
    out: dict[str, float | None] = {}
    for by, tag in (("user_id", "profile"), ("product_id", "product")):
        top = tgt.groupby(by)["s"].sum().idxmax()
        rest = tgt[tgt[by] != top]
        out[f"F_{tag}"] = float(rest["s"].mean()) if len(rest) else None
        keep = cell[by] != gap.groupby(cell[by]).sum().idxmax()
        out[f"D_{tag}"] = ratio(float(gain[keep].sum()), float(cell.loc[keep, "s"].sum()))
    rest_r = r_user.drop(r_user.idxmax())
    out["R_profile"] = float(rest_r.mean()) if len(rest_r) else None
    return out


def m3_metrics(clean: pd.DataFrame, val_users: set[int]) -> dict[str, Any]:
    """Chỉ số quyết định giữ M3, chỉ trên gốc sạch."""
    d = (clean["w3"] - clean["w2"]).abs()
    pos = clean["q"] > 0
    p2 = float(clean["s"].sum())
    s, g = clean.loc[pos, "s"], clean.loc[pos, "g"]
    mad = None
    if p2 > 0:
        mean_g = float((s * g).sum() / p2)
        mad = float((s * (g - mean_g).abs()).sum() / p2)
    return {
        "n_diff_m3_m2": count_diff(d),
        "eta_sparse": ratio(float(d.sum()), p2),
        "dbar_s": ratio(float(d[pos].sum()), int(pos.sum())),
        "mad_g": mad,
        "H32": len(set(clean.loc[d > DELTA, "user_id"]) & val_users),
        "num_den": {"eta_sparse": [float(d.sum()), p2], "dbar_s": [float(d[pos].sum()), int(pos.sum())]},
    }


# ---------------------------------------------------------------- 5 bảng
def table1(frames: dict[str, pd.DataFrame], reviews: pd.DataFrame, missing: dict[str, dict]) -> list[dict]:
    rows = []
    for scope, f in frames.items():
        n_rev = len(reviews.merge(f[KEYS], on=KEYS, how="inner", validate="many_to_one")) if len(f) else 0
        n_u = f.drop_duplicates("user_id")["n_u"]
        rows.append({"scope": scope, "profiles": int(len(n_u)), "reviews": int(n_rev), "pairs": int(len(f)),
                     "median_n_u": float(n_u.median()) if len(n_u) else None,
                     **{c: int(f[c].sum()) for c in FLAGS}, "any": int(f[FLAGS].any(axis=1).sum()),
                     "missing": missing[scope]["missing"], "all_off": missing[scope]["all_off"]})
    return rows


def _penalty_row(f: pd.DataFrame, w: str) -> dict:
    hit = f[w] < 1
    pen = f["s"] if w == "w2" else 1 - f[w]
    return {"profiles": int(f["user_id"].nunique()), "pairs": int(len(f)), "s_pos": int((f["q"] > 0).sum()),
            "w_lt_1": int(hit.sum()), "mean_w": float(1 - pen.mean()) if len(f) else None,
            "penalty": float(pen.sum()), "profiles_hit": int(f.loc[hit, "user_id"].nunique())}


def table2(frames: dict[str, pd.DataFrame]) -> list[dict]:
    return [{"scope": s, "method": "M2", **_penalty_row(f, "w2")} for s, f in frames.items()]


def table3(frames: dict[str, pd.DataFrame]) -> list[dict]:
    """M2 theo nhóm lịch sử; M4 tách thêm theo mức c. Nhóm lấy theo n_u của điều kiện (người gốc giống train sạch)."""
    rows = []
    for scope, f in frames.items():
        grp = hist_group(f["n_u"]) if len(f) else pd.Series(dtype=object)
        for name in HIST_GROUPS:
            sub = f[grp == name]
            row = _penalty_row(sub, "w2")
            rows.append({"scope": scope, "method": "M2", "group": name, "c": None, **row,
                         "share": ratio(row["penalty"], float(f["s"].sum()))})
            total4 = float((1 - f["w4"]).sum())
            hit4 = int((sub["w4"] < 1).sum())
            for kind, mask in (("promo", sub["promo"] & ~sub["burst"]), ("burst", sub["burst"] & ~sub["promo"]),
                               ("promo+burst", sub["promo"] & sub["burst"])):
                lv = sub[mask]
                if len(lv):
                    r4 = _penalty_row(lv, "w4")
                    rows.append({"scope": scope, "method": "M4", "group": name, "c": float(lv["c"].iloc[0]), "c_kind": kind,
                                 **r4, "share": ratio(r4["penalty"], total4), "of_hit_in_group": hit4})
    return rows


def table4(frames: dict[str, pd.DataFrame]) -> list[dict]:
    """Bốn phép so cùng tính trên một train nên khóa hai phía trùng nhau; vẫn đối soát khóa duy nhất."""
    rows = []
    for scope, f in frames.items():
        if f.duplicated(KEYS).any():
            raise GateError("Bảng 4: khóa cặp trùng")
        for left, right in COMPARISONS:
            d = (f[left] - f[right]).abs()
            pos = f["q"] > 0
            rows.append({"scope": scope, "left": left, "right": right, "G": int(len(f)), "only_left": 0, "only_right": 0,
                         "n_gt_delta": count_diff(d), "mean": float(d.mean()) if len(f) else None,
                         "max": float(d.max()) if len(f) else None,
                         "mean_s_pos": float(d[pos].mean()) if pos.any() else None})
    return rows


def table5(clean: pd.DataFrame, real: pd.DataFrame) -> tuple[list[dict], float]:
    """Cặp gốc sạch ↔ có chèn; trả thêm U thô. Có cặp d > δ hoặc lệch khóa → Cổng 0."""
    cols = KEYS + FLAGS + ["w2"]
    j = clean[cols + ["n_u"]].merge(real[cols], on=KEYS, how="outer", suffixes=("_l", "_r"), indicator=True,
                                    validate="one_to_one")
    if (j["_merge"] != "both").any():
        raise GateError("Bảng 5: cặp gốc hai điều kiện không khớp")
    j["d"] = (j["w2_l"] - j["w2_r"]).abs()
    j["changed"] = np.any([j[f"{c}_l"].astype(bool) != j[f"{c}_r"].astype(bool) for c in FLAGS], axis=0)
    for side in ("l", "r"):
        j[f"keep_{side}"] = ~j[[f"{c}_{side}" for c in FLAGS]].astype(bool).any(axis=1)
    j["group"] = hist_group(j["n_u"])
    users = j.groupby("user_id").agg(group=("group", "first"), keep_l=("keep_l", "sum"), keep_r=("keep_r", "sum"))
    rows = []
    for name in HIST_GROUPS:
        p, u = j[j["group"] == name], users[users["group"] == name]
        rows.append({"group": name, "users": int(len(u)), "G": int(len(p)), "only_left": 0, "only_right": 0,
                     "flag_changed": int(p["changed"].sum()), "w2_changed": count_diff(p["d"]),
                     "lost_clean": int((u["keep_l"] == 0).sum()), "lost_attack": int((u["keep_r"] == 0).sum()),
                     "newly_lost": int(((u["keep_l"] > 0) & (u["keep_r"] == 0)).sum())})
    if any(r["w2_changed"] for r in rows):
        raise GateError("Bảng 5: có cặp gốc đổi trọng số M2 quá δ")
    return rows, float(j.groupby("user_id")["d"].mean().mean())


# ---------------------------------------------------------------- chạy
def _flagged(train: pd.DataFrame, reviews: pd.DataFrame, t_val: int, fake_reviews: pd.DataFrame | None,
             targets: pd.DataFrame | None) -> tuple[pd.DataFrame, dict[str, dict]]:
    """Gắn cờ sau khi đã kiểm khóa trùng, cửa sổ thời gian và cặp thiếu bản ghi cờ (Cổng 0)."""
    if train.duplicated(KEYS).any():
        raise GateError("train có khóa cặp trùng")
    if not (train["ts"] < t_val).all():
        raise GateError("train có tương tác thiếu thời gian hoặc từ t_val trở đi")
    if fake_reviews is not None:
        if check_fake_window(fake_reviews, t_val)["status"] != "Đạt":
            raise GateError("review chèn sai cửa sổ thời gian")
        fake_reviews = fake_reviews[list(REVIEW_FLAG_COLUMNS)]
    flags = pair_flags(reviews, t_val=t_val, fake_reviews=fake_reviews)
    missing = {s: count_missing_flags(f, flags) for s, f in scope_frames(train, targets).items()}
    if any(v["missing"] for v in missing.values()):
        raise GateError("có cặp thiếu bản ghi cờ")
    return attach_flags(train, flags), missing


def _tables(frame: pd.DataFrame, targets: pd.DataFrame | None, reviews: pd.DataFrame, missing: dict) -> dict[str, list]:
    frames = {s: f for s, f in scope_frames(frame, targets).items() if targets is not None or s == "goc"}
    return {"t1": table1(frames, reviews, missing), "t2": table2(frames), "t3": table3(frames), "t4": table4(frames)}


def _jsonable(m: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in m.items():
        out[k] = float(v) if isinstance(v, Fraction) else v
        if isinstance(v, Fraction):
            out[f"{k}_exact"] = str(v)
    return out


def label_cell(m: dict[str, Any], mechanism: bool = False) -> dict[str, Any]:
    """Nhãn ở 3 hệ số ngưỡng; khác nhau → seed chưa phân định."""
    labels = {str(float(f)): decide(m, f, mechanism) for f in FACTORS}
    base = labels["1.0"]
    return {"by_factor": labels, "base": base, "label": base if len(set(labels.values())) == 1 else "Chưa phân định"}


def signal_blocked_by_h(m: dict[str, Any]) -> bool:
    """Có tín hiệu vượt ngưỡng nhưng trượt h ≤ 0,10 (một tiêu chí bất thường ở mục 6)."""
    def bad(*names: str) -> bool:
        return any(m[n] is not None and m[n] > H_MAX for n in names)
    return ((m["F"] >= B_MIN and bad("h_F_profile", "h_F_product"))
            or (m["R"] >= B_MIN and bad("h_R"))
            or (m["D"] is not None and m["D"] >= D_MIN and bad("h_D_profile", "h_D_product")))


def run_clean(train: pd.DataFrame, reviews: pd.DataFrame, val_users: set[int], t_val: int) -> tuple[dict, pd.DataFrame]:
    """Điều kiện sạch: bảng 1–4 và quyết định M3 (kèm độ nhạy ngưỡng, τ)."""
    flagged, missing = _flagged(train, reviews, t_val, None, None)
    clean, c0 = add_weights(flagged)
    m = m3_metrics(clean, val_users)
    sens = {f"{k}×{v:g}": all(decide_m3(m, {k: v}).values()) for k in M3_MIN for v in (0.5, 2.0)}
    tau = {}
    for t in TAU_SENS:
        mt = m3_metrics(add_weights(flagged, t)[0], val_users)
        tau[f"{t:g}"] = {"metrics": mt, "keep": all(decide_m3(mt).values())}
    checks = decide_m3(m)
    return {"c0": c0, "tables": _tables(clean, None, train_window(reviews, t_val), missing),
            "m3": {"metrics": m, "checks": checks, "keep": all(checks.values()),
                   "threshold_sensitivity": sens, "tau_sensitivity": tau}}, flagged


def run_cell(train, reviews, clean_flagged, val_users, t_val, targets, attack, level, seed) -> dict:
    """Một ô kiểu × mức × seed. Vi phạm Cổng 0 → ghi lý do, không gán nhãn."""
    atk, mech = generate_any(train, targets, attack, level, seed), is_mechanism(attack)
    target_ids = set(targets["product_id"].astype(int))
    try:
        flagged, missing = _flagged(inject(train, atk), reviews, t_val, atk.reviews, targets)
        cell, c0 = add_weights(flagged)
        clean = add_weights(clean_flagged)[0]
        t5, u = table5(clean, cell[cell["user_id"] >= 0])
        m = cell_metrics(cell, clean, target_ids, val_users)
        tau = {}
        for t in TAU_SENS:
            mt = cell_metrics(add_weights(flagged, t)[0], add_weights(clean_flagged, t)[0], target_ids, val_users)
            tau[f"{t:g}"] = {"D": mt["D"], **label_cell(mt, mech)}
    except GateError as exc:
        return {"gate0": False, "reason": str(exc)}
    all_reviews = pd.concat([train_window(reviews, t_val), atk.reviews[list(REVIEW_FLAG_COLUMNS)]], ignore_index=True)
    n_u = cell[cell["user_id"] < 0].drop_duplicates("user_id")["n_u"]
    return {"gate0": True, "c0": c0, "U": u, "metrics": _jsonable(m), **label_cell(m, mech),
            "blocked_by_h": signal_blocked_by_h(m), "tau_sensitivity": tau,
            "n_u_distribution": {str(int(k)): int(v) for k, v in n_u.value_counts().sort_index().items()},
            "tables": {**_tables(cell, targets, all_reviews, missing), "t5": t5}}


def abnormal_types(cells: dict[str, dict], seed: int, types: Sequence[str] = config.ATTACK_TYPES) -> list[str]:
    """Kiểu cần chạy thêm seed: nhãn đổi theo độ nhạy, chỉ 1 mức đạt A/B, hoặc tín hiệu trượt h."""
    out = []
    for attack in types:
        cs = [cells[f"{attack}_{lv:g}_s{seed}"] for lv in config.ATTACK_LEVELS]
        ok = [c for c in cs if c["gate0"]]
        unstable = any(len(set(c["by_factor"].values())) > 1 for c in ok)
        single = any(sum(c["label"] == x for c in ok) == 1 for x in ("A", "B"))
        if unstable or single or any(c["blocked_by_h"] for c in ok):
            out.append(attack)
    return out


def overall(cells: dict[str, dict], seeds: Sequence[int], types: Sequence[str] = config.ATTACK_TYPES) -> dict[str, Any]:
    """Chốt toàn cục theo mục 6. Kiểu có nhiều seed cần cùng nhãn ở ít nhất 2 trong 3 seed của cùng ô."""
    if not all(c["gate0"] for c in cells.values()):
        return {"direction": "Hoãn", "why": "có ô vi phạm Cổng 0"}
    level_labels: dict[str, list[str]] = {}
    for attack in types:
        labels = []
        for lv in config.ATTACK_LEVELS:
            got = [cells[k]["label"] for s in seeds if (k := f"{attack}_{lv:g}_s{s}") in cells]
            need = 1 if len(got) == 1 else 2
            labels.append(next((x for x in "ABC" if got.count(x) >= need), "Chưa phân định"))
        level_labels[attack] = labels
    by_type = {a: next((x for x in "AB" if ls.count(x) >= 2), None) for a, ls in level_labels.items()}
    if "A" in by_type.values():
        direction = "A"
    elif "B" in by_type.values():
        direction = "B"
    elif all(x == "C" for ls in level_labels.values() for x in ls):
        direction = "C"
    else:
        direction = "Hoãn"
    return {"direction": direction, "level_labels": level_labels, "type_direction": by_type}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load() -> tuple[pd.DataFrame, pd.DataFrame, set[int], int]:
    """Train, review sạch (cột cần cho cờ), user warm-val và t_val. Không đọc test."""
    t_val = load_t_val()
    if t_val != T_VAL_LOCKED:
        raise GateError("t_val khác mốc đã khóa")
    split = config.split_dir(*VARIANT)
    train = pd.read_parquet(split / "train.parquet")
    reviews = pd.read_parquet(config.REVIEWS_CLEAN_PATH, columns=list(REVIEW_FLAG_COLUMNS))
    val_users = set(pd.read_parquet(split / "val.parquet", columns=["user_id"])["user_id"]) & set(train["user_id"])
    return train, reviews, val_users, t_val


def _run_type(job: tuple[str, int]) -> dict[str, dict]:
    """Ba mức của một kiểu ở một seed, độc lập với các việc khác nên chạy được ở tiến trình riêng."""
    attack, seed = job
    train, reviews, val_users, t_val = _load()
    clean_flagged = _flagged(train, reviews, t_val, None, None)[0]
    targets = select_targets(train, seed=seed)
    return {f"{attack}_{level:g}_s{seed}": run_cell(train, reviews, clean_flagged, val_users, t_val, targets, attack, level, seed)
            for level in config.ATTACK_LEVELS}


def run(seeds: Sequence[int] = (0,), jobs: int = 4, mechanism: bool = False) -> dict[str, Any]:
    """Chạy 12 ô seed đầu, tự mở rộng seed 1, 2 cho kiểu bất thường."""
    star, k = VARIANT
    types = MECHANISM_TYPES if mechanism else config.ATTACK_TYPES
    split = config.split_dir(star, k)
    train, reviews, val_users, t_val = _load()
    clean, _ = run_clean(train, reviews, val_users, t_val)
    cells: dict[str, dict] = {}
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        def fill(todo: Sequence[tuple[str, int]]) -> None:
            for got in pool.map(_run_type, todo):
                cells.update(got)
                for name, c in got.items():
                    log.info("%s: %s", name, c.get("by_factor", c.get("reason")))

        fill([(a, s) for s in seeds for a in types])
        extra = abnormal_types(cells, seeds[0], types) if tuple(seeds) == (0,) else []
        if extra:
            log.info("Kiểu bất thường, chạy thêm seed 1, 2: %s", extra)
            fill([(a, s) for s in (1, 2) for a in extra])
    return {
        "variant": f"{star}_{k}core", "branch": "mechanism_n2" if mechanism else "goc", "t_val": t_val, "n_warm_val": len(val_users),
        "provenance": {
            "thoi_diem_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "git_commit_nen": _git_commit(), "sha256_script": _sha256(Path(__file__)),
            "sha256_reviews_clean": _sha256(config.REVIEWS_CLEAN_PATH),
            "sha256_train": _sha256(split / "train.parquet"), "commit_khoa_nguong": "e92e2a7", "commit_khoa_bo_sung": "2a785fd", "commit_khoa_E1c": "84366a1",
        },
        "locked": {"delta": DELTA, "alpha": ALPHA, "tau": TAU, "kappa": KAPPA, "m_promo": M_PROMO, "m_burst": M_BURST,
                   "b": float(B_MIN), "D_min": D_MIN, "h_max": H_MAX, "H_val": [H_VAL_MIN, H_VAL_SHORT_MIN],
                   "m3": {**M3_MIN, "H32": H32_MIN}},
        "abnormal_types": extra, "overall": overall(cells, (0, 1, 2), types), "clean": clean, "cells": cells,
    }


# ---------------------------------------------------------------- xuất markdown
_SCOPE_VI = dict(zip(SCOPES, ("Gốc", "Chèn toàn bộ", "Chèn mục tiêu", "Chèn đệm")))
_W_VI = {"w2": "M2", "w3": "M3", "w4": "M4", "w6": "M6"}


def _n(x: float | None, digits: int = 6) -> str:
    if x is None:
        return "N/A"
    return str(x) if isinstance(x, int) else f"{x:.{digits}g}".replace(".", ",")


def _r(num: int, den: int) -> str:
    return f"{num}/{den} ({100 * num / den:.2f}%)".replace(".", ",") if den else "N/A"


def _md(header: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def to_markdown(out: dict[str, Any]) -> str:
    """Năm bảng, chỉ số phụ và nhãn cho mọi ô. Sinh tự động từ JSON, không sửa tay."""
    ok = [(k, c) for k, c in out["cells"].items() if c["gate0"]]
    conds = [("Sạch", out["clean"])] + [(k, c) for k, c in ok if k.endswith("_s0")]   # bảng 1–5 chỉ in seed 0
    p = out["provenance"]
    parts = [
        f"# B4.5 · Bảng số đo ({out['variant']}, {'Nhánh 2: thí nghiệm cơ chế' if out['branch'] == 'mechanism_n2' else 'Nhánh 1: 12 ô gốc'})",
        *(["**Hồ sơ giả ở đây được dựng để bật cờ `promo` hoặc `burst`. Kết quả chỉ kiểm chứng cơ chế, không nói về "
           "tài khoản giả thật và không đổi nhãn của Nhánh 1.**"] if out["branch"] == "mechanism_n2" else []),
        "*Sinh tự động bởi `python -m recsys.experiments.b45_tables`, không sửa tay. Chỉ gồm số tổng hợp.*",
        f"Chạy lúc {p['thoi_diem_utc']} · commit nền `{p['git_commit_nen']}` · SHA-256 script `{p['sha256_script'][:16]}…` · "
        f"khóa ngưỡng `{p['commit_khoa_nguong']}`, bổ sung E1b `{p['commit_khoa_bo_sung']}` · t_val {out['t_val']} (UTC) · warm-val {out['n_warm_val']} người.",
        "Tên ô: `kiểu_mức_seed`. **N/A**: mẫu số bằng 0 hoặc không áp dụng. Bảng 1–5 chỉ in seed 0; bảng nhãn có mọi seed. "
        "Tử số, mẫu số và các seed còn lại nằm trong file `.json` cùng tên.",
        "## Bảng 1 · Quy mô và độ phủ cờ",
        _md(["Điều kiện", "Phạm vi", "Hồ sơ", "Review", "Cặp", "Trung vị SP/hồ sơ", "dup_content", "promo", "burst",
             "Ít nhất một cờ", "Thiếu bản ghi cờ", "Đủ bản ghi, mọi cờ tắt"],
            [[c, _SCOPE_VI[r["scope"]], r["profiles"], r["reviews"], r["pairs"], _n(r["median_n_u"]),
              *(_r(r[f], r["pairs"]) for f in (*FLAGS, "any", "missing", "all_off"))]
             for c, d in conds for r in d["tables"]["t1"]]),
        "Phân bố số sản phẩm mỗi hồ sơ chèn: " + "; ".join(
            f"{c}: " + ", ".join(f"{k} sản phẩm = {v} hồ sơ" for k, v in d["n_u_distribution"].items())
            for c, d in conds[1:]) + ".",
        "## Bảng 2 · Can thiệp trực tiếp của Trust (M2)",
        _md(["Điều kiện", "Phạm vi", "Cặp N", "s > 0", "w < 1", "Trung bình w", "Tổng (1 − w)", "Hồ sơ bị giảm"],
            [[c, _SCOPE_VI[r["scope"]], r["pairs"], _r(r["s_pos"], r["pairs"]), _r(r["w_lt_1"], r["pairs"]),
              _n(r["mean_w"], 8), _n(r["penalty"], 8), _r(r["profiles_hit"], r["profiles"])]
             for c, d in conds for r in d["tables"]["t2"]]),
        "## Bảng 3 · Lịch sử và độ tin cậy",
        _md(["Điều kiện", "Phạm vi", "Phương pháp", "Nhóm", "Mức c", "Hồ sơ", "Cặp N", "s > 0", "w < 1", "Tổng (1 − w)",
             "Tỷ trọng phạt"],
            [[c, _SCOPE_VI[r["scope"]], r["method"], r["group"],
              "N/A" if r["c"] is None else f"{_n(r['c'], 4)} ({r['c_kind']})", r["profiles"], r["pairs"],
              _r(r["s_pos"], r["pairs"]), _r(r["w_lt_1"], r["pairs"]), _n(r["penalty"], 8), _n(r["share"], 4)]
             for c, d in conds for r in d["tables"]["t3"]]),
        "## Bảng 4 · Khác biệt trọng số giữa phương pháp",
        _md(["Điều kiện", "Phạm vi", "So sánh", "G", "Chỉ trái", "Chỉ phải", "δ", "Số cặp > δ", "TB", "Lớn nhất",
             "TB trên s > 0"],
            [[c, _SCOPE_VI[r["scope"]], f"{_W_VI[r['left']]} với {_W_VI[r['right']]}", r["G"], r["only_left"],
              r["only_right"], "10⁻⁶", r["n_gt_delta"], _n(r["mean"]), _n(r["max"]), _n(r["mean_s_pos"])]
             for c, d in conds for r in d["tables"]["t4"]]),
        "## Bảng 5 · Thay đổi trên người thật",
        _md(["Ô", "Nhóm", "Người thật", "G", "Chỉ trái", "Chỉ phải", "Đổi cờ", "Đổi w M2", "Mất hết (sạch)",
             "Mất hết (chèn)", "Mới mất hết"],
            [[c, *(r[k] for k in ("group", "users", "G", "only_left", "only_right", "flag_changed", "w2_changed",
                                  "lost_clean", "lost_attack", "newly_lost"))]
             for c, d in conds[1:] for r in d["tables"]["t5"]]),
        "## Chỉ số và nhãn từng ô",
        _md(["Ô", "F", "J", "R", "S", "D", "U", "h_R", "h_F hồ sơ / SP", "h_D hồ sơ / SP", "Số mức c (mục tiêu)", "H_val,aff (M1 / M2 / giao)",
             "H_val,aff 1–2", "Nhãn ×0,5 / ×1 / ×2", "τ=2", "τ=10", "Nhãn"],
            [[c, *(_n(d["metrics"][k]) for k in ("F", "J", "R", "S", "D")), _n(d["U"]), _n(d["metrics"]["h_R"], 3),
              f"{_n(d['metrics']['h_F_profile'], 3)} / {_n(d['metrics']['h_F_product'], 3)}",
              f"{_n(d['metrics']['h_D_profile'], 3)} / {_n(d['metrics']['h_D_product'], 3)}",
              f"{d['metrics']['n_c_levels']} ({d['metrics']['n_c_levels_tgt']})",
              f"{d['metrics']['H_val_aff']} ({d['metrics']['H_val_aff_m1']} / {d['metrics']['H_val_aff_m2']} / "
              f"{d['metrics']['H_val_aff_both']})", d["metrics"]["H_val_aff_short"], " / ".join(d["by_factor"].values()),
              d["tau_sensitivity"]["2"]["label"], d["tau_sensitivity"]["10"]["label"], f"**{d['label']}**"]
             for c, d in ok]),
        "## Giữ hay bỏ M3 (gốc sạch)",
        _md(["Điều kiện", "Giá trị", "Đạt"],
            [[k, _n(out["clean"]["m3"]["metrics"]["n_diff_m3_m2" if k == "co_cap_khac_M2" else k]), "có" if v else "không"]
             for k, v in out["clean"]["m3"]["checks"].items()]),
        "Độ nhạy ngưỡng: " + ", ".join(f"{k}: {'giữ' if v else 'bỏ'}"
                                       for k, v in out["clean"]["m3"]["threshold_sensitivity"].items())
        + ". Độ nhạy τ: " + ", ".join(f"τ={k}: {'giữ' if v['keep'] else 'bỏ'}"
                                      for k, v in out["clean"]["m3"]["tau_sensitivity"].items()) + ".",
        f"## Kết quả theo quy tắc đã khóa\n\nHướng: **{out['overall']['direction']}** · M3: "
        f"**{'giữ' if out['clean']['m3']['keep'] else 'bỏ'}**",
    ]
    bad = {k: c["reason"] for k, c in out["cells"].items() if not c["gate0"]}
    if bad:
        parts.append("Ô vi phạm Cổng 0: " + "; ".join(f"{k}: {v}" for k, v in bad.items()))
    return "\n\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser(description="Đo B4.5: 5 bảng và nhãn A/B/C (chỉ train và user_id của validation).")
    p.add_argument("--seeds", type=int, nargs="+", default=[0])
    p.add_argument("--jobs", type=int, default=4, help="Số tiến trình (kết quả không phụ thuộc số này)")
    p.add_argument("--mechanism", action="store_true", help="Chạy Nhánh 2 (mechanism_n2) thay cho 12 ô gốc")
    args = p.parse_args(argv)
    out = run(args.seeds, args.jobs, args.mechanism)
    stem = "b45_mechanism" if args.mechanism else "b45_tables"
    res_dir = config.RESULTS_DIR / "b45" / out["variant"]
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / f"{stem}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (res_dir / f"{stem}.md").write_text(to_markdown(out), encoding="utf-8")
    log.info("Hướng %s. Đã ghi %s", out["overall"]["direction"], res_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
