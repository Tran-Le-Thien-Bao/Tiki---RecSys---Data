"""Tổng hợp kết quả Giai đoạn 2a (RQ1, RQ2): stage2a_summary.json, bảng T1–T5 và hình H6.

Chạy CLI (sau khi hoàn tất python -m recsys.experiments.stage2 --part 2a):
    python -m recsys.experiments.stage2_report --star all --k 0 --seeds 0 1 2 3 4

Đầu ra trong results/stage2/:
- stage2a_summary.json: toàn bộ số liệu tổng hợp T1–T5.
- stage2a_tables.md: các bảng Markdown T1–T5 sẵn sàng đưa vào báo cáo DS300.
- h6_hit_ratio.png: hình H6 (hit ratio@10 theo mức tấn công, 4 ô cho 4 kiểu, mỗi mô hình 1 đường).

Lưu ý: Prediction shift (T2) chỉ so trong cùng một mô hình (thang điểm mỗi mô hình khác nhau).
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
from recsys.schema import RunConfig

log = logging.getLogger(__name__)


def _load_run(
    root: Path, cfg: RunConfig,
) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame | None, pd.DataFrame | None] | None:
    """Đọc summary.json, per_user, per_user_targets và per_target_hits (nếu có) của một lần chạy."""
    run_dir = root / cfg.stage / cfg.run_id
    s_path = run_dir / "summary.json"
    p_path = run_dir / "per_user.parquet"
    if not s_path.exists() or not p_path.exists():
        return None
    summary = json.loads(s_path.read_text(encoding="utf-8"))
    per_user = pd.read_parquet(p_path)
    t_path = run_dir / "per_user_targets.parquet"
    per_user_targets = pd.read_parquet(t_path) if t_path.exists() else None
    pth_path = run_dir / "per_target_hits.parquet"
    per_target_hits = pd.read_parquet(pth_path) if pth_path.exists() else None
    return summary, per_user, per_user_targets, per_target_hits


def _collect_target_rates(dfs: list[tuple[int, pd.DataFrame]], col: str) -> np.ndarray:
    """Gom tỷ lệ hit theo cặp (seed, product_id) đã sắp khóa để chạy bootstrap theo mục tiêu."""
    vals: list[float] = []
    for seed, df in sorted(dfs, key=lambda item: item[0]):
        if col not in df.columns or "product_id" not in df.columns:
            continue
        ordered = df.sort_values("product_id", kind="mergesort")
        vals.extend(ordered[col].to_numpy(dtype=float).tolist())
    return np.asarray(vals, dtype=float)


def _mean_over_seeds_by_user(dfs: list[pd.DataFrame], col: str) -> np.ndarray:
    """Trung bình theo seed cho từng user (căn theo user_hash) để chạy bootstrap theo user."""
    if not dfs:
        return np.array([], dtype=float)
    base_hashes = dfs[0]["user_hash"].tolist()
    stacked = []
    for df in dfs:
        aligned = df.set_index("user_hash").reindex(base_hashes)[col].to_numpy(dtype=float)
        stacked.append(aligned)
    return np.nanmean(np.vstack(stacked), axis=0)


def _fmt_ci(ci: CI, decimals: int = 4, mark_zero: bool = False) -> str:
    if np.isnan(ci.mean):
        return "—"
    txt = f"{ci.mean:.{decimals}f} [{ci.lo:.{decimals}f}, {ci.hi:.{decimals}f}]"
    if mark_zero and not ci.distinguishable:
        txt += " (không phân biệt được)"
    return txt


def build_stage2a_report(
    root: Path = config.RESULTS_DIR,
    *,
    star: str = "all",
    k: int = 0,
    eval_split: str = "val",
    seeds: Sequence[int] = config.SEEDS_STAGE2,
    models: Sequence[str] = config.MODELS,
    attacks: Sequence[str] = config.ATTACK_TYPES,
    levels: Sequence[float] = config.ATTACK_LEVELS,
    n_boot: int = config.N_BOOTSTRAP,
    write: bool = True,
) -> dict[str, Any]:
    """Tổng hợp T1–T5 từ các lần chạy stage2a trong `root/stage2/`."""
    # Đọc toàn bộ các lần chạy có sẵn: key = (model, attack, level, seed)
    loaded: dict[
        tuple[str, str | None, float, int],
        tuple[dict[str, Any], pd.DataFrame, pd.DataFrame | None, pd.DataFrame | None],
    ] = {}
    missing_runs: list[str] = []

    datasets: list[tuple[str | None, float]] = [(None, 0.0)] + [
        (atk, float(lvl)) for atk in attacks for lvl in levels
    ]
    for m in models:
        for atk, lvl in datasets:
            for s in seeds:
                cfg = RunConfig(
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
                item = _load_run(root, cfg)
                if item is None:
                    missing_runs.append(cfg.run_id)
                else:
                    loaded[(m, atk, lvl, int(s))] = item

    # ---------------- T1: Hit ratio@10 theo mô hình × kiểu × mức (tổng + unpopular + mid)
    t1_rows: list[dict[str, Any]] = []
    for m in models:
        for atk, lvl in datasets:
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
            hit_all = _mean_over_seeds_by_user(pu_list, "hit@10")
            ci_all = bootstrap_ci(hit_all, n_boot=n_boot)

            ci_unpop = (
                bootstrap_ci(_mean_over_seeds_by_user(grp_list, "hit_unpop@10"), n_boot=n_boot)
                if grp_list
                else CI(float("nan"), float("nan"), float("nan"), 0)
            )
            ci_mid = (
                bootstrap_ci(_mean_over_seeds_by_user(grp_list, "hit_mid@10"), n_boot=n_boot)
                if grp_list
                else CI(float("nan"), float("nan"), float("nan"), 0)
            )
            macro_vals = _collect_target_rates(pth_list, "hit_rate@10")
            ci_macro = (
                bootstrap_ci(macro_vals, n_boot=n_boot)
                if len(macro_vals) > 0
                else CI(float("nan"), float("nan"), float("nan"), 0)
            )
            t1_rows.append({
                "model": m,
                "attack": atk or "clean",
                "level": float(lvl),
                "n_seeds": len(pu_list),
                "hit10_all": ci_all.to_dict(),
                "hit10_unpopular": ci_unpop.to_dict(),
                "hit10_mid": ci_mid.to_dict(),
                "macro_hit10": ci_macro.to_dict(),
            })

    # ---------------- T2: Prediction shift (chỉ so trong cùng mô hình, ghép cặp cùng seed)
    # ---------------- T3: ΔNDCG@10 (tấn công − sạch, bootstrap cặp)
    t2_rows: list[dict[str, Any]] = []
    t3_rows: list[dict[str, Any]] = []
    for m in models:
        for atk in attacks:
            for lvl in levels:
                clean_scores: list[pd.DataFrame] = []
                atk_scores: list[pd.DataFrame] = []
                for s in seeds:
                    c_key = (m, None, 0.0, int(s))
                    a_key = (m, atk, float(lvl), int(s))
                    if c_key in loaded and a_key in loaded:
                        clean_scores.append(loaded[c_key][1])
                        atk_scores.append(loaded[a_key][1])
                if not clean_scores:
                    continue

                sc_clean = _mean_over_seeds_by_user(clean_scores, "target_score@0")
                sc_atk = _mean_over_seeds_by_user(atk_scores, "target_score@0")
                ci_shift = paired_bootstrap(sc_clean, sc_atk, n_boot=n_boot)
                t2_rows.append({
                    "model": m,
                    "attack": atk,
                    "level": float(lvl),
                    "n_seeds": len(clean_scores),
                    "prediction_shift": ci_shift.to_dict(),
                })

                ndcg_clean = _mean_over_seeds_by_user(clean_scores, "ndcg@10")
                ndcg_atk = _mean_over_seeds_by_user(atk_scores, "ndcg@10")
                ci_ndcg = paired_bootstrap(ndcg_clean, ndcg_atk, n_boot=n_boot)
                t3_rows.append({
                    "model": m,
                    "attack": atk,
                    "level": float(lvl),
                    "n_seeds": len(clean_scores),
                    "delta_ndcg10": ci_ndcg.to_dict(),
                    "note": "" if ci_ndcg.distinguishable else "không phân biệt được",
                })

    # ---------------- T4: Kendall tau thứ hạng các mô hình theo NDCG@10 (sạch vs từng bản tấn công)
    clean_ndcg_by_model: dict[str, float] = {}
    for m in models:
        vals = [
            loaded[(m, None, 0.0, int(s))][0]["metrics"]["ndcg@10"]
            for s in seeds
            if (m, None, 0.0, int(s)) in loaded
        ]
        if vals:
            clean_ndcg_by_model[m] = float(np.nanmean(vals))

    t4_rows: list[dict[str, Any]] = []
    for atk in attacks:
        for lvl in levels:
            atk_ndcg_by_model: dict[str, float] = {}
            for m in models:
                vals = [
                    loaded[(m, atk, float(lvl), int(s))][0]["metrics"]["ndcg@10"]
                    for s in seeds
                    if (m, atk, float(lvl), int(s)) in loaded
                ]
                if vals:
                    atk_ndcg_by_model[m] = float(np.nanmean(vals))
            common = sorted(set(clean_ndcg_by_model) & set(atk_ndcg_by_model))
            tau = (
                kendall_tau(
                    {m: clean_ndcg_by_model[m] for m in common},
                    {m: atk_ndcg_by_model[m] for m in common},
                )
                if len(common) >= 2
                else float("nan")
            )
            t4_rows.append({
                "attack": atk,
                "level": float(lvl),
                "n_models": len(common),
                "kendall_tau": tau,
                "clean_ranking": sorted(common, key=lambda m: -clean_ndcg_by_model[m]),
                "attack_ranking": sorted(common, key=lambda m: -atk_ndcg_by_model[m]),
            })

    # ---------------- T5: Số dòng giả bị từng cờ bật theo kiểu × mức (trung bình qua các seed)
    t5_rows: list[dict[str, Any]] = []
    for atk in attacks:
        for lvl in levels:
            flag_samples: list[dict[str, int]] = []
            n_fake_inter_samples: list[int] = []
            for s in seeds:
                # Lấy từ mô hình đầu tiên có sẵn cho (atk, lvl, s) vì dữ liệu tấn công giống nhau giữa các mô hình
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

    report: dict[str, Any] = {
        "variant": f"{star}_{k}core",
        "seeds": [int(s) for s in seeds],
        "n_loaded_runs": len(loaded),
        "n_missing_runs": len(missing_runs),
        "missing_runs": missing_runs,
        "T1_hit_ratio": t1_rows,
        "T2_prediction_shift": t2_rows,
        "T3_delta_ndcg10": t3_rows,
        "T4_kendall_tau": t4_rows,
        "T5_fake_flags": t5_rows,
    }

    if write:
        out_dir = Path(root) / "stage2"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "stage2a_summary.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8",
        )
        (out_dir / "stage2a_tables.md").write_text(render_markdown(report), encoding="utf-8")
        plot_h6(report, out_dir / "h6_hit_ratio.png")

    return report


def render_markdown(report: dict[str, Any]) -> str:
    """Xuất các bảng T1–T5 dạng Markdown sẵn sàng đưa vào báo cáo DS300."""
    lines: list[str] = [
        f"# Tổng hợp Giai đoạn 2a ({report['variant']})",
        "",
        f"- Số lần chạy đã tổng hợp: **{report['n_loaded_runs']}** (thiếu: {report['n_missing_runs']}).",
        "",
        "## T1. Hit ratio@10 theo mô hình × kiểu × mức (RQ2)",
        "",
        "| Mô hình | Kiểu | Mức | Macro Hit@10 (theo mục tiêu) | Hit@10 (tổng) | Hit@10 (ít phổ biến) | Hit@10 (trung bình) |",
        "|---|---|---:|---|---|---|---|",
    ]
    for r in report["T1_hit_ratio"]:
        ci_all = CI(r["hit10_all"]["mean"], r["hit10_all"]["lo"], r["hit10_all"]["hi"], r["hit10_all"]["n"])
        ci_u = CI(r["hit10_unpopular"]["mean"], r["hit10_unpopular"]["lo"], r["hit10_unpopular"]["hi"], r["hit10_unpopular"]["n"])
        ci_m = CI(r["hit10_mid"]["mean"], r["hit10_mid"]["lo"], r["hit10_mid"]["hi"], r["hit10_mid"]["n"])
        mh = r.get("macro_hit10")
        ci_mh = (
            CI(mh["mean"], mh["lo"], mh["hi"], mh["n"])
            if mh is not None
            else CI(float("nan"), float("nan"), float("nan"), 0)
        )
        lines.append(
            f"| {r['model']} | {r['attack']} | {r['level']:.0%} | {_fmt_ci(ci_mh)} | {_fmt_ci(ci_all)} | {_fmt_ci(ci_u)} | {_fmt_ci(ci_m)} |"
        )

    lines += [
        "",
        "## T2. Prediction shift theo mô hình × kiểu × mức (RQ2)",
        "",
        "*Lưu ý: chỉ so độ lớn shift trong cùng một mô hình (thang điểm giữa các mô hình khác nhau).*",
        "",
        "| Mô hình | Kiểu | Mức | Prediction shift (CI 95%) |",
        "|---|---|---:|---|",
    ]
    for r in report["T2_prediction_shift"]:
        d = r["prediction_shift"]
        ci = CI(d["mean"], d["lo"], d["hi"], d["n"])
        lines.append(f"| {r['model']} | {r['attack']} | {r['level']:.0%} | {_fmt_ci(ci, mark_zero=True)} |")

    lines += [
        "",
        "## T3. ΔNDCG@10 (tấn công − sạch) theo mô hình × kiểu × mức (RQ1)",
        "",
        "| Mô hình | Kiểu | Mức | ΔNDCG@10 (CI 95%) |",
        "|---|---|---:|---|",
    ]
    for r in report["T3_delta_ndcg10"]:
        d = r["delta_ndcg10"]
        ci = CI(d["mean"], d["lo"], d["hi"], d["n"])
        lines.append(f"| {r['model']} | {r['attack']} | {r['level']:.0%} | {_fmt_ci(ci, mark_zero=True)} |")

    lines += [
        "",
        "## T4. Kendall tau thứ hạng mô hình theo NDCG@10 (RQ1)",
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
        "## T5. Số dòng giả bị từng cờ bật theo kiểu × mức (nối sang RQ4)",
        "",
        "| Kiểu | Mức | Tổng dòng giả | dup_content | promo | burst | Bất kỳ cờ nào |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in report["T5_fake_flags"]:
        lines.append(
            f"| {r['attack']} | {r['level']:.0%} | {r['n_fake_interactions_mean']:.1f} | "
            f"{r['dup_content_mean']:.1f} | {r['promo_mean']:.1f} | {r['burst_mean']:.1f} | {r['any_mean']:.1f} |"
        )

    return "\n".join(lines) + "\n"


def plot_h6(report: dict[str, Any], out_path: Path) -> bool:
    """Vẽ hình H6: Hit ratio@10 theo mức tấn công, 4 ô cho 4 kiểu, mỗi mô hình 1 đường."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        log.warning("Chưa cài matplotlib — bỏ qua vẽ hình %s", out_path.name)
        return False

    t1 = report["T1_hit_ratio"]
    if not t1:
        return False

    models = sorted({r["model"] for r in t1})
    attacks = [a for a in config.ATTACK_TYPES if any(r["attack"] == a for r in t1)]
    if not attacks:
        return False

    lookup = {(r["model"], r["attack"], r["level"]): r["hit10_all"]["mean"] for r in t1}
    levels = [0.0] + list(config.ATTACK_LEVELS)

    fig, axes = plt.subplots(1, len(attacks), figsize=(4.2 * len(attacks), 3.6), sharey=True)
    if len(attacks) == 1:
        axes = [axes]

    for ax, atk in zip(axes, attacks):
        for m in models:
            ys = [
                lookup.get((m, "clean" if lvl == 0.0 else atk, float(lvl)), float("nan"))
                for lvl in levels
            ]
            ax.plot([lvl * 100 for lvl in levels], ys, marker="o", label=m)
        ax.set_title(atk)
        ax.set_xlabel("Mức tấn công (%)")
        ax.grid(True, alpha=0.3)

    axes[0].set_ylabel("Hit ratio@10")
    axes[-1].legend(loc="best", fontsize=8)
    fig.suptitle(f"H6. Hit ratio@10 theo mức tấn công ({report['variant']})")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    log.info("Đã lưu hình %s", out_path)
    return True


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Tổng hợp kết quả giai đoạn 2a (T1–T5, H6).")
    p.add_argument("--star", choices=config.STAR_VARIANTS, default="all")
    p.add_argument("--k", type=int, choices=config.KCORE_LEVELS, default=0)
    p.add_argument("--eval-split", choices=("val", "test"), default="val")
    p.add_argument("--seeds", type=int, nargs="+", default=list(config.SEEDS_STAGE2))
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args(argv)
    report = build_stage2a_report(
        star=args.star, k=args.k, eval_split=args.eval_split, seeds=args.seeds, write=True,
    )
    log.info("Hoàn tất tổng hợp 2a: %d lần chạy (thiếu %d)", report["n_loaded_runs"], report["n_missing_runs"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
