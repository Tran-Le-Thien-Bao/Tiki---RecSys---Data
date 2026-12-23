"""Các điều kiện đầu vào chung của kiểm toán và báo cáo Stage 2."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

GROUP_HITS = ("hit_unpop@10", "hit_mid@10")
REQUIRED_COLUMNS = {
    "per_user.parquet": ("user_hash", "ndcg@10", "hit@10", "recall@10", "target_score@0"),
    "per_user_targets.parquet": ("user_hash", *GROUP_HITS),
    "per_target_hits.parquet": ("product_id", "group", "denom", "hits@10", "hit_rate@10"),
}


def user_hit_errors(users: pd.DataFrame, groups: pd.DataFrame, metrics: object,
                    tol: float = 1e-6) -> list[tuple[str, str]]:
    """Đối chiếu theo người. Một người có thể trúng cả hai nhóm mục tiêu."""
    errors = []
    for frame, name, code in (
        (users, "per_user.parquet", "duplicate_user_hash"),
        (groups, "per_user_targets.parquet", "duplicate_user_targets_hash"),
    ):
        if "user_hash" not in frame:
            return errors  # Nơi gọi kiểm riêng các cột bắt buộc.
        keys = frame["user_hash"]
        if keys.isna().any() or keys.astype(str).str.strip().eq("").any():
            errors.append(("invalid_user_hash", f"{name} có user_hash trống"))
        if keys.astype(str).duplicated().any():
            errors.append((code, f"{name} có user_hash trùng"))
    if errors:
        return errors

    keys = pd.Index(users["user_hash"].astype(str))
    group_keys = pd.Index(groups["user_hash"].astype(str))
    order = group_keys.get_indexer(keys)
    if len(keys) != len(group_keys) or (order < 0).any():
        return [("user_targets_mismatch", "Tập user_hash của hai tệp không trùng khớp")]
    if not len(keys) or "hit@10" not in users or not set(GROUP_HITS).issubset(groups):
        return errors

    total = users["hit@10"].to_numpy(dtype=float)
    hits = groups[list(GROUP_HITS)].to_numpy(dtype=float)[order]
    if not np.isin(total, [0, 1]).all() or not np.isin(hits, [0, 1]).all():
        return [("non_binary_hit", "Các cột hit@10 tổng và theo nhóm phải là 0 hoặc 1")]
    mismatch = total != hits.any(axis=1)
    if mismatch.any():
        errors.append(("group_hit_mismatch", f"{mismatch.sum()} người có hit@10 khác OR của hai nhóm"))
    for col, mean in zip(GROUP_HITS, hits.mean(axis=0)):
        value = metrics.get(col) if isinstance(metrics, dict) else None
        if (type(value) not in (int, float) or not math.isfinite(value) or abs(value - mean) > tol):
            errors.append(("group_mean_mismatch", f"summary.metrics.{col} thiếu hoặc lệch trung bình nhóm"))
    return errors
