"""Test cho tổng hợp giai đoạn 2a (stage2_report.py): T1–T5 và xuất JSON/Markdown (không đọc data/)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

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
    assert len(report["T3_target_groups"]) == len(models) * len(attacks) * len(levels) * 2
    assert len(report["T4_kendall_tau"]) == len(attacks) * len(levels)
    assert len(report["T5_fake_flags"]) == len(attacks) * len(levels)

    # T1 có đủ NDCG@10, Recall@10, 2 nhóm mục tiêu unpopular và mid, cùng macro_hit10 theo mục tiêu
    for row in report["T1_hit_ratio"]:
        assert row["ndcg10"]["n"] == 30
        assert row["recall10"]["n"] == 30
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
    assert "ΔMacro Hit@10" in md_text
    assert "Jaccard@10 không được tính" in md_text


def test_stage2a_alignment_nan_commit_official_and_cli_fail_closed(tmp_path: Path) -> None:
    """C1/C2: lệch tập user/target, NaN, commit unknown đều báo ValueError; official=True kỳ vọng đúng 102 lượt."""
    df_a = pd.DataFrame({"user_hash": ["a", "b"], "ndcg@10": [1.0, 0.0]})
    df_b = pd.DataFrame({"user_hash": ["b", "c"], "ndcg@10": [0.0, 1.0]})
    with pytest.raises(ValueError, match="user_hash"):
        stage2_report._mean_over_seeds_by_user([df_a, df_b], "ndcg@10")

    df_nan = pd.DataFrame({"user_hash": ["a", "b"], "ndcg@10": [1.0, float("nan")]})
    with pytest.raises(ValueError, match="NaN"):
        stage2_report._mean_over_seeds_by_user([df_nan], "ndcg@10")

    pt_c = pd.DataFrame({"product_id": [1, 2], "hit_rate@10": [0.1, 0.2]})
    pt_a = pd.DataFrame({"product_id": [1, 3], "hit_rate@10": [0.2, 0.3]})
    with pytest.raises(ValueError, match="product_id"):
        stage2_report._paired_target_diff([(0, pt_c)], [(0, pt_a)], "hit_rate@10", n_boot=20)

    pt_nan = pd.DataFrame({"product_id": [1, 2], "hit_rate@10": [0.1, float("nan")]})
    with pytest.raises(ValueError, match="NaN"):
        stage2_report._collect_target_rates([(0, pt_nan)], "hit_rate@10")

    cfg = RunConfig(stage="stage2", model="popular", seed=0, eval_split="test")
    d = tmp_path / "stage2" / cfg.run_id
    d.mkdir(parents=True)
    df_a.to_parquet(d / "per_user.parquet", index=False)
    (d / "summary.json").write_text(json.dumps({
        "run_id": cfg.run_id, "config": cfg.to_dict(), "git_commit": "unknown",
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="git_commit"):
        stage2_report._load_run(tmp_path, cfg)

    rep_off = stage2_report.build_stage2a_report(
        root=tmp_path / "empty", official=True, eval_split="test", seeds=(0, 1, 2), write=False,
    )
    assert rep_off["n_loaded_runs"] == 0
    assert rep_off["n_missing_runs"] == 102
    assert stage2_report.main(["--root", str(tmp_path / "empty"), "--official"]) == 1


def test_stage2a_v2_04_paired_prediction_shift_cross_user_and_required_target_files(tmp_path: Path) -> None:
    """V2-04: chặn lệch user giữa clean/atk, ghép cặp target_score@0 trong từng seed khi có NaN, và bắt buộc đủ tệp mục tiêu ở official."""
    df_c = pd.DataFrame({"user_hash": ["a", "b"], "score": [1.0, 2.0]})
    df_a = pd.DataFrame({"user_hash": ["b", "c"], "score": [1.0, 2.0]})
    with pytest.raises(ValueError, match="user_hash"):
        stage2_report._paired_user_mean_diff([df_c], [df_a], "score", n_boot=20, allow_nan=True)

    clean_s = [pd.DataFrame({"user_hash": ["a"], "score": [v]}) for v in (1.0, float("nan"), 3.0)]
    atk_s = [pd.DataFrame({"user_hash": ["a"], "score": [v]}) for v in (1.0, 0.0, float("nan"))]
    ci, stats = stage2_report._paired_user_mean_diff(clean_s, atk_s, "score", n_boot=30, allow_nan=True)
    assert ci.mean == pytest.approx(0.0, abs=1e-12)
    assert stats == {"n_total_pairs": 3, "n_dropped_pairs": 2, "n_valid_users": 1, "n_dropped_users": 0}

    cfg = RunConfig(stage="stage2", model="popular", seed=0, eval_split="test")
    d = tmp_path / "stage2" / cfg.run_id
    d.mkdir(parents=True)
    pd.DataFrame({"user_hash": ["a"], "ndcg@10": [0.5], "hit@10": [0.0]}).to_parquet(d / "per_user.parquet", index=False)
    (d / "summary.json").write_text(json.dumps({
        "run_id": cfg.run_id, "config": cfg.to_dict(), "git_commit": "abc1234",
    }), encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="per_user_targets.parquet"):
        stage2_report._load_run(tmp_path, cfg, require_target_files=True)

    # P2: 0/102 lượt không được ghi đè kết quả cũ
    old_dir = tmp_path / "protect_old" / "stage2"
    old_dir.mkdir(parents=True)
    old_json = old_dir / "stage2a_summary.json"
    old_md = old_dir / "stage2a_tables.md"
    old_json.write_text('{"keep": true}', encoding="utf-8")
    old_md.write_text("OLD_CONTENT", encoding="utf-8")
    assert stage2_report.main(["--root", str(tmp_path / "protect_old"), "--official"]) == 1
    assert old_json.read_text(encoding="utf-8") == '{"keep": true}'
    assert old_md.read_text(encoding="utf-8") == "OLD_CONTENT"


def test_stage2a_v5_rejects_mixed_commits_and_official_defaults_locked_commit(tmp_path: Path) -> None:
    """V5: chặn trộn nhiều git_commit dù không truyền expected_commit; --official mặc định khóa LOCKED_COMMIT."""
    c0 = RunConfig(stage="stage2", model="popular", seed=0, eval_split="test")
    c1 = RunConfig(stage="stage2", model="popular", seed=1, eval_split="test")
    for cfg, sha in ((c0, "commit_a"), (c1, "commit_b")):
        d = tmp_path / "mixed" / "stage2" / cfg.run_id
        d.mkdir(parents=True)
        pd.DataFrame({
            "user_hash": ["a"], "ndcg@10": [0.5], "recall@10": [0.5],
            "hit@10": [0.0], "target_score@0": [0.2],
        }).to_parquet(d / "per_user.parquet", index=False)
        (d / "summary.json").write_text(json.dumps({
            "run_id": cfg.run_id, "config": cfg.to_dict(), "git_commit": sha,
            "metrics": {"ndcg@10": 0.5},
        }), encoding="utf-8")
    with pytest.raises(ValueError, match="nhiều git_commit"):
        stage2_report.build_stage2a_report(
            root=tmp_path / "mixed", models=("popular",), attacks=(), levels=(),
            eval_split="test", seeds=(0, 1), expected_commit=None, write=False,
        )

    # --official mặc định kiểm LOCKED_COMMIT (từ chối commit khác dù không truyền --expected-commit)
    d_bad = tmp_path / "off_bad" / "stage2" / c0.run_id
    d_bad.mkdir(parents=True)
    pd.DataFrame({
        "user_hash": ["a"], "ndcg@10": [0.5], "recall@10": [0.5],
        "hit@10": [0.0], "target_score@0": [0.2],
    }).to_parquet(d_bad / "per_user.parquet", index=False)
    pd.DataFrame({
        "user_hash": ["a"], "hit_unpop@10": [0.0], "hit_mid@10": [0.0],
    }).to_parquet(d_bad / "per_user_targets.parquet", index=False)
    pd.DataFrame({
        "product_id": [1], "group": ["unpopular"], "denom": [1], "hits@10": [0], "hit_rate@10": [0.0],
    }).to_parquet(d_bad / "per_target_hits.parquet", index=False)
    (d_bad / "summary.json").write_text(json.dumps({
        "run_id": c0.run_id, "config": c0.to_dict(), "git_commit": "deadbeef",
        "metrics": {"ndcg@10": 0.5, "hit_unpop@10": 0.0, "hit_mid@10": 0.0},
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="Lệch git_commit"):
        stage2_report.main(["--root", str(tmp_path / "off_bad"), "--official"])
