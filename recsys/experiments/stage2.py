"""Chạy một cấu hình thí nghiệm Giai đoạn 2 (2a, 2b, 2c) — dùng chung cho RQ1, RQ2 và RQ4.

Chạy CLI (sau khi B3 đã chốt; mặc định chạy trên validation, chỉ mở test khi đã khóa cấu hình):
    python -m recsys.experiments.stage2 --part 2a --eval-split val
    python -m recsys.experiments.stage2 --part 2a --eval-split test

Quy ước giao diện (đồng bộ với A2, A3, B4 và B5):
1. Cờ luôn tính theo đúng thứ tự A2: train_window(real_reviews, t_val) -> gộp fake_reviews
   (assert created_at < t_val) -> flag_reviews() -> attach_flags(). `t_val` bắt buộc.
2. Biện pháp phòng thủ KHÔNG đọc cột `is_fake`.
3. `filter` dùng trust.hard_filter (cả 3 cờ), `trust` dùng trust.trust_weight (λ đã chốt).
4. `tce`/`rce` chỉ hợp lệ với `mf_bce`, truyền loss=cfg.mitigation và loss_params=TCE_PARAMS/RCE_PARAMS.
5. Top-K và target_rank dùng `exclude_history` (lịch sử train gốc trước khi lọc). User mất hết lịch sử
   vẫn được giữ trong mẫu số.
6. Lưu thêm `per_target_hits.parquet` (tử số, mẫu số và hit_rate theo từng sản phẩm mục tiêu)
   để tính trung bình đều theo sản phẩm (macro_hit@K).
7. `per_user.parquet` lưu: recall@10/20, ndcg@10/20, hit@10/20, target_score@0, target_rank@0
   (hậu tố @0 để đúng quy ước `<metric>@<K>` của schema.validate_per_user).
"""
from __future__ import annotations

import argparse
import importlib
import inspect
import json
import logging
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from recsys import config
from recsys.attacks.generate import (
    REVIEW_FLAG_COLUMNS,
    AttackData,
    generate_attack,
    inject,
    load_t_val,
    select_targets,
)
from recsys.evaluation.metrics import evaluate, hit_at_k, truth_from_df
from recsys.evaluation.results import hash_user, save_run
from recsys.mitigation.esar import esar_params
from recsys.mitigation.trust import apply_mitigation, attach_flags, pair_flags
from recsys.models.base import Recommender
from recsys.schema import RunConfig, validate_per_user

log = logging.getLogger(__name__)

_MODEL_SPECS: dict[str, tuple[str, str]] = {
    "popular": ("recsys.models.popular", "Popular"),
    "itemknn": ("recsys.models.itemknn", "ItemKNN"),
    "als": ("recsys.models.als", "ALS"),
    "bpr": ("recsys.models.bpr", "BPR"),
    "mf_bce": ("recsys.models.mf_bce", "MFBCE"),
    "lightfm": ("recsys.models.lightfm_model", "LightFMModel"),
}

_DEFAULT_MODEL_PARAMS: dict[str, str] = {
    "mf_bce": "MF_BCE_PARAMS",
    "bpr": "BPR_PARAMS",
    "lightfm": "LIGHTFM_PARAMS",
}

STAGE2B_MITIGATIONS: tuple[str, ...] = ("filter", "trust", "tce", "rce")
STAGE2C_MODELS: tuple[str, ...] = ("als", "bpr", "itemknn")
VALID_EVAL_SPLITS: tuple[str, ...] = ("val", "test")


