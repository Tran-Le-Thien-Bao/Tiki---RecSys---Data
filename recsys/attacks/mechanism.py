"""Hồ sơ giả cho thí nghiệm cơ chế `mechanism_n2` (docs/DS300_E2_Mau_B45.md, mục 8.3 Nhánh 2).

Hồ sơ được dựng để bật đúng cờ `promo` hoặc `burst`, chỉ dùng kiểm chứng cơ chế trọng số,
KHÔNG đại diện cho tấn công thực tế. Tương tác, mục tiêu, sản phẩm đệm và thời gian lấy nguyên từ
`generate_attack`; chỉ đổi review của dòng mục tiêu:

- pass_idx = (j // số mục tiêu) % 2 = 0 (promo): 1 review có từ khóa quảng cáo, hậu tố uid để không trùng nội dung;
- pass_idx = 1 (burst): 2 review cùng sản phẩm, cùng thời điểm, không có từ khóa.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from recsys import config
from recsys.attacks.generate import AttackData, generate_attack

MECH_PREFIX = "mech_"
MECHANISM_TYPES: tuple[str, ...] = tuple(MECH_PREFIX + a for a in config.ATTACK_TYPES)
PROMO_TEXT = "săn sale ưu đãi {uid}"   # câu tự đặt, không lấy từ dữ liệu


def is_mechanism(attack: str | None) -> bool:
    """True nếu tên kiểu thuộc thí nghiệm cơ chế."""
    return attack in MECHANISM_TYPES


def generate_mechanism(train: pd.DataFrame, targets: pd.DataFrame, attack: str, level: float, seed: int) -> AttackData:
    """Sinh hồ sơ cơ chế; `attack` dạng 'mech_<kiểu nền>'. Các mức lồng nhau như bộ sinh gốc."""
    if not is_mechanism(attack):
        raise ValueError(f"attack phải thuộc {MECHANISM_TYPES}, nhận {attack!r}")
    base = generate_attack(train, targets, attack=attack[len(MECH_PREFIX):], level=level, seed=seed)
    inter, rev = base.interactions.copy(), base.reviews.copy()
    target_ids = set(targets["product_id"].astype(int))

    def split(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Mặt nạ dòng mục tiêu thuộc nhóm promo và nhóm burst."""
        j = config.FAKE_USER_ID_START - df["user_id"].to_numpy()
        on_target = df["product_id"].isin(target_ids).to_numpy()
        is_burst = (j // len(targets)) % 2 == 1
        return on_target & ~is_burst, on_target & is_burst

    promo, burst = split(rev)
    rev.loc[promo, "content"] = [PROMO_TEXT.format(uid=u) for u in rev.loc[promo, "user_id"]]
    extra = rev[burst].copy()
    extra["content"] = ""
    extra["review_id"] = int(rev["review_id"].min()) - 1 - np.arange(len(extra))
    rev = pd.concat([rev, extra], ignore_index=True).astype(base.reviews.dtypes.to_dict())

    inter.loc[split(inter)[1], "n_reviews"] = 2
    inter = inter.astype(base.interactions.dtypes.to_dict())
    return AttackData(interactions=inter, reviews=rev,
                      info={**base.info, "attack": attack, "n_promo_profiles": int(promo.sum()), "n_burst_profiles": int(burst.sum())})


def generate_any(train: pd.DataFrame, targets: pd.DataFrame, attack: str, level: float, seed: int) -> AttackData:
    """Chọn bộ sinh theo tên kiểu: tấn công gốc hoặc cơ chế."""
    fn = generate_mechanism if is_mechanism(attack) else generate_attack
    return fn(train, targets, attack=attack, level=level, seed=seed)
