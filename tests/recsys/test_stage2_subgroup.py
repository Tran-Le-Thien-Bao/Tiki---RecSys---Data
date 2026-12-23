"""Test phân tích nhóm 1–2 tương tác (`scripts/stage2_subgroup.py`) trên dữ liệu giả."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from recsys.evaluation.bootstrap import CI
from recsys.schema import RunConfig
from scripts import stage2_subgroup

NDCG = {None: [0.4, 0.2, 0.5, 0.1], "trust": [0.3, 0.2, 0.7, 0.1]}


def _write(root: Path, order: list[int] | None = None) -> None:
    for mit, vals in NDCG.items():
        for s in (0, 1):
            d = root / "stage2" / RunConfig(stage="stage2", model="mf_bce", seed=s, mitigation=mit, eval_split="test").run_id
            d.mkdir(parents=True)
            df = pd.DataFrame({"user_hash": list("abcd"), "ndcg@10": vals})
            (df.iloc[order] if order and mit else df).to_parquet(d / "per_user.parquet", index=False)


def test_cost_split_by_train_count_and_row_order(tmp_path: Path) -> None:
    """Chi phí tính tay: nhóm 1–2 = (0,1 + 0)/2; nhóm từ 3 = (−0,2 + 0)/2; thứ tự dòng không ảnh hưởng."""
    _write(tmp_path, order=[2, 0, 3, 1])
    counts = pd.Series([1, 2, 3, 9, 5], index=list("abcde"))
    rows = stage2_subgroup.subgroup_costs(tmp_path, counts, ["trust"], seeds=(0, 1), n_boot=50)
    assert [r["n_users"] for r in rows] == [2, 2]
    assert rows[0]["cost"]["mean"] == pytest.approx(0.05)
    assert rows[1]["cost"]["mean"] == pytest.approx(-0.10)
    assert rows[0]["ndcg_m0"] == pytest.approx(0.3)
    assert "0,0500" in stage2_subgroup.render(rows, "test")


def test_user_missing_from_train_raises(tmp_path: Path) -> None:
    _write(tmp_path)
    with pytest.raises(ValueError, match="không có trong train"):
        stage2_subgroup.subgroup_costs(tmp_path, pd.Series([1, 2, 3], index=list("abc")), ["trust"], seeds=(0, 1))


def test_empty_subgroup_and_nan_ci_not_distinguishable(tmp_path: Path) -> None:
    """CI NaN/rỗng trả distinguishable=False; nhóm rỗng báo n_users=0, ndcg_m0=None, exploratory=True."""
    assert CI(float("nan"), float("nan"), float("nan"), 0).distinguishable is False
    _write(tmp_path)
    counts = pd.Series([1, 1, 2, 2], index=list("abcd"))
    rows = stage2_subgroup.subgroup_costs(tmp_path, counts, ["trust"], seeds=(0, 1), n_boot=30)
    empty_row = rows[1]
    assert empty_row["group"] == "từ 3 trở lên"
    assert empty_row["n_users"] == 0
    assert empty_row["ndcg_m0"] is None
    assert empty_row["cost"]["distinguishable"] is False
    assert empty_row["exploratory"] is True
    assert empty_row["note"] == "nhóm rỗng"


def test_subgroup_rejects_nan_per_user(tmp_path: Path) -> None:
    for mit in (None, "trust"):
        d = tmp_path / "stage2" / RunConfig(stage="stage2", model="mf_bce", seed=0, mitigation=mit, eval_split="test").run_id
        d.mkdir(parents=True)
        pd.DataFrame({"user_hash": ["a", "b"], "ndcg@10": [0.5, float("nan")]}).to_parquet(d / "per_user.parquet")
    with pytest.raises(ValueError, match="NaN"):
        stage2_subgroup.subgroup_costs(tmp_path, pd.Series([1, 3], index=["a", "b"]), ["trust"], seeds=(0,))


def test_subgroup_v5_summary_validation_and_mixed_commits(tmp_path: Path) -> None:
    """V5: require_summary chặn thiếu summary.json, commit unknown, lệch eval_split và trộn commit giữa M0/biện pháp."""
    import json

    counts = pd.Series([1, 3], index=["a", "b"])
    _write(tmp_path)
    with pytest.raises(FileNotFoundError, match="summary.json"):
        stage2_subgroup.subgroup_costs(tmp_path, counts, ["trust"], seeds=(0,), require_summary=True)

    def _put_summary(mit: str | None, commit: str, split: str = "test") -> None:
        cfg = RunConfig(stage="stage2", model="mf_bce", seed=0, mitigation=mit, eval_split="test")
        d = tmp_path / "stage2" / cfg.run_id
        d.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"user_hash": ["a", "b"], "ndcg@10": [0.4, 0.2]}).to_parquet(d / "per_user.parquet", index=False)
        (d / "summary.json").write_text(json.dumps({
            "run_id": cfg.run_id, "git_commit": commit, "config": {**cfg.to_dict(), "eval_split": split},
        }), encoding="utf-8")

    # commit unknown
    _put_summary(None, "unknown")
    _put_summary("trust", "abc1234")
    with pytest.raises(ValueError, match="git_commit không hợp lệ"):
        stage2_subgroup.subgroup_costs(tmp_path, counts, ["trust"], seeds=(0,), require_summary=True)

    # lệch eval_split
    _put_summary(None, "abc1234", split="val")
    with pytest.raises(ValueError, match="eval_split"):
        stage2_subgroup.subgroup_costs(tmp_path, counts, ["trust"], seeds=(0,), require_summary=True)

    # trộn 2 commit khác nhau giữa M0 và trust
    _put_summary(None, "commit_1")
    _put_summary("trust", "commit_2")
    with pytest.raises(ValueError, match="nhiều git_commit"):
        stage2_subgroup.subgroup_costs(tmp_path, counts, ["trust"], seeds=(0,), require_summary=True)