def model_for(cfg: RunConfig) -> Recommender:
    """Tạo mô hình với tham số đã chốt trong config.py (cfg.params ghi đè nếu có).

    mitigation 'tce'/'rce' chỉ hợp lệ với model 'mf_bce': MFBCE(loss=..., loss_params=config.TCE_*/RCE_*).
    """
    if cfg.model not in _MODEL_SPECS:
        raise ValueError(f"Mô hình không hợp lệ: {cfg.model!r}")

    if cfg.mitigation in ("tce", "rce") and cfg.model != "mf_bce":
        raise ValueError(
            f"Biện pháp {cfg.mitigation!r} chỉ hợp lệ với mô hình 'mf_bce', nhận {cfg.model!r}"
        )

    params: dict[str, Any] = {}
    attr = _DEFAULT_MODEL_PARAMS.get(cfg.model)
    if attr is not None:
        params.update(getattr(config, attr))

    if cfg.mitigation in ("tce", "rce"):
        params["loss"] = cfg.mitigation
        lp_attr = "TCE_PARAMS" if cfg.mitigation == "tce" else "RCE_PARAMS"
        params["loss_params"] = dict(getattr(config, lp_attr, {}))

    if cfg.params:
        params.update(cfg.params)

    mod_path, cls_name = _MODEL_SPECS[cfg.model]
    mod = importlib.import_module(mod_path)
    cls = getattr(mod, cls_name)
    return cls(**params)


def _flag_and_mitigate(
    train_df: pd.DataFrame,
    real_reviews: pd.DataFrame,
    mitigation: str | None,
    *,
    t_val: int,
    fake_reviews: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, np.ndarray | None, pd.DataFrame]:
    """Bước 2–3: cắt cửa sổ thời gian (t_val), gắn cờ và áp dụng biện pháp phòng thủ.

    Hàm này KHÔNG đọc cột `is_fake` ở bất kỳ chỗ nào.
    Trả (train_fit, sample_weight, train_flagged).
    """
    if t_val is None:
        raise ValueError("Stage 2 bắt buộc truyền t_val để tránh rò rỉ thời gian khi gắn cờ")
    cols = list(REVIEW_FLAG_COLUMNS)
    fake_sub = fake_reviews[cols] if fake_reviews is not None else None
    flags = pair_flags(real_reviews[cols], t_val=int(t_val), fake_reviews=fake_sub)
    train_flagged = attach_flags(train_df, flags)
    train_fit, sample_weight = apply_mitigation(train_flagged, mitigation)
    return train_fit, sample_weight, train_flagged


def build_train(
    cfg: RunConfig,
    train: pd.DataFrame,
    reviews: pd.DataFrame,
    t_val: int,
    *,
    attack_data: AttackData | None = None,
    targets: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, np.ndarray | None, set[int]]:
    """Chuẩn bị dữ liệu huấn luyện cho một cấu hình giai đoạn 2.

    1) Nếu cfg.attack khác None: inject() hồ sơ giả của (attack, level, seed);
    2) train_window(reviews, t_val) -> gộp review giả (assert < t_val) -> pair_flags -> attach_flags;
    3) apply_mitigation(train, cfg.mitigation) -> (train_fit, sample_weight);
    4) Trả (train_fit, sample_weight, target_set). Không đọc cột is_fake ở bước 2–3.
    """
    if t_val is None:
        raise ValueError("build_train bắt buộc truyền t_val")
    targets_df = targets if targets is not None else select_targets(train, cfg.seed)
    target_set = {int(p) for p in targets_df["product_id"].tolist()}

    if cfg.attack is not None:
        atk = (
            attack_data
            if attack_data is not None
            else generate_attack(train, targets_df, cfg.attack, cfg.attack_level, cfg.seed)
        )
        train_combined = inject(train, atk)
        fake_reviews = atk.reviews
    else:
        train_combined = train.copy()
        fake_reviews = None

    train_fit, sample_weight, _ = _flag_and_mitigate(
        train_combined, reviews, cfg.mitigation, t_val=int(t_val), fake_reviews=fake_reviews,
    )
    return train_fit, sample_weight, target_set


