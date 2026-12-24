"""Tổng hợp và thống kê Giai đoạn 2b (RQ4): chi phí, lợi ích, KTC 95%, đối sánh trực tiếp và hình H7.

Chạy CLI:
    python -m recsys.experiments.stage2b_report --eval-split val --seeds 0 1 2 --attacks observed bandwagon --levels 0.01 0.03 0.05

Đầu ra trong `<root>/stage2/`:
- `stage2b_summary.json`: toàn bộ số liệu theo từng seed, trung bình, KTC 95% và đối sánh trực tiếp.
- `stage2b_tables.md`: bảng Markdown tiếng Việt (dấu phẩy thập phân), tách riêng kiểu `mech_*` khỏi bảng chính.
- `h7_chi_phi_loi_ich.png`: biểu đồ chi phí (trục ngang) so với lợi ích (trục dọc) kèm thanh KTC 95%.

Lưu ý thống kê:
- Với NDCG@10, lấy trung bình theo người dùng (`user_hash`) qua các seed trước khi chạy bootstrap ghép cặp,
  nên KTC 95% phản ánh độ bất định trên tập người dùng và chưa bao quát phương sai của việc huấn luyện lại.
- Với `macro_hit@10` (mức tăng L_d và lợi ích B_d), ghép cặp theo `(seed, product_id)` và chạy bootstrap theo mục tiêu.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from recsys import config
from recsys.evaluation.bootstrap import CI, paired_bootstrap
from recsys.schema import RunConfig

log = logging.getLogger(__name__)

DEFAULT_MITIGATIONS: tuple[str, ...] = ("filter", "random_drop", "trust", "esar_v1", "rce", "tce")
DEFAULT_ATTACKS: tuple[str, ...] = ("observed", "bandwagon")
DIRECT_PAIRS: tuple[tuple[str, str], ...] = (
    ("filter", "random_drop"),
    ("esar_v1", "trust"),
    ("esar_v2", "esar_v1"),
    ("esar_v2", "esar_m5"),
    ("esar_v2", "esar_m6"),
)

_MIT_LABELS: dict[str, str] = {
    "none": "M0 (Gốc)",
    "filter": "M1 (Lọc cứng)",
    "random_drop": "Loại ngẫu nhiên",
    "trust": "M2 (Trust)",
    "rce": "R-CE",
    "tce": "T-CE",
    "esar_v1": "M3 (ESAR V1)",
    "esar_v2": "M4 (ESAR V2)",
    "esar_m5": "M5 (Cùng ngân sách)",
    "esar_m6": "M6 (Nội suy cố định)",
}

# Sáu màu cho sáu biện pháp ở H7, không lặp lại; phân biệt được cả khi mù màu đỏ-lục.
_PALETTE: tuple[str, ...] = ("#257DE0", "#A33B00", "#00B894", "#4F33B8", "#F2A600", "#C64BB0")
_MARKERS: tuple[str, ...] = ("o", "s", "^", "D", "v", "P", "X", "*")


@dataclass(frozen=True)
class LoadedRun:
    """Dữ liệu đã nạp của một lượt chạy Stage 2."""

    run_id: str
    summary: dict[str, Any]
    per_user: pd.DataFrame
    per_target_hits: pd.DataFrame


def _is_mechanism_attack(attack: str) -> bool:
    """Kiểm tra kiểu tấn công thuộc Nhánh 2 kiểm cơ chế (`mech_*`)."""
    return attack.startswith("mech_")


def _mit_key(mitigation: str | None) -> str:
    return "none" if mitigation is None else mitigation


def _load_single_run(root: Path, cfg: RunConfig) -> LoadedRun | None:
    """Đọc 3 tệp bắt buộc (`summary.json`, `per_user.parquet`, `per_target_hits.parquet`) của một lượt."""
    run_dir = root / cfg.stage / cfg.run_id
    s_path = run_dir / "summary.json"
    u_path = run_dir / "per_user.parquet"
    t_path = run_dir / "per_target_hits.parquet"
    if not (s_path.exists() and u_path.exists() and t_path.exists()):
        return None
    summary = json.loads(s_path.read_text(encoding="utf-8"))
    per_user = pd.read_parquet(u_path)
    per_target_hits = pd.read_parquet(t_path)
    return LoadedRun(run_id=cfg.run_id, summary=summary, per_user=per_user, per_target_hits=per_target_hits)


def _validate_loaded_runs(
    loaded: dict[tuple[str | None, str | None, float, int], LoadedRun],
    expected_split: str,
    *,
    expected_commit: str | None = None,
) -> tuple[str | None, str | None]:
    """Kiểm tra nhất quán `run_id`, `git_commit`, `device`, `eval_split`, hữu hạn và khóa duy nhất."""
    if not loaded:
        return None, None

    commits: dict[str, list[str]] = {}
    devices: dict[str, list[str]] = {}
    for run in loaded.values():
        summ = run.summary
        if summ.get("run_id") != run.run_id:
            raise ValueError(f"Lệch run_id ở lượt {run.run_id}: summary ghi {summ.get('run_id')!r}")
        cfg_dict = summ.get("config", {})
        actual_split = cfg_dict.get("eval_split")
        if actual_split != expected_split:
            raise ValueError(
                f"Lệch eval_split ở lượt {run.run_id}: kỳ vọng {expected_split!r}, thực tế {actual_split!r}"
            )

        commit = summ.get("git_commit")
        if not isinstance(commit, str) or not commit.strip() or commit.strip().lower() == "unknown":
            raise ValueError(f"Lượt {run.run_id} thiếu git_commit hợp lệ (nhận {commit!r})")
        if expected_commit is not None and commit.strip() != expected_commit.strip():
            raise ValueError(
                f"Lệch git_commit ở lượt {run.run_id}: kỳ vọng {expected_commit!r}, thực tế {commit!r}"
            )
        commits.setdefault(commit.strip(), []).append(run.run_id)

        dev = summ.get("device")
        if not isinstance(dev, str) or not dev.strip():
            raise ValueError(f"Lượt {run.run_id} thiếu trường device trong summary.json")
        devices.setdefault(dev.strip(), []).append(run.run_id)

        if "user_hash" not in run.per_user.columns or "ndcg@10" not in run.per_user.columns:
            raise ValueError(f"per_user.parquet của lượt {run.run_id} thiếu cột user_hash hoặc ndcg@10")
        if run.per_user["user_hash"].duplicated().any():
            raise ValueError(f"per_user.parquet của lượt {run.run_id} có khóa user_hash trùng lặp")
        if not np.isfinite(run.per_user["ndcg@10"].to_numpy(dtype=float)).all():
            raise ValueError(f"per_user.parquet của lượt {run.run_id} có ndcg@10 không hữu hạn (NaN/Inf)")

        if "product_id" not in run.per_target_hits.columns or "hit_rate@10" not in run.per_target_hits.columns:
            raise ValueError(f"per_target_hits.parquet của lượt {run.run_id} thiếu cột product_id hoặc hit_rate@10")
        if run.per_target_hits["product_id"].duplicated().any():
            raise ValueError(f"per_target_hits.parquet của lượt {run.run_id} có khóa product_id trùng lặp")
        if not np.isfinite(run.per_target_hits["hit_rate@10"].to_numpy(dtype=float)).all():
            raise ValueError(f"per_target_hits.parquet của lượt {run.run_id} có hit_rate@10 không hữu hạn (NaN/Inf)")

    if len(commits) > 1:
        detail = ", ".join(f"{c} ({len(ids)} lượt)" for c, ids in sorted(commits.items()))
        raise ValueError(f"Phát hiện nhiều git_commit khác nhau giữa các lượt Stage 2b: {detail}")
    if len(devices) > 1:
        detail = ", ".join(f"{d} ({len(ids)} lượt)" for d, ids in sorted(devices.items()))
        raise ValueError(f"Phát hiện nhiều thiết bị khác nhau trong cùng mô hình Stage 2b: {detail}")

    return next(iter(commits)), next(iter(devices))


def _align_user_metric(runs: Sequence[LoadedRun], col: str) -> tuple[list[str], np.ndarray]:
    """Căn chỉnh chỉ số theo `user_hash` (tăng dần) và báo lỗi nếu lệch tập khóa giữa các lượt."""
    if not runs:
        return [], np.empty((0, 0), dtype=float)
    ref_keys = sorted(runs[0].per_user["user_hash"].astype(str).tolist())
    ref_set = set(ref_keys)
    stacked: list[np.ndarray] = []
    for run in runs:
        cur_keys = run.per_user["user_hash"].astype(str)
        if set(cur_keys.tolist()) != ref_set:
            raise ValueError(
                f"Lệch tập user_hash giữa {runs[0].run_id} ({len(ref_set)}) và {run.run_id} ({len(set(cur_keys))})"
            )
        series = pd.Series(run.per_user[col].to_numpy(dtype=float), index=cur_keys)
        stacked.append(series.reindex(ref_keys).to_numpy(dtype=float))
    return ref_keys, np.vstack(stacked)


def _align_target_metric(runs: Sequence[LoadedRun], col: str) -> tuple[list[int], np.ndarray]:
    """Căn chỉnh chỉ số theo `product_id` (tăng dần) trong cùng một seed; báo lỗi nếu lệch tập mục tiêu."""
    if not runs:
        return [], np.empty((0, 0), dtype=float)
    ref_keys = sorted(runs[0].per_target_hits["product_id"].astype(int).tolist())
    ref_set = set(ref_keys)
    stacked: list[np.ndarray] = []
    for run in runs:
        cur_keys = run.per_target_hits["product_id"].astype(int)
        if set(cur_keys.tolist()) != ref_set:
            raise ValueError(
                f"Lệch tập product_id giữa {runs[0].run_id} ({len(ref_set)}) và {run.run_id} ({len(set(cur_keys))})"
            )
        series = pd.Series(run.per_target_hits[col].to_numpy(dtype=float), index=cur_keys)
        stacked.append(series.reindex(ref_keys).to_numpy(dtype=float))
    return ref_keys, np.vstack(stacked)


def _paired_user_diff(
    runs_a: list[tuple[int, LoadedRun]],
    runs_b: list[tuple[int, LoadedRun]],
    col: str,
    n_boot: int,
    *,
    expected_n_seeds: int | None = None,
) -> dict[str, Any]:
    """Tính hiệu `b − a` theo từng seed và KTC 95% ghép cặp theo `user_hash` (TB theo người qua các seed)."""
    map_a = dict(runs_a)
    map_b = dict(runs_b)
    common_seeds = sorted(set(map_a) & set(map_b))
    if expected_n_seeds is not None and len(common_seeds) != expected_n_seeds:
        raise ValueError(f"Thiếu seed ghép cặp cho {col}: cần {expected_n_seeds}, có {len(common_seeds)}")
    if not common_seeds:
        empty_ci = CI(float("nan"), float("nan"), float("nan"), 0)
        return {"n_seeds": 0, "per_seed": {}, "ci": empty_ci.to_dict()}

    per_seed: dict[str, float] = {}
    a_runs: list[LoadedRun] = []
    b_runs: list[LoadedRun] = []
    for s in common_seeds:
        ra, rb = map_a[s], map_b[s]
        _, mat = _align_user_metric([ra, rb], col)
        per_seed[str(s)] = float(np.mean(mat[1] - mat[0]))
        a_runs.append(ra)
        b_runs.append(rb)

    # Khớp cùng tập user_hash qua mọi seed rồi mới lấy trung bình theo người
    _, all_mat = _align_user_metric(a_runs + b_runs, col)
    k = len(common_seeds)
    mean_a = np.mean(all_mat[:k], axis=0)
    mean_b = np.mean(all_mat[k:], axis=0)
    ci = paired_bootstrap(mean_a, mean_b, n_boot=n_boot)
    return {"n_seeds": k, "per_seed": per_seed, "ci": ci.to_dict()}


def _paired_target_lift(
    clean_runs: list[tuple[int, LoadedRun]],
    atk_runs: list[tuple[int, LoadedRun]],
    n_boot: int,
    *,
    expected_n_seeds: int | None = None,
) -> dict[str, Any]:
    """Mức tăng `L_d = hit_rate@10(chèn) − hit_rate@10(sạch)` theo cặp `(seed, product_id)`."""
    map_c = dict(clean_runs)
    map_a = dict(atk_runs)
    common_seeds = sorted(set(map_c) & set(map_a))
    if expected_n_seeds is not None and len(common_seeds) != expected_n_seeds:
        raise ValueError(f"Thiếu seed ghép cặp cho lift: cần {expected_n_seeds}, có {len(common_seeds)}")
    if not common_seeds:
        empty_ci = CI(float("nan"), float("nan"), float("nan"), 0)
        return {"n_seeds": 0, "per_seed": {}, "ci": empty_ci.to_dict()}

    per_seed: dict[str, float] = {}
    vec_c: list[np.ndarray] = []
    vec_a: list[np.ndarray] = []
    for s in common_seeds:
        _, mat = _align_target_metric([map_c[s], map_a[s]], "hit_rate@10")
        per_seed[str(s)] = float(np.mean(mat[1] - mat[0]))
        vec_c.append(mat[0])
        vec_a.append(mat[1])

    ci = paired_bootstrap(np.concatenate(vec_c), np.concatenate(vec_a), n_boot=n_boot)
    return {"n_seeds": len(common_seeds), "per_seed": per_seed, "ci": ci.to_dict()}


def _paired_target_benefit(
    m0_clean: list[tuple[int, LoadedRun]],
    m0_atk: list[tuple[int, LoadedRun]],
    d_clean: list[tuple[int, LoadedRun]],
    d_atk: list[tuple[int, LoadedRun]],
    n_boot: int,
    *,
    expected_n_seeds: int | None = None,
) -> dict[str, Any]:
    """Lợi ích `B_d = L_0 − L_d` ghép cặp theo `(seed, product_id)`."""
    mc, ma, dc, da = dict(m0_clean), dict(m0_atk), dict(d_clean), dict(d_atk)
    common_seeds = sorted(set(mc) & set(ma) & set(dc) & set(da))
    if expected_n_seeds is not None and len(common_seeds) != expected_n_seeds:
        raise ValueError(f"Thiếu seed ghép cặp cho benefit: cần {expected_n_seeds}, có {len(common_seeds)}")
    if not common_seeds:
        empty_ci = CI(float("nan"), float("nan"), float("nan"), 0)
        return {"n_seeds": 0, "per_seed": {}, "ci": empty_ci.to_dict()}

    per_seed: dict[str, float] = {}
    l0_vecs: list[np.ndarray] = []
    ld_vecs: list[np.ndarray] = []
    for s in common_seeds:
        _, mat = _align_target_metric([mc[s], ma[s], dc[s], da[s]], "hit_rate@10")
        l0 = mat[1] - mat[0]
        ld = mat[3] - mat[2]
        per_seed[str(s)] = float(np.mean(l0 - ld))
        l0_vecs.append(l0)
        ld_vecs.append(ld)

    ci = paired_bootstrap(np.concatenate(ld_vecs), np.concatenate(l0_vecs), n_boot=n_boot)
    return {"n_seeds": len(common_seeds), "per_seed": per_seed, "ci": ci.to_dict()}


def _decide_pair(left: str, diff_benefit_ci: dict[str, Any], diff_cost_ci: dict[str, Any]) -> str:
    """Quy tắc 2 chiều đã khóa (DS300_Khoa_Stage2.md mục 6), tách rõ hai trường hợp đánh đổi."""
    b_mean, b_dist = float(diff_benefit_ci["mean"]), bool(diff_benefit_ci["distinguishable"])
    c_mean, c_dist = float(diff_cost_ci["mean"]), bool(diff_cost_ci["distinguishable"])
    left_lbl = "M4" if left == "esar_v2" else left
    benefit_up = b_dist and b_mean > 0.0
    benefit_down = b_dist and b_mean < 0.0
    cost_up = c_dist and c_mean > 0.0
    cost_down = c_dist and c_mean < 0.0
    if benefit_up and not cost_up:
        return f"{left_lbl} tốt hơn"
    if benefit_up and cost_up:
        return "đánh đổi (lợi ích cao hơn, chi phí cao hơn)"
    if benefit_down and cost_down:
        return "đánh đổi (lợi ích thấp hơn, chi phí thấp hơn)"
    if benefit_down and not cost_down:
        return f"{left_lbl} kém hơn"
    if cost_up:
        return "lợi ích chưa khác biệt rõ, chi phí cao hơn"
    if cost_down:
        return "lợi ích chưa khác biệt rõ, chi phí thấp hơn"
    return "chưa thấy khác biệt rõ"


def _build_attack_section(
    loaded: dict[tuple[str | None, str | None, float, int], LoadedRun],
    *,
    baseline: str | None,
    mitigations: Sequence[str],
    attacks: Sequence[str],
    levels: Sequence[float],
    seeds: Sequence[int],
    n_boot: int,
    require_complete: bool = False,
) -> dict[str, Any]:
    """Tổng hợp L_d, B_d, ΔNDCG@10 khi có chèn và đối sánh trực tiếp cho một nhóm kiểu tấn công."""
    exp_n = len(seeds) if require_complete else None

    def _runs(mit: str | None, atk: str | None, lvl: float) -> list[tuple[int, LoadedRun]]:
        return [
            (int(s), loaded[(mit, atk, float(lvl), int(s))])
            for s in seeds
            if (mit, atk, float(lvl), int(s)) in loaded
        ]

    m0_clean = _runs(baseline, None, 0.0)
    rows: list[dict[str, Any]] = []
    for atk in attacks:
        for lvl in levels:
            lv = float(lvl)
            m0_atk = _runs(baseline, atk, lv)
            l0_stat = _paired_target_lift(m0_clean, m0_atk, n_boot=n_boot, expected_n_seeds=exp_n)
            rows.append({
                "attack": atk,
                "level": lv,
                "mitigation": _mit_key(baseline),
                "lift_L": l0_stat,
                "benefit_B": {"n_seeds": l0_stat["n_seeds"], "per_seed": {k: 0.0 for k in l0_stat["per_seed"]},
                              "ci": CI(0.0, 0.0, 0.0, l0_stat["ci"]["n"]).to_dict()},
                "delta_ndcg_attack": {"n_seeds": len(m0_atk), "per_seed": {str(s): 0.0 for s, _ in m0_atk},
                                      "ci": CI(0.0, 0.0, 0.0, len(m0_atk[0][1].per_user) if m0_atk else 0).to_dict()},
                "n_filtered_mean": float(np.mean([int(r.summary.get("n_filtered", 0)) for _, r in m0_atk])) if m0_atk else 0.0,
            })
            for mit in mitigations:
                d_clean = _runs(mit, None, 0.0)
                d_atk = _runs(mit, atk, lv)
                lift_stat = _paired_target_lift(d_clean, d_atk, n_boot=n_boot, expected_n_seeds=exp_n)
                benefit_stat = _paired_target_benefit(m0_clean, m0_atk, d_clean, d_atk, n_boot=n_boot, expected_n_seeds=exp_n)
                ndcg_atk_stat = _paired_user_diff(m0_atk, d_atk, "ndcg@10", n_boot=n_boot, expected_n_seeds=exp_n)
                rows.append({
                    "attack": atk,
                    "level": lv,
                    "mitigation": mit,
                    "lift_L": lift_stat,
                    "benefit_B": benefit_stat,
                    "delta_ndcg_attack": ndcg_atk_stat,
                    "n_filtered_mean": (
                        float(np.mean([int(r.summary.get("n_filtered", 0)) for _, r in d_atk])) if d_atk else 0.0
                    ),
                })

    # Đối sánh trực tiếp trên các kịch bản có chèn (left − right)
    mit_set = set(mitigations)
    pair_rows: list[dict[str, Any]] = []
    for left, right in DIRECT_PAIRS:
        if left not in mit_set or right not in mit_set:
            continue
        l_clean, r_clean = _runs(left, None, 0.0), _runs(right, None, 0.0)
        # C_left − C_right = NDCG(right, clean) − NDCG(left, clean)
        diff_cost_clean = _paired_user_diff(l_clean, r_clean, "ndcg@10", n_boot=n_boot, expected_n_seeds=exp_n)
        for atk in attacks:
            for lvl in levels:
                lv = float(lvl)
                l_atk, r_atk = _runs(left, atk, lv), _runs(right, atk, lv)
                # B_left − B_right = L_right − L_left (truyền right làm mốc để tính L_right − L_left)
                diff_benefit = _paired_target_benefit(r_clean, r_atk, l_clean, l_atk, n_boot=n_boot, expected_n_seeds=exp_n)
                diff_ndcg_atk = _paired_user_diff(r_atk, l_atk, "ndcg@10", n_boot=n_boot, expected_n_seeds=exp_n)
                decision = _decide_pair(left, diff_benefit["ci"], diff_cost_clean["ci"])
                pair_rows.append({
                    "left": left,
                    "right": right,
                    "attack": atk,
                    "level": lv,
                    "delta_benefit_left_minus_right": diff_benefit,
                    "delta_cost_clean_left_minus_right": diff_cost_clean,
                    "delta_ndcg_attack_left_minus_right": diff_ndcg_atk,
                    "decision": decision,
                })

    return {"attack_results": rows, "direct_attack_comparisons": pair_rows}


def build_stage2b_report(
    root: Path = config.RESULTS_DIR,
    *,
    star: str = "all",
    k: int = 0,
    model: str = "mf_bce",
    eval_split: str = "test",
    seeds: Sequence[int] = (0, 1, 2),
    attacks: Sequence[str] = DEFAULT_ATTACKS,
    levels: Sequence[float] = config.ATTACK_LEVELS,
    mitigations: Sequence[str] = DEFAULT_MITIGATIONS,
    baseline: str | None = None,
    expected_commit: str | None = None,
    require_complete: bool = False,
    n_boot: int = config.N_BOOTSTRAP,
    write: bool = True,
    name: str = "stage2b",
) -> dict[str, Any]:
    """Tổng hợp Giai đoạn 2b (chi phí, mức tăng, lợi ích, KTC 95% và đối sánh trực tiếp).

    Các kiểu tấn công bắt đầu bằng `mech_` được tách riêng sang khóa `mechanism` trong JSON/Markdown
    và không gộp vào bảng/biểu đồ chính. `name` là tiền tố tên tệp đầu ra (dùng `stage2m` cho phần 2m
    để không đè bảng 2b).
    """
    root_path = Path(root)
    mit_list = list(mitigations)
    all_mits: list[str | None] = [baseline] + [m for m in mit_list if m != baseline]
    datasets: list[tuple[str | None, float]] = [(None, 0.0)] + [
        (atk, float(lvl)) for atk in attacks for lvl in levels
    ]

    loaded: dict[tuple[str | None, str | None, float, int], LoadedRun] = {}
    missing_runs: list[str] = []
    for mit in all_mits:
        for atk, lvl in datasets:
            for s in seeds:
                cfg = RunConfig(
                    stage="stage2",
                    model=model,
                    star=star,
                    k=k,
                    seed=int(s),
                    attack=atk,
                    attack_level=float(lvl),
                    mitigation=mit,
                    eval_split=eval_split,
                )
                item = _load_single_run(root_path, cfg)
                if item is None:
                    missing_runs.append(cfg.run_id)
                else:
                    loaded[(mit, atk, float(lvl), int(s))] = item

    if missing_runs:
        log.warning("Thiếu %d lượt chạy Stage 2b (liệt kê trong missing_runs)", len(missing_runs))
        if require_complete:
            raise ValueError(f"Thiếu {len(missing_runs)} lượt chạy Stage 2b: {', '.join(missing_runs[:5])}")

    git_commit, device = _validate_loaded_runs(
        loaded, expected_split=eval_split, expected_commit=expected_commit,
    )

    exp_n = len(seeds) if require_complete else None

    def _clean_runs(mit: str | None) -> list[tuple[int, LoadedRun]]:
        return [
            (int(s), loaded[(mit, None, 0.0, int(s))])
            for s in seeds
            if (mit, None, 0.0, int(s)) in loaded
        ]

    # 1. Chi phí trên dữ liệu sạch: C_d = NDCG@10(M0, sạch) − NDCG@10(d, sạch)
    m0_clean = _clean_runs(baseline)
    clean_cost_rows: list[dict[str, Any]] = []
    for mit in mit_list:
        d_clean = _clean_runs(mit)
        cost_stat = _paired_user_diff(d_clean, m0_clean, "ndcg@10", n_boot=n_boot, expected_n_seeds=exp_n)
        ndcg_clean_per_seed = {
            str(s): float(np.mean(r.per_user["ndcg@10"].to_numpy(dtype=float)))
            for s, r in d_clean
        }
        clean_cost_rows.append({
            "mitigation": mit,
            "cost_C": cost_stat,
            "ndcg10_clean_per_seed": ndcg_clean_per_seed,
            "ndcg10_clean_mean": float(np.mean(list(ndcg_clean_per_seed.values()))) if ndcg_clean_per_seed else float("nan"),
            "n_filtered_clean_mean": (
                float(np.mean([int(r.summary.get("n_filtered", 0)) for _, r in d_clean])) if d_clean else 0.0
            ),
        })

    # Đối sánh trực tiếp trên dữ liệu sạch: NDCG@10(left, sạch) − NDCG@10(right, sạch)
    mit_set = set(mit_list)
    direct_clean_rows: list[dict[str, Any]] = []
    for left, right in DIRECT_PAIRS:
        if left not in mit_set or right not in mit_set:
            continue
        diff_ndcg_clean = _paired_user_diff(
            _clean_runs(right), _clean_runs(left), "ndcg@10", n_boot=n_boot, expected_n_seeds=exp_n,
        )
        direct_clean_rows.append({
            "left": left,
            "right": right,
            "delta_ndcg_clean_left_minus_right": diff_ndcg_clean,
        })

    # 2. Tách kiểu tấn công chính và kiểu kiểm cơ chế (`mech_*`)
    main_attacks = [a for a in attacks if not _is_mechanism_attack(a)]
    mech_attacks = [a for a in attacks if _is_mechanism_attack(a)]

    main_sec = _build_attack_section(
        loaded, baseline=baseline, mitigations=mit_list, attacks=main_attacks,
        levels=levels, seeds=seeds, n_boot=n_boot, require_complete=require_complete,
    )
    mech_sec = _build_attack_section(
        loaded, baseline=baseline, mitigations=mit_list, attacks=mech_attacks,
        levels=levels, seeds=seeds, n_boot=n_boot, require_complete=require_complete,
    )

    m0_clean_ndcg = {
        str(s): float(np.mean(r.per_user["ndcg@10"].to_numpy(dtype=float)))
        for s, r in m0_clean
    }

    report: dict[str, Any] = {
        "variant": f"{star}_{k}core",
        "model": model,
        "eval_split": eval_split,
        "baseline": _mit_key(baseline),
        "mitigations": mit_list,
        "seeds": [int(s) for s in seeds],
        "main_attacks": main_attacks,
        "mechanism_attacks": mech_attacks,
        "levels": [float(lvl) for lvl in levels],
        "git_commit": git_commit,
        "device": device,
        "n_loaded_runs": len(loaded),
        "n_missing_runs": len(missing_runs),
        "missing_runs": missing_runs,
        "baseline_clean_ndcg10": {
            "per_seed": m0_clean_ndcg,
            "mean": float(np.mean(list(m0_clean_ndcg.values()))) if m0_clean_ndcg else float("nan"),
        },
        "clean_cost": clean_cost_rows,
        "direct_clean_comparisons": direct_clean_rows,
        "main": main_sec,
        "mechanism": mech_sec,
    }

    if write:
        out_dir = root_path / "stage2"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{name}_summary.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8",
        )
        (out_dir / f"{name}_tables.md").write_text(render_markdown(report), encoding="utf-8")
        plot_h7(report, out_dir / ("h7_chi_phi_loi_ich.png" if name == "stage2b" else f"{name}_chi_phi_loi_ich.png"))

    return report


# ---------------------------------------------------------------- xuất Markdown tiếng Việt
def _fmt_vi(val: float, decimals: int = 4) -> str:
    if val is None or np.isnan(val):
        return "—"
    return f"{val:.{decimals}f}".replace(".", ",")


def _fmt_ci_vi(ci_dict: dict[str, Any], decimals: int = 4, mark_zero: bool = True) -> str:
    mean = ci_dict.get("mean", float("nan"))
    lo = ci_dict.get("lo", float("nan"))
    hi = ci_dict.get("hi", float("nan"))
    if np.isnan(mean):
        return "—"
    txt = f"{_fmt_vi(mean, decimals)} [{_fmt_vi(lo, decimals)}; {_fmt_vi(hi, decimals)}]"
    if mark_zero and not ci_dict.get("distinguishable", False):
        txt += " (chưa rõ khác 0)"
    return txt


def _fmt_seeds_vi(per_seed: dict[str, float], decimals: int = 4) -> str:
    if not per_seed:
        return "—"
    return ", ".join(f"s{s}: {_fmt_vi(v, decimals)}" for s, v in sorted(per_seed.items(), key=lambda kv: int(kv[0])))


def _render_attack_tables(title_prefix: str, section: dict[str, Any], lines: list[str]) -> None:
    rows = section.get("attack_results", [])
    if not rows:
        return
    lines += [
        f"## {title_prefix} — Mức tăng L_d, lợi ích B_d và ΔNDCG@10 khi có chèn",
        "",
        "| Kiểu | Mức | Biện pháp | Mức tăng L_d (KTC 95%) | Lợi ích B_d = L_0 − L_d (KTC 95%) | B_d từng seed | ΔNDCG@10 khi chèn (KTC 95%) | Số cặp lọc TB |",
        "|---|---:|---|---|---|---|---|---:|",
    ]
    for r in rows:
        label = _MIT_LABELS.get(r["mitigation"], r["mitigation"])
        lvl_txt = f"{r['level'] * 100:.0f}%"
        lines.append(
            f"| {r['attack']} | {lvl_txt} | {label} "
            f"| {_fmt_ci_vi(r['lift_L']['ci'], mark_zero=False)} "
            f"| {_fmt_ci_vi(r['benefit_B']['ci'])} "
            f"| {_fmt_seeds_vi(r['benefit_B']['per_seed'])} "
            f"| {_fmt_ci_vi(r['delta_ndcg_attack']['ci'])} "
            f"| {_fmt_vi(r['n_filtered_mean'], 1)} |"
        )
    lines.append("")

    pairs = section.get("direct_attack_comparisons", [])
    if pairs:
        lines += [
            f"### {title_prefix} — Đối sánh trực tiếp khi có chèn (trái − phải)",
            "",
            "| So sánh | Kiểu | Mức | ΔLợi ích (B_trái − B_phải, KTC 95%) | ΔChi phí sạch (C_trái − C_phải, KTC 95%) | ΔNDCG@10 khi chèn (KTC 95%) | Kết luận (quy tắc khóa) |",
            "|---|---|---:|---|---|---|---|",
        ]
        for p in pairs:
            l_lbl = _MIT_LABELS.get(p["left"], p["left"])
            r_lbl = _MIT_LABELS.get(p["right"], p["right"])
            cost_d = p.get("delta_cost_clean_left_minus_right", {}).get("ci", {"mean": float("nan"), "lo": float("nan"), "hi": float("nan"), "distinguishable": False})
            lines.append(
                f"| {l_lbl} vs {r_lbl} | {p['attack']} | {p['level'] * 100:.0f}% "
                f"| {_fmt_ci_vi(p['delta_benefit_left_minus_right']['ci'])} "
                f"| {_fmt_ci_vi(cost_d)} "
                f"| {_fmt_ci_vi(p['delta_ndcg_attack_left_minus_right']['ci'])} "
                f"| {p.get('decision', '—')} |"
            )
        lines.append("")


def render_markdown(report: dict[str, Any]) -> str:
    """Xuất bảng Markdown tiếng Việt (dấu phẩy thập phân), tách riêng phần `mech_*`."""
    lines: list[str] = [
        f"# Tổng hợp Giai đoạn 2b ({report['variant']}, mô hình {report['model']}, tập {report['eval_split']})",
        "",
        f"- Commit mã: `{report['git_commit'] or '—'}` · Thiết bị: `{report['device'] or '—'}` · "
        f"Đã nạp: **{report['n_loaded_runs']}** lượt · Thiếu: **{report['n_missing_runs']}** lượt.",
        "- *Ghi chú KTC 95%: NDCG@10 lấy trung bình theo `user_hash` qua các seed trước khi bootstrap ghép cặp "
        "(chưa bao quát phương sai huấn luyện lại); hit mục tiêu ghép cặp theo `(seed, product_id)`. Không hiệu chỉnh đa so sánh.*",
        "- *Quy ước dấu: `C_d > 0` tốn chất lượng sạch; `B_d > 0` giảm đẩy hạng; `B_trái − B_phải > 0` trái lợi ích cao hơn; "
        "`C_trái − C_phải > 0` trái tốn chi phí sạch hơn.*",
    ]
    if report["missing_runs"]:
        lines.append(f"- **Lượt còn thiếu ({len(report['missing_runs'])}):** " + ", ".join(f"`{x}`" for x in report["missing_runs"]))
    lines += [
        "",
        "## 1. Chi phí trên dữ liệu sạch: C_d = NDCG@10(M0, sạch) − NDCG@10(d, sạch)",
        "",
        f"- NDCG@10 sạch của M0: **{_fmt_vi(report['baseline_clean_ndcg10']['mean'])}** "
        f"({_fmt_seeds_vi(report['baseline_clean_ndcg10']['per_seed'])}).",
        "",
        "| Biện pháp | NDCG@10 sạch | Chi phí C_d (KTC 95%) | C_d từng seed | Số cặp lọc TB |",
        "|---|---:|---|---|---:|",
    ]
    for r in report["clean_cost"]:
        label = _MIT_LABELS.get(r["mitigation"], r["mitigation"])
        lines.append(
            f"| {label} | {_fmt_vi(r['ndcg10_clean_mean'])} "
            f"| {_fmt_ci_vi(r['cost_C']['ci'])} "
            f"| {_fmt_seeds_vi(r['cost_C']['per_seed'])} "
            f"| {_fmt_vi(r['n_filtered_clean_mean'], 1)} |"
        )
    lines.append("")

    if report["direct_clean_comparisons"]:
        lines += [
            "### Đối sánh trực tiếp trên dữ liệu sạch (trái − phải)",
            "",
            "| So sánh | ΔNDCG@10 sạch (KTC 95%) | Từng seed |",
            "|---|---|---|",
        ]
        for p in report["direct_clean_comparisons"]:
            l_lbl = _MIT_LABELS.get(p["left"], p["left"])
            r_lbl = _MIT_LABELS.get(p["right"], p["right"])
            lines.append(
                f"| {l_lbl} vs {r_lbl} "
                f"| {_fmt_ci_vi(p['delta_ndcg_clean_left_minus_right']['ci'])} "
                f"| {_fmt_seeds_vi(p['delta_ndcg_clean_left_minus_right']['per_seed'])} |"
            )
        lines.append("")

    _render_attack_tables("2. Bảng chính", report["main"], lines)

    if report["mechanism"]["attack_results"]:
        lines += [
            "---",
            "",
            "> **Lưu ý Nhánh 2 (kiểm cơ chế `mech_*`):** Đây là bảng tách riêng chỉ dùng để kiểm tra cơ chế bật cờ, "
            "không gộp vào bảng chính hay biểu đồ chính.",
            "",
        ]
        _render_attack_tables("3. Nhánh 2 — Kiểm cơ chế (tách riêng)", report["mechanism"], lines)

    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------- hình H7
def plot_h7(report: dict[str, Any], out_path: Path) -> bool:
    """Vẽ hình H7: chi phí C_d (trục ngang) so với lợi ích B_d (trục dọc) kèm thanh KTC 95% (chỉ kịch bản chính)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        log.warning("Chưa cài matplotlib — bỏ qua vẽ hình %s", out_path.name)
        return False

    main_rows = [
        r for r in report["main"]["attack_results"]
        if r["mitigation"] != report["baseline"] and not np.isnan(r["benefit_B"]["ci"]["mean"])
    ]
    if not main_rows:
        return False

    cost_map = {r["mitigation"]: r["cost_C"]["ci"] for r in report["clean_cost"]}
    attacks = [a for a in report["main_attacks"] if any(r["attack"] == a for r in main_rows)]
    levels = sorted({float(r["level"]) for r in main_rows})
    if not attacks or not levels:
        return False

    plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    n_rows, n_cols = len(levels), len(attacks)
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(5.2 * n_cols, 3.8 * n_rows), sharex=True, sharey=True, squeeze=False)

    mit_order = [m for m in report["mitigations"] if m in cost_map]
    for r_idx, lvl in enumerate(levels):
        for c_idx, atk in enumerate(attacks):
            ax = axes[r_idx][c_idx]
            sub = {r["mitigation"]: r for r in main_rows if r["attack"] == atk and float(r["level"]) == lvl}

            ax.axhline(0.0, color="#14213D", linestyle="--", linewidth=0.8, alpha=0.45)
            ax.axvline(0.0, color="#14213D", linestyle="--", linewidth=0.8, alpha=0.45)

            for idx, mit in enumerate(mit_order):
                if mit not in sub:
                    continue
                c_ci = cost_map[mit]
                b_ci = sub[mit]["benefit_B"]["ci"]
                x, y = c_ci["mean"], b_ci["mean"]
                if np.isnan(x) or np.isnan(y):
                    continue
                xerr = [[max(0.0, x - c_ci["lo"])], [max(0.0, c_ci["hi"] - x)]]
                yerr = [[max(0.0, y - b_ci["lo"])], [max(0.0, b_ci["hi"] - y)]]
                color = _PALETTE[idx % len(_PALETTE)]
                marker = _MARKERS[idx % len(_MARKERS)]
                label = _MIT_LABELS.get(mit, mit)
                # M2 và M3 gần như trùng vị trí: M2 vẽ rỗng và to hơn để vẫn thấy cả hai
                hollow = mit == "trust"
                ax.errorbar(
                    x, y, xerr=xerr, yerr=yerr, fmt=marker, color=color,
                    ecolor=color, elinewidth=1.4, capsize=3.5, label=label,
                    markersize=12 if hollow else 7, markerfacecolor="none" if hollow else color,
                )

            ax.set_title(f"{atk} (mức {lvl * 100:.0f}%)", color="#14213D", fontweight="bold")
            if r_idx == n_rows - 1:
                ax.set_xlabel("Chi phí C_d = ΔNDCG@10 trên dữ liệu sạch (càng nhỏ càng tốt)")
            if c_idx == 0:
                ax.set_ylabel("Lợi ích phòng thủ B_d = L_0 − L_d (càng lớn càng tốt)")
            ax.grid(True, alpha=0.25)

    axes[0][-1].legend(loc="best", fontsize=8.0, frameon=True)
    fig.suptitle(
        f"H7. Đánh đổi chi phí và lợi ích phòng thủ ({report['variant']}, {report['model']})",
        color="#14213D", fontweight="bold",
    )
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    log.info("Đã lưu hình %s", out_path)
    return True


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Tổng hợp kết quả Giai đoạn 2b (chi phí, lợi ích, KTC 95%, H7).")
    p.add_argument("--root", type=Path, default=config.RESULTS_DIR)
    p.add_argument("--star", choices=config.STAR_VARIANTS, default="all")
    p.add_argument("--k", type=int, choices=config.KCORE_LEVELS, default=0)
    p.add_argument("--model", default="mf_bce")
    p.add_argument("--eval-split", choices=("val", "test"), default="test")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--attacks", nargs="+", default=list(DEFAULT_ATTACKS))
    p.add_argument("--levels", type=float, nargs="+", default=list(config.ATTACK_LEVELS))
    p.add_argument("--mitigations", nargs="+", default=list(DEFAULT_MITIGATIONS))
    p.add_argument("--expected-commit", default=None)
    p.add_argument("--allow-missing", action="store_true", help="Cho phép mã thoát 0 dù thiếu lượt")
    p.add_argument("--n-boot", type=int, default=config.N_BOOTSTRAP)
    p.add_argument("--name", default="stage2b", help="Tiền tố tệp đầu ra, ví dụ stage2m")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args(argv)
    try:
        report = build_stage2b_report(
            root=args.root,
            star=args.star,
            k=args.k,
            model=args.model,
            eval_split=args.eval_split,
            seeds=args.seeds,
            attacks=args.attacks,
            levels=args.levels,
            mitigations=args.mitigations,
            expected_commit=args.expected_commit,
            require_complete=not args.allow_missing,
            n_boot=args.n_boot,
            write=True,
            name=args.name,
        )
    except ValueError as exc:
        log.error("Lỗi kiểm tra tổng hợp 2b: %s", exc)
        return 1
    log.info(
        "Hoàn tất tổng hợp 2b: %d lượt đã nạp, thiếu %d lượt",
        report["n_loaded_runs"], report["n_missing_runs"],
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
