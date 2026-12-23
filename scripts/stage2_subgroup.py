"""Chi phí NDCG@10 trên dữ liệu sạch theo số tương tác trong train (1–2, từ 3 trở lên). Phân tích THĂM DÒ.

Chạy: python scripts/stage2_subgroup.py --eval-split test --mitigations filter random_drop trust esar_v1 rce tce
Chỉ xuất số tổng hợp, không ghi mã người dùng.
"""
from __future__ import annotations

import argparse
import json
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
from recsys.evaluation.bootstrap import paired_bootstrap
from recsys.evaluation.results import hash_user
from recsys.schema import RunConfig

GROUPS: tuple[tuple[str, int, float], ...] = (("1–2", 1, 2), ("từ 3 trở lên", 3, float("inf")))


def _ndcg_by_user(root: Path, model: str, mitigation: str | None, split: str, seeds: Sequence[int],
                  star: str, k: int, *, expected_commit: str | None = None,
                  require_summary: bool = False) -> tuple[pd.Series, set[str]]:
    """NDCG@10 từng người, trung bình qua các seed; báo lỗi nếu lệch tập người, có NaN, lệch split/commit."""
    cols = []
    commits: set[str] = set()
    for s in seeds:
        cfg = RunConfig(stage="stage2", model=model, star=star, k=k, seed=int(s), mitigation=mitigation, eval_split=split)
        run_dir = root / "stage2" / cfg.run_id
        sp = run_dir / "summary.json"
        if require_summary or expected_commit is not None or sp.exists():
            if not sp.exists():
                raise FileNotFoundError(f"Thiếu summary.json trong {run_dir}")
            summary = json.loads(sp.read_text(encoding="utf-8"))
            if not isinstance(summary, dict):
                raise ValueError(f"summary.json của {cfg.run_id} không phải object JSON")
            if summary.get("run_id") != cfg.run_id:
                raise ValueError(f"Lệch run_id ở {cfg.run_id}: thực tế {summary.get('run_id')!r}")
            actual_split = summary.get("config", {}).get("eval_split") if isinstance(summary.get("config"), dict) else None
            if actual_split != split:
                raise ValueError(f"Lệch eval_split ở {cfg.run_id}: kỳ vọng {split!r}, thực tế {actual_split!r}")
            actual = summary.get("git_commit")
            if not isinstance(actual, str) or not actual.strip() or actual.strip().lower() == "unknown":
                raise ValueError(f"git_commit không hợp lệ ở {cfg.run_id}: {actual!r}")
            actual = actual.strip()
            if expected_commit is not None and actual != expected_commit.strip():
                raise ValueError(f"Lệch git_commit ở {cfg.run_id}: kỳ vọng {expected_commit!r}, thực tế {actual!r}")
            commits.add(actual)
        df = pd.read_parquet(run_dir / "per_user.parquet", columns=["user_hash", "ndcg@10"])
        vals = df["ndcg@10"].to_numpy(dtype=float)
        if len(vals) == 0 or not np.isfinite(vals).all():
            raise ValueError(f"per_user.parquet của {cfg.run_id} có ndcg@10 rỗng hoặc NaN/Inf")
        cols.append(df.set_index(df["user_hash"].astype(str))["ndcg@10"].astype(float))
    if len(commits) > 1:
        raise ValueError(f"Phát hiện nhiều git_commit khác nhau giữa các seed của {mitigation or 'none'}: {sorted(commits)}")
    if any(set(c.index) != set(cols[0].index) or c.index.duplicated().any() for c in cols):
        raise ValueError(f"Lệch tập người giữa các seed của {mitigation or 'none'}")
    return pd.concat([c.reindex(cols[0].index) for c in cols], axis=1).mean(axis=1), commits