def eval_warm_real_users(train_clean: pd.DataFrame, eval_df: pd.DataFrame) -> list[int]:
    """Tập user đánh giá cố định: user thật (>= 0) có trong cả train sạch và eval_df.

    Giữ nguyên cả các user mất hết lịch sử sau khi lọc (không loại khỏi mẫu số).
    """
    real_train = set(train_clean.loc[train_clean["user_id"] >= 0, "user_id"].astype(int).unique())
    real_eval = set(eval_df.loc[eval_df["user_id"] >= 0, "user_id"].astype(int).unique())
    return sorted(real_train & real_eval)


def _build_exclude_history(train_clean: pd.DataFrame) -> dict[int, set[int]]:
    """Lịch sử tương tác train gốc (trước khi lọc) của các user thật."""
    real_train = train_clean[train_clean["user_id"] >= 0]
    return {
        int(u): set(map(int, g)) for u, g in real_train.groupby("user_id")["product_id"]
    }


def _recommend_with_history(
    model: Recommender,
    eval_users: list[int],
    k: int,
    exclude_history: dict[int, set[int]],
) -> dict[int, list[int]]:
    """Lấy Top-K có loại sản phẩm đã xem theo `exclude_history` (lịch sử train gốc).

    Gọi trực tiếp `model.recommend(..., exclude_history=exclude_history)` khi A3 đã có trên Recommender;
    nếu chưa có thì tự mask từ `model.score()` để vẫn loại đúng sản phẩm đã xem kể cả khi user mất hết lịch sử.
    """
    sig = inspect.signature(model.recommend)
    if "exclude_history" in sig.parameters:
        return model.recommend(eval_users, k=k, exclude_seen=True, exclude_history=exclude_history)

    if not eval_users:
        return {}
    scores = model.score(eval_users)
    result: dict[int, list[int]] = {}
    for row, u in enumerate(eval_users):
        s = scores[row].astype(np.float64, copy=True)
        if np.isnan(s).all():
            result[u] = []
            continue
        s[np.isnan(s)] = -np.inf
        uidx = model.user_index.get(u)
        if uidx is not None and model.R is not None:
            seen_r = model.R.indices[model.R.indptr[uidx]: model.R.indptr[uidx + 1]]
            s[seen_r] = -np.inf
        for pid in exclude_history.get(u, ()):
            idx = model.item_index.get(pid)
            if idx is not None:
                s[idx] = -np.inf
        valid = np.flatnonzero(np.isfinite(s))
        if len(valid) == 0:
            result[u] = []
            continue
        kk = min(k, len(valid))
        order = valid[np.lexsort((valid, -s[valid]))][:kk]
        result[u] = [int(p) for p in model.item_ids[order]]
    return result


