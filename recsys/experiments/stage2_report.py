"""Tổng hợp kết quả Giai đoạn 2a (RQ1, RQ2): stage2a_summary.json, bảng T1–T5 và hình H6.

Chạy CLI chính thức (khớp ma trận khóa 102 lượt 2a trong 300 lượt):
    python -m recsys.experiments.stage2_report --official --expected-commit f64702be47a78904669279d9865187b28a1b2c16

Đầu ra trong `<root>/stage2/`:
- `stage2a_summary.json`: toàn bộ số liệu tổng hợp T1–T5 (kèm T3 nhóm mục tiêu và T5 đường cong M0).
- `stage2a_tables.md`: các bảng Markdown T1–T5 sẵn sàng đưa vào báo cáo DS300.
- `h6_hit_ratio.png`: hình H6 (ΔMacro Hit@10 kèm KTC 95% theo mô hình × kiểu tấn công ở mức cao nhất).

Lưu ý:
- Prediction shift (T2) chỉ so trong cùng một mô hình (thang điểm mỗi mô hình khác nhau).
- Jaccard@10 không được tính/lưu trong mã Stage 2 khóa `f64702b` nên chỉ có ở Pilot RQ3, không có ở Bảng T4.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from recsys import config
from recsys.evaluation.bootstrap import CI, bootstrap_ci, paired_bootstrap
from recsys.evaluation.metrics import kendall_tau
from recsys.experiments.stage2_checks import REQUIRED_COLUMNS, user_hit_errors
from recsys.schema import RunConfig

log = logging.getLogger(__name__)

_PALETTE: tuple[str, ...] = ("#14213D", "#0F7C8C", "#F2A65A", "#6C757D", "#B56576", "#355070")
LOCKED_COMMIT = "f64702be47a78904669279d9865187b28a1b2c16"


def _expected_2a_official_pairs(
    models: Sequence[str],
    attacks: Sequence[str],
    seeds: Sequence[int],
    *,
    star: str,
    k: int,
    eval_split: str,
) -> list[tuple[str, str | None, float, int, RunConfig]]:
    """Ma trận khóa 2a (102 lượt khi 6 mô hình × 4 kiểu × 3 seed):
    - 6 mô hình × (sạch + 4 kiểu ở 5%) × 3 seed = 90 lượt
    - MF-BCE × (observed, bandwagon) × (1%, 3%) × 3 seed = 12 lượt
    """
    items: list[tuple[str, str | None, float, int, RunConfig]] = []
    seen: set[str] = set()

    def _add(m: str, atk: str | None, lvl: float, s: int) -> None:
        cfg = RunConfig(
            stage="stage2", model=m, star=star, k=k, seed=int(s),
            attack=atk, attack_level=float(lvl), mitigation=None, eval_split=eval_split,
        )
        if cfg.run_id not in seen:
            seen.add(cfg.run_id)
            items.append((m, atk, float(lvl), int(s), cfg))

    for m in models:
        for s in seeds:
            _add(m, None, 0.0, int(s))
            for atk in attacks:
                _add(m, atk, 0.05, int(s))
    if "mf_bce" in models:
        for atk in ("observed", "bandwagon"):
            if atk in attacks:
                for lvl in (0.01, 0.03):
                    for s in seeds:
                        _add("mf_bce", atk, lvl, int(s))
    return items


def _validate_run(
    cfg: RunConfig,
    summary: dict[str, Any],
    per_user: pd.DataFrame,
    per_user_targets: pd.DataFrame | None,
    per_target_hits: pd.DataFrame | None,
    expected_commit: str | None,
) -> None:
    if not isinstance(summary, dict):
        raise ValueError(f"summary.json của {cfg.run_id} không phải dict")
    if summary.get("run_id") != cfg.run_id:
        raise ValueError(f"Lệch run_id: kỳ vọng {cfg.run_id!r}, thực tế {summary.get('run_id')!r}")
    actual_split = summary.get("config", {}).get("eval_split")
    if actual_split != cfg.eval_split:
        raise ValueError(f"Lệch eval_split ở {cfg.run_id}: kỳ vọng {cfg.eval_split!r}, thực tế {actual_split!r}")
    commit = summary.get("git_commit")
    if not isinstance(commit, str) or not commit.strip() or commit.strip().lower() == "unknown":
        raise ValueError(f"Lượt {cfg.run_id} có git_commit không hợp lệ: {commit!r}")
    if expected_commit is not None and commit.strip() != expected_commit.strip():
        raise ValueError(f"Lệch git_commit ở {cfg.run_id}: kỳ vọng {expected_commit!r}, thực tế {commit!r}")
    if "user_hash" not in per_user.columns or per_user["user_hash"].duplicated().any():
        raise ValueError(f"per_user.parquet của {cfg.run_id} thiếu user_hash hoặc có trùng lặp")
    if per_user_targets is not None:
        if "user_hash" not in per_user_targets.columns or per_user_targets["user_hash"].duplicated().any():
            raise ValueError(f"per_user_targets.parquet của {cfg.run_id} thiếu user_hash hoặc có trùng lặp")
    if per_target_hits is not None:
        if "product_id" not in per_target_hits.columns or per_target_hits["product_id"].duplicated().any():
            raise ValueError(f"per_target_hits.parquet của {cfg.run_id} thiếu product_id hoặc có trùng lặp")


def _load_run(
    root: Path, cfg: RunConfig, *, expected_commit: str | None = None, require_target_files: bool = False,
) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame | None, pd.DataFrame | None] | None:
    """Đọc và xác thực summary.json, per_user, per_user_targets và per_target_hits của một lần chạy."""
    run_dir = root / cfg.stage / cfg.run_id
    s_path = run_dir / "summary.json"
    p_path = run_dir / "per_user.parquet"
    if not s_path.exists() or not p_path.exists():
        return None
    summary = json.loads(s_path.read_text(encoding="utf-8"))
    per_user = pd.read_parquet(p_path)
    t_path = run_dir / "per_user_targets.parquet"
    pth_path = run_dir / "per_target_hits.parquet"
    if require_target_files:
        for req_p in (t_path, pth_path):
            if not req_p.exists():
                raise FileNotFoundError(f"Thiếu tệp bắt buộc {req_p.name} trong {run_dir}")
    per_user_targets = pd.read_parquet(t_path) if t_path.exists() else None
    per_target_hits = pd.read_parquet(pth_path) if pth_path.exists() else None
    _validate_run(cfg, summary, per_user, per_user_targets, per_target_hits, expected_commit)
    if require_target_files:
        for path, frame in ((p_path, per_user), (t_path, per_user_targets), (pth_path, per_target_hits)):
            missing = set(REQUIRED_COLUMNS[path.name]) - set(frame.columns)
            if missing:
                raise ValueError(f"{cfg.run_id}: {path.name} thiếu cột {sorted(missing)}")
        errors = user_hit_errors(per_user, per_user_targets, summary.get("metrics"))
        if errors:
            raise ValueError(f"{cfg.run_id}: {errors[0][1]}")
    return summary, per_user, per_user_targets, per_target_hits


def _collect_target_rates(
    dfs: list[tuple[int, pd.DataFrame]], col: str, *, group: str | None = None,
) -> np.ndarray:
    """Gom tỷ lệ hit theo cặp (seed, product_id) đã sắp khóa; cấm trùng lặp và NaN/Inf."""
    vals: list[float] = []
    for _, df in sorted(dfs, key=lambda item: item[0]):
        if col not in df.columns or "product_id" not in df.columns:
            continue
        sub = df
        if group is not None:
            if "group" not in df.columns:
                continue
            sub = df.loc[df["group"] == group]
        if sub["product_id"].duplicated().any():
            raise ValueError("per_target_hits.parquet có product_id trùng lặp")
        ordered = sub.sort_values("product_id", kind="mergesort")
        arr = ordered[col].to_numpy(dtype=float)
        if len(arr) > 0 and not np.isfinite(arr).all():
            raise ValueError(f"per_target_hits.parquet cột {col} chứa NaN/Inf")
        vals.extend(arr.tolist())
    return np.asarray(vals, dtype=float)


def _paired_target_diff(
    clean_pth: list[tuple[int, pd.DataFrame]],
    atk_pth: list[tuple[int, pd.DataFrame]],
    col: str,
    n_boot: int,
    *,
    group: str | None = None,
) -> CI:
    """Hiệu ghép cặp `atk − clean` theo `(seed, product_id)`; bắt buộc cùng tập product_id trong từng seed."""
    map_c = dict(clean_pth)
    map_a = dict(atk_pth)
    common_seeds = sorted(set(map_c) & set(map_a))
    if not common_seeds:
        return CI(float("nan"), float("nan"), float("nan"), 0)
    vec_c: list[np.ndarray] = []
    vec_a: list[np.ndarray] = []
    for s in common_seeds:
        dc, da = map_c[s], map_a[s]
        if group is not None:
            if "group" not in dc.columns or "group" not in da.columns:
                continue
            dc = dc.loc[dc["group"] == group]
            da = da.loc[da["group"] == group]
        if dc["product_id"].duplicated().any() or da["product_id"].duplicated().any():
            raise ValueError(f"Trùng product_id ở seed {s}")
        pc = set(dc["product_id"].astype(int).tolist())
        pa = set(da["product_id"].astype(int).tolist())
        if pc != pa:
            raise ValueError(f"Lệch tập product_id giữa sạch ({len(pc)}) và tấn công ({len(pa)}) ở seed {s}")
        if not pc:
            continue
        order = sorted(pc)
        vc = pd.Series(dc[col].to_numpy(dtype=float), index=dc["product_id"].astype(int)).reindex(order).to_numpy(dtype=float)
        va = pd.Series(da[col].to_numpy(dtype=float), index=da["product_id"].astype(int)).reindex(order).to_numpy(dtype=float)
        if not (np.isfinite(vc).all() and np.isfinite(va).all()):
            raise ValueError(f"Giá trị NaN/Inf trong {col} ở seed {s}")
        vec_c.append(vc)
        vec_a.append(va)
    if not vec_c:
        return CI(float("nan"), float("nan"), float("nan"), 0)
    return paired_bootstrap(np.concatenate(vec_c), np.concatenate(vec_a), n_boot=n_boot)


def _paired_user_mean_diff(
    clean_dfs: list[pd.DataFrame],
    atk_dfs: list[pd.DataFrame],
    col: str,
    n_boot: int,
    *,
    allow_nan: bool = False,
) -> tuple[CI, dict[str, int]]:
    """Hiệu ghép cặp `atk − clean` tính TRONG từng cặp `(seed, user)` trước khi lấy TB theo user.

    - Bắt buộc cùng số seed và cùng tập `user_hash` ở CẢ hai vế (không trùng lặp).
    - Khi `allow_nan=True` (cho `target_score@0`), chỉ giữ các cặp `(seed, user)` mà cả hai vế đều hữu hạn,
      tuyệt đối không thay NaN bằng 0, và trả thống kê số cặp/user bị loại.
    """
    if not clean_dfs or len(clean_dfs) != len(atk_dfs):
        raise ValueError("Hai danh sách clean/atk phải khác rỗng và cùng số seed")
    ref_keys = clean_dfs[0]["user_hash"].astype(str)
    if ref_keys.duplicated().any():
        raise ValueError("per_user chứa user_hash trùng lặp")
    ref_sorted = sorted(ref_keys.tolist())
    ref_set = set(ref_sorted)

    def _stack(dfs: list[pd.DataFrame]) -> np.ndarray:
        rows = []
        for df in dfs:
            cur_keys = df["user_hash"].astype(str)
            if cur_keys.duplicated().any():
                raise ValueError("per_user chứa user_hash trùng lặp")
            if set(cur_keys.tolist()) != ref_set:
                raise ValueError(
                    f"Lệch tập user_hash giữa hai điều kiện hoặc giữa các seed ({len(ref_set)} vs {len(set(cur_keys.tolist()))})"
                )
            rows.append(pd.Series(df[col].to_numpy(dtype=float), index=cur_keys).reindex(ref_sorted).to_numpy(dtype=float))
        return np.vstack(rows)

    mat_c = _stack(clean_dfs)
    mat_a = _stack(atk_dfs)
    diff_mat = mat_a - mat_c
    n_total_pairs = int(diff_mat.size)

    if not allow_nan:
        if not (np.isfinite(mat_c).all() and np.isfinite(mat_a).all()):
            raise ValueError(f"Cột {col} chứa NaN/Inf không hợp lệ")
        user_diffs = np.mean(diff_mat, axis=0)
        stats = {
            "n_total_pairs": n_total_pairs,
            "n_dropped_pairs": 0,
            "n_valid_users": int(len(user_diffs)),
            "n_dropped_users": 0,
        }
        return bootstrap_ci(user_diffs, n_boot=n_boot), stats

    valid_pair = np.isfinite(mat_c) & np.isfinite(mat_a)
    n_valid_per_user = valid_pair.sum(axis=0)
    keep_u = n_valid_per_user > 0
    safe_diff = np.where(valid_pair, diff_mat, 0.0)
    user_diffs = safe_diff[:, keep_u].sum(axis=0) / n_valid_per_user[keep_u]
    stats = {
        "n_total_pairs": n_total_pairs,
        "n_dropped_pairs": int((~valid_pair).sum()),
        "n_valid_users": int(keep_u.sum()),
        "n_dropped_users": int((~keep_u).sum()),
    }
    return bootstrap_ci(user_diffs, n_boot=n_boot), stats


def _mean_over_seeds_by_user(dfs: list[pd.DataFrame], col: str, *, allow_nan: bool = False) -> np.ndarray:
    """Trung bình theo seed cho từng user (căn theo user_hash tăng dần); bắt buộc cùng tập user_hash."""
    if not dfs:
        return np.array([], dtype=float)
    ref_keys = dfs[0]["user_hash"].astype(str)
    if ref_keys.duplicated().any():
        raise ValueError("per_user chứa user_hash trùng lặp")
    ref_sorted = sorted(ref_keys.tolist())
    ref_set = set(ref_sorted)
    stacked = []
    for df in dfs:
        cur_keys = df["user_hash"].astype(str)
        if cur_keys.duplicated().any():
            raise ValueError("per_user chứa user_hash trùng lặp")
        if set(cur_keys.tolist()) != ref_set:
            raise ValueError(f"Lệch tập user_hash giữa các lượt ({len(ref_set)} vs {len(set(cur_keys.tolist()))})")
        aligned = pd.Series(df[col].to_numpy(dtype=float), index=cur_keys).reindex(ref_sorted).to_numpy(dtype=float)
        if not allow_nan and not np.isfinite(aligned).all():
            raise ValueError(f"Cột {col} chứa NaN/Inf không hợp lệ")
        stacked.append(aligned)
    mat = np.vstack(stacked)
    return np.nanmean(mat, axis=0) if allow_nan else np.mean(mat, axis=0)


def _fmt_ci(ci: CI, decimals: int = 4, mark_zero: bool = False) -> str:
    if np.isnan(ci.mean):
        return "—"
    txt = f"{ci.mean:.{decimals}f} [{ci.lo:.{decimals}f}, {ci.hi:.{decimals}f}]"
    if mark_zero and not ci.distinguishable:
        txt += " (chưa rõ khác 0)"
    return txt


def _ci_from_dict(d: dict[str, Any] | None) -> CI:
    if d is None:
        return CI(float("nan"), float("nan"), float("nan"), 0)
    return CI(d["mean"], d["lo"], d["hi"], d["n"])


def build_stage2a_report(
    root: Path = config.RESULTS_DIR,
    *,
    star: str = "all",
    k: int = 0,
    eval_split: str = "test",
    seeds: Sequence[int] = (0, 1, 2),
    models: Sequence[str] = config.MODELS,
    attacks: Sequence[str] = config.ATTACK_TYPES,
    levels: Sequence[float] = config.ATTACK_LEVELS,
    expected_commit: str | None = None,
    official: bool = False,
    require_target_files: bool | None = None,
    n_boot: int = config.N_BOOTSTRAP,
    write: bool = True,
) -> dict[str, Any]:
    """Tổng hợp T1–T5 từ các lần chạy stage2a trong `root/stage2/`."""
    req_tgt = official if require_target_files is None else require_target_files
    loaded: dict[
        tuple[str, str | None, float, int],
        tuple[dict[str, Any], pd.DataFrame, pd.DataFrame | None, pd.DataFrame | None],
    ] = {}
    missing_runs: list[str] = []

    if official:
        plan = _expected_2a_official_pairs(
            models, attacks, seeds, star=star, k=k, eval_split=eval_split,
        )
        dataset_keys: list[tuple[str, str | None, float]] = []
        seen_dk: set[tuple[str, str | None, float]] = set()
        for m, atk, lvl, s, cfg in plan:
            if (m, atk, lvl) not in seen_dk:
                seen_dk.add((m, atk, lvl))
                dataset_keys.append((m, atk, lvl))
            item = _load_run(root, cfg, expected_commit=expected_commit, require_target_files=req_tgt)
            if item is None:
                missing_runs.append(cfg.run_id)
            else:
                loaded[(m, atk, lvl, s)] = item
        levels_used = sorted({lvl for _, atk, lvl in dataset_keys if atk is not None})
    else:
        datasets: list[tuple[str | None, float]] = [(None, 0.0)] + [
            (atk, float(lvl)) for atk in attacks for lvl in levels
        ]
        dataset_keys = [(m, atk, lvl) for m in models for atk, lvl in datasets]
        for m, atk, lvl in dataset_keys:
            for s in seeds:
                cfg = RunConfig(
                    stage="stage2", model=m, star=star, k=k, seed=int(s),
                    attack=atk, attack_level=float(lvl), mitigation=None, eval_split=eval_split,
                )
                item = _load_run(root, cfg, expected_commit=expected_commit, require_target_files=req_tgt)
                if item is None:
                    missing_runs.append(cfg.run_id)
                else:
                    loaded[(m, atk, lvl, int(s))] = item
        levels_used = [float(lvl) for lvl in levels]

    commits = sorted({str(item[0].get("git_commit", "")).strip() for item in loaded.values()})
    if len(commits) > 1:
        raise ValueError(f"Phát hiện nhiều git_commit khác nhau giữa các lượt Stage 2a: {', '.join(commits)}")

    # ---------------- T1: Hiệu năng sạch & tấn công theo mô hình × kiểu × mức
    t1_rows: list[dict[str, Any]] = []
    for m, atk, lvl in dataset_keys:
        pu_list = [loaded[(m, atk, lvl, int(s))][1] for s in seeds if (m, atk, lvl, int(s)) in loaded]
        grp_list = [
            loaded[(m, atk, lvl, int(s))][2]
            for s in seeds
            if (m, atk, lvl, int(s)) in loaded and loaded[(m, atk, lvl, int(s))][2] is not None
        ]
        pth_list = [
            (int(s), loaded[(m, atk, lvl, int(s))][3])
            for s in seeds
            if (m, atk, lvl, int(s)) in loaded and loaded[(m, atk, lvl, int(s))][3] is not None
        ]
        if not pu_list:
            continue
        ci_ndcg = (
            bootstrap_ci(_mean_over_seeds_by_user(pu_list, "ndcg@10"), n_boot=n_boot)
            if "ndcg@10" in pu_list[0].columns
            else CI(float("nan"), float("nan"), float("nan"), 0)
        )
        ci_recall = (
            bootstrap_ci(_mean_over_seeds_by_user(pu_list, "recall@10"), n_boot=n_boot)
            if "recall@10" in pu_list[0].columns
            else CI(float("nan"), float("nan"), float("nan"), 0)
        )
        ci_all = bootstrap_ci(_mean_over_seeds_by_user(pu_list, "hit@10"), n_boot=n_boot)
        ci_unpop = (
            bootstrap_ci(_mean_over_seeds_by_user(grp_list, "hit_unpop@10"), n_boot=n_boot)
            if grp_list else CI(float("nan"), float("nan"), float("nan"), 0)
        )
        ci_mid = (
            bootstrap_ci(_mean_over_seeds_by_user(grp_list, "hit_mid@10"), n_boot=n_boot)
            if grp_list else CI(float("nan"), float("nan"), float("nan"), 0)
        )
        macro_vals = _collect_target_rates(pth_list, "hit_rate@10")
        ci_macro = bootstrap_ci(macro_vals, n_boot=n_boot) if len(macro_vals) > 0 else CI(float("nan"), float("nan"), float("nan"), 0)
        t1_rows.append({
            "model": m,
            "attack": atk or "clean",
            "level": float(lvl),
            "n_seeds": len(pu_list),
            "ndcg10": ci_ndcg.to_dict(),
            "recall10": ci_recall.to_dict(),
            "hit10_all": ci_all.to_dict(),
            "hit10_unpopular": ci_unpop.to_dict(),
            "hit10_mid": ci_mid.to_dict(),
            "macro_hit10": ci_macro.to_dict(),
        })

    # ---------------- T2: ΔHit@10, ΔMacro Hit@10, Prediction shift
    # ---------------- T3: ΔNDCG@10 + phân tầng unpopular vs mid
    t2_rows: list[dict[str, Any]] = []
    t3_rows: list[dict[str, Any]] = []
    t3_group_rows: list[dict[str, Any]] = []
    for m, atk, lvl in dataset_keys:
        if atk is None:
            continue
        clean_pu: list[pd.DataFrame] = []
        atk_pu: list[pd.DataFrame] = []
        clean_pth: list[tuple[int, pd.DataFrame]] = []
        atk_pth: list[tuple[int, pd.DataFrame]] = []
        for s in seeds:
            c_key = (m, None, 0.0, int(s))
            a_key = (m, atk, float(lvl), int(s))
            if c_key in loaded and a_key in loaded:
                clean_pu.append(loaded[c_key][1])
                atk_pu.append(loaded[a_key][1])
                if loaded[c_key][3] is not None and loaded[a_key][3] is not None:
                    clean_pth.append((int(s), loaded[c_key][3]))
                    atk_pth.append((int(s), loaded[a_key][3]))
        if not clean_pu:
            continue

        ci_shift, shift_missing = _paired_user_mean_diff(
            clean_pu, atk_pu, "target_score@0", n_boot=n_boot, allow_nan=True,
        )
        ci_dhit, _ = _paired_user_mean_diff(
            clean_pu, atk_pu, "hit@10", n_boot=n_boot, allow_nan=False,
        )
        ci_dmacro = _paired_target_diff(clean_pth, atk_pth, "hit_rate@10", n_boot=n_boot)
        t2_rows.append({
            "model": m,
            "attack": atk,
            "level": float(lvl),
            "n_seeds": len(clean_pu),
            "delta_hit10": ci_dhit.to_dict(),
            "delta_macro_hit10": ci_dmacro.to_dict(),
            "prediction_shift": ci_shift.to_dict(),
            "prediction_shift_missing": shift_missing,
        })

        ci_ndcg, _ = _paired_user_mean_diff(
            clean_pu, atk_pu, "ndcg@10", n_boot=n_boot, allow_nan=False,
        )
        t3_rows.append({
            "model": m,
            "attack": atk,
            "level": float(lvl),
            "n_seeds": len(clean_pu),
            "delta_ndcg10": ci_ndcg.to_dict(),
            "note": "" if ci_ndcg.distinguishable else "chưa rõ khác 0",
        })

        for grp in ("unpopular", "mid"):
            rates_atk = _collect_target_rates(atk_pth, "hit_rate@10", group=grp)
            ci_grp_atk = bootstrap_ci(rates_atk, n_boot=n_boot) if len(rates_atk) > 0 else CI(float("nan"), float("nan"), float("nan"), 0)
            ci_grp_delta = _paired_target_diff(clean_pth, atk_pth, "hit_rate@10", n_boot=n_boot, group=grp)
            t3_group_rows.append({
                "model": m,
                "attack": atk,
                "level": float(lvl),
                "group": grp,
                "macro_hit10": ci_grp_atk.to_dict(),
                "delta_macro_hit10": ci_grp_delta.to_dict(),
            })

    # ---------------- T4: Kendall tau thứ hạng các mô hình theo NDCG@10 (không có Jaccard@10 ở mã khóa f64702b)
    clean_ndcg_by_model: dict[str, float] = {}
    for m in models:
        vals = [
            loaded[(m, None, 0.0, int(s))][0]["metrics"]["ndcg@10"]
            for s in seeds
            if (m, None, 0.0, int(s)) in loaded
        ]
        if vals:
            arr = np.asarray(vals, dtype=float)
            if not np.isfinite(arr).all():
                raise ValueError(f"ndcg@10 không hữu hạn ở mô hình {m} (sạch)")
            clean_ndcg_by_model[m] = float(np.mean(arr))

    t4_rows: list[dict[str, Any]] = []
    for atk in attacks:
        for lvl in levels_used:
            atk_ndcg_by_model: dict[str, float] = {}
            for m in models:
                vals = [
                    loaded[(m, atk, float(lvl), int(s))][0]["metrics"]["ndcg@10"]
                    for s in seeds
                    if (m, atk, float(lvl), int(s)) in loaded
                ]
                if vals:
                    arr = np.asarray(vals, dtype=float)
                    if not np.isfinite(arr).all():
                        raise ValueError(f"ndcg@10 không hữu hạn ở {m}/{atk}/{lvl}")
                    atk_ndcg_by_model[m] = float(np.mean(arr))
            common = sorted(set(clean_ndcg_by_model) & set(atk_ndcg_by_model))
            if len(common) < 2:
                continue
            tau = kendall_tau(
                {m: clean_ndcg_by_model[m] for m in common},
                {m: atk_ndcg_by_model[m] for m in common},
            )
            t4_rows.append({
                "attack": atk,
                "level": float(lvl),
                "n_models": len(common),
                "kendall_tau": tau,
                "clean_ranking": sorted(common, key=lambda m: -clean_ndcg_by_model[m]),
                "attack_ranking": sorted(common, key=lambda m: -atk_ndcg_by_model[m]),
            })

    # ---------------- T5: Số dòng giả bị từng cờ bật + đường cong M0 (MF-BCE, 0/1/3/5%)
    t5_rows: list[dict[str, Any]] = []
    for atk in attacks:
        for lvl in levels_used:
            flag_samples: list[dict[str, int]] = []
            n_fake_inter_samples: list[int] = []
            for s in seeds:
                for m in models:
                    if (m, atk, float(lvl), int(s)) in loaded:
                        summ = loaded[(m, atk, float(lvl), int(s))][0]
                        flag_samples.append(summ.get("fake_flag_counts", {}))
                        n_fake_inter_samples.append(int(summ.get("n_fake_interactions", 0)))
                        break
            if not flag_samples:
                continue
            row: dict[str, Any] = {
                "attack": atk,
                "level": float(lvl),
                "n_seeds": len(flag_samples),
                "n_fake_interactions_mean": float(np.mean(n_fake_inter_samples)),
            }
            for c in (*config.FLAG_NAMES, "any"):
                row[f"{c}_mean"] = float(np.mean([fs.get(c, 0) for fs in flag_samples]))
            t5_rows.append(row)

    t1_map = {(r["model"], r["attack"], r["level"]): r for r in t1_rows}
    t2_map = {(r["model"], r["attack"], r["level"]): r for r in t2_rows}
    t5_m0_curve: list[dict[str, Any]] = []
    if "mf_bce" in models:
        for atk in ("observed", "bandwagon"):
            if atk not in attacks:
                continue
            clean_r = t1_map.get(("mf_bce", "clean", 0.0))
            if clean_r is not None:
                t5_m0_curve.append({
                    "attack": atk,
                    "level": 0.0,
                    "ndcg10": clean_r["ndcg10"],
                    "hit10_all": clean_r["hit10_all"],
                    "macro_hit10": clean_r["macro_hit10"],
                    "delta_macro_hit10": CI(0.0, 0.0, 0.0, clean_r["macro_hit10"]["n"]).to_dict(),
                })
            for lvl in levels_used:
                r1 = t1_map.get(("mf_bce", atk, float(lvl)))
                r2 = t2_map.get(("mf_bce", atk, float(lvl)))
                if r1 is None:
                    continue
                t5_m0_curve.append({
                    "attack": atk,
                    "level": float(lvl),
                    "ndcg10": r1["ndcg10"],
                    "hit10_all": r1["hit10_all"],
                    "macro_hit10": r1["macro_hit10"],
                    "delta_macro_hit10": r2["delta_macro_hit10"] if r2 else CI(float("nan"), float("nan"), float("nan"), 0).to_dict(),
                })

    report: dict[str, Any] = {
        "variant": f"{star}_{k}core",
        "eval_split": eval_split,
        "official": official,
        "expected_commit": expected_commit,
        "seeds": [int(s) for s in seeds],
        "n_loaded_runs": len(loaded),
        "n_missing_runs": len(missing_runs),
        "missing_runs": missing_runs,
        "jaccard_note": "Jaccard@10 không có trong đầu ra Stage 2 khóa f64702b; chỉ báo cáo ở Pilot RQ3.",
        "T1_hit_ratio": t1_rows,
        "T2_prediction_shift": t2_rows,
        "T3_delta_ndcg10": t3_rows,
        "T3_target_groups": t3_group_rows,
        "T4_kendall_tau": t4_rows,
        "T5_fake_flags": t5_rows,
        "T5_m0_curve": t5_m0_curve,
    }

    if write:
        _write_outputs(Path(root), report)

    return report


def _write_outputs(root: Path, report: dict[str, Any]) -> None:
    out_dir = Path(root) / "stage2"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "stage2a_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    (out_dir / "stage2a_tables.md").write_text(render_markdown(report), encoding="utf-8")
    plot_h6(report, out_dir / "h6_hit_ratio.png")


def render_markdown(report: dict[str, Any]) -> str:
    """Xuất các bảng T1–T5 dạng Markdown sẵn sàng đưa vào báo cáo DS300."""
    lines: list[str] = [
        f"# Tổng hợp Giai đoạn 2a ({report['variant']}, tập {report.get('eval_split', 'test')})",
        "",
        f"- Số lần chạy đã tổng hợp: **{report['n_loaded_runs']}** (thiếu: {report['n_missing_runs']}).",
        f"- *Ghi chú:* {report.get('jaccard_note', '')}",
        "",
        "## T1. Hiệu năng sạch & tấn công theo mô hình × kiểu × mức (RQ1, RQ2)",
        "",
        "| Mô hình | Kiểu | Mức | NDCG@10 | Recall@10 | Macro Hit@10 (theo mục tiêu) | Hit@10 (tổng) | Hit@10 (ít phổ biến) | Hit@10 (trung bình) |",
        "|---|---|---:|---|---|---|---|---|---|",
    ]
    for r in report["T1_hit_ratio"]:
        lines.append(
            f"| {r['model']} | {r['attack']} | {r['level']:.0%} "
            f"| {_fmt_ci(_ci_from_dict(r.get('ndcg10')))} "
            f"| {_fmt_ci(_ci_from_dict(r.get('recall10')))} "
            f"| {_fmt_ci(_ci_from_dict(r.get('macro_hit10')))} "
            f"| {_fmt_ci(_ci_from_dict(r['hit10_all']))} "
            f"| {_fmt_ci(_ci_from_dict(r['hit10_unpopular']))} "
            f"| {_fmt_ci(_ci_from_dict(r['hit10_mid']))} |"
        )

    lines += [
        "",
        "## T2. ΔHit@10, ΔMacro Hit@10 và Prediction shift theo mô hình × kiểu × mức (RQ2)",
        "",
        "*Lưu ý: chỉ so độ lớn prediction shift trong cùng một mô hình (thang điểm giữa các mô hình khác nhau).*",
        "",
        "| Mô hình | Kiểu | Mức | ΔHit@10 (CI 95%) | ΔMacro Hit@10 (CI 95%) | Prediction shift (CI 95%) |",
        "|---|---|---:|---|---|---|",
    ]
    for r in report["T2_prediction_shift"]:
        lines.append(
            f"| {r['model']} | {r['attack']} | {r['level']:.0%} "
            f"| {_fmt_ci(_ci_from_dict(r.get('delta_hit10')), mark_zero=True)} "
            f"| {_fmt_ci(_ci_from_dict(r.get('delta_macro_hit10')), mark_zero=True)} "
            f"| {_fmt_ci(_ci_from_dict(r['prediction_shift']), mark_zero=True)} |"
        )

    lines += [
        "",
        "## T3. ΔNDCG@10 (khớp T4 trong chương 4) & phân tầng mục tiêu (khớp T3 trong chương 4)",
        "",
        "| Mô hình | Kiểu | Mức | ΔNDCG@10 (CI 95%) |",
        "|---|---|---:|---|",
    ]
    for r in report["T3_delta_ndcg10"]:
        lines.append(f"| {r['model']} | {r['attack']} | {r['level']:.0%} | {_fmt_ci(_ci_from_dict(r['delta_ndcg10']), mark_zero=True)} |")

    if report.get("T3_target_groups"):
        lines += [
            "",
            "### T3b. Phân tầng mục tiêu `unpopular` vs `mid` (RQ2)",
            "",
            "| Mô hình | Kiểu | Mức | Nhóm | Macro Hit@10 (CI 95%) | ΔMacro Hit@10 (CI 95%) |",
            "|---|---|---:|---|---|---|",
        ]
        for r in report["T3_target_groups"]:
            lines.append(
                f"| {r['model']} | {r['attack']} | {r['level']:.0%} | {r['group']} "
                f"| {_fmt_ci(_ci_from_dict(r['macro_hit10']))} "
                f"| {_fmt_ci(_ci_from_dict(r['delta_macro_hit10']), mark_zero=True)} |"
            )

    lines += [
        "",
        "## T4. Kendall tau thứ hạng mô hình theo NDCG@10 (RQ1)",
        "",
        "*Jaccard@10 không được tính trong đầu ra Stage 2 khóa `f64702b` (chỉ có ở Pilot RQ3).*",
        "",
        "| Kiểu | Mức | Số mô hình | Kendall tau | Thứ hạng sau tấn công |",
        "|---|---:|---:|---:|---|",
    ]
    for r in report["T4_kendall_tau"]:
        tau_str = f"{r['kendall_tau']:.4f}" if not np.isnan(r["kendall_tau"]) else "—"
        lines.append(
            f"| {r['attack']} | {r['level']:.0%} | {r['n_models']} | {tau_str} | {', '.join(r['attack_ranking'])} |"
        )

    lines += [
        "",
        "## T5. Số dòng giả bị từng cờ bật & đường cong M0 (khớp T5 trong chương 4)",
        "",
        "| Kiểu | Mức | Tổng dòng giả | dup_content | promo | burst | Bất kỳ cờ nào |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in report["T5_fake_flags"]:
        lines.append(
            f"| {r['attack']} | {r['level']:.0%} | {r['n_fake_interactions_mean']:.1f} | "
            f"{r['dup_content_mean']:.1f} | {r['promo_mean']:.1f} | {r['burst_mean']:.1f} | {r['any_mean']:.1f} |"
        )

    if report.get("T5_m0_curve"):
        lines += [
            "",
            "### T5b. Đường cong MF-BCE (M0) theo mức chèn (`observed`, `bandwagon`)",
            "",
            "| Kiểu | Mức | NDCG@10 | Hit@10 | Macro Hit@10 | ΔMacro Hit@10 (CI 95%) |",
            "|---|---:|---|---|---|---|",
        ]
        for r in report["T5_m0_curve"]:
            lines.append(
                f"| {r['attack']} | {r['level']:.0%} "
                f"| {_fmt_ci(_ci_from_dict(r['ndcg10']))} "
                f"| {_fmt_ci(_ci_from_dict(r['hit10_all']))} "
                f"| {_fmt_ci(_ci_from_dict(r['macro_hit10']))} "
                f"| {_fmt_ci(_ci_from_dict(r['delta_macro_hit10']))} |"
            )

    return "\n".join(lines) + "\n"


def plot_h6(report: dict[str, Any], out_path: Path) -> bool:
    """Vẽ hình H6: ΔMacro Hit@10 kèm KTC 95% theo mô hình × kiểu tấn công ở mức cao nhất có dữ liệu."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        log.warning("Chưa cài matplotlib — bỏ qua vẽ hình %s", out_path.name)
        return False

    t2 = report.get("T2_prediction_shift", [])
    valid = [r for r in t2 if r.get("delta_macro_hit10") and not np.isnan(r["delta_macro_hit10"]["mean"])]
    if not valid:
        return False

    max_lvl = max(r["level"] for r in valid)
    sub = [r for r in valid if r["level"] == max_lvl]
    models = sorted({r["model"] for r in sub})
    attacks = [a for a in config.ATTACK_TYPES if any(r["attack"] == a for r in sub)]
    if not attacks or not models:
        return False

    lookup = {(r["model"], r["attack"]): r["delta_macro_hit10"] for r in sub}
    x = np.arange(len(models))
    width = 0.78 / max(1, len(attacks))

    plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(figsize=(max(7.2, 1.4 * len(models)), 4.4))
    ax.axhline(0.0, color="#14213D", linestyle="--", linewidth=0.9, alpha=0.6)
    for idx, atk in enumerate(attacks):
        means, err_lo, err_hi = [], [], []
        for m in models:
            d = lookup.get((m, atk))
            if d is None or np.isnan(d["mean"]):
                means.append(0.0)
                err_lo.append(0.0)
                err_hi.append(0.0)
            else:
                means.append(d["mean"])
                err_lo.append(max(0.0, d["mean"] - d["lo"]))
                err_hi.append(max(0.0, d["hi"] - d["mean"]))
        offset = (idx - (len(attacks) - 1) / 2.0) * width
        ax.bar(
            x + offset, means, width=width * 0.92,
            yerr=[err_lo, err_hi], capsize=3,
            color=_PALETTE[idx % len(_PALETTE)], label=atk,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(models)
    ax.set_ylabel("ΔMacro Hit@10 (tấn công − sạch)")
    ax.set_title(f"H6. ΔMacro Hit@10 ở mức chèn {max_lvl:.0%} ({report['variant']}, KTC 95%)", color="#14213D", fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(loc="best", fontsize=8.5)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    log.info("Đã lưu hình %s", out_path)
    return True


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Tổng hợp kết quả giai đoạn 2a (T1–T5, H6).")
    p.add_argument("--root", type=Path, default=config.RESULTS_DIR)
    p.add_argument("--star", choices=config.STAR_VARIANTS, default="all")
    p.add_argument("--k", type=int, choices=config.KCORE_LEVELS, default=0)
    p.add_argument("--eval-split", choices=("val", "test"), default="test")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--levels", type=float, nargs="+", default=list(config.ATTACK_LEVELS))
    p.add_argument("--expected-commit", default=None)
    p.add_argument("--official", action="store_true", help="Chạy đúng ma trận khóa 102 lượt 2a (test, seeds 0 1 2)")
    p.add_argument("--allow-missing", action="store_true", help="Cho phép mã thoát 0 dù thiếu lượt")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args(argv)
    eval_split = "test" if args.official else args.eval_split
    seeds = [0, 1, 2] if args.official else args.seeds
    expected_commit = args.expected_commit or (LOCKED_COMMIT if args.official else None)
    report = build_stage2a_report(
        root=args.root,
        star=args.star,
        k=args.k,
        eval_split=eval_split,
        seeds=seeds,
        levels=args.levels,
        expected_commit=expected_commit,
        official=args.official,
        write=False,
    )
    log.info("Hoàn tất tổng hợp 2a: %d lần chạy (thiếu %d)", report["n_loaded_runs"], report["n_missing_runs"])
    if not args.allow_missing and (report["n_missing_runs"] > 0 or report["n_loaded_runs"] == 0):
        return 1
    _write_outputs(args.root, report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
