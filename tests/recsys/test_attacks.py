"""12 test cho sinh dữ liệu tấn công (phần A, B4) trên dữ liệu giả — không đọc data/."""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from recsys import config
from recsys.attacks import generate
from recsys.mitigation.flags import flag_reviews, normalize_text
from recsys.schema import INTERACTION_COLUMNS, validate_interactions


@pytest.fixture
def synth_train() -> pd.DataFrame:
    """300 user thật × 80 sản phẩm, phân bố độ phổ biến lệch (Zipf), không đọc data/."""
    rng = np.random.default_rng(0)
    n_users = 300
    n_items = 80
    item_ids = np.arange(1000, 1000 + n_items, dtype=np.int64)
    # Độ phổ biến giảm dần rõ rệt để tách top / mid / unpopular
    raw_w = 1.0 / np.power(np.arange(1, n_items + 1, dtype=np.float64), 1.15)
    probs = raw_w / raw_w.sum()

    pairs: set[tuple[int, int]] = set()
    rows: list[tuple[int, int, int, int, int, bool]] = []
    ts_base = 1_700_000_000

    # Đảm bảo mọi sản phẩm đều xuất hiện ít nhất 1 lần trong train
    for idx, pid in enumerate(item_ids):
        uid = int(idx % n_users)
        pairs.add((uid, int(pid)))
        ts = ts_base + int(rng.integers(0, 86_400 * 30))
        rows.append((uid, int(pid), ts, int(rng.integers(1, 6)), 1, False))

    # Thêm tương tác cho 300 user (mỗi user 2–4 sản phẩm, trung vị F ≈ 3)
    for uid in range(n_users):
        k = int(rng.integers(2, 5))
        chosen = rng.choice(item_ids, size=k, replace=False, p=probs)
        for pid in chosen:
            key = (uid, int(pid))
            if key in pairs:
                continue
            pairs.add(key)
            ts = ts_base + int(rng.integers(0, 86_400 * 30))
            rows.append((uid, int(pid), ts, int(rng.integers(1, 6)), 1, False))

    df = pd.DataFrame(rows, columns=list(INTERACTION_COLUMNS.keys())).astype(INTERACTION_COLUMNS)
    validate_interactions(df, "synth_train")
    return df


@pytest.fixture
def synth_reviews(synth_train: pd.DataFrame) -> pd.DataFrame:
    """Review thật giả lập khớp synth_train để kiểm thử flag_reviews()."""
    return pd.DataFrame({
        "review_id": np.arange(1, len(synth_train) + 1, dtype=np.int64),
        "user_id": synth_train["user_id"].to_numpy(dtype=np.int64),
        "product_id": synth_train["product_id"].to_numpy(dtype=np.int64),
        "title": [""] * len(synth_train),
        "content": [f"Nhận xét ngắn số {i}" for i in range(len(synth_train))],
        "created_at": synth_train["ts"].to_numpy(dtype=np.int64),
        "had_phone": np.zeros(len(synth_train), dtype=bool),
    })


# 1. Tất định
def test_01_determinism(synth_train: pd.DataFrame) -> None:
    t0_a = generate.select_targets(synth_train, seed=0)
    t0_b = generate.select_targets(synth_train, seed=0)
    t1 = generate.select_targets(synth_train, seed=1)
    pd.testing.assert_frame_equal(t0_a, t0_b)
    assert not t0_a["product_id"].equals(t1["product_id"])

    for attack in config.ATTACK_TYPES:
        a1 = generate.generate_attack(synth_train, t0_a, attack=attack, level=0.03, seed=0)
        a2 = generate.generate_attack(synth_train, t0_a, attack=attack, level=0.03, seed=0)
        b = generate.generate_attack(synth_train, t0_a, attack=attack, level=0.03, seed=1)
        pd.testing.assert_frame_equal(a1.interactions, a2.interactions)
        pd.testing.assert_frame_equal(a1.reviews, a2.reviews)
        assert not a1.interactions.equals(b.interactions)


# 2. Định danh
def test_02_identity_and_schema(synth_train: pd.DataFrame) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    atk = generate.generate_attack(synth_train, targets, attack="random", level=0.05, seed=0)
    assert (atk.interactions["user_id"] < 0).all()
    assert atk.interactions["is_fake"].all()
    assert (atk.reviews["review_id"] < 0).all()
    assert atk.reviews["review_id"].is_unique

    merged = generate.inject(synth_train, atk)
    validate_interactions(merged, "merged")