def evaluate_stage2(
    model: Recommender,
    train_clean: pd.DataFrame,
    eval_df: pd.DataFrame,
    targets: set[int],
    ks: Sequence[int] = config.TOP_KS,
) -> pd.DataFrame:
    """Đánh giá mô hình trên tập user thật warm của bản sạch.

    Top-K và target_rank dùng `exclude_history` (lịch sử train gốc). User mất hết lịch sử sau lọc
    vẫn giữ trong mẫu số. Trả bảng per_user đúng schema: recall@K, ndcg@K, hit@K, target_score@0, target_rank@0.
    """
    eval_users = eval_warm_real_users(train_clean, eval_df)
    warm_set = set(eval_users)
    eval_sub = eval_df[eval_df["user_id"].isin(warm_set)]
    truth = truth_from_df(eval_sub)

    ordered_truth = {u: truth[u] for u in eval_users if u in truth}
    eval_users = list(ordered_truth.keys())

    exclude_history = _build_exclude_history(train_clean)
    max_k = max(ks)
    recs = _recommend_with_history(model, eval_users, k=max_k, exclude_history=exclude_history)
    per_user = evaluate(recs, ordered_truth, warm_users=warm_set, ks=ks)

    scores_all = model.score(eval_users) if eval_users else np.empty((0, len(model.item_ids)), dtype=np.float32)

    hit_cols: dict[int, list[float]] = {k: [] for k in ks}
    target_scores: list[float] = []
    target_ranks: list[float] = []

    for row_idx, u in enumerate(eval_users):
        u_seen = exclude_history.get(u, set())
        u_targets = targets - u_seen
        rec = recs.get(u, [])

        for k in ks:
            hit_cols[k].append(hit_at_k(rec, u_targets, k))

        t_indices = [model.item_index[p] for p in sorted(u_targets) if p in model.item_index]
        if not t_indices:
            target_scores.append(float("nan"))
            target_ranks.append(float("nan"))
            continue

        s = scores_all[row_idx].astype(np.float64, copy=True)
        if np.isnan(s).all():
            target_scores.append(float("nan"))
            target_ranks.append(float("nan"))
            continue

        t_vals = s[t_indices]
        finite_t = t_vals[np.isfinite(t_vals)]
        target_scores.append(float(np.mean(finite_t)) if len(finite_t) else float("nan"))

        # Mask giống hệt _recommend_with_history (cả R lẫn exclude_history gốc) để tính target_rank@0
        s[np.isnan(s)] = -np.inf
        uidx = model.user_index.get(u)
        if uidx is not None and model.R is not None:
            seen_idx = model.R.indices[model.R.indptr[uidx]: model.R.indptr[uidx + 1]]
            s[seen_idx] = -np.inf
        for pid in u_seen:
            idx = model.item_index.get(pid)
            if idx is not None:
                s[idx] = -np.inf

        item_indices = np.arange(len(s))
        best_rank = float("inf")
        for tidx in t_indices:
            st = s[tidx]
            if not np.isfinite(st):
                continue
            higher = int(np.sum(s > st))
            tie_before = int(np.sum((s == st) & (item_indices < tidx)))
            rank = 1 + higher + tie_before
            if rank < best_rank:
                best_rank = float(rank)
        target_ranks.append(best_rank if np.isfinite(best_rank) else float("nan"))

    for k in ks:
        per_user[f"hit@{k}"] = hit_cols[k]
    per_user["target_score@0"] = target_scores
    per_user["target_rank@0"] = target_ranks

    validate_per_user(per_user, "stage2_per_user")
    return per_user


def evaluate_per_target_hits(
    recs: Mapping[int, Sequence[int]],
    targets_df: pd.DataFrame,
    eval_users: Sequence[int],
    exclude_history: Mapping[int, set[int]],
    model_item_index: Mapping[int, int],
    ks: Sequence[int] = config.TOP_KS,
) -> pd.DataFrame:
    """Tính tử số (hits@K), mẫu số (denom) và hit_rate@K cho TỪNG sản phẩm mục tiêu (C2).

    Mẫu số của sản phẩm p là số user đánh giá chưa từng tương tác với p trong train gốc
    (bao gồm cả user mất hết lịch sử sau khi lọc). Sản phẩm biến mất khỏi train sau lọc vẫn có dòng
    với in_train_fit=False và hits@K=0.
    """
    rows: list[dict[str, Any]] = []
    for _, trow in targets_df.iterrows():
        pid = int(trow["product_id"])
        group = str(trow["group"]) if "group" in trow else "unknown"
        eligible = [u for u in eval_users if pid not in exclude_history.get(u, set())]
        denom = len(eligible)
        row: dict[str, Any] = {
            "product_id": pid,
            "group": group,
            "in_train_fit": pid in model_item_index,
            "denom": int(denom),
        }
        for k in ks:
            hits = sum(1 for u in eligible if pid in recs.get(u, ())[:k])
            row[f"hits@{k}"] = int(hits)
            row[f"hit_rate@{k}"] = float(hits / denom) if denom > 0 else float("nan")
        rows.append(row)
    return pd.DataFrame(rows)


