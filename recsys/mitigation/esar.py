"""Trọng số ESAR và các đối chứng M3–M6 trên MF-BCE (docs/ESAR_V2_PROPOSAL.md mục 3, 4.2, 6.1, 6.2).

    M3 esar_v1 : a = g_u                       w = max(ε, 1 − α·s·a)
    M4 esar_v2 : a = c_ui + (1 − c_ui)·g_u     w = max(ε, 1 − α·s·a)
    M5 esar_m5 : w = max(ε, 1 − β·s), β chọn sao cho Σ(1 − w) bằng của M4
    M6 esar_m6 : như M4 nhưng c_ui = c0 cố định; config.ESAR_C0 = None → c0 khớp ngân sách với M4

Với s_ui = min(1, Σ_k f_uik·λ_k), g_u = n_u/(n_u + τ), r_k = m_k/(m_k + κ).

`train` phải đã có các cột cờ (trust.attach_flags) và là train TRƯỚC khi lọc của điều kiện đang xét.
Chỉ đọc user_id, product_id và cột cờ; KHÔNG đọc is_fake. Mọi hàm trọng số trả float32 trong [ε, 1],
cùng độ dài và thứ tự dòng với train. Tham số để None thì lấy từ config tại lúc gọi.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

import numpy as np
import pandas as pd

from recsys import config

_BISECT_STEPS = 200


# ---------------------------------------------------------------- tham số
def _lam(lam: Mapping[str, float] | None) -> Mapping[str, float]:
    if lam is not None:
        return lam
    if config.TRUST_LAMBDA_IS_PROVISIONAL:
        raise RuntimeError("config.TRUST_LAMBDA còn tạm: chốt λ trước khi dùng trọng số ESAR")
    return config.TRUST_LAMBDA


def _tau(tau: float | None) -> float:
    value = float(config.ESAR_TAU if tau is None else tau)
    if not (np.isfinite(value) and value > 0):
        raise ValueError(f"tau phải hữu hạn và > 0, nhận {value}")
    return value


def _alpha(alpha: float | None) -> float:
    value = float(config.ESAR_ALPHA if alpha is None else alpha)
    if not (np.isfinite(value) and value >= 0):
        raise ValueError(f"alpha phải hữu hạn và >= 0, nhận {value}")
    return value


def _eps(eps: float | None) -> float:
    value = float(config.TRUST_EPS if eps is None else eps)
    if not 0 < value <= 1:
        raise ValueError(f"eps phải thuộc (0, 1], nhận {value}")
    return value


# ---------------------------------------------------------------- thành phần n_u, g_u, s_ui, c_ui
def user_history_counts(train: pd.DataFrame) -> np.ndarray:
    """n_u theo từng dòng: số product_id khác nhau của user trong train."""
    return train.groupby("user_id")["product_id"].transform("nunique").to_numpy(dtype=np.int64)


def _history_factor(train: pd.DataFrame, tau: float | None) -> np.ndarray:
    """g_u = n_u / (n_u + τ)."""
    n_u = user_history_counts(train).astype(float)
    return n_u / (n_u + _tau(tau))


def _penalty_sum(train: pd.DataFrame, lam: Mapping[str, float]) -> np.ndarray:
    """Σ_k f_uik·λ_k, chưa chặn 1."""
    total = np.zeros(len(train), dtype=float)
    for name, value in lam.items():
        total += value * train[name].to_numpy(dtype=float)
    return total


def base_penalty(train: pd.DataFrame, lam: Mapping[str, float] | None = None) -> np.ndarray:
    """s_ui = min(1, Σ_k f_uik·λ_k), cùng mức phạt với Trust Weight."""
    return np.minimum(1.0, _penalty_sum(train, _lam(lam)))


def evidence_confidence(
    train: pd.DataFrame,
    lam: Mapping[str, float] | None = None,
    label_counts: Mapping[str, int] | None = None,
    kappa: float | None = None,
) -> np.ndarray:
    """c_ui = trung bình r_k = m_k/(m_k + κ) theo phần đóng góp f_uik·λ_k của từng cờ.

    c_ui đo mức hỗ trợ nhãn theo QUY TẮC, không phải xác suất đúng của từng review.
    Cặp có Σ f·λ = 0 nhận c = 0; giá trị này không ảnh hưởng vì s = 0 luôn cho w = 1.
    Cờ có λ > 0 mà không có nhãn hợp lệ (m_k ≤ 0 hoặc thiếu) → ValueError: λ của cờ đó chưa ước lượng được,
    phải bỏ cờ khỏi `lam` ở MỌI nhánh dùng chung điểm phạt (kể cả Trust), không gán ngầm r_k = 0.
    """
    lam = _lam(lam)
    counts = config.ESAR_LABEL_COUNTS if label_counts is None else label_counts
    k = float(config.ESAR_KAPPA if kappa is None else kappa)
    if not (np.isfinite(k) and k > 0):
        raise ValueError(f"kappa phải hữu hạn và > 0, nhận {k}")

    lam_r: dict[str, float] = {}
    for name, value in lam.items():
        if value == 0:
            continue
        m = float(counts.get(name, 0))
        if not (np.isfinite(m) and m > 0):
            raise ValueError(f"cờ {name!r} có λ = {value} nhưng không có nhãn hợp lệ (m_k = {m:g})")
        lam_r[name] = value * m / (m + k)

    den = _penalty_sum(train, lam)
    num = _penalty_sum(train, lam_r)
    return np.divide(num, den, out=np.zeros(len(train), dtype=float), where=den > 0)


# ---------------------------------------------------------------- trọng số
def _interp_weight(s: np.ndarray, g: np.ndarray, c: np.ndarray | float, alpha: float, eps: float) -> np.ndarray:
    """max(ε, 1 − α·s·(c + (1 − c)·g)) dạng float64; chặn sàn SAU khi nội suy."""
    return np.clip(1.0 - alpha * s * (c + (1.0 - c) * g), eps, 1.0)


def esar_v1_weight(
    train: pd.DataFrame,
    lam: Mapping[str, float] | None = None,
    *,
    tau: float | None = None,
    alpha: float | None = None,
    eps: float | None = None,
) -> np.ndarray:
    """M3 (V1): chỉ điều tiết theo độ dài lịch sử, a = g_u."""
    w = _interp_weight(base_penalty(train, lam), _history_factor(train, tau), 0.0, _alpha(alpha), _eps(eps))
    return w.astype(np.float32)


def _v2_weight64(train, lam, label_counts, tau, kappa, alpha, eps) -> np.ndarray:
    c = evidence_confidence(train, lam, label_counts, kappa)
    return _interp_weight(base_penalty(train, lam), _history_factor(train, tau), c, _alpha(alpha), _eps(eps))


def esar_v2_weight(
    train: pd.DataFrame,
    lam: Mapping[str, float] | None = None,
    label_counts: Mapping[str, int] | None = None,
    *,
    tau: float | None = None,
    kappa: float | None = None,
    alpha: float | None = None,
    eps: float | None = None,
) -> np.ndarray:
    """M4 (V2): a = c_ui + (1 − c_ui)·g_u."""
    return _v2_weight64(train, lam, label_counts, tau, kappa, alpha, eps).astype(np.float32)


def budget_matched_trust_weight_with_stats(
    train: pd.DataFrame,
    lam: Mapping[str, float] | None = None,
    label_counts: Mapping[str, int] | None = None,
    *,
    tau: float | None = None,
    kappa: float | None = None,
    alpha: float | None = None,
    eps: float | None = None,
) -> tuple[np.ndarray, dict[str, float]]:
    """M5 kèm số đo ngân sách: beta, target_budget (B_4), actual_budget, budget_diff = actual − target.

    Ngân sách tính ở float64, trước khi ép trọng số về float32.
    """
    a, e = _alpha(alpha), _eps(eps)
    s = base_penalty(train, lam)
    target = float(np.sum(1.0 - _v2_weight64(train, lam, label_counts, tau, kappa, a, e)))

    def spent(beta: float) -> float:
        return float(np.sum(np.minimum(1.0 - e, beta * s)))

    beta = 0.0
    if target > 0:
        beta = target / float(s.sum())
        if beta * float(s.max()) > 1.0 - e:   # có cặp chạm sàn → vế trái không còn tuyến tính theo β
            lo, hi = 0.0, a                   # 0 ≤ a_ui ≤ 1 nên nghiệm luôn nằm trong [0, α]
            for _ in range(_BISECT_STEPS):
                mid = (lo + hi) / 2
                if spent(mid) < target:
                    lo = mid
                else:
                    hi = mid
            beta = hi
    actual = spent(beta)
    stats = {"beta": beta, "target_budget": target, "actual_budget": actual, "budget_diff": actual - target}
    return np.clip(1.0 - beta * s, e, 1.0).astype(np.float32), stats


def budget_matched_trust_weight(train: pd.DataFrame, *args: Any, **kwargs: Any) -> np.ndarray:
    """M5: Trust Weight có cùng tổng mức giảm trọng số với M4 (tham số như hàm _with_stats)."""
    return budget_matched_trust_weight_with_stats(train, *args, **kwargs)[0]


def fixed_interp_weight(
    train: pd.DataFrame,
    lam: Mapping[str, float] | None = None,
    *,
    c0: float | None = None,
    tau: float | None = None,
    alpha: float | None = None,
    eps: float | None = None,
) -> np.ndarray:
    """M6: V2 với c_ui = c0 ở mọi cặp. c0 và config.ESAR_C0 cùng None → budget_matched_c0 trên chính train này."""
    value = config.ESAR_C0 if c0 is None else c0
    c = budget_matched_c0(train, lam, tau=tau) if value is None else float(value)
    if not 0 <= c <= 1:
        raise ValueError(f"c0 phải thuộc [0, 1], nhận {c}")
    w = _interp_weight(base_penalty(train, lam), _history_factor(train, tau), c, _alpha(alpha), _eps(eps))
    return w.astype(np.float32)


def budget_matched_c0(
    train: pd.DataFrame,
    lam: Mapping[str, float] | None = None,
    label_counts: Mapping[str, int] | None = None,
    *,
    tau: float | None = None,
    kappa: float | None = None,
) -> float:
    """Mốc chẩn đoán: c0 cho M6 cùng ngân sách với M4 khi không cặp nào chạm sàn.

    c0 = Σ s(1 − g)c / Σ s(1 − g). Mẫu số bằng 0 (không cặp nào bị phạt) → trả 0.0;
    khi đó mọi c0 đều cho cùng trọng số nên giá trị này không mang thông tin.
    """
    room = base_penalty(train, lam) * (1.0 - _history_factor(train, tau))
    den = float(room.sum())
    if den <= 0:
        return 0.0
    c = evidence_confidence(train, lam, label_counts, kappa)
    return float(np.clip(float((room * c).sum()) / den, 0.0, 1.0))


# ---------------------------------------------------------------- nối với apply_mitigation / stage2
_WEIGHT_FUNCS: dict[str, Callable[[pd.DataFrame], np.ndarray]] = {
    "esar_v1": esar_v1_weight,
    "esar_v2": esar_v2_weight,
    "esar_m5": budget_matched_trust_weight,
    "esar_m6": fixed_interp_weight,
}
ESAR_MITIGATIONS: tuple[str, ...] = tuple(_WEIGHT_FUNCS)


def esar_weight(train: pd.DataFrame, mitigation: str) -> np.ndarray:
    """Trọng số của biện pháp ESAR theo tên, dùng tham số trong config."""
    return _WEIGHT_FUNCS[mitigation](train)


def esar_params(mitigation: str | None) -> dict[str, Any] | None:
    """Tham số config thực sự ảnh hưởng tới biện pháp (ghi vào summary.json); không phải ESAR → None."""
    if mitigation not in _WEIGHT_FUNCS:
        return None
    params: dict[str, Any] = {
        "lambda": dict(config.TRUST_LAMBDA),
        "eps": config.TRUST_EPS,
        "tau": config.ESAR_TAU,
        "alpha": config.ESAR_ALPHA,
    }
    if mitigation in ("esar_v2", "esar_m5") or (mitigation == "esar_m6" and config.ESAR_C0 is None):
        params["kappa"] = config.ESAR_KAPPA
        params["label_counts"] = dict(config.ESAR_LABEL_COUNTS)
    if mitigation == "esar_m6":
        params["c0"] = "khop_ngan_sach" if config.ESAR_C0 is None else config.ESAR_C0
    return params


def esar_stats(train: pd.DataFrame, mitigation: str | None) -> dict[str, float] | None:
    """Số đo ngân sách cần lưu cùng kết quả (mục 6.1): M5 (β) và M6 khớp ngân sách (c0); biện pháp khác → None."""
    if mitigation == "esar_m6" and config.ESAR_C0 is None:
        target = float(np.sum(1.0 - _v2_weight64(train, None, None, None, None, _alpha(None), _eps(None))))
        actual = float(np.sum(1.0 - fixed_interp_weight(train).astype(float)))
        return {"c0": budget_matched_c0(train), "target_budget": target, "actual_budget": actual, "budget_diff": actual - target}
    if mitigation != "esar_m5":
        return None
    return budget_matched_trust_weight_with_stats(train)[1]
