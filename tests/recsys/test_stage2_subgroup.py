"""Test phân tích nhóm 1–2 tương tác (`scripts/stage2_subgroup.py`) trên dữ liệu giả."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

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