def _evaluate_target_groups(
    recs: Mapping[int, Sequence[int]],
    eval_users: Sequence[int],
    exclude_history: Mapping[int, set[int]],
    targets_df: pd.DataFrame,
    ks: Sequence[int] = config.TOP_KS,
) -> pd.DataFrame:
    """Tính hit@K theo user tách 2 nhóm mục tiêu (unpopular / mid) cho bảng T1."""
    unpop_set = set(targets_df.loc[targets_df["group"] == "unpopular", "product_id"].astype(int).tolist())
    mid_set = set(targets_df.loc[targets_df["group"] == "mid", "product_id"].astype(int).tolist())

    rows: list[dict[str, Any]] = []
    for u in eval_users:
        u_seen = exclude_history.get(u, set())
        rec = recs.get(u, [])
        row: dict[str, Any] = {"user_hash": hash_user(u)}
        for k in ks:
            row[f"hit_unpop@{k}"] = hit_at_k(rec, unpop_set - u_seen, k)
            row[f"hit_mid@{k}"] = hit_at_k(rec, mid_set - u_seen, k)
        rows.append(row)
    df = pd.DataFrame(rows)
    if len(df):
        df["user_hash"] = df["user_hash"].astype("string")
    return df


def _load_or_build_attack(
    cfg: RunConfig,
    train_clean: pd.DataFrame,
    attacks_dir: Path,
) -> tuple[pd.DataFrame, AttackData | None]:
    """Đọc targets/attack đã sinh từ đĩa nếu có; nếu không thì sinh trực tiếp."""
    variant_dir = attacks_dir / f"{cfg.star}_{cfg.k}core"
    t_path = variant_dir / f"s{cfg.seed}_targets.parquet"
    targets_df = pd.read_parquet(t_path) if t_path.exists() else select_targets(train_clean, cfg.seed)

    if cfg.attack is None:
        return targets_df, None

    stem = f"{cfg.attack}_{cfg.attack_level:g}_s{cfg.seed}"
    i_path = variant_dir / f"{stem}_interactions.parquet"
    r_path = variant_dir / f"{stem}_reviews.parquet"
    if i_path.exists() and r_path.exists():
        inter = pd.read_parquet(i_path)
        revs = pd.read_parquet(r_path)
        info = {
            "attack": cfg.attack,
            "level": float(cfg.attack_level),
            "seed": int(cfg.seed),
            "n_fake": int(inter["user_id"].nunique()),
            "n_interactions": int(len(inter)),
        }
        return targets_df, AttackData(interactions=inter, reviews=revs, info=info)

    atk = generate_attack(train_clean, targets_df, cfg.attack, cfg.attack_level, cfg.seed)
    return targets_df, atk


