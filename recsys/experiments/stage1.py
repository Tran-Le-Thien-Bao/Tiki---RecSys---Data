"""Giai đoạn 1 (docs/DO_AN.md mục 4.6): tổng hợp các lần chạy trong results/stage1 và chọn bản dữ liệu.

Quy tắc chọn (mục 5.3 file giao việc B3, chốt trước khi xem kết quả):
1. Loại bản có số user warm ở test < STAGE1_MIN_TEST_WARM.
2. Điểm của bản = trung vị qua các mô hình của nửa độ rộng CI 95% NDCG@10 chia cho NDCG@10.
3. Chọn điểm nhỏ nhất.
4. Nếu bản thứ hai chênh dưới STAGE1_TIE_TOL so với bản thứ nhất: trong hai bản chọn bản nhiều user warm ở test hơn.
5. Chưa đủ mô hình thì kết quả là tạm thời.

Chỉ đọc kết quả trên validation. Chạy:  python -m recsys.experiments.stage1
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from recsys import config
from recsys.evaluation.bootstrap import bootstrap_ci

log = logging.getLogger(__name__)
METRIC = "ndcg@10"
SUMMARY_NAME = "stage1_summary.json"


def variant_name(star: str, k: int) -> str:
    return f"{star}_{k}core"


def load_runs(root: Path = config.RESULTS_DIR / "stage1") -> pd.DataFrame:
    """Đọc mọi summary.json → bảng: run_id, model, star, k, seed, n_users, ndcg@10 (trung bình)."""
    rows = []
    for path in sorted(Path(root).glob("*/summary.json")):
        s = json.loads(path.read_text(encoding="utf-8"))
        cfg = s["config"]
        if cfg.get("eval_split") != "val" or cfg.get("attack") or cfg.get("mitigation"):
            raise ValueError(f"{path.parent.name}: giai đoạn 1 chỉ nhận lần chạy trên val, không tấn công, không biện pháp")
        rows.append({"run_id": path.parent.name, "model": cfg["model"], "star": cfg["star"], "k": int(cfg["k"]),
                     "seed": int(cfg["seed"]), "n_users": int(s["n_users"]), METRIC: float(s["mean"][METRIC])})
    if not rows:
        raise FileNotFoundError(f"không thấy summary.json nào trong {root}")
    return pd.DataFrame(rows)


def variant_table(runs: pd.DataFrame, root: Path = config.RESULTS_DIR / "stage1") -> pd.DataFrame:
    """Mỗi (star, k, model) một dòng: n_users, ndcg10, ci_lo, ci_hi, rel_halfwidth, seed_std.

    Gộp seed: ghép per_user theo user_hash, lấy trung bình NDCG@10 của mỗi user qua các seed,
    rồi bootstrap trên vectơ đó. Chỉ tính user warm.
    """
    rows = []
    for (star, k, model), group in runs.groupby(["star", "k", "model"], sort=True):
        per_seed = []
        for r in group.sort_values("seed").itertuples():
            pu = pd.read_parquet(Path(root) / r.run_id / "per_user.parquet",
                                 columns=["user_hash", "is_warm", METRIC])
            pu = pu[pu["is_warm"].astype(bool)]
            per_seed.append(pu.set_index("user_hash")[METRIC].rename(r.seed))
        users = set(per_seed[0].index)
        if any(len(s) != len(users) or set(s.index) != users for s in per_seed):
            raise ValueError(f"{star}_{k}core/{model}: các seed không chấm cùng một tập user")
        wide = pd.concat(per_seed, axis=1).sort_index()   # sắp theo user_hash để bootstrap lặp lại được
        ci = bootstrap_ci(wide.mean(axis=1).to_numpy())
        rel = (ci.hi - ci.lo) / 2 / ci.mean if ci.mean > 0 else math.inf
        rows.append({"star": star, "k": int(k), "model": model, "n_users": ci.n, "n_seeds": len(per_seed),
                     "ndcg10": ci.mean, "ci_lo": ci.lo, "ci_hi": ci.hi, "rel_halfwidth": rel,
                     "seed_std": float(np.std(wide.mean(axis=0).to_numpy(), ddof=1)) if len(per_seed) > 1 else 0.0})
    return pd.DataFrame(rows)


def choose_variant(table: pd.DataFrame, test_warm: dict[str, int],
                   min_test_warm: int = config.STAGE1_MIN_TEST_WARM,
                   tie_tol: float = config.STAGE1_TIE_TOL,
                   n_models_required: int = len(config.MODELS)) -> dict:
    """Áp quy tắc mục 5.3. Trả về bản được chọn, điểm từng bản, lý do và cờ "tam_thoi"."""
    scores: dict[str, float] = {}
    model_sets: dict[str, frozenset[str]] = {}
    excluded: list[str] = []
    for (star, k), group in table.groupby(["star", "k"], sort=True):
        name = variant_name(star, k)
        if test_warm[name] < min_test_warm:
            excluded.append(name)
            continue
        scores[name] = float(group["rel_halfwidth"].median())
        model_sets[name] = frozenset(group["model"])
    if not scores:
        raise ValueError(f"không bản nào có từ {min_test_warm} user warm ở test")
    if len(set(model_sets.values())) > 1:
        raise ValueError("các bản không có cùng tập mô hình nên không so được: chạy nốt các cấu hình còn thiếu")

    ranked = sorted(scores, key=lambda n: (scores[n], -test_warm[n]))
    chosen = ranked[0]
    reason = f"điểm nhỏ nhất ({scores[chosen]:.4f})"
    if len(ranked) > 1:
        first, second = ranked[0], ranked[1]
        if scores[second] - scores[first] < tie_tol * scores[first]:
            chosen = max((first, second), key=lambda n: test_warm[n])
            reason = (f"{first} ({scores[first]:.4f}) và {second} ({scores[second]:.4f}) chênh dưới "
                      f"{tie_tol:.0%}; chọn bản nhiều user warm ở test hơn ({test_warm[chosen]})")
    n_models = len(next(iter(model_sets.values())))
    return {"chosen": chosen, "reason": reason, "scores": scores, "excluded": excluded,
            "test_warm": {n: int(test_warm[n]) for n in sorted(set(scores) | set(excluded))},
            "n_models": n_models, "tam_thoi": n_models < n_models_required}


def _finite(x: float) -> float | None:
    return float(x) if math.isfinite(x) else None   # JSON không có Infinity


def _markdown(table: pd.DataFrame, result: dict) -> str:
    lines = ["| Bản | Mô hình | User warm (val) | NDCG@10 | CI 95% | rel_halfwidth | seed_std |",
             "|---|---|---|---|---|---|---|"]
    for r in table.itertuples():
        lines.append(f"| {variant_name(r.star, r.k)} | {r.model} | {r.n_users} | {r.ndcg10:.4f} | "
                     f"{r.ci_lo:.4f} – {r.ci_hi:.4f} | {r.rel_halfwidth:.4f} | {r.seed_std:.5f} |")
    lines += ["", "| Bản | Điểm (trung vị rel_halfwidth) | User warm (test) |", "|---|---|---|"]
    for name in sorted(result["scores"], key=result["scores"].get):
        lines.append(f"| {name} | {result['scores'][name]:.4f} | {result['test_warm'][name]} |")
    lines += ["", f"Loại (dưới ngưỡng user warm ở test): {', '.join(result['excluded']) or 'không có'}",
              f"Chọn: {result['chosen']}{' (TẠM)' if result['tam_thoi'] else ''} — {result['reason']}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="Tổng hợp giai đoạn 1").parse_args(argv)
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    root = config.RESULTS_DIR / "stage1"
    runs = load_runs(root)
    expected = {(star, k) for star in config.STAR_VARIANTS for k in config.KCORE_LEVELS}
    missing = expected - set(zip(runs["star"], runs["k"]))
    if missing:
        raise ValueError(f"thiếu kết quả của bản: {sorted(variant_name(*m) for m in missing)}")
    for (star, k, model), group in runs.groupby(["star", "k", "model"]):
        if sorted(group["seed"]) != sorted(config.SEEDS_STAGE1):
            raise ValueError(f"{variant_name(star, k)}/{model}: seed {sorted(group['seed'])}, "
                             f"cần {list(config.SEEDS_STAGE1)}")

    table = variant_table(runs, root)
    splits = json.loads(config.PREP_SUMMARY_PATH.read_text(encoding="utf-8"))["splits"]
    test_warm = {name: v["test"]["n_warm_users"] for name, v in splits.items()}
    result = choose_variant(table, test_warm)

    report = {
        "eval_split": "val",
        "rule": {"min_test_warm": config.STAGE1_MIN_TEST_WARM, "tie_tol": config.STAGE1_TIE_TOL},
        "n_runs": int(len(runs)),
        **result,
        "scores": {n: _finite(v) for n, v in result["scores"].items()},
        "table": [{**row, "rel_halfwidth": _finite(row["rel_halfwidth"])} for row in table.to_dict("records")],
    }
    out = root / SUMMARY_NAME
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(_markdown(table, result))
    log.info("Đã ghi %s", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