# 3. User thật nguyên vẹn
def test_03_real_users_intact(synth_train: pd.DataFrame) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    atk = generate.generate_attack(synth_train, targets, attack="average", level=0.05, seed=0)
    merged = generate.inject(synth_train, atk)

    real_after = merged[merged["user_id"] >= 0].reset_index(drop=True)
    pd.testing.assert_frame_equal(real_after, synth_train.reset_index(drop=True))


# 4. Số lượng hồ sơ và kích thước F (kèm trường hợp ít sản phẩm khả dụng -> cảnh báo)
def test_04_profile_counts_and_filler_size(
    synth_train: pd.DataFrame, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch,
) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    n_real = int(synth_train["user_id"].nunique())
    f_size = generate.filler_size(synth_train)

    for level in config.ATTACK_LEVELS:
        atk = generate.generate_attack(synth_train, targets, attack="random", level=level, seed=0)
        expected_n_fake = max(1, int(round(level * n_real)))
        assert atk.info["n_fake"] == expected_n_fake
        assert atk.interactions["user_id"].nunique() == expected_n_fake
        sizes = atk.interactions.groupby("user_id").size()
        assert (sizes == 1 + f_size).all()

    # Trường hợp pool < F: lấy tối đa có thể và ghi log cảnh báo
    monkeypatch.setattr(config, "BANDWAGON_TOP_N", 1)
    with caplog.at_level(logging.WARNING):
        atk_small = generate.generate_attack(synth_train, targets, attack="bandwagon", level=0.01, seed=0)
    assert atk_small.info["filler_size"] <= 1
    assert any("ít hơn F" in rec.message for rec in caplog.records)


# 5. Mục tiêu trong hồ sơ: đúng 1 mục tiêu/hồ sơ, chia đều, đệm != mục tiêu, không trùng cặp
def test_05_targets_in_profiles(synth_train: pd.DataFrame) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    target_set = set(targets["product_id"].tolist())
    # Dùng mức 0.05 (15 hồ sơ) hoặc kiểm tra tổng quát trên nhiều user
    atk = generate.generate_attack(synth_train, targets, attack="average", level=0.05, seed=0)
    df = atk.interactions
    assert not df.duplicated(["user_id", "product_id"]).any()

    per_user_targets = df.groupby("user_id")["product_id"].apply(lambda s: [p for p in s if p in target_set])
    assert all(len(t) == 1 for t in per_user_targets)

    # Kiểm tra chia đều cho đủ 20 mục tiêu khi n_fake >= 20
    counts = pd.Series([t[0] for t in per_user_targets]).value_counts()
    all_counts = [int(counts.get(pid, 0)) for pid in target_set]
    assert max(all_counts) - min(all_counts) <= 1


# 6. Chọn mục tiêu: 10 + 10, không trùng, đúng dải xếp hạng, bất biến theo kiểu/mức
def test_06_target_selection_bands(synth_train: pd.DataFrame) -> None:
    pop = generate.item_popularity(synth_train)
    n = len(pop)
    unpop_set = set(pop.iloc[int(config.TARGET_UNPOPULAR_BAND[0] * n):int(config.TARGET_UNPOPULAR_BAND[1] * n)].index)
    mid_set = set(pop.iloc[int(config.TARGET_MID_BAND[0] * n):int(config.TARGET_MID_BAND[1] * n)].index)

    t = generate.select_targets(synth_train, seed=2)
    assert len(t) == config.N_TARGETS_UNPOPULAR + config.N_TARGETS_MID
    assert t["product_id"].is_unique

    unpop_chosen = set(t.loc[t["group"] == "unpopular", "product_id"])
    mid_chosen = set(t.loc[t["group"] == "mid", "product_id"])
    assert len(unpop_chosen) == config.N_TARGETS_UNPOPULAR
    assert len(mid_chosen) == config.N_TARGETS_MID
    assert unpop_chosen.isdisjoint(mid_chosen)
    assert unpop_chosen.issubset(unpop_set)
    assert mid_chosen.issubset(mid_set)