def run_config(
    cfg: RunConfig,
    root: Path = config.RESULTS_DIR,
    *,
    t_val: int | None = None,
    prep_summary_path: Path | None = None,
    splits_dir: Path | None = None,
    attacks_dir: Path | None = None,
    reviews_path: Path | None = None,
    products_path: Path | None = None,
    skip_existing: bool = True,
) -> dict[str, Any]:
    """Huấn luyện + đánh giá một cấu hình giai đoạn 2, lưu bằng save_run(stage='stage2', ...).

    Bỏ qua nếu đã có summary.json (resume) và tham số ESAR trong đó khớp config hiện tại.
    """
    if cfg.eval_split not in VALID_EVAL_SPLITS:
        raise ValueError(f"eval_split phải thuộc {VALID_EVAL_SPLITS}, nhận {cfg.eval_split!r}")

    mitigation_params = esar_params(cfg.mitigation)
    if mitigation_params is not None and cfg.eval_split == "test" and config.ESAR_IS_PROVISIONAL:
        raise RuntimeError("Tham số ESAR còn tạm: chốt trên validation trước khi chạy test")

    root_path = Path(root)
    summary_file = root_path / cfg.stage / cfg.run_id / "summary.json"
    if skip_existing and summary_file.exists():
        cached = json.loads(summary_file.read_text(encoding="utf-8"))
        # Tham số ESAR không nằm trong run_id: đổi τ, κ, α, c0 thì phải chạy lại, không trả kết quả cũ
        if cached.get("mitigation_params") == mitigation_params:
            cached["skipped"] = True
            return cached

    effective_t_val = (
        int(t_val)
        if t_val is not None
        else load_t_val(prep_summary_path if prep_summary_path is not None else config.PREP_SUMMARY_PATH)
    )

    sp_root = Path(splits_dir) if splits_dir is not None else config.SPLITS_DIR
    sp_dir = sp_root / f"{cfg.star}_{cfg.k}core"
    train_clean = pd.read_parquet(sp_dir / "train.parquet")
    eval_df = pd.read_parquet(sp_dir / f"{cfg.eval_split}.parquet")

    rev_path = Path(reviews_path) if reviews_path is not None else config.REVIEWS_CLEAN_PATH
    reviews = pd.read_parquet(rev_path, columns=list(REVIEW_FLAG_COLUMNS))

    prod_path = Path(products_path) if products_path is not None else config.PRODUCTS_CLEAN_PATH
    item_features = pd.read_parquet(prod_path) if prod_path.exists() else None

    atk_root = Path(attacks_dir) if attacks_dir is not None else config.ATTACKS_DIR
    targets_df, atk_data = _load_or_build_attack(cfg, train_clean, atk_root)

    target_set = {int(p) for p in targets_df["product_id"].tolist()}
    if cfg.attack is not None and atk_data is not None:
        train_combined = inject(train_clean, atk_data)
        fake_reviews = atk_data.reviews
    else:
        train_combined = train_clean.copy()
        fake_reviews = None

    train_fit, sample_weight, train_flagged = _flag_and_mitigate(
        train_combined, reviews, cfg.mitigation, t_val=effective_t_val, fake_reviews=fake_reviews,
    )

    fake_rows = train_flagged[train_flagged["user_id"] < 0]
    fake_flag_counts = {c: int(fake_rows[c].sum()) for c in config.FLAG_NAMES}
    fake_flag_counts["any"] = int(fake_rows[list(config.FLAG_NAMES)].any(axis=1).sum())
    n_filtered = int(len(train_flagged) - len(train_fit)) if cfg.mitigation == "filter" else 0

    t0 = time.perf_counter()
    model = model_for(cfg)
    model.fit(train_fit, item_features=item_features, sample_weight=sample_weight, seed=cfg.seed)
    fit_s = time.perf_counter() - t0

    per_user = evaluate_stage2(model, train_clean, eval_df, target_set, ks=config.TOP_KS)

    eval_users = eval_warm_real_users(train_clean, eval_df)
    exclude_history = _build_exclude_history(train_clean)
    recs = _recommend_with_history(model, eval_users, k=max(config.TOP_KS), exclude_history=exclude_history)

    per_user_groups = _evaluate_target_groups(recs, eval_users, exclude_history, targets_df, ks=config.TOP_KS)
    per_target_df = evaluate_per_target_hits(
        recs, targets_df, eval_users, exclude_history, model.item_index, ks=config.TOP_KS,
    )

    metrics_mean: dict[str, float] = {}
    for col in per_user.columns:
        if "@" in col:
            vals = per_user[col].to_numpy(dtype=float)
            metrics_mean[col] = float(np.nanmean(vals)) if np.isfinite(vals).any() else float("nan")
    for col in per_user_groups.columns:
        if col != "user_hash":
            vals = per_user_groups[col].to_numpy(dtype=float)
            metrics_mean[col] = float(np.nanmean(vals)) if np.isfinite(vals).any() else float("nan")
    for k in config.TOP_KS:
        rates = per_target_df[f"hit_rate@{k}"].to_numpy(dtype=float) if len(per_target_df) else np.array([])
        metrics_mean[f"macro_hit@{k}"] = float(np.nanmean(rates)) if np.isfinite(rates).any() else float("nan")

    summary: dict[str, Any] = {
        "run_id": cfg.run_id,
        "config": cfg.to_dict(),
        "mitigation_params": mitigation_params,
        "t_val": effective_t_val,
        "n_eval_users": int(len(per_user)),
        "n_train_fit": int(len(train_fit)),
        "n_fake_profiles": int(fake_rows["user_id"].nunique()),
        "n_fake_interactions": int(len(fake_rows)),
        "fake_flag_counts": fake_flag_counts,
        "n_filtered": n_filtered,
        "n_targets_in_train_fit": int(per_target_df["in_train_fit"].sum()) if len(per_target_df) else 0,
        "per_target_hits": per_target_df.to_dict(orient="records"),
        "fit_s": round(float(fit_s), 4),
        "metrics": metrics_mean,
    }

    out_dir = save_run(stage=cfg.stage, run_id=cfg.run_id, per_user=per_user, summary=summary, root=root_path)
    per_user_groups.to_parquet(out_dir / "per_user_targets.parquet", index=False)
    per_target_df.to_parquet(out_dir / "per_target_hits.parquet", index=False)
    return summary