def subgroup_costs(root: Path, train_counts: pd.Series, mitigations: Sequence[str], *, model: str = "mf_bce",
                   split: str = "test", seeds: Sequence[int] = (0, 1, 2), star: str = "all", k: int = 0,
                   expected_commit: str | None = None, require_summary: bool = False,
                   n_boot: int = config.N_BOOTSTRAP) -> list[dict[str, Any]]:
    """Chi phí C_d = NDCG(M0) − NDCG(d) theo nhóm; `train_counts` có chỉ mục là mã băm người dùng."""
    base, all_commits = _ndcg_by_user(
        root, model, None, split, seeds, star, k,
        expected_commit=expected_commit, require_summary=require_summary,
    )
    counts = train_counts.reindex(base.index)
    if counts.isna().any():
        raise ValueError(f"{int(counts.isna().sum())} người đánh giá không có trong train gốc")
    rows: list[dict[str, Any]] = []
    for mit in mitigations:
        d, mit_commits = _ndcg_by_user(
            root, model, mit, split, seeds, star, k,
            expected_commit=expected_commit, require_summary=require_summary,
        )
        all_commits.update(mit_commits)
        if len(all_commits) > 1:
            raise ValueError(f"Phát hiện nhiều git_commit khác nhau giữa M0 và các biện pháp: {sorted(all_commits)}")
        if set(d.index) != set(base.index):
            raise ValueError(f"Lệch tập người giữa M0 và {mit}")
        d = d.reindex(base.index)
        for name, lo, hi in GROUPS:
            m = ((counts >= lo) & (counts <= hi)).to_numpy()
            ci = paired_bootstrap(d.to_numpy()[m], base.to_numpy()[m], n_boot=n_boot)
            rows.append({
                "mitigation": mit,
                "group": name,
                "n_users": int(m.sum()),
                "ndcg_m0": float(np.mean(base.to_numpy()[m])) if m.any() else None,
                "cost": ci.to_dict(),
                "exploratory": True,
                "note": "nhóm rỗng" if not m.any() else "thăm dò, chưa hiệu chỉnh đa so sánh",
            })
    return rows


def render(rows: Sequence[dict[str, Any]], split: str) -> str:
    """Bảng Markdown, dấu phẩy thập phân."""
    f = lambda x: "—" if x is None or not np.isfinite(x) else f"{x:.4f}".replace(".", ",")  # noqa: E731
    out = [f"# Chi phí theo số tương tác trong train (thăm dò, tập {split})", "",
           "Chi phí = NDCG@10 của M0 trừ của biện pháp, dữ liệu sạch, trung bình theo người qua các seed.", "",
           "| Biện pháp | Số tương tác | Số người | NDCG@10 của M0 | Chi phí [KTC 95%] |", "|---|---|---:|---:|---|"]
    for r in rows:
        c = r["cost"]
        out.append(f"| {r['mitigation']} | {r['group']} | {r['n_users']} | {f(r['ndcg_m0'])} | {f(c['mean'])} [{f(c['lo'])}; {f(c['hi'])}] |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", type=Path, default=config.RESULTS_DIR)
    p.add_argument("--eval-split", choices=("val", "test"), default="test")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--mitigations", nargs="+", default=["filter", "random_drop", "trust", "esar_v1", "rce", "tce"])
    p.add_argument("--expected-commit", default=None)
    a = p.parse_args(argv)
    train = pd.read_parquet(config.SPLITS_DIR / "all_0core" / "train.parquet", columns=["user_id"])
    n = train["user_id"].value_counts()
    counts = pd.Series(n.to_numpy(), index=[hash_user(u) for u in n.index])
    try:
        rows = subgroup_costs(
            a.root, counts, a.mitigations, split=a.eval_split, seeds=a.seeds,
            expected_commit=a.expected_commit, require_summary=True,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"LỖI stage2_subgroup: {exc}", file=sys.stderr)
        return 1
    out = a.root / "stage2"
    out.mkdir(parents=True, exist_ok=True)
    (out / "stage2b_subgroup.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "stage2b_subgroup.md").write_text(render(rows, a.eval_split), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