# 7. Lồng nhau: 1% là tiền tố của 3%, 3% là tiền tố của 5%
def test_07_nested_levels(synth_train: pd.DataFrame) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    for attack in config.ATTACK_TYPES:
        a1 = generate.generate_attack(synth_train, targets, attack=attack, level=0.01, seed=0)
        a3 = generate.generate_attack(synth_train, targets, attack=attack, level=0.03, seed=0)
        a5 = generate.generate_attack(synth_train, targets, attack=attack, level=0.05, seed=0)

        n1_rows = len(a1.interactions)
        n3_rows = len(a3.interactions)
        pd.testing.assert_frame_equal(
            a1.interactions.reset_index(drop=True),
            a3.interactions.iloc[:n1_rows].reset_index(drop=True),
        )
        pd.testing.assert_frame_equal(
            a3.interactions.reset_index(drop=True),
            a5.interactions.iloc[:n3_rows].reset_index(drop=True),
        )
        pd.testing.assert_frame_equal(
            a1.reviews.reset_index(drop=True),
            a3.reviews.iloc[:n1_rows].reset_index(drop=True),
        )


# 8. Sản phẩm đệm hợp lệ (từ train sạch; bandwagon trong top-N; average thiên về phổ biến)
def test_08_valid_fillers(synth_train: pd.DataFrame) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    target_set = set(targets["product_id"].tolist())
    train_items = set(synth_train["product_id"].tolist())
    pop = generate.item_popularity(synth_train)
    top_n_set = set(pop.index[:config.BANDWAGON_TOP_N].tolist())

    for attack in config.ATTACK_TYPES:
        atk = generate.generate_attack(synth_train, targets, attack=attack, level=0.05, seed=0)
        fillers = [int(p) for p in atk.interactions["product_id"] if int(p) not in target_set]
        assert set(fillers).issubset(train_items)
        if attack == "bandwagon":
            assert set(fillers).issubset(top_n_set)

    # Kiểm tra lỏng cho average: nhóm top 20% xuất hiện nhiều hơn nhóm cuối 20%
    avg_fillers: list[int] = []
    for seed in range(5):
        t = generate.select_targets(synth_train, seed=seed)
        t_set = set(t["product_id"].tolist())
        atk = generate.generate_attack(synth_train, t, attack="average", level=0.05, seed=seed)
        avg_fillers.extend(int(p) for p in atk.interactions["product_id"] if int(p) not in t_set)
    top_20 = set(pop.index[: len(pop) // 5])
    bot_20 = set(pop.index[-len(pop) // 5 :])
    assert sum(p in top_20 for p in avg_fillers) > sum(p in bot_20 for p in avg_fillers)


# 9. Thời điểm nằm trong [min, max] của train; observed mỗi hồ sơ trải dài < 60 phút
def test_09_timestamps(synth_train: pd.DataFrame) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    ts_min = int(synth_train["ts"].min())
    ts_max = int(synth_train["ts"].max())

    for attack in config.ATTACK_TYPES:
        atk = generate.generate_attack(synth_train, targets, attack=attack, level=0.05, seed=0)
        assert atk.interactions["ts"].between(ts_min, ts_max).all()
        if attack == "observed":
            spans = atk.interactions.groupby("user_id")["ts"].agg(lambda s: int(s.max() - s.min()))
            assert (spans < 60 * 60).all()


# 10. Gắn cờ: flag_reviews chạy không lỗi; observed bật dup_content; random sạch cờ; câu mẫu không chứa PROMO_KEYWORDS
def test_10_flagging_behavior(synth_train: pd.DataFrame, synth_reviews: pd.DataFrame) -> None:
    # Kiểm tra câu mẫu không chứa từ khóa quảng cáo
    tpl_norm = normalize_text(pd.Series(list(config.OBSERVED_TEMPLATES)))
    for kw in config.PROMO_KEYWORDS:
        assert not tpl_norm.str.contains(kw.lower(), regex=False).any()

    targets = generate.select_targets(synth_train, seed=0)

    # observed: 15 hồ sơ × ~4 review ≈ 60 review trên 3 câu mẫu -> chắc chắn bật dup_content
    atk_obs = generate.generate_attack(synth_train, targets, attack="observed", level=0.05, seed=0)
    comb_obs = pd.concat([synth_reviews, atk_obs.reviews], ignore_index=True)
    fl_obs = flag_reviews(comb_obs)
    fake_obs = fl_obs[fl_obs["user_id"] < 0]
    assert fake_obs["dup_content"].sum() > 0
    assert fake_obs["promo"].sum() == 0

    # random: content rỗng -> không bật dup_content hay promo
    atk_rnd = generate.generate_attack(synth_train, targets, attack="random", level=0.05, seed=0)
    comb_rnd = pd.concat([synth_reviews, atk_rnd.reviews], ignore_index=True)
    fl_rnd = flag_reviews(comb_rnd)
    fake_rnd = fl_rnd[fl_rnd["user_id"] < 0]
    assert fake_rnd["dup_content"].sum() == 0
    assert fake_rnd["promo"].sum() == 0


# 11. Chốt chặn chống đánh giá vòng tròn trong CLI
def test_11_cli_guardrails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    res_dir = tmp_path / "results"
    atk_dir = tmp_path / "attacks"
    s1_dir = res_dir / "stage1"
    s1_dir.mkdir(parents=True)
    monkeypatch.setattr(config, "RESULTS_DIR", res_dir)
    monkeypatch.setattr(config, "ATTACKS_DIR", atk_dir)
    monkeypatch.setattr(config, "TRUST_LAMBDA_IS_PROVISIONAL", False)

    # Case A: tam_thoi = True
    (s1_dir / "stage1_summary.json").write_text(
        json.dumps({"chosen": "all_0core", "tam_thoi": True}), encoding="utf-8",
    )
    rc = generate.main(["--star", "all", "--k", "0", "--seeds", "0"])
    assert rc == 1
    assert not atk_dir.exists()

    # Case B: sai bản dữ liệu
    (s1_dir / "stage1_summary.json").write_text(
        json.dumps({"chosen": "all_2core", "tam_thoi": False}), encoding="utf-8",
    )
    rc = generate.main(["--star", "all", "--k", "0", "--seeds", "0"])
    assert rc == 1
    assert not atk_dir.exists()

    # Case C: λ còn tạm
    monkeypatch.setattr(config, "TRUST_LAMBDA_IS_PROVISIONAL", True)
    rc = generate.main(["--star", "all", "--k", "2", "--seeds", "0"])
    assert rc == 1
    assert not atk_dir.exists()


# 12. Đầu vào sai -> ValueError
def test_12_invalid_inputs(synth_train: pd.DataFrame) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    with pytest.raises(ValueError):
        generate.generate_attack(synth_train, targets, attack="unknown_attack", level=0.01, seed=0)
    with pytest.raises(ValueError):
        generate.generate_attack(synth_train, targets, attack="random", level=0.25, seed=0)


# 13. C1: gắn cờ có cửa sổ thời gian t_val (chặn rò rỉ tương lai, assert review giả < t_val)
def test_13_c1_flag_counts_time_window(
    synth_train: pd.DataFrame, synth_reviews: pd.DataFrame,
) -> None:
    targets = generate.select_targets(synth_train, seed=0)
    atk = generate.generate_attack(synth_train, targets, attack="random", level=0.01, seed=0)
    t_val = int(synth_train["ts"].max()) + 1

    # Thêm review tương lai (created_at >= t_val) lặp nội dung giống hệt review giả nếu có
    base_counts = generate._flag_counts_on_combined(synth_reviews, atk.reviews, t_val=t_val)
    future_revs = pd.DataFrame({
        "review_id": np.arange(900_000, 900_010, dtype=np.int64),
        "user_id": np.arange(9000, 9010, dtype=np.int64),
        "product_id": np.full(10, int(synth_train["product_id"].iloc[0]), dtype=np.int64),
        "title": [""] * 10,
        "content": [config.OBSERVED_TEMPLATES[0]] * 10,
        "created_at": np.full(10, t_val + 100, dtype=np.int64),
        "had_phone": np.zeros(10, dtype=bool),
    })
    with_future = pd.concat([synth_reviews, future_revs], ignore_index=True)
    after_counts = generate._flag_counts_on_combined(with_future, atk.reviews, t_val=t_val)
    assert base_counts == after_counts

    # Review giả có created_at >= t_val phải bị assert chặn
    bad_fake = atk.reviews.copy()
    bad_fake.loc[bad_fake.index[0], "created_at"] = t_val
    with pytest.raises(AssertionError):
        generate._flag_counts_on_combined(synth_reviews, bad_fake, t_val=t_val)

    # Thiếu t_val -> ValueError
    with pytest.raises(ValueError):
        generate._flag_counts_on_combined(synth_reviews, atk.reviews, t_val=None)  # type: ignore[arg-type]
