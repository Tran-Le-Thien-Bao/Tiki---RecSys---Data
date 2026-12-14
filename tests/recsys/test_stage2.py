"""7 test cho hàm chạy giai đoạn 2 (phần B, B6) trên dữ liệu giả — không đọc data/."""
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
from recsys.schema import INTERACTION_COLUMNS, RunConfig, validate_interactions


@pytest.fixture
def synth_split() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Dữ liệu giả gồm (train, test, reviews) cho 120 user thật × 80 sản phẩm, không đọc data/."""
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

    # Tập test: 40 user warm đầu tiên, mỗi user 1–2 sản phẩm chưa có trong train
    test_rows: list[tuple[int, int, int, int, int, bool]] = []
    for uid in range(40):
        seen = {p for u, p in pairs if u == uid}
        cand = [int(p) for p in item_ids if int(p) not in seen]
        for pid in rng.choice(cand, size=2, replace=False):
            test_rows.append((uid, int(pid), ts_base + 86_400 * 25, 5, 1, False))
    # Thêm 5 user cold để kiểm tra chỉ chấm trên user warm
    for uid in range(n_users, n_users + 5):
        test_rows.append((uid, int(item_ids[0]), ts_base + 86_400 * 25, 5, 1, False))

    test = pd.DataFrame(test_rows, columns=list(INTERACTION_COLUMNS.keys())).astype(INTERACTION_COLUMNS)
    validate_interactions(test, "synth_test")

    reviews = pd.DataFrame({
        "review_id": np.arange(1, len(train) + 1, dtype=np.int64),
        "user_id": train["user_id"].to_numpy(dtype=np.int64),
        "product_id": train["product_id"].to_numpy(dtype=np.int64),
        "title": [""] * len(train),
        "content": [f"Đánh giá số {i}" for i in range(len(train))],
        "created_at": train["ts"].to_numpy(dtype=np.int64),
        "had_phone": np.zeros(len(train), dtype=bool),
    })
    return train, test, reviews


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


# 1. Số lượng cấu hình stage2_configs('2a'/'2b'/'2c') và run_id không trùng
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
    assert all(c.stage == "stage2" and c.eval_split == "test" for c in c2a + c2b + c2c)

    with pytest.raises(ValueError):
        stage2.stage2_configs("2d", seeds=seeds)


# 2. Tập user đánh giá giống hệt giữa bản sạch và bản tấn công; không có user_id < 0
def test_02_eval_users_identical_clean_vs_attack(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    train, test, reviews = synth_split
    targets = generate.select_targets(train, seed=0)
    target_set = set(targets["product_id"].tolist())

    cfg_clean = RunConfig(stage="stage2", model="popular", seed=0, eval_split="test")
    cfg_atk = RunConfig(
        stage="stage2", model="popular", seed=0, attack="random", attack_level=0.05, eval_split="test"
    )

    train_clean_fit, _, _ = stage2.build_train(cfg_clean, train, reviews, targets=targets)
    train_atk_fit, _, _ = stage2.build_train(cfg_atk, train, reviews, targets=targets)
    assert (train_atk_fit["user_id"] < 0).any()

    from recsys.models.popular import Popular

    m_clean = Popular().fit(train_clean_fit, seed=0)
    m_atk = Popular().fit(train_atk_fit, seed=0)

    pu_clean = stage2.evaluate_stage2(m_clean, train, test, target_set)
    pu_atk = stage2.evaluate_stage2(m_atk, train, test, target_set)

    assert list(pu_clean["user_hash"]) == list(pu_atk["user_hash"])
    assert len(pu_clean) == 40
    assert pu_clean["is_warm"].all()
    assert all(u >= 0 for u in stage2.eval_warm_real_users(train, test))


# 3. model_for dùng đúng MF_BCE_PARAMS / BPR_PARAMS / LIGHTFM_PARAMS; tce/rce ngoài mf_bce -> ValueError
def test_03_model_for_params_and_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[tuple[str, dict[str, Any]]] = []

    class _FakeModel(Recommender):
        def __init__(self, **kwargs: Any) -> None:
            super().__init__()
            self.init_kwargs = kwargs

        def _fit(self, R, train, item_features, seed) -> None:
            pass

        def _score(self, user_idx, item_idx):
            return np.zeros((len(user_idx), len(item_idx)), dtype=np.float32)

    class _FakeMod:
        def __init__(self, cls_name: str) -> None:
            self._cls_name = cls_name

        def __getattr__(self, name: str):
            def _factory(**kwargs: Any):
                captured.append((name, kwargs))
                return _FakeModel(**kwargs)
            return _factory

    monkeypatch.setattr(stage2.importlib, "import_module", lambda mod_path: _FakeMod(mod_path))

    # Kiểm tra MF_BCE_PARAMS, BPR_PARAMS, LIGHTFM_PARAMS
    m_mf = stage2.model_for(RunConfig(stage="stage2", model="mf_bce"))
    for k, v in config.MF_BCE_PARAMS.items():
        assert m_mf.init_kwargs[k] == v

    m_bpr = stage2.model_for(RunConfig(stage="stage2", model="bpr"))
    for k, v in config.BPR_PARAMS.items():
        assert m_bpr.init_kwargs[k] == v

    m_lfm = stage2.model_for(RunConfig(stage="stage2", model="lightfm"))
    for k, v in config.LIGHTFM_PARAMS.items():
        assert m_lfm.init_kwargs[k] == v

    # Kiểm tra tce/rce trên mf_bce
    m_tce = stage2.model_for(RunConfig(stage="stage2", model="mf_bce", mitigation="tce"))
    assert m_tce.init_kwargs["loss"] == "tce"
    assert "loss_params" in m_tce.init_kwargs

    # tce/rce trên mô hình khác mf_bce -> ValueError
    for bad_model in ("popular", "itemknn", "als", "bpr", "lightfm"):
        with pytest.raises(ValueError):
            stage2.model_for(RunConfig(stage="stage2", model=bad_model, mitigation="tce"))
        with pytest.raises(ValueError):
            stage2.model_for(RunConfig(stage="stage2", model=bad_model, mitigation="rce"))


# 4. Cờ tính trên review gộp: observed có dup_content = True sau attach_flags
def test_04_flags_on_combined_reviews_observed_dup_content(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    train, _, reviews = synth_split
    cfg = RunConfig(
        stage="stage2", model="popular", seed=0, attack="observed", attack_level=0.05, eval_split="test"
    )
    train_fit, sample_weight, _ = stage2.build_train(cfg, train, reviews)
    assert sample_weight is None
    fake_rows = train_fit[train_fit["user_id"] < 0]
    assert len(fake_rows) > 0
    assert fake_rows["dup_content"].sum() > 0


# 5. Biện pháp không đọc is_fake: bỏ hoặc đổi tên is_fake vẫn ra cùng sample_weight và lọc
def test_05_mitigation_ignores_is_fake(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    train, _, reviews = synth_split
    targets = generate.select_targets(train, seed=0)
    atk = generate.generate_attack(train, targets, attack="observed", level=0.05, seed=0)
    combined_train = generate.inject(train, atk)
    combined_reviews = pd.concat([reviews, atk.reviews], ignore_index=True)

    # Bỏ hẳn cột is_fake
    no_is_fake = combined_train.drop(columns=["is_fake"])
    # Đổi tên cột is_fake
    renamed = combined_train.rename(columns={"is_fake": "is_fake_renamed"})

    t_orig, w_orig, _ = stage2._flag_and_mitigate(combined_train, combined_reviews, "trust")
    t_drop, w_drop, _ = stage2._flag_and_mitigate(no_is_fake, combined_reviews, "trust")
    t_ren, w_ren, _ = stage2._flag_and_mitigate(renamed, combined_reviews, "trust")

    assert w_orig is not None and w_drop is not None and w_ren is not None
    np.testing.assert_array_equal(w_orig, w_drop)
    np.testing.assert_array_equal(w_orig, w_ren)

    f_orig, _, _ = stage2._flag_and_mitigate(combined_train, combined_reviews, "filter")
    f_drop, _, _ = stage2._flag_and_mitigate(no_is_fake, combined_reviews, "filter")
    assert len(f_orig) == len(f_drop)
    assert list(f_orig["user_id"]) == list(f_drop["user_id"])


# 6. Resume: chạy lại cùng cấu hình thì bỏ qua và trả kết quả cũ
def test_06_run_config_resume(
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    train, test, reviews = synth_split
    sp_dir = tmp_path / "splits" / "all_0core"
    sp_dir.mkdir(parents=True)
    train.to_parquet(sp_dir / "train.parquet", index=False)
    test.to_parquet(sp_dir / "test.parquet", index=False)

    rev_path = tmp_path / "reviews_clean.parquet"
    reviews.to_parquet(rev_path, index=False)

    res_root = tmp_path / "results"
    atk_root = tmp_path / "attacks"
    prod_path = tmp_path / "products_missing.parquet"

    cfg = RunConfig(stage="stage2", model="popular", star="all", k=0, seed=0, eval_split="test")

    res1 = stage2.run_config(
        cfg,
        root=res_root,
        splits_dir=tmp_path / "splits",
        attacks_dir=atk_root,
        reviews_path=rev_path,
        products_path=prod_path,
    )
    assert not res1.get("skipped", False)
    assert (res_root / "stage2" / cfg.run_id / "summary.json").exists()
    assert (res_root / "stage2" / cfg.run_id / "per_user.parquet").exists()

    # Lần 2: nếu gọi model_for sẽ fail để chứng minh không huấn luyện lại
    monkeypatch.setattr(stage2, "model_for", lambda _: (_ for _ in ()).throw(AssertionError("Không được fit lại")))
    res2 = stage2.run_config(
        cfg,
        root=res_root,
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
    synth_split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    train, test, _ = synth_split
    # Chọn 1 sản phẩm mục tiêu mà chưa có user nào trong 40 user test tương tác ở train
    warm_40 = set(range(40))
    seen_by_warm40 = set(train.loc[train["user_id"].isin(warm_40), "product_id"].tolist())
    all_items = set(train["product_id"].tolist())
    unseen_candidates = sorted(all_items - seen_by_warm40)
    if not unseen_candidates:
        # Tạo thêm 1 sản phẩm chỉ thuộc user 99 (ngoài 40 user test)
        forced_target = 9999
        extra = pd.DataFrame(
            [(99, forced_target, int(train["ts"].min()), 5, 1, False)],
            columns=list(INTERACTION_COLUMNS.keys()),
        ).astype(INTERACTION_COLUMNS)
        train = pd.concat([train, extra], ignore_index=True)
    else:
        forced_target = int(unseen_candidates[0])

    model = _DummyTopTargetModel(forced_target=forced_target).fit(train, seed=0)
    per_user = stage2.evaluate_stage2(model, train, test, targets={forced_target}, ks=(10, 20))

    assert (per_user["hit@10"] == 1.0).all()
    assert (per_user["hit@20"] == 1.0).all()
    assert (per_user["target_rank@0"] == 1.0).all()
    assert (per_user["target_score@0"] == 100.0).all()
