"""Kiểm tra chất lượng và tính nhất quán kết quả Giai đoạn 2 (Stage 2 audit).

Chạy CLI:
    python scripts/stage2_audit.py --eval-split test --expected-commit <sha> --seeds 0 1 2

Kiểm tra từng lượt theo danh sách kỳ vọng dựng từ `stage2_configs` + `filter_configs`:
- Đủ 4 tệp kết quả (`summary.json`, `per_user.parquet`, `per_user_targets.parquet`, `per_target_hits.parquet`).
- Khớp `git_commit` khóa (cấm `"unknown"`), khớp `eval_split`, đúng `device` (`bpr`/`mf_bce` = `cuda`, còn lại = `cpu`),
  khớp `effective_params` theo `resolve_effective_params` và `mitigation_params` theo `esar_params`.
- Số người đánh giá `n_eval_users` nhất quán giữa các lượt và khớp `len(per_user)`.
- Mọi chỉ số trong `metrics` hữu hạn; `ndcg@10`, `hit@10`, `macro_hit@10` nằm trong [0, 1].
- `macro_hit@10` và `ndcg@10` khớp trung bình tính lại từ `per_target_hits.parquet` và `per_user.parquet`.
- `n_fake_profiles` khớp mức tấn công (0 ở lượt sạch; `max(1, round(level * n_real_users))` ở lượt có chèn).
- Không có cột cấm (`FORBIDDEN_RESULT_COLUMNS`) trong `per_user.parquet`; không có thư mục lượt thừa.

Cung cấp thêm `compare_run_dirs` để đối chiếu độ lệch lớn nhất giữa hai lần chạy lại cùng `run_id`.
Mã thoát CLI khác 0 nếu phát hiện bất kỳ lỗi chặn nào.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import logging
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from recsys import config
from recsys.experiments.stage2 import (
    filter_configs,
    resolve_effective_params,
    stage2_configs,
)
from recsys.experiments.stage2_checks import REQUIRED_COLUMNS, user_hit_errors
from recsys.mitigation.esar import esar_params
from recsys.schema import FORBIDDEN_RESULT_COLUMNS, RunConfig

log = logging.getLogger(__name__)

REQUIRED_FILES: tuple[str, ...] = (
    "summary.json",
    "per_user.parquet",
    "per_user_targets.parquet",
    "per_target_hits.parquet",
)
LOCKED_COMMIT = "f64702be47a78904669279d9865187b28a1b2c16"
ALLOWED_STAGE2_TOP_PATTERNS: tuple[str, ...] = (
    ".gitkeep",
    "d2_tuning_summary.json",
    "timing_check_*.json",
    "stage2a_*",
    "stage2b_*",
    "stage2m_*",
    "h6_*.png",
    "h7_*.png",
)
GPU_MODELS: frozenset[str] = frozenset({"bpr", "mf_bce"})
BOUNDED_METRICS: tuple[str, ...] = ("ndcg@10", "hit@10", "macro_hit@10", "recall@10")
DEFAULT_REAL_USERS_BY_VARIANT: dict[str, int] = {"all_0core": 198_339}
EXPECTED_T_VAL_BY_VARIANT: dict[str, int] = {"all_0core": 1_699_293_264}
VALID_TARGET_GROUPS: frozenset[str] = frozenset({"unpopular", "mid"})


def _current_tool_git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=_REPO_ROOT, text=True).strip()
    except Exception:  # noqa: BLE001
        return None


def _is_allowed_top_file(name: str) -> bool:
    return any(fnmatch.fnmatch(name, pat) for pat in ALLOWED_STAGE2_TOP_PATTERNS)


def _is_real_number(val: Any) -> bool:
    return not isinstance(val, bool) and isinstance(val, (int, float)) and bool(np.isfinite(float(val)))


def build_expected_configs(
    *,
    star: str = "all",
    k: int = 0,
    eval_split: str = "test",
    seeds: Sequence[int] = (0, 1, 2),
    extra_configs: Sequence[RunConfig] | None = None,
) -> list[RunConfig]:
    """Dựng danh sách lượt Stage 2 kỳ vọng từ `stage2_configs` + `filter_configs`, kèm `extra_configs` nếu có."""
    part_2a = filter_configs(
        stage2_configs("2a", seeds=seeds, star=star, k=k, eval_split=eval_split),
        levels=(0.0, 0.05),
    )
    part_2b = filter_configs(
        stage2_configs("2b", seeds=seeds, star=star, k=k, eval_split=eval_split),
        attacks=("clean", "observed", "bandwagon"),
    )
    part_m0_extra = filter_configs(
        stage2_configs("2a", seeds=seeds, star=star, k=k, eval_split=eval_split),
        models=("mf_bce",),
        attacks=("observed", "bandwagon"),
        levels=(0.01, 0.03),
    )

    combined: list[RunConfig] = []
    seen_ids: set[str] = set()
    for cfg in [*part_2a, *part_2b, *part_m0_extra, *(extra_configs or ())]:
        if cfg.run_id not in seen_ids:
            seen_ids.add(cfg.run_id)
            combined.append(cfg)
    return combined


def _expected_device(model: str, gpu_device: str = "cuda") -> str:
    return gpu_device if model in GPU_MODELS else "cpu"


def _expected_fake_profiles(cfg: RunConfig, n_real_users: int | None) -> int | None:
    if cfg.attack is None:
        return 0
    if n_real_users is None:
        return None
    return max(1, int(round(float(cfg.attack_level) * int(n_real_users))))


def _audit_single_run(
    root: Path,
    cfg: RunConfig,
    *,
    expected_commit: str | None,
    gpu_device: str,
    n_real_users: int | None,
    tol: float,
    expected_targets_per_group: tuple[int, int] | None = None,
    expected_t_val: int | None = None,
) -> tuple[list[dict[str, Any]], int | None, int | None, frozenset[str] | None, tuple[tuple[int, str, int], ...] | None]:
    """Kiểm tra một lượt; trả `(lỗi, n_eval_users, t_val, tập user_hash, chữ ký mục tiêu)`."""
    errors: list[dict[str, Any]] = []

    def _err(code: str, detail: str) -> None:
        errors.append({"run_id": cfg.run_id, "code": code, "detail": detail})

    run_dir = root / cfg.stage / cfg.run_id
    if not run_dir.exists():
        _err("missing_run", f"Thiếu thư mục kết quả {cfg.run_id}")
        return errors, None, None, None, None

    missing_files = [fname for fname in REQUIRED_FILES if not (run_dir / fname).exists()]
    if missing_files:
        _err("missing_files", f"Thiếu tệp: {', '.join(missing_files)}")
        return errors, None, None, None, None

    empty_files = [fname for fname in REQUIRED_FILES if (run_dir / fname).stat().st_size <= 0]
    if empty_files:
        _err("empty_file", f"Tệp rỗng (0 byte): {', '.join(empty_files)}")
        return errors, None, None, None, None

    extra_entries = sorted(p.name for p in run_dir.iterdir() if p.name not in REQUIRED_FILES)
    if extra_entries:
        _err("extra_file", f"Có tệp/thư mục lạ trong lượt chạy: {', '.join(extra_entries)}")

    try:
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        _err("invalid_summary_json", f"Không đọc được summary.json: {exc}")
        return errors, None, None, None, None

    if not isinstance(summary, dict):
        _err("invalid_summary_json", "summary.json không phải JSON object")
        return errors, None, None, None, None

    # 0. run_id
    actual_run_id = summary.get("run_id")
    if actual_run_id != cfg.run_id:
        _err("run_id_mismatch", f"Kỳ vọng run_id={cfg.run_id!r}, thực tế {actual_run_id!r}")

    # 1. git_commit
    actual_commit = summary.get("git_commit")
    if not isinstance(actual_commit, str) or not actual_commit.strip() or actual_commit.strip().lower() == "unknown":
        _err("invalid_git_commit", f"git_commit không hợp lệ: {actual_commit!r}")
    elif expected_commit is not None and actual_commit.strip() != expected_commit.strip():
        _err("git_commit_mismatch", f"Kỳ vọng {expected_commit!r}, thực tế {actual_commit!r}")

    # 2. config (giữ eval_split_mismatch riêng để rõ nghĩa)
    actual_cfg = summary.get("config")
    exp_cfg = cfg.to_dict()
    if not isinstance(actual_cfg, dict):
        _err("config_mismatch", f"summary.json thiếu mục config hợp lệ: {actual_cfg!r}")
    else:
        actual_split = actual_cfg.get("eval_split")
        if actual_split != cfg.eval_split:
            _err("eval_split_mismatch", f"Kỳ vọng {cfg.eval_split!r}, thực tế {actual_split!r}")
        for key, exp_val in exp_cfg.items():
            if key == "eval_split":
                continue
            act_val = actual_cfg.get(key)
            if key == "attack_level":
                ok = _is_real_number(act_val) and abs(float(act_val) - float(exp_val)) <= 1e-12
            else:
                ok = act_val == exp_val
            if not ok:
                _err("config_mismatch", f"config[{key!r}] kỳ vọng {exp_val!r}, thực tế {act_val!r}")

    # 2b. t_val
    t_val_raw = summary.get("t_val")
    t_val_out: int | None = None
    if isinstance(t_val_raw, bool) or not isinstance(t_val_raw, int) or t_val_raw <= 0:
        _err("invalid_t_val", f"summary t_val không hợp lệ: {t_val_raw!r}")
    else:
        t_val_out = int(t_val_raw)
        if expected_t_val is not None and t_val_out != expected_t_val:
            _err("t_val_mismatch", f"Kỳ vọng t_val={expected_t_val}, thực tế {t_val_out}")

    # 3. device
    exp_dev = _expected_device(cfg.model, gpu_device=gpu_device)
    actual_dev = summary.get("device")
    if actual_dev != exp_dev:
        _err("device_mismatch", f"Mô hình {cfg.model} kỳ vọng device={exp_dev!r}, thực tế {actual_dev!r}")

    # 4. effective_params
    try:
        exp_params = resolve_effective_params(cfg, device=exp_dev)
    except ValueError as exc:
        _err("effective_params_error", f"Không tính được tham số kỳ vọng: {exc}")
    else:
        actual_params = summary.get("effective_params")
        if actual_params != exp_params:
            _err("effective_params_mismatch", f"Kỳ vọng {exp_params}, thực tế {actual_params}")

    # 4b. Tham số ESAR (None với biện pháp khác)
    exp_mit = json.loads(json.dumps(esar_params(cfg.mitigation)))
    if summary.get("mitigation_params") != exp_mit:
        _err("mitigation_params_mismatch", f"Kỳ vọng {exp_mit}, thực tế {summary.get('mitigation_params')}")

    # 5. Đọc đủ 3 tệp parquet và kiểm cột cấm trên cả 3
    try:
        per_user = pd.read_parquet(run_dir / "per_user.parquet")
        per_user_targets = pd.read_parquet(run_dir / "per_user_targets.parquet")
        per_target = pd.read_parquet(run_dir / "per_target_hits.parquet")
    except Exception as exc:  # noqa: BLE001
        _err("parquet_read_error", f"Lỗi đọc parquet: {exc}")
        return errors, None, t_val_out, None, None

    for fname, df in (
        ("per_user.parquet", per_user),
        ("per_user_targets.parquet", per_user_targets),
        ("per_target_hits.parquet", per_target),
    ):
        forbidden = sorted(set(df.columns) & FORBIDDEN_RESULT_COLUMNS)
        if forbidden:
            _err("forbidden_columns", f"{fname} chứa cột cấm: {', '.join(forbidden)}")

    # 6. per_user.parquet schema, uniqueness, n_eval_users
    n_eval_out: int | None = int(len(per_user))
    user_set: frozenset[str] | None = None
    if len(per_user) == 0:
        _err("n_eval_users_mismatch", "per_user.parquet rỗng")
    for req_col in REQUIRED_COLUMNS["per_user.parquet"]:
        if req_col not in per_user.columns:
            _err("missing_user_column", f"per_user.parquet thiếu cột {req_col}")
    if "user_hash" in per_user.columns:
        user_set = frozenset(per_user["user_hash"].astype(str))

    n_eval_summary = summary.get("n_eval_users")
    if isinstance(n_eval_summary, bool) or not isinstance(n_eval_summary, int) or n_eval_summary != len(per_user):
        _err("n_eval_users_mismatch", f"summary n_eval_users={n_eval_summary!r} khác len(per_user)={len(per_user)}")

    # 6b. Kiểm finite, miền [0, 1] và nhị phân {0, 1} cho hit@10 trên per_user.parquet
    for ucol in ("ndcg@10", "hit@10", "recall@10"):
        if ucol in per_user.columns:
            vals = per_user[ucol].to_numpy(dtype=float)
            if len(vals) == 0 or not np.isfinite(vals).all():
                _err("non_finite_per_user", f"per_user.parquet cột {ucol} chứa NaN/Inf")
            elif not ((vals >= 0.0).all() and (vals <= 1.0).all()):
                _err("metric_out_of_range", f"per_user.parquet cột {ucol} có giá trị ngoài [0, 1]")
            elif ucol == "hit@10" and not np.all((np.abs(vals) <= 1e-12) | (np.abs(vals - 1.0) <= 1e-12)):
                _err("non_binary_hit", "per_user.parquet cột hit@10 có giá trị không nhị phân {0, 1}")

    # 6c. Kiểm per_user_targets.parquet (bắt buộc đủ cột nhóm và giá trị nhị phân {0, 1})
    for req_ut in REQUIRED_COLUMNS["per_user_targets.parquet"]:
        if req_ut not in per_user_targets.columns:
            _err("missing_user_targets_column", f"per_user_targets.parquet thiếu cột {req_ut}")
    for code, detail in user_hit_errors(per_user, per_user_targets, summary.get("metrics"), tol):
        _err(code, detail)
    for col in per_user_targets.columns:
        if col.startswith("hit_") and "@" in col:
            vals = per_user_targets[col].to_numpy(dtype=float)
            if len(vals) > 0:
                if not np.isfinite(vals).all() or not ((vals >= 0.0).all() and (vals <= 1.0).all()):
                    _err("invalid_user_targets_values", f"per_user_targets.parquet cột {col} không hữu hạn hoặc ngoài [0, 1]")
                elif not np.all((np.abs(vals) <= 1e-12) | (np.abs(vals - 1.0) <= 1e-12)):
                    _err("invalid_user_targets_values", f"per_user_targets.parquet cột {col} có giá trị không nhị phân {{0, 1}}")

    # 6d. Kiểm per_target_hits.parquet (denom <= n_eval_users, group hợp lệ, đối soát summary.per_target_hits)
    target_ok = True
    target_sig: tuple[tuple[int, str, int], ...] | None = None
    if len(per_target) == 0:
        _err("empty_target_hits", "per_target_hits.parquet rỗng")
        target_ok = False
    for req_col in REQUIRED_COLUMNS["per_target_hits.parquet"]:
        if req_col not in per_target.columns:
            _err("missing_target_column", f"per_target_hits.parquet thiếu cột {req_col}")
            target_ok = False
    if target_ok:
        if per_target["product_id"].duplicated().any():
            _err("duplicate_target_id", "per_target_hits.parquet có product_id trùng")
        groups_t = per_target["group"].astype(str)
        if not set(groups_t.tolist()).issubset(VALID_TARGET_GROUPS):
            _err("invalid_target_stats", f"per_target_hits.parquet có group không hợp lệ: {sorted(set(groups_t) - VALID_TARGET_GROUPS)}")
        elif expected_targets_per_group is not None:
            exp_u, exp_m = expected_targets_per_group
            got_u = int((groups_t == "unpopular").sum())
            got_m = int((groups_t == "mid").sum())
            if (got_u, got_m) != (exp_u, exp_m):
                _err(
                    "invalid_target_groups",
                    f"Kỳ vọng (unpopular, mid)=({exp_u}, {exp_m}), thực tế ({got_u}, {got_m})",
                )

        denoms = per_target["denom"].to_numpy(dtype=float)
        hits_t = per_target["hits@10"].to_numpy(dtype=float)
        rates_t = per_target["hit_rate@10"].to_numpy(dtype=float)
        valid_num = np.isfinite(denoms).all() and np.isfinite(hits_t).all() and np.isfinite(rates_t).all()
        if not valid_num:
            _err("invalid_target_stats", "per_target_hits.parquet chứa NaN/Inf")
        else:
            is_int_d = np.all(denoms == np.floor(denoms)) and np.all(denoms > 0)
            within_users = True if n_eval_out is None or n_eval_out == 0 else bool(np.all(denoms <= n_eval_out))
            is_int_h = np.all(hits_t == np.floor(hits_t)) and np.all((hits_t >= 0) & (hits_t <= denoms))
            in_unit_r = np.all((rates_t >= 0.0) & (rates_t <= 1.0))
            if not (is_int_d and within_users and is_int_h and in_unit_r):
                _err(
                    "invalid_target_stats",
                    f"per_target_hits.parquet có denom/hits@10/hit_rate@10 không hợp lệ (n_eval_users={n_eval_out})",
                )
            elif not np.all(np.abs((hits_t / denoms) - rates_t) <= tol):
                _err("target_rate_mismatch", "per_target_hits.parquet có hit_rate@10 != hits@10 / denom")
            if is_int_d and not per_target["product_id"].duplicated().any():
                target_sig = tuple(sorted(
                    (int(p), str(g), int(d))
                    for p, g, d in zip(per_target["product_id"], per_target["group"], per_target["denom"])
                ))

        # Đối soát chéo giữa per_user / per_user_targets và per_target_hits (ràng buộc Top-10)
        if valid_num and not per_target["product_id"].duplicated().any():
            u_both = 0
            if {"hit_unpop@10", "hit_mid@10"}.issubset(per_user_targets.columns):
                uu = per_user_targets["hit_unpop@10"].to_numpy(dtype=float)
                um = per_user_targets["hit_mid@10"].to_numpy(dtype=float)
                if len(uu) > 0 and len(uu) == len(um) and np.isfinite(uu).all() and np.isfinite(um).all():
                    u_both = int(np.sum((uu > 0.5) & (um > 0.5)))
            for grp_name, ut_col in (("unpopular", "hit_unpop@10"), ("mid", "hit_mid@10")):
                if ut_col in per_user_targets.columns:
                    u_arr = per_user_targets[ut_col].to_numpy(dtype=float)
                    if len(u_arr) > 0 and np.isfinite(u_arr).all():
                        u_hits = int(round(float(np.sum(u_arr))))
                        g_hits = hits_t[groups_t.to_numpy() == grp_name]
                        t_sum = int(round(float(np.sum(g_hits))))
                        t_max = int(round(float(np.max(g_hits)))) if len(g_hits) else 0
                        n_grp = len(g_hits)
                        max_grp_hits = min(n_grp, 10) * max(0, u_hits - u_both) + min(n_grp, 9) * min(u_hits, u_both)
                        if not (t_max <= u_hits <= t_sum <= max_grp_hits):
                            _err(
                                "user_target_hit_inconsistency",
                                f"Nhóm {grp_name}: bất nhất U={u_hits} (cả 2 nhóm={u_both}) so với tổng hits={t_sum}, max={t_max}, trần Top-10={max_grp_hits}",
                            )
            if "hit@10" in per_user.columns:
                all_u_arr = per_user["hit@10"].to_numpy(dtype=float)
                if len(all_u_arr) > 0 and np.isfinite(all_u_arr).all():
                    all_u = int(round(float(np.sum(all_u_arr))))
                    all_t_sum = int(round(float(np.sum(hits_t))))
                    all_t_max = int(round(float(np.max(hits_t)))) if len(hits_t) else 0
                    n_tot = len(hits_t)
                    max_tot_hits = min(n_tot, 10) * all_u
                    if not (all_t_max <= all_u <= all_t_sum <= max_tot_hits):
                        _err(
                            "user_target_hit_inconsistency",
                            f"Toàn bộ mục tiêu: bất nhất U={all_u} so với tổng hits={all_t_sum}, max={all_t_max}, trần Top-10={max_tot_hits}",
                        )

        # Đối soát summary["per_target_hits"] nếu có trong summary.json
        if "per_target_hits" in summary and summary["per_target_hits"] is not None:
            s_pth = summary["per_target_hits"]
            if not isinstance(s_pth, list) or len(s_pth) != len(per_target):
                _err("summary_target_mismatch", "summary.per_target_hits lệch số dòng với per_target_hits.parquet")
            elif valid_num:
                try:
                    s_map: dict[int, tuple[str, int, int, float]] = {}
                    for row in s_pth:
                        if (
                            isinstance(row["denom"], bool)
                            or isinstance(row["hits@10"], bool)
                            or not _is_real_number(row["hit_rate@10"])
                        ):
                            raise ValueError("denom/hits@10/hit_rate@10 không hợp lệ")
                        s_map[int(row["product_id"])] = (
                            str(row["group"]), int(row["denom"]), int(row["hits@10"]), float(row["hit_rate@10"]),
                        )
                    p_map = {
                        int(p): (str(g), int(d), int(h), float(r))
                        for p, g, d, h, r in zip(
                            per_target["product_id"], per_target["group"], per_target["denom"],
                            per_target["hits@10"], per_target["hit_rate@10"],
                        )
                    }
                    if set(s_map) != set(p_map):
                        _err("summary_target_mismatch", "summary.per_target_hits lệch tập product_id với per_target_hits.parquet")
                    else:
                        for pid, (sg, sd, sh, sr) in s_map.items():
                            pg, pd_, ph, pr = p_map[pid]
                            if sg != pg or sd != pd_ or sh != ph or not _is_real_number(sr) or abs(sr - pr) > tol:
                                _err("summary_target_mismatch", f"summary.per_target_hits lệch ở product_id={pid}")
                                break
                except (KeyError, TypeError, ValueError) as exc:
                    _err("summary_target_mismatch", f"summary.per_target_hits không hợp lệ: {exc}")

    # 7. metrics hữu hạn và miền [0, 1]
    metrics = summary.get("metrics")
    if not isinstance(metrics, dict) or not metrics:
        _err("missing_metrics", "summary.json thiếu mục metrics")
    else:
        non_finite = [k for k, v in metrics.items() if not _is_real_number(v)]
        if non_finite:
            _err("non_finite_metrics", f"Chỉ số không hữu hạn: {', '.join(sorted(non_finite))}")

        for mname in BOUNDED_METRICS:
            val = metrics.get(mname)
            if not _is_real_number(val):
                _err("missing_bounded_metric", f"Thiếu hoặc không hữu hạn chỉ số bắt buộc {mname}")
            elif not (0.0 <= float(val) <= 1.0):
                _err("metric_out_of_range", f"{mname}={val} nằm ngoài [0, 1]")

        # 8. Đối soát macro_hit@10 từ per_target_hits.parquet (KHÔNG dùng nanmean)
        if target_ok and _is_real_number(metrics.get("macro_hit@10")):
            rates = per_target["hit_rate@10"].to_numpy(dtype=float)
            if not np.isfinite(rates).all():
                _err("macro_hit_mismatch", "per_target_hits.parquet có hit_rate@10 không hữu hạn")
            else:
                recomp_macro = float(np.mean(rates))
                if abs(recomp_macro - float(metrics["macro_hit@10"])) > tol:
                    _err(
                        "macro_hit_mismatch",
                        f"summary macro_hit@10={metrics['macro_hit@10']} khác tính lại {recomp_macro}",
                    )

        # 9. Đối soát ndcg@10 và hit@10 từ per_user.parquet (KHÔNG dùng nanmean)
        if "ndcg@10" in per_user.columns and _is_real_number(metrics.get("ndcg@10")):
            ndcgs = per_user["ndcg@10"].to_numpy(dtype=float)
            if not np.isfinite(ndcgs).all():
                _err("ndcg_mismatch", "per_user.parquet có ndcg@10 không hữu hạn")
            else:
                recomp_ndcg = float(np.mean(ndcgs))
                if abs(recomp_ndcg - float(metrics["ndcg@10"])) > tol:
                    _err(
                        "ndcg_mismatch",
                        f"summary ndcg@10={metrics['ndcg@10']} khác tính lại {recomp_ndcg}",
                    )

        if "hit@10" in per_user.columns and _is_real_number(metrics.get("hit@10")):
            hits_u = per_user["hit@10"].to_numpy(dtype=float)
            if not np.isfinite(hits_u).all():
                _err("hit_mismatch", "per_user.parquet có hit@10 không hữu hạn")
            else:
                recomp_hit = float(np.mean(hits_u))
                if abs(recomp_hit - float(metrics["hit@10"])) > tol:
                    _err(
                        "hit_mismatch",
                        f"summary hit@10={metrics['hit@10']} khác tính lại {recomp_hit}",
                    )

        if "recall@10" in per_user.columns and _is_real_number(metrics.get("recall@10")):
            recalls_u = per_user["recall@10"].to_numpy(dtype=float)
            if not np.isfinite(recalls_u).all():
                _err("recall_mismatch", "per_user.parquet có recall@10 không hữu hạn")
            else:
                recomp_recall = float(np.mean(recalls_u))
                if abs(recomp_recall - float(metrics["recall@10"])) > tol:
                    _err(
                        "recall_mismatch",
                        f"summary recall@10={metrics['recall@10']} khác tính lại {recomp_recall}",
                    )

    # 10. Kiểm n_fake_profiles theo mức tấn công
    exp_fake = _expected_fake_profiles(cfg, n_real_users)
    actual_fake = summary.get("n_fake_profiles")
    if exp_fake is not None and actual_fake != exp_fake:
        _err("fake_profiles_mismatch", f"Kỳ vọng n_fake_profiles={exp_fake}, thực tế {actual_fake!r}")
    elif exp_fake is None and cfg.attack is not None and (isinstance(actual_fake, bool) or not isinstance(actual_fake, int) or actual_fake <= 0):
        _err("fake_profiles_mismatch", f"Lượt chèn phải có n_fake_profiles > 0, thực tế {actual_fake!r}")

    return errors, n_eval_out, t_val_out, user_set, target_sig


def audit_stage2(
    root: Path = config.RESULTS_DIR,
    *,
    star: str = "all",
    k: int = 0,
    eval_split: str = "test",
    seeds: Sequence[int] = (0, 1, 2),
    expected_commit: str | None = None,
    allow_unpinned_commit: bool = False,
    expected_configs: Sequence[RunConfig] | None = None,
    extra_configs: Sequence[RunConfig] | None = None,
    expected_targets_per_group: tuple[int, int] | None = None,
    expected_t_val: int | None = None,
    gpu_device: str = "cuda",
    n_real_users: int | None = None,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """Kiểm toán toàn bộ thư mục kết quả Stage 2 và trả báo cáo chi tiết."""
    root_path = Path(root)
    variant = f"{star}_{k}core"
    real_users = n_real_users if n_real_users is not None else DEFAULT_REAL_USERS_BY_VARIANT.get(variant)

    cfgs = (
        list(expected_configs)
        if expected_configs is not None
        else build_expected_configs(
            star=star, k=k, eval_split=eval_split, seeds=seeds, extra_configs=extra_configs,
        )
    )
    expected_ids = {c.run_id for c in cfgs}

    all_errors: list[dict[str, Any]] = []
    if (expected_commit is None or not str(expected_commit).strip()) and not allow_unpinned_commit:
        all_errors.append({
            "run_id": "__global__",
            "code": "missing_expected_commit",
            "detail": "Bắt buộc truyền expected_commit để kiểm toán khóa phiên bản (fail-closed).",
        })

    n_eval_by_run: dict[str, int] = {}
    t_val_by_run: dict[str, int] = {}
    user_sets: list[tuple[str, frozenset[str]]] = []
    target_sigs_by_seed: dict[int, list[tuple[str, tuple[tuple[int, str, int], ...]]]] = {}
    passed_runs = 0

    for cfg in cfgs:
        errs, n_eval, t_val_run, user_set, target_sig = _audit_single_run(
            root_path,
            cfg,
            expected_commit=expected_commit,
            gpu_device=gpu_device,
            n_real_users=real_users,
            tol=tol,
            expected_targets_per_group=expected_targets_per_group,
            expected_t_val=expected_t_val,
        )
        if n_eval is not None:
            n_eval_by_run[cfg.run_id] = n_eval
        if t_val_run is not None:
            t_val_by_run[cfg.run_id] = t_val_run
        if user_set is not None:
            user_sets.append((cfg.run_id, user_set))
        if target_sig is not None:
            target_sigs_by_seed.setdefault(int(cfg.seed), []).append((cfg.run_id, target_sig))
        if errs:
            all_errors.extend(errs)
        else:
            passed_runs += 1

    # Kiểm tra nhất quán (product_id, group, denom) giữa mọi lượt CÙNG seed
    for seed_val, sig_list in sorted(target_sigs_by_seed.items()):
        if len(sig_list) > 1:
            ref_id, ref_sig = sig_list[0]
            bad = [rid for rid, sig in sig_list[1:] if sig != ref_sig]
            if bad:
                all_errors.append({
                    "run_id": "__global__",
                    "code": "inconsistent_target_set",
                    "detail": f"Seed {seed_val}: lệch (product_id, group, denom) so với {ref_id}: {', '.join(bad[:5])}",
                })

    # Kiểm tra nhất quán số người đánh giá giữa mọi lượt
    distinct_n_eval = sorted(set(n_eval_by_run.values()))
    if len(distinct_n_eval) > 1:
        counts = {str(n): sum(1 for v in n_eval_by_run.values() if v == n) for n in distinct_n_eval}
        all_errors.append({
            "run_id": "__global__",
            "code": "inconsistent_n_eval_users",
            "detail": f"Số người đánh giá không đồng nhất giữa các lượt: {counts}",
        })

    # Kiểm tra nhất quán tập user_hash giữa mọi lượt
    if len(user_sets) > 1:
        ref_id, ref_set = user_sets[0]
        mismatched = [rid for rid, uset in user_sets[1:] if uset != ref_set]
        if mismatched:
            all_errors.append({
                "run_id": "__global__",
                "code": "inconsistent_eval_user_set",
                "detail": f"Tập user_hash lệch so với {ref_id}: {', '.join(mismatched[:5])}",
            })

    # Kiểm tra nhất quán t_val giữa mọi lượt
    distinct_t_val = sorted(set(t_val_by_run.values()))
    if len(distinct_t_val) > 1:
        all_errors.append({
            "run_id": "__global__",
            "code": "inconsistent_t_val",
            "detail": f"t_val không đồng nhất giữa các lượt: {distinct_t_val}",
        })

    # Kiểm tra lượt thừa và tệp lạ trong <root>/stage2/
    stage2_dir = root_path / "stage2"
    extra_runs: list[str] = []
    if stage2_dir.exists():
        for entry in sorted(stage2_dir.iterdir()):
            if entry.is_dir() and entry.name not in expected_ids:
                extra_runs.append(entry.name)
                all_errors.append({
                    "run_id": entry.name,
                    "code": "extra_run",
                    "detail": f"Thư mục lượt thừa không nằm trong danh sách kỳ vọng: {entry.name}",
                })
            elif entry.is_file() and not _is_allowed_top_file(entry.name):
                all_errors.append({
                    "run_id": "__global__",
                    "code": "extra_file",
                    "detail": f"Tệp lạ trong thư mục stage2/: {entry.name}",
                })

    error_counts: dict[str, int] = {}
    for e in all_errors:
        error_counts[e["code"]] = error_counts.get(e["code"], 0) + 1

    return {
        "variant": variant,
        "eval_split": eval_split,
        "expected_commit": expected_commit,
        "tool_git_commit": _current_tool_git_commit(),
        "n_expected_runs": len(cfgs),
        "n_passed_runs": passed_runs,
        "n_failed_runs": len(cfgs) - passed_runs,
        "n_extra_runs": len(extra_runs),
        "extra_runs": extra_runs,
        "n_eval_users_values": distinct_n_eval,
        "n_errors": len(all_errors),
        "error_counts": error_counts,
        "passed": len(all_errors) == 0,
        "errors": all_errors,
    }


def compare_run_dirs(dir_a: Path, dir_b: Path) -> dict[str, Any]:
    """So sánh hai thư mục kết quả của cùng một `run_id`, trả độ lệch tuyệt đối lớn nhất từng chỉ số."""
    path_a, path_b = Path(dir_a), Path(dir_b)
    for p in (path_a, path_b):
        for fname in ("summary.json", "per_user.parquet", "per_target_hits.parquet"):
            if not (p / fname).exists():
                raise FileNotFoundError(f"Thiếu tệp {fname} trong {p}")

    sa = json.loads((path_a / "summary.json").read_text(encoding="utf-8"))
    sb = json.loads((path_b / "summary.json").read_text(encoding="utf-8"))
    ma = sa.get("metrics", {})
    mb = sb.get("metrics", {})

    summary_keys = sorted(set(ma) | set(mb))
    summary_diff: dict[str, float] = {}
    for key in summary_keys:
        if key not in ma or key not in mb:
            raise ValueError(f"Lệch khóa chỉ số summary giữa hai lần chạy: thiếu {key!r}")
        summary_diff[key] = float(abs(float(ma[key]) - float(mb[key])))

    # Căn chỉnh per_user theo user_hash
    ua = pd.read_parquet(path_a / "per_user.parquet")
    ub = pd.read_parquet(path_b / "per_user.parquet")
    keys_a = ua["user_hash"].astype(str)
    keys_b = ub["user_hash"].astype(str)
    if set(keys_a.tolist()) != set(keys_b.tolist()) or len(ua) != len(ub):
        raise ValueError("Tập user_hash giữa hai thư mục không khớp nhau")
    order_u = sorted(keys_a.tolist())
    ua_i = ua.assign(_k=keys_a).set_index("_k").reindex(order_u)
    ub_i = ub.assign(_k=keys_b).set_index("_k").reindex(order_u)

    per_user_max_diff: dict[str, float] = {}
    for col in sorted(set(ua.columns) & set(ub.columns)):
        if "@" not in col:
            continue
        va = ua_i[col].to_numpy(dtype=float)
        vb = ub_i[col].to_numpy(dtype=float)
        both_nan = np.isnan(va) & np.isnan(vb)
        diff = np.where(both_nan, 0.0, np.abs(va - vb))
        per_user_max_diff[col] = float(np.max(diff)) if len(diff) else 0.0

    # Căn chỉnh per_target_hits theo product_id
    ta = pd.read_parquet(path_a / "per_target_hits.parquet")
    tb = pd.read_parquet(path_b / "per_target_hits.parquet")
    pa = ta["product_id"].astype(int)
    pb = tb["product_id"].astype(int)
    if set(pa.tolist()) != set(pb.tolist()) or len(ta) != len(tb):
        raise ValueError("Tập product_id giữa hai thư mục không khớp nhau")
    order_p = sorted(pa.tolist())
    ta_i = ta.assign(_p=pa).set_index("_p").reindex(order_p)
    tb_i = tb.assign(_p=pb).set_index("_p").reindex(order_p)

    per_target_max_diff: dict[str, float] = {}
    for col in ("hit_rate@10", "hit_rate@20", "hits@10", "hits@20", "denom"):
        if col in ta_i.columns and col in tb_i.columns:
            va = ta_i[col].to_numpy(dtype=float)
            vb = tb_i[col].to_numpy(dtype=float)
            both_nan = np.isnan(va) & np.isnan(vb)
            diff = np.where(both_nan, 0.0, np.abs(va - vb))
            per_target_max_diff[col] = float(np.max(diff)) if len(diff) else 0.0

    all_diffs = list(summary_diff.values()) + list(per_user_max_diff.values()) + list(per_target_max_diff.values())
    return {
        "run_id_a": sa.get("run_id"),
        "run_id_b": sb.get("run_id"),
        "summary_metrics_max_diff": summary_diff,
        "per_user_max_diff": per_user_max_diff,
        "per_target_max_diff": per_target_max_diff,
        "max_overall_diff": float(max(all_diffs)) if all_diffs else 0.0,
    }


def render_audit_markdown(report: dict[str, Any]) -> str:
    """Xuất báo cáo kiểm tra chất lượng Stage 2 dạng Markdown tiếng Việt."""
    status = "ĐẠT" if report["passed"] else "KHÔNG ĐẠT (CÓ LỖI CHẶN)"
    lines: list[str] = [
        f"# Biên bản kiểm tra chất lượng Stage 2 ({report['variant']}, tập {report['eval_split']})",
        "",
        f"- **Kết luận:** **{status}**",
        f"- Commit khóa kỳ vọng: `{report['expected_commit'] or 'không chỉ định'}`",
        f"- Số lượt kỳ vọng: **{report['n_expected_runs']}** · Đạt: **{report['n_passed_runs']}** · "
        f"Lỗi: **{report['n_failed_runs']}** · Lượt thừa: **{report['n_extra_runs']}**",
        f"- Tập giá trị `n_eval_users` ghi nhận: `{report['n_eval_users_values']}`",
        "",
    ]

    if report["error_counts"]:
        lines += [
            "## Tổng hợp theo loại lỗi",
            "",
            "| Mã lỗi | Số lượng |",
            "|---|---:|",
        ]
        for code, cnt in sorted(report["error_counts"].items()):
            lines.append(f"| `{code}` | {cnt} |")
        lines.append("")

    if report["errors"]:
        lines += [
            "## Chi tiết lỗi chặn",
            "",
            "| Lượt (`run_id`) | Mã lỗi | Chi tiết |",
            "|---|---|---|",
        ]
        for err in report["errors"]:
            lines.append(f"| `{err['run_id']}` | `{err['code']}` | {err['detail']} |")
        lines.append("")
    else:
        lines.append("Không phát hiện lỗi chặn nào trên toàn bộ danh sách lượt kỳ vọng.")
        lines.append("")

    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Kiểm tra chất lượng kết quả Giai đoạn 2.")
    p.add_argument("--root", type=Path, default=config.RESULTS_DIR)
    p.add_argument("--star", choices=config.STAR_VARIANTS, default="all")
    p.add_argument("--k", type=int, choices=config.KCORE_LEVELS, default=0)
    p.add_argument("--eval-split", choices=("val", "test"), default="test")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--expected-commit", default=LOCKED_COMMIT)
    p.add_argument("--gpu-device", choices=("cuda", "cpu"), default="cuda")
    p.add_argument("--n-real-users", type=int, default=None)
    p.add_argument("--include-2m", action="store_true", help="Kỳ vọng thêm các lượt của phần 2m")
    p.add_argument("--official-300", action="store_true", help="Kiểm đúng ma trận chính thức 300 lượt (test, seeds 0 1 2, kèm 2m)")
    p.add_argument("--out-json", type=Path, default=None)
    p.add_argument("--out-md", type=Path, default=None)
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args(argv)
    eval_split = "test" if args.official_300 else args.eval_split
    seeds = [0, 1, 2] if args.official_300 else args.seeds
    include_2m = bool(args.official_300 or args.include_2m)
    extra = (
        stage2_configs("2m", seeds=seeds, star=args.star, k=args.k, eval_split=eval_split)
        if include_2m else None
    )
    variant = f"{args.star}_{args.k}core"
    exp_tpg = (10, 10) if args.official_300 else None
    exp_tval = EXPECTED_T_VAL_BY_VARIANT.get(variant) if args.official_300 else None
    report = audit_stage2(
        root=args.root,
        extra_configs=extra,
        star=args.star,
        k=args.k,
        eval_split=eval_split,
        seeds=seeds,
        expected_commit=args.expected_commit,
        expected_targets_per_group=exp_tpg,
        expected_t_val=exp_tval,
        gpu_device=args.gpu_device,
        n_real_users=args.n_real_users,
    )
    out_json = args.out_json or (args.root / "stage2_audit.json")
    out_md = args.out_md or (args.root / "stage2_audit.md")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    out_md.write_text(render_audit_markdown(report), encoding="utf-8")
    log.info(
        "Kiểm tra Stage 2 xong: %s (%d/%d lượt đạt, %d lỗi)",
        "ĐẠT" if report["passed"] else "KHÔNG ĐẠT",
        report["n_passed_runs"], report["n_expected_runs"], report["n_errors"],
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
