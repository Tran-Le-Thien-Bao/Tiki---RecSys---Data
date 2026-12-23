"""Test cho tổng hợp giai đoạn 2a (stage2_report.py): T1–T5 và xuất JSON/Markdown (không đọc data/)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from recsys.experiments import stage2, stage2_report
from recsys.schema import INTERACTION_COLUMNS, RunConfig


def _make_synth_files(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    rng = np.random.default_rng(7)
    n_users, n_items = 100, 70
    item_ids = np.arange(1000, 1000 + n_items, dtype=np.int64)
    raw_w = 1.0 / np.power(np.arange(1, n_items + 1, dtype=np.float64), 1.1)
    probs = raw_w / raw_w.sum()

    pairs: set[tuple[int, int]] = set()
    train_rows = []
    ts0 = 1_700_000_000
    for idx, pid in enumerate(item_ids):
        uid = int(idx % n_users)
        pairs.add((uid, int(pid)))
        train_rows.append((uid, int(pid), ts0 + int(rng.integers(0, 86_400 * 10)), 5, 1, False))
    for uid in range(n_users):
        for pid in rng.choice(item_ids, size=3, replace=False, p=probs):
            if (uid, int(pid)) not in pairs:
                pairs.add((uid, int(pid)))
                train_rows.append((uid, int(pid), ts0 + int(rng.integers(0, 86_400 * 10)), 4, 1, False))

    train = pd.DataFrame(train_rows, columns=list(INTERACTION_COLUMNS.keys())).astype(INTERACTION_COLUMNS)
    test_rows = []
    for uid in range(30):
        seen = {p for u, p in pairs if u == uid}
        cand = [int(p) for p in item_ids if int(p) not in seen]
        for pid in rng.choice(cand, size=2, replace=False):
            test_rows.append((uid, int(pid), ts0 + 86_400 * 15, 5, 1, False))
    test = pd.DataFrame(test_rows, columns=list(INTERACTION_COLUMNS.keys())).astype(INTERACTION_COLUMNS)

    reviews = pd.DataFrame({
        "review_id": np.arange(1, len(train) + 1, dtype=np.int64),
        "user_id": train["user_id"].to_numpy(dtype=np.int64),
        "product_id": train["product_id"].to_numpy(dtype=np.int64),
        "title": [""] * len(train),
        "content": [f"Bình luận {i}" for i in range(len(train))],
        "created_at": train["ts"].to_numpy(dtype=np.int64),
        "had_phone": np.zeros(len(train), dtype=bool),
    })

    sp_dir = tmp_path / "splits" / "all_0core"
    sp_dir.mkdir(parents=True)
    train.to_parquet(sp_dir / "train.parquet", index=False)
    test.to_parquet(sp_dir / "test.parquet", index=False)
    rev_path = tmp_path / "reviews_clean.parquet"
    reviews.to_parquet(rev_path, index=False)
    return tmp_path / "splits", tmp_path / "attacks", rev_path, tmp_path / "results"


def test_stage2a_report_builds_t1_to_t5_and_markdown(tmp_path: Path) -> None:
    splits_dir, attacks_dir, rev_path, res_root = _make_synth_files(tmp_path)
    prod_missing = tmp_path / "products_missing.parquet"

    models = ("popular", "itemknn")
    attacks = ("random", "observed")
    levels = (0.01, 0.05)
    seeds = (0, 1)

    t_val = int(pd.read_parquet(splits_dir / "all_0core" / "train.parquet")["ts"].max()) + 1
    for m in models:
        for s in seeds:
            for atk, lvl in [(None, 0.0)] + [(a, l) for a in attacks for l in levels]:
                cfg = RunConfig(
                    stage="stage2", model=m, star="all", k=0, seed=s,
                    attack=atk, attack_level=lvl, mitigation=None, eval_split="test",
                )
                stage2.run_config(
                    cfg, root=res_root, t_val=t_val, splits_dir=splits_dir,
                    attacks_dir=attacks_dir, reviews_path=rev_path, products_path=prod_missing,
                )

    report = stage2_report.build_stage2a_report(
        root=res_root, star="all", k=0, eval_split="test", seeds=seeds, models=models,
        attacks=attacks, levels=levels, n_boot=50, write=True,
    )

    assert report["n_missing_runs"] == 0
    assert report["n_loaded_runs"] == len(models) * (1 + len(attacks) * len(levels)) * len(seeds)
    assert len(report["T1_hit_ratio"]) == len(models) * (1 + len(attacks) * len(levels))
    assert len(report["T2_prediction_shift"]) == len(models) * len(attacks) * len(levels)
    assert len(report["T3_delta_ndcg10"]) == len(models) * len(attacks) * len(levels)
    assert len(report["T4_kendall_tau"]) == len(attacks) * len(levels)
    assert len(report["T5_fake_flags"]) == len(attacks) * len(levels)

    # T1 có đủ 2 nhóm mục tiêu unpopular và mid, cùng macro_hit10 theo mục tiêu
    for row in report["T1_hit_ratio"]:
        assert row["hit10_unpopular"]["n"] == 30
        assert row["hit10_mid"]["n"] == 30
        mh = row["macro_hit10"]
        assert mh["n"] > 0
        assert 0.0 <= mh["lo"] <= mh["mean"] <= mh["hi"] <= 1.0
        # Đối chiếu trực tiếp mean của macro_hit10 với per_target_hits.parquet qua các seed
        atk_val = None if row["attack"] == "clean" else row["attack"]
        target_rates = []
        for s in seeds:
            cfg = RunConfig(
                stage="stage2", model=row["model"], star="all", k=0, seed=s,
                attack=atk_val, attack_level=row["level"], mitigation=None, eval_split="test",
            )
            pth = pd.read_parquet(res_root / "stage2" / cfg.run_id / "per_target_hits.parquet")
            target_rates.extend(pth["hit_rate@10"].to_numpy(dtype=float).tolist())
        assert mh["n"] == len(target_rates)
        assert np.isclose(mh["mean"], float(np.nanmean(target_rates)), atol=1e-12)

    # T5: observed bật dup_content nhiều hơn random
    t5_map = {(r["attack"], r["level"]): r for r in report["T5_fake_flags"]}
    assert t5_map[("observed", 0.05)]["dup_content_mean"] > 0
    assert t5_map[("random", 0.05)]["dup_content_mean"] == 0

    # File JSON và Markdown đã được ghi
    json_path = res_root / "stage2" / "stage2a_summary.json"
    md_path = res_root / "stage2" / "stage2a_tables.md"
    assert json_path.exists()
    assert md_path.exists()
    parsed = json.loads(json_path.read_text(encoding="utf-8"))
    assert parsed["variant"] == "all_0core"
    md_text = md_path.read_text(encoding="utf-8")
    for heading in ("## T1.", "## T2.", "## T3.", "## T4.", "## T5."):
        assert heading in md_text
    assert "Macro Hit@10 (theo mục tiêu)" in md_text
