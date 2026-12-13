"""Test tổng hợp giai đoạn 1 trên dữ liệu giả trong tmp_path."""
from __future__ import annotations

import json

import pandas as pd
import pytest

from recsys.experiments.stage1 import choose_variant, load_runs, variant_table


def make_run(root, model, star, k, seed, scores: dict[str, float]) -> None:
    """Một thư mục kết quả giả; thứ tự dòng theo đúng thứ tự khóa của scores."""
    d = root / f"{model}__{star}_{k}core__s{seed}__val"
    d.mkdir(parents=True)
    pu = pd.DataFrame({"user_hash": list(scores), "is_warm": True, "n_truth": 1,
                       "ndcg@10": list(scores.values())})
    pu.to_parquet(d / "per_user.parquet", index=False)
    summary = {"config": {"model": model, "star": star, "k": k, "seed": seed, "eval_split": "val",
                          "attack": None, "mitigation": None},
               "n_users": len(pu), "mean": {"ndcg@10": float(pu["ndcg@10"].mean())}}
    (d / "summary.json").write_text(json.dumps(summary), encoding="utf-8")


def table_of(rel: dict[tuple[str, int], float], models=("popular", "itemknn", "als")) -> pd.DataFrame:
    return pd.DataFrame([{"star": s, "k": k, "model": m, "rel_halfwidth": v}
                         for (s, k), v in rel.items() for m in models])


def test_load_runs_doc_du_cot(tmp_path):
    make_run(tmp_path, "als", "pos45", 3, 2, {"a": 0.2, "b": 0.4})
    runs = load_runs(tmp_path)
    row = runs.iloc[0]
    assert (row["model"], row["star"], row["k"], row["seed"], row["n_users"]) == ("als", "pos45", 3, 2, 2)
    assert row["ndcg@10"] == pytest.approx(0.3)


def test_gop_seed_theo_user_hash(tmp_path):
    # a = (0,9 + 0,9 + 0,9)/3 = 0,9; b = (0 + 0,3 + 0,6)/3 = 0,3 — thứ tự dòng khác nhau giữa các seed
    make_run(tmp_path, "als", "all", 2, 0, {"a": 0.9, "b": 0.0})
    make_run(tmp_path, "als", "all", 2, 1, {"b": 0.3, "a": 0.9})
    make_run(tmp_path, "als", "all", 2, 2, {"b": 0.6, "a": 0.9})
    row = variant_table(load_runs(tmp_path), tmp_path).iloc[0]
    assert row["n_users"] == 2
    assert row["ndcg10"] == pytest.approx(0.6)
    # CI của vectơ [0,9; 0,3]: hai đầu là giá trị từng user
    assert (row["ci_lo"], row["ci_hi"]) == (pytest.approx(0.3), pytest.approx(0.9))


def test_rel_halfwidth(tmp_path):
    make_run(tmp_path, "als", "all", 2, 0, {f"u{i}": (i % 5) / 5 for i in range(50)})
    row = variant_table(load_runs(tmp_path), tmp_path).iloc[0]
    assert row["rel_halfwidth"] == pytest.approx((row["ci_hi"] - row["ci_lo"]) / 2 / row["ndcg10"])


def test_loai_ban_it_user_test():
    table = table_of({("all", 5): 0.01, ("all", 2): 0.50})
    out = choose_variant(table, {"all_5core": 338, "all_2core": 1700}, min_test_warm=500)
    assert out["chosen"] == "all_2core"
    assert out["excluded"] == ["all_5core"]


def test_chon_diem_nho_nhat():
    table = table_of({("all", 0): 0.30, ("all", 2): 0.20, ("all", 3): 0.40})
    # một mô hình lệch không kéo được trung vị
    table.loc[(table["k"] == 2) & (table["model"] == "popular"), "rel_halfwidth"] = 5.0
    out = choose_variant(table, {"all_0core": 3000, "all_2core": 1700, "all_3core": 900})
    assert out["chosen"] == "all_2core"
    assert out["scores"]["all_2core"] == pytest.approx(0.20)


def test_ngang_diem_chon_nhieu_user():
    test_warm = {"all_2core": 1700, "all_0core": 3000}
    close = table_of({("all", 2): 0.200, ("all", 0): 0.210})   # chênh 5%
    far = table_of({("all", 2): 0.200, ("all", 0): 0.230})     # chênh 15%
    assert choose_variant(close, test_warm, tie_tol=0.10)["chosen"] == "all_0core"
    assert choose_variant(far, test_warm, tie_tol=0.10)["chosen"] == "all_2core"


def test_tam_thoi_khi_thieu_mo_hinh():
    test_warm = {"all_2core": 1700}
    three = table_of({("all", 2): 0.2})
    six = table_of({("all", 2): 0.2}, models=("popular", "itemknn", "als", "bpr", "mf_bce", "lightfm"))
    assert choose_variant(three, test_warm, n_models_required=6)["tam_thoi"] is True
    assert choose_variant(six, test_warm, n_models_required=6)["tam_thoi"] is False