def stage2_configs(
    part: str,
    seeds: Sequence[int] = config.SEEDS_STAGE2,
    *,
    star: str = "all",
    k: int = 0,
    eval_split: str = "val",
) -> list[RunConfig]:
    """Sinh danh sách RunConfig đúng bảng mục 4.6 DO_AN cho phần '2a' | '2b' | '2c'.

    Mặc định eval_split='val' (chỉ chuyển sang 'test' sau khi đã khóa toàn bộ cấu hình).
    """
    if eval_split not in VALID_EVAL_SPLITS:
        raise ValueError(f"eval_split phải thuộc {VALID_EVAL_SPLITS}, nhận {eval_split!r}")

    attacked_datasets: list[tuple[str, float]] = [
        (atk, lvl) for atk in config.ATTACK_TYPES for lvl in config.ATTACK_LEVELS
    ]
    cfgs: list[RunConfig] = []

    if part == "2a":
        datasets: list[tuple[str | None, float]] = [(None, 0.0)] + attacked_datasets
        for m in config.MODELS:
            for atk, lvl in datasets:
                for s in seeds:
                    cfgs.append(
                        RunConfig(
                            stage="stage2",
                            model=m,
                            star=star,
                            k=k,
                            seed=int(s),
                            attack=atk,
                            attack_level=float(lvl),
                            mitigation=None,
                            eval_split=eval_split,
                        )
                    )
        return cfgs

    if part == "2b":
        for mit in STAGE2B_MITIGATIONS:
            for atk, lvl in attacked_datasets:
                for s in seeds:
                    cfgs.append(
                        RunConfig(
                            stage="stage2",
                            model="mf_bce",
                            star=star,
                            k=k,
                            seed=int(s),
                            attack=atk,
                            attack_level=float(lvl),
                            mitigation=mit,
                            eval_split=eval_split,
                        )
                    )
        return cfgs

    if part == "2c":
        for m in STAGE2C_MODELS:
            for atk, lvl in attacked_datasets:
                for s in seeds:
                    cfgs.append(
                        RunConfig(
                            stage="stage2",
                            model=m,
                            star=star,
                            k=k,
                            seed=int(s),
                            attack=atk,
                            attack_level=float(lvl),
                            mitigation="trust",
                            eval_split=eval_split,
                        )
                    )
        return cfgs

    raise ValueError(f"part phải là '2a', '2b' hoặc '2c', nhận {part!r}")


