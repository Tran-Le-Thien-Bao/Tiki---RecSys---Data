"""Hai biện pháp phòng thủ dựa trên cờ: lọc cứng và trọng số tin cậy (docs/DO_AN.md mục 4.5.5).

Chỉ nhìn thấy cờ (dup_content, promo, burst), KHÔNG đọc cột is_fake: ngoài đời không biết tài khoản nào là giả.

Cách dùng: flags = pair_flags(reviews) → train = attach_flags(train, flags) → apply_mitigation(train, ...).
Khi có tấn công, gọi pair_flags trên review thật GHÉP với review giả, vì cờ dup_content đếm trên toàn bộ dữ liệu.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from recsys import config
from recsys.mitigation.esar import ESAR_MITIGATIONS, esar_weight
from recsys.mitigation.flags import flag_reviews, flags_by_pair


def pair_flags(
    reviews: pd.DataFrame,
    t_val: int | None = None,
    fake_reviews: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Cờ theo cặp. Cột: user_id, product_id, dup_content, promo, burst.

    Khi truyền `t_val` (bắt buộc ở B4/B6): cắt review thật bằng `train_window(reviews, t_val)`
    trước khi gộp `fake_reviews` (kèm assert `created_at < t_val`) và tính cờ.
    """
    return flags_by_pair(flag_reviews(reviews, t_val=t_val, fake_reviews=fake_reviews))


def attach_flags(train: pd.DataFrame, flags: pd.DataFrame) -> pd.DataFrame:
    """Ghép 3 cột cờ vào train theo (user_id, product_id). Cặp không có trong bảng cờ → False.

    Giữ nguyên số dòng, thứ tự dòng và index của train; bảng cờ phải có tối đa một dòng cho mỗi cặp.
    """
    keys = ["user_id", "product_id"]
    cols = list(config.FLAG_NAMES)
    out = train.drop(columns=cols, errors="ignore").merge(
        flags[keys + cols], on=keys, how="left", validate="many_to_one")
    for c in cols:
        out[c] = out[c].eq(True)   # NaN (không có trong bảng cờ) → False
    out.index = train.index
    return out


def hard_filter(train: pd.DataFrame, flag_names=config.FLAG_NAMES) -> pd.DataFrame:
    """Lọc cứng: bỏ mọi dòng có ít nhất một cờ True."""
    flagged = train[list(flag_names)].any(axis=1)
    return train[~flagged].reset_index(drop=True)


def random_drop(
    train: pd.DataFrame,
    seed: int = 0,
    flag_names=config.FLAG_NAMES,
) -> pd.DataFrame:
    """Đối chứng loại ngẫu nhiên: bỏ ngẫu nhiên đúng bằng số cặp mà `hard_filter` loại trên cùng tập dữ liệu.

    Tái lập theo `seed`, KHÔNG đọc cột `is_fake`.
    """
    n_drop = int(train[list(flag_names)].any(axis=1).sum())
    if n_drop <= 0:
        return train.reset_index(drop=True)
    if n_drop >= len(train):
        return train.iloc[0:0].reset_index(drop=True)
    rng = np.random.default_rng(int(seed))
    drop_idx = set(rng.choice(len(train), size=n_drop, replace=False).tolist())
    keep_mask = np.array([i not in drop_idx for i in range(len(train))], dtype=bool)
    return train.iloc[keep_mask].reset_index(drop=True)


def trust_weight(train: pd.DataFrame, lam: dict[str, float] | None = None,
                 eps: float = config.TRUST_EPS) -> np.ndarray:
    """w = max(eps, 1 − min(1, Σ_k lam[k] · cờ_k)), float32, cùng độ dài và thứ tự với train."""
    if lam is None:
        if config.TRUST_LAMBDA_IS_PROVISIONAL:
            raise RuntimeError("config.TRUST_LAMBDA còn tạm: chốt λ trước khi dùng trọng số tin cậy")
        lam = config.TRUST_LAMBDA
    penalty = np.zeros(len(train), dtype=float)
    for name, value in lam.items():
        penalty += value * train[name].to_numpy(dtype=float)
    return np.maximum(eps, 1.0 - np.minimum(1.0, penalty)).astype(np.float32)


def apply_mitigation(
    train: pd.DataFrame,
    mitigation: str | None,
    *,
    seed: int = 0,
) -> tuple[pd.DataFrame, np.ndarray | None]:
    """Trả (train dùng để huấn luyện, sample_weight). train phải đã có 3 cột cờ (xem attach_flags).

    "tce"/"rce" trả nguyên train vì hai biện pháp này nằm trong loss của MF-BCE.
    "random_drop" loại ngẫu nhiên đúng bằng số cặp mà "filter" loại (tái lập theo `seed`).
    """
    if mitigation is None or mitigation in ("tce", "rce"):
        return train, None
    if mitigation == "filter":
        return hard_filter(train), None
    if mitigation == "random_drop":
        return random_drop(train, seed=seed), None
    if mitigation == "trust":
        return train, trust_weight(train)
    if mitigation in ESAR_MITIGATIONS:
        return train, esar_weight(train, mitigation)
    raise ValueError(f"biện pháp không hợp lệ: {mitigation!r}")
