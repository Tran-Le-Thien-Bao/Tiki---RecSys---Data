"""Phân tích hậu nghiệm cho Pilot RQ3: đo lại khi loại lịch sử train GỐC khỏi danh sách gợi ý.

`recsys/experiments/pilot.py` chỉ loại sản phẩm còn trong train SAU lọc, nên sản phẩm vừa bị lọc có thể được gợi ý
lại cho chính người đó. Script này giữ nguyên mọi thứ khác của Pilot, chạy cả hai cách loại và chỉ xuất số tổng hợp.
Không sửa `pilot_summary.json`.

Chạy:  python scripts/pilot_history_check.py   → results/pilot/pilot_history_check.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from recsys import config
from recsys.evaluation.bootstrap import bootstrap_ci, paired_bootstrap
from recsys.evaluation.metrics import evaluate, jaccard_at_k, truth_from_df
from recsys.experiments.pilot import MODELS, pair_flags
from recsys.prep.split import make_split, time_cutoffs

OUT = config.RESULTS_DIR / "pilot" / "pilot_history_check.json"


def compare(train: pd.DataFrame, val: pd.DataFrame, flagged: pd.DataFrame, models: dict, seed: int = 0) -> dict:
    """So train gốc với train đã lọc, dưới hai cách loại lịch sử. Trả số tổng hợp theo mô hình."""
    drop = (train.merge(flagged, on=["user_id", "product_id"], how="left", indicator=True)["_merge"] == "both").to_numpy()
    filtered = train[~drop].reset_index(drop=True)
    warm = set(train["user_id"].unique())
    truth = truth_from_df(val[val["user_id"].isin(warm)])
    users = sorted(truth)
    history = train[train["user_id"].isin(users)].groupby("user_id")["product_id"].apply(set).to_dict()
    out = {"n_users": len(users), "train_pairs": int(len(train)), "train_pairs_removed": int(drop.sum()), "models": {}}
    k = max(config.TOP_KS)
    for name, cls in models.items():
        base = cls().fit(train, seed=seed).recommend(users, k=k)
        model = cls().fit(filtered, seed=seed)
        a = evaluate(base, truth, warm_users=warm, ks=config.TOP_KS)["ndcg@10"].to_numpy()
        out["models"][name] = {}
        for label, kwargs in (("loai_lich_su_sau_loc", {}), ("loai_lich_su_goc", {"exclude_history": history})):
            recs = model.recommend(users, k=k, **kwargs)
            b = evaluate(recs, truth, warm_users=warm, ks=config.TOP_KS)["ndcg@10"].to_numpy()
            jac = np.array([jaccard_at_k(base[u], recs[u], config.JACCARD_K) for u in users])
            out["models"][name][label] = {
                "delta_ndcg@10": paired_bootstrap(a, b, seed=config.BOOTSTRAP_SEED).to_dict(),
                "jaccard@10": bootstrap_ci(jac, seed=config.BOOTSTRAP_SEED).to_dict(),
                "users_with_seen_item_in_top10": sum(bool(set(recs[u][:10]) & history[u]) for u in users),
            }
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Pilot RQ3: kiểm tra hậu nghiệm cách loại lịch sử")
    ap.add_argument("--k", nargs="+", type=int, default=[0, 2], choices=list(config.KCORE_LEVELS))
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    inter = pd.read_parquet(config.INTERACTIONS_PATH)
    t_val, t_test = time_cutoffs(inter)
    pf, _ = pair_flags()
    flagged = pf[pf["dup_content"] | pf["promo"]][["user_id", "product_id"]]
    report = {"loai_phan_tich": "hậu nghiệm, không thay kết quả Pilot trong pilot_summary.json",
              "eval_split": "val", "seed": 0, "t_val": int(t_val), "configs": {}}
    for k in args.k:
        s = make_split(inter, "all", k, t_val, t_test)
        report["configs"][f"all_{k}core"] = compare(s.train, s.val, flagged, MODELS)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