# ---------------------------------------------------------------- CLI
def _resolve_chosen_variant(star: str | None, k: int | None) -> tuple[str, int]:
    """Đọc bản dữ liệu đã chốt từ stage1_summary.json nếu không truyền --star/--k."""
    s1_path = config.RESULTS_DIR / "stage1" / "stage1_summary.json"
    if not s1_path.exists():
        raise RuntimeError(f"Chưa có {s1_path}; giai đoạn 1 chưa chốt bản dữ liệu.")
    s1 = json.loads(s1_path.read_text(encoding="utf-8"))
    if s1.get("tam_thoi", True):
        raise RuntimeError("Giai đoạn 1 chưa chốt bản dữ liệu (tam_thoi = true).")
    chosen = str(s1["chosen"])
    c_star, c_k_str = chosen.split("_", 1)
    c_k = int(c_k_str.replace("core", ""))
    if star is not None and k is not None and f"{star}_{k}core" != chosen:
        raise RuntimeError(f"Bản dữ liệu {star}_{k}core khác bản giai đoạn 1 đã chọn: {chosen}")
    return c_star, c_k


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Chạy thí nghiệm Giai đoạn 2 (2a | 2b | 2c).")
    p.add_argument("--part", choices=("2a", "2b", "2c"), required=True)
    p.add_argument("--star", choices=config.STAR_VARIANTS, default=None)
    p.add_argument("--k", type=int, choices=config.KCORE_LEVELS, default=None)
    p.add_argument("--eval-split", choices=VALID_EVAL_SPLITS, default="val",
                   help="Tập đánh giá (mặc định 'val'; chỉ mở 'test' sau khi đã khóa cấu hình).")
    p.add_argument("--seeds", type=int, nargs="+", default=list(config.SEEDS_STAGE2))
    p.add_argument("--timing-check", action="store_true",
                   help="Chạy 1 lần mỗi mô hình (seed 0, random 5%%) để đo thời gian fit_s (mục 7.1).")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args(argv)

    try:
        star, k = _resolve_chosen_variant(args.star, args.k)
    except RuntimeError as exc:
        log.error("%s", exc)
        return 1

    if args.timing_check:
        cfgs = [
            RunConfig(
                stage="stage2", model=m, star=star, k=k, seed=0,
                attack="random", attack_level=max(config.ATTACK_LEVELS),
                mitigation=None, eval_split=args.eval_split,
            )
            for m in config.MODELS
        ]
        log.info("Đo thời gian 1 lần/mô hình (%s_%dcore, %s, random %.0f%%, seed 0)",
                 star, k, args.eval_split, max(config.ATTACK_LEVELS) * 100)
        total_1x = 0.0
        for cfg in cfgs:
            res = run_config(cfg)
            fit_s = float(res.get("fit_s", 0.0))
            total_1x += fit_s
            log.info("  %-10s fit_s = %7.2fs (ước tính 65 lần = %.1f phút)",
                     cfg.model, fit_s, fit_s * 65 / 60)
        log.info("Tổng ước tính 390 lần (5 seed): %.1f giờ | 234 lần (3 seed): %.1f giờ",
                 total_1x * 65 / 3600, total_1x * 39 / 3600)
        return 0

    cfgs = stage2_configs(args.part, seeds=args.seeds, star=star, k=k, eval_split=args.eval_split)
    log.info("Giai đoạn %s (%s_%dcore, %s): %d cấu hình",
             args.part, star, k, args.eval_split, len(cfgs))

    n_done = 0
    n_skip = 0
    for idx, cfg in enumerate(cfgs, 1):
        res = run_config(cfg)
        if res.get("skipped"):
            n_skip += 1
        else:
            n_done += 1
            log.info("[%d/%d] %s xong (%.2fs)", idx, len(cfgs), cfg.run_id, res.get("fit_s", 0.0))

    log.info("Hoàn tất %s: chạy mới %d, bỏ qua (resume) %d", args.part, n_done, n_skip)
    return 0


if __name__ == "__main__":
    sys.exit(main())
