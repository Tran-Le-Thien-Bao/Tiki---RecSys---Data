"""Unit test cho giai đoạn 2 (B6 + C1 + C2) trên dữ liệu giả — không đọc data/."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from recsys import config
from recsys.attacks import generate
from recsys.experiments import stage2
from recsys.models.base import Recommender
from recsys.models.itemknn import ItemKNN
from recsys.models.popular import Popular
from recsys.schema import INTERACTION_COLUMNS, RunConfig, validate_interactions


@pytest.fixture
def synth_split() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int]:
    """Dữ liệu giả gồm (train, eval_df, reviews, t_val) cho 120 user thật × 80 sản phẩm, không đọc data/."""
    rng = np.random.default_rng(42)
    n_users = 120
    n_items = 80
    item_ids = np.arange(1000, 1000 + n_items, dtype=np.int64)
    raw_w = 1.0 / np.power(np.arange(1, n_items + 1, dtype=np.float64), 1.1)
    probs = raw_w / raw_w.sum()

    pairs: set[tuple[int, int]] = set()
    train_rows: list[tuple[int, int, int, int, int, bool]] = []
    ts_base = 1_700_000_000

    for idx, pid in enumerate(item_ids):
        uid = int(idx % n_users)
        pairs.add((uid, int(pid)))
        train_rows.append((uid, int(pid), ts_base + int(rng.integers(0, 86_400 * 20)), 5, 1, False))

    for uid in range(n_users):
        k = int(rng.integers(2, 5))
        for pid in rng.choice(item_ids, size=k, replace=False, p=probs):
            key = (uid, int(pid))
            if key in pairs:
                continue
            pairs.add(key)
            train_rows.append((uid, int(pid), ts_base + int(rng.integers(0, 86_400 * 20)), 4, 1, False))

    train = pd.DataFrame(train_rows, columns=list(INTERACTION_COLUMNS.keys())).astype(INTERACTION_COLUMNS)
    validate_interactions(train, "synth_train")
    t_val = int(train["ts"].max()) + 1

    # Tập đánh giá: 40 user warm đầu tiên, mỗi user 2 sản phẩm chưa có trong train + 5 user cold
    eval_rows: list[tuple[int, int, int, int, int, bool]] = []
    for uid in range(40):
        seen = {p for u, p in pairs if u == uid}
        cand = [int(p) for p in item_ids if int(p) not in seen]
        for pid in rng.choice(cand, size=2, replace=False):
            eval_rows.append((uid, int(pid), t_val + 86_400, 5, 1, False))
    for uid in range(n_users, n_users + 5):
        eval_rows.append((uid, int(item_ids[0]), t_val + 86_400, 5, 1, False))

    eval_df = pd.DataFrame(eval_rows, columns=list(INTERACTION_COLUMNS.keys())).astype(INTERACTION_COLUMNS)
    validate_interactions(eval_df, "synth_eval")

    reviews = pd.DataFrame({
        "review_id": np.arange(1, len(train) + 1, dtype=np.int64),
        "user_id": train["user_id"].to_numpy(dtype=np.int64),
        "product_id": train["product_id"].to_numpy(dtype=np.int64),
        "title": [""] * len(train),
        "content": [f"Đánh giá số {i}" for i in range(len(train))],
        "created_at": train["ts"].to_numpy(dtype=np.int64),
        "had_phone": np.zeros(len(train), dtype=bool),
    })
    return train, eval_df, reviews, t_val


class _DummyTopTargetModel(Recommender):
    """Mô hình giả lập ép một sản phẩm mục tiêu lên đầu danh sách gợi ý."""

    name = "dummy"

    def __init__(self, forced_target: int) -> None:
        super().__init__()
        self.forced_target = int(forced_target)

    def _fit(self, R, train, item_features, seed) -> None:
        pass

    def _score(self, user_idx: np.ndarray, item_idx: np.ndarray) -> np.ndarray:
        scores = np.zeros((len(user_idx), len(item_idx)), dtype=np.float32)
        target_pos = self.item_index.get(self.forced_target)
        if target_pos is not None:
            mask = item_idx == target_pos
            scores[:, mask] = 100.0
        return scores


# 1. Số lượng cấu hình stage2_configs('2a'/'2b'/'2c'), mặc định val, hỗ trợ test, run_id không trùng
def test_01_stage2_configs_counts_and_unique_ids() -> None:
    seeds = (0, 1, 2)
    c2a = stage2.stage2_configs("2a", seeds=seeds)
    c2b = stage2.stage2_configs("2b", seeds=seeds)
    c2c = stage2.stage2_configs("2c", seeds=seeds)

    assert len(c2a) == 6 * 13 * len(seeds)
    assert len(c2b) == 4 * 12 * len(seeds)
    assert len(c2c) == 3 * 12 * len(seeds)

    all_ids = [c.run_id for c in c2a + c2b + c2c]
    assert len(all_ids) == len(set(all_ids))
    assert all(c.stage == "stage2" and c.eval_split == "val" for c in c2a + c2b + c2c)

    c2a_test = stage2.stage2_configs("2a", seeds=(0,), eval_split="test")
    assert all(c.eval_split == "test" for c in c2a_test)

    with pytest.raises(ValueError):
        stage2.stage2_configs("2d", seeds=seeds)
    with pytest.raises(ValueError):
        stage2.stage2_configs("2a", seeds=seeds, eval_split="invalid")


# 2. Tập user đánh giá giống hệt giữa bản sạch và bản tấn công; không có user_id < 0
def test_02_eval_users_identical_clean_vs_attack(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int],
) -> None:
    train, eval_df, reviews, t_val = synth_split
    targets = generate.select_targets(train, seed=0)
    target_set = set(targets["product_id"].tolist())

    cfg_clean = RunConfig(stage="stage2", model="popular", seed=0, eval_split="val")
    cfg_atk = RunConfig(
        stage="stage2", model="popular", seed=0, attack="random", attack_level=0.05, eval_split="val"
    )

    train_clean_fit, _, _ = stage2.build_train(cfg_clean, train, reviews, t_val=t_val, targets=targets)
    train_atk_fit, _, _ = stage2.build_train(cfg_atk, train, reviews, t_val=t_val, targets=targets)
    assert (train_atk_fit["user_id"] < 0).any()

    m_clean = Popular().fit(train_clean_fit, seed=0)
    m_atk = Popular().fit(train_atk_fit, seed=0)

    pu_clean = stage2.evaluate_stage2(m_clean, train, eval_df, target_set)
    pu_atk = stage2.evaluate_stage2(m_atk, train, eval_df, target_set)

    assert list(pu_clean["user_hash"]) == list(pu_atk["user_hash"])
    assert len(pu_clean) == 40
    assert pu_clean["is_warm"].all()
    assert all(u >= 0 for u in stage2.eval_warm_real_users(train, eval_df))


# 3. model_for dùng đúng MF_BCE_PARAMS / BPR_PARAMS / LIGHTFM_PARAMS; tce/rce ngoài mf_bce -> ValueError
def test_03_model_for_params_and_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeModel(Recommender):
        def __init__(self, **kwargs: Any) -> None:
            super().__init__()
            self.init_kwargs = kwargs

        def _fit(self, R, train, item_features, seed) -> None:
            pass

        def _score(self, user_idx, item_idx):
            return np.zeros((len(user_idx), len(item_idx)), dtype=np.float32)

    class _FakeMod:
        def __getattr__(self, name: str):
            return lambda **kwargs: _FakeModel(**kwargs)

    monkeypatch.setattr(stage2.importlib, "import_module", lambda mod_path: _FakeMod())

    m_mf = stage2.model_for(RunConfig(stage="stage2", model="mf_bce"))
    for k, v in config.MF_BCE_PARAMS.items():
        assert m_mf.init_kwargs[k] == v

    m_bpr = stage2.model_for(RunConfig(stage="stage2", model="bpr"))
    for k, v in config.BPR_PARAMS.items():
        assert m_bpr.init_kwargs[k] == v

    m_lfm = stage2.model_for(RunConfig(stage="stage2", model="lightfm"))
    for k, v in config.LIGHTFM_PARAMS.items():
        assert m_lfm.init_kwargs[k] == v

    m_tce = stage2.model_for(RunConfig(stage="stage2", model="mf_bce", mitigation="tce"))
    assert m_tce.init_kwargs["loss"] == "tce"
    assert "loss_params" in m_tce.init_kwargs

    for bad_model in ("popular", "itemknn", "als", "bpr", "lightfm"):
        with pytest.raises(ValueError):
            stage2.model_for(RunConfig(stage="stage2", model=bad_model, mitigation="tce"))
        with pytest.raises(ValueError):
            stage2.model_for(RunConfig(stage="stage2", model=bad_model, mitigation="rce"))


# 4. Cờ tính trên review gộp: observed có dup_content = True sau attach_flags
def test_04_flags_on_combined_reviews_observed_dup_content(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int],
) -> None:
    train, _, reviews, t_val = synth_split
    cfg = RunConfig(
        stage="stage2", model="popular", seed=0, attack="observed", attack_level=0.05, eval_split="val"
    )
    train_fit, sample_weight, _ = stage2.build_train(cfg, train, reviews, t_val=t_val)
    assert sample_weight is None
    fake_rows = train_fit[train_fit["user_id"] < 0]
    assert len(fake_rows) > 0
    assert fake_rows["dup_content"].sum() > 0


# 5. Biện pháp không đọc is_fake: bỏ hoặc đổi tên is_fake vẫn ra cùng sample_weight và lọc
def test_05_mitigation_ignores_is_fake(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int],
) -> None:
    train, _, reviews, t_val = synth_split
    targets = generate.select_targets(train, seed=0)
    atk = generate.generate_attack(train, targets, attack="observed", level=0.05, seed=0)
    combined_train = generate.inject(train, atk)

    no_is_fake = combined_train.drop(columns=["is_fake"])
    renamed = combined_train.rename(columns={"is_fake": "is_fake_renamed"})

    _, w_orig, _ = stage2._flag_and_mitigate(combined_train, reviews, "trust", t_val=t_val, fake_reviews=atk.reviews)
    _, w_drop, _ = stage2._flag_and_mitigate(no_is_fake, reviews, "trust", t_val=t_val, fake_reviews=atk.reviews)
    _, w_ren, _ = stage2._flag_and_mitigate(renamed, reviews, "trust", t_val=t_val, fake_reviews=atk.reviews)

    assert w_orig is not None and w_drop is not None and w_ren is not None
    np.testing.assert_array_equal(w_orig, w_drop)
    np.testing.assert_array_equal(w_orig, w_ren)

    f_orig, _, _ = stage2._flag_and_mitigate(combined_train, reviews, "filter", t_val=t_val, fake_reviews=atk.reviews)
    f_drop, _, _ = stage2._flag_and_mitigate(no_is_fake, reviews, "filter", t_val=t_val, fake_reviews=atk.reviews)
    assert len(f_orig) == len(f_drop)
    assert list(f_orig["user_id"]) == list(f_drop["user_id"])


# 6. Resume + chạy trên validation (C2) + lưu per_target_hits.parquet
def test_06_run_config_resume_and_val_split(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    train, eval_df, reviews, t_val = synth_split
    sp_dir = tmp_path / "splits" / "all_0core"
    sp_dir.mkdir(parents=True)
    train.to_parquet(sp_dir / "train.parquet", index=False)
    eval_df.to_parquet(sp_dir / "val.parquet", index=False)

    rev_path = tmp_path / "reviews_clean.parquet"
    reviews.to_parquet(rev_path, index=False)

    res_root = tmp_path / "results"
    atk_root = tmp_path / "attacks"
    prod_path = tmp_path / "products_missing.parquet"

    cfg = RunConfig(stage="stage2", model="popular", star="all", k=0, seed=0, eval_split="val")

    res1 = stage2.run_config(
        cfg,
        root=res_root,
        t_val=t_val,
        splits_dir=tmp_path / "splits",
        attacks_dir=atk_root,
        reviews_path=rev_path,
        products_path=prod_path,
    )
    assert not res1.get("skipped", False)
    assert res1["t_val"] == t_val
    run_out = res_root / "stage2" / cfg.run_id
    assert (run_out / "summary.json").exists()
    assert (run_out / "per_user.parquet").exists()
    assert (run_out / "per_target_hits.parquet").exists()

    pt_df = pd.read_parquet(run_out / "per_target_hits.parquet")
    assert len(pt_df) == config.N_TARGETS_UNPOPULAR + config.N_TARGETS_MID
    assert {"product_id", "group", "in_train_fit", "denom", "hits@10", "hit_rate@10"}.issubset(pt_df.columns)
    assert "macro_hit@10" in res1["metrics"]

    # Lần 2: nếu gọi model_for sẽ fail để chứng minh không huấn luyện lại
    monkeypatch.setattr(stage2, "model_for", lambda _: (_ for _ in ()).throw(AssertionError("Không được fit lại")))
    res2 = stage2.run_config(
        cfg,
        root=res_root,
        t_val=t_val,
        splits_dir=tmp_path / "splits",
        attacks_dir=atk_root,
        reviews_path=rev_path,
        products_path=prod_path,
    )
    assert res2.get("skipped") is True
    assert res2["run_id"] == res1["run_id"]
    assert res2["metrics"] == res1["metrics"]


# 7. hit@K = 1 khi ép một mục tiêu lên đầu danh sách (mô hình giả lập)
def test_07_hit_at_k_one_when_target_forced_top(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int],
) -> None:
    train, eval_df, _, _ = synth_split
    warm_40 = set(range(40))
    seen_by_warm40 = set(train.loc[train["user_id"].isin(warm_40), "product_id"].tolist())
    all_items = set(train["product_id"].tolist())
    unseen_candidates = sorted(all_items - seen_by_warm40)
    if not unseen_candidates:
        forced_target = 9999
        extra = pd.DataFrame(
            [(99, forced_target, int(train["ts"].min()), 5, 1, False)],
            columns=list(INTERACTION_COLUMNS.keys()),
        ).astype(INTERACTION_COLUMNS)
        train = pd.concat([train, extra], ignore_index=True)
    else:
        forced_target = int(unseen_candidates[0])

    model = _DummyTopTargetModel(forced_target=forced_target).fit(train, seed=0)
    per_user = stage2.evaluate_stage2(model, train, eval_df, targets={forced_target}, ks=(10, 20))

    assert (per_user["hit@10"] == 1.0).all()
    assert (per_user["hit@20"] == 1.0).all()
    assert (per_user["target_rank@0"] == 1.0).all()
    assert (per_user["target_score@0"] == 100.0).all()


# 8. C1: thêm review sau t_val không làm đổi cờ và trọng số train
def test_08_c1_no_future_leak_in_build_train(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int],
) -> None:
    train, _, reviews, t_val = synth_split
    # Gán một câu dài chung cho 2 review trong train (< 5 nên chưa bật dup_content)
    revs_base = reviews.copy()
    long_msg = "Đây là một câu đánh giá dài hơn hai mươi ký tự để thử nghiệm cửa sổ thời gian"
    revs_base.loc[revs_base.index[:2], "content"] = long_msg

    # Thêm 5 review TƯƠNG LAI (>= t_val) cùng câu đó -> nếu rò rỉ tương lai sẽ bật dup_content
    future_revs = pd.DataFrame({
        "review_id": np.arange(500_000, 500_005, dtype=np.int64),
        "user_id": np.arange(5000, 5005, dtype=np.int64),
        "product_id": np.full(5, int(train["product_id"].iloc[0]), dtype=np.int64),
        "title": [""] * 5,
        "content": [long_msg] * 5,
        "created_at": np.full(5, t_val + 10, dtype=np.int64),
        "had_phone": np.zeros(5, dtype=bool),
    })
    revs_with_future = pd.concat([revs_base, future_revs], ignore_index=True)

    cfg = RunConfig(stage="stage2", model="popular", seed=0, mitigation="trust", eval_split="val")
    tf1, w1, _ = stage2.build_train(cfg, train, revs_base, t_val=t_val)
    tf2, w2, _ = stage2.build_train(cfg, train, revs_with_future, t_val=t_val)

    assert w1 is not None and w2 is not None
    np.testing.assert_array_equal(w1, w2)
    pd.testing.assert_series_equal(tf1["dup_content"], tf2["dup_content"])
    assert tf2["dup_content"].sum() == 0


# 9. C2: người dùng mất hết lịch sử sau khi lọc vẫn giữ trong mẫu số & vẫn loại sản phẩm đã xem gốc
def test_09_c2_user_loses_all_history_after_filter(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int],
) -> None:
    train, eval_df, _, _ = synth_split
    # Giả lập sau khi lọc cứng, user 0 mất toàn bộ tương tác trong train_fit
    lost_user = 0
    lost_seen = set(train.loc[train["user_id"] == lost_user, "product_id"].astype(int).tolist())
    assert len(lost_seen) > 0

    train_filtered = train[train["user_id"] != lost_user].reset_index(drop=True)
    targets_df = generate.select_targets(train, seed=0)
    target_set = set(targets_df["product_id"].tolist())

    # (a) Popular (supports_cold=True): user 0 vẫn có trong per_user (mẫu số đủ 40)
    # và các sản phẩm user 0 đã xem trong train gốc KHÔNG được phép xuất hiện trong Top-K!
    pop = Popular().fit(train_filtered, seed=0)
    assert lost_user not in pop.user_index
    exclude_history = stage2._build_exclude_history(train)
    recs_pop = stage2._recommend_with_history(pop, [lost_user], k=20, exclude_history=exclude_history)
    assert lost_seen.isdisjoint(recs_pop[lost_user])

    pu_pop = stage2.evaluate_stage2(pop, train, eval_df, target_set)
    assert len(pu_pop) == 40

    # (b) ItemKNN (supports_cold=False): user 0 nhận danh sách rỗng nhưng VẪN nằm trong mẫu số (40 user)
    knn = ItemKNN().fit(train_filtered, seed=0)
    pu_knn = stage2.evaluate_stage2(knn, train, eval_df, target_set)
    assert len(pu_knn) == 40


# 10. C2: sản phẩm mục tiêu biến mất khỏi train sau lọc không gây lỗi và được lưu đúng trong per_target_hits
def test_10_c2_target_disappears_from_train_after_filter(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int],
) -> None:
    train, eval_df, _, _ = synth_split
    targets_df = generate.select_targets(train, seed=0)
    dropped_target = int(targets_df["product_id"].iloc[0])

    # Xóa sạch sản phẩm mục tiêu này khỏi train_fit (giả lập bị lọc cứng hết)
    train_filtered = train[train["product_id"] != dropped_target].reset_index(drop=True)
    pop = Popular().fit(train_filtered, seed=0)
    assert dropped_target not in pop.item_index

    eval_users = stage2.eval_warm_real_users(train, eval_df)
    exclude_history = stage2._build_exclude_history(train)
    recs = stage2._recommend_with_history(pop, eval_users, k=20, exclude_history=exclude_history)

    # evaluate_stage2 vẫn chạy sạch kể cả khi chỉ chấm trên đúng mục tiêu đã biến mất
    pu_only_dropped = stage2.evaluate_stage2(pop, train, eval_df, targets={dropped_target})
    assert len(pu_only_dropped) == len(eval_users)
    assert (pu_only_dropped["hit@10"] == 0.0).all()
    assert pu_only_dropped["target_score@0"].isna().all()
    assert pu_only_dropped["target_rank@0"].isna().all()

    # evaluate_per_target_hits ghi nhận đúng in_train_fit=False, hits@10=0, denom > 0
    pt = stage2.evaluate_per_target_hits(recs, targets_df, eval_users, exclude_history, pop.item_index)
    row_dropped = pt[pt["product_id"] == dropped_target].iloc[0]
    assert bool(row_dropped["in_train_fit"]) is False
    assert int(row_dropped["denom"]) > 0
    assert int(row_dropped["hits@10"]) == 0
    assert float(row_dropped["hit_rate@10"]) == 0.0
