"""Sinh dữ liệu tấn công shilling (push attack) cho phản hồi ngầm (docs/DO_AN.md mục 4.5.7).

Chạy CLI (sau khi B1 và B3 đã chốt):
    python -m recsys.attacks.generate --star all --k 0 --seeds 0 1 2 3 4

Quy tắc bắt buộc:
- Hồ sơ giả chỉ thêm vào train, user_id âm (từ config.FAKE_USER_ID_START), is_fake = True.
- Không chạm vào dòng của user thật. Không sao chép hay in/log nội dung review thật.
- Mọi hàm ngẫu nhiên dùng np.random.default_rng(seed) tường minh.
- Các mức tấn công lồng nhau: mức nhỏ hơn là n hồ sơ đầu tiên của mức lớn hơn.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from recsys import config
from recsys.mitigation.flags import flag_reviews
from recsys.schema import INTERACTION_COLUMNS, validate_interactions

log = logging.getLogger(__name__)

REVIEW_FLAG_COLUMNS: tuple[str, ...] = (
    "review_id", "user_id", "product_id", "title", "content", "created_at", "had_phone",
)


@dataclass(frozen=True)
class AttackData:
    """Dữ liệu giả sinh cho một cấu hình (attack, level, seed)."""

    interactions: pd.DataFrame   # chỉ các dòng giả, đúng schema.INTERACTION_COLUMNS
    reviews: pd.DataFrame        # review giả, đúng cột flag_reviews() cần
    info: dict                   # số đếm tổng hợp: n_fake, filler_size, targets, ...


def item_popularity(train: pd.DataFrame) -> pd.Series:
    """Số user thật khác nhau theo product_id (bỏ user_id < 0).

    Xếp giảm dần theo độ phổ biến; hòa thì product_id nhỏ đứng trước.
    """
    real = train[train["user_id"] >= 0]
    counts = real.groupby("product_id")["user_id"].nunique()
    if counts.empty:
        return pd.Series(dtype="int64", name="popularity")
    df = counts.rename("popularity").reset_index()
    df = df.sort_values(["popularity", "product_id"], ascending=[False, True], kind="mergesort")
    return df.set_index("product_id")["popularity"].astype("int64")


def select_targets(train: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Chọn 20 sản phẩm mục tiêu: 10 ít phổ biến (30% cuối) + 10 trung bình (40%–60%).

    Chỉ phụ thuộc (train sạch, seed). Trả bảng gồm cột: product_id, group, popularity.
    """
    pop = item_popularity(train)
    n = len(pop)
    lo_u, hi_u = config.TARGET_UNPOPULAR_BAND
    lo_m, hi_m = config.TARGET_MID_BAND

    unpop_pool = pop.iloc[int(lo_u * n):int(hi_u * n)]
    mid_pool = pop.iloc[int(lo_m * n):int(hi_m * n)]

    if len(unpop_pool) < config.N_TARGETS_UNPOPULAR:
        raise ValueError(
            f"Không đủ sản phẩm ít phổ biến ({len(unpop_pool)} < {config.N_TARGETS_UNPOPULAR})"
        )
    if len(mid_pool) < config.N_TARGETS_MID:
        raise ValueError(
            f"Không đủ sản phẩm phổ biến trung bình ({len(mid_pool)} < {config.N_TARGETS_MID})"
        )

    rng = np.random.default_rng(int(seed))
    unpop_ids = rng.choice(unpop_pool.index.to_numpy(dtype=np.int64),
                           size=config.N_TARGETS_UNPOPULAR, replace=False)
    mid_ids = rng.choice(mid_pool.index.to_numpy(dtype=np.int64),
                         size=config.N_TARGETS_MID, replace=False)

    rows = [
        {"product_id": int(pid), "group": "unpopular", "popularity": int(pop.loc[pid])}
        for pid in unpop_ids
    ] + [
        {"product_id": int(pid), "group": "mid", "popularity": int(pop.loc[pid])}
        for pid in mid_ids
    ]
    out = pd.DataFrame(rows, columns=["product_id", "group", "popularity"])
    return out.astype({"product_id": "int64", "popularity": "int64"})


def filler_size(train: pd.DataFrame) -> int:
    """Trung vị số tương tác/user thật trong train, làm tròn, tối thiểu 1."""
    real = train[train["user_id"] >= 0]
    if real.empty:
        raise ValueError("train không có tương tác của user thật")
    counts = real.groupby("user_id").size()
    return max(1, int(round(float(counts.median()))))


def _filler_pool(pop: pd.Series, target_set: set[int], attack: str) -> tuple[np.ndarray, np.ndarray | None]:
    """Tập sản phẩm đệm khả dụng và phân phối xác suất (None = đều)."""
    if attack == "bandwagon":
        top_ids = pop.index[:config.BANDWAGON_TOP_N]
        pool = np.array([int(pid) for pid in top_ids if int(pid) not in target_set], dtype=np.int64)
        return pool, None

    non_targets = [int(pid) for pid in pop.index if int(pid) not in target_set]
    pool = np.array(non_targets, dtype=np.int64)
    if attack == "random":
        return pool, None

    # average & observed: xác suất tỉ lệ với độ phổ biến
    weights = pop.loc[non_targets].to_numpy(dtype=np.float64)
    probs = weights / weights.sum() if len(weights) else None
    return pool, probs


def generate_attack(train: pd.DataFrame, targets: pd.DataFrame, attack: str,
                    level: float, seed: int) -> AttackData:
    """Sinh hồ sơ giả cho một (kiểu, mức, seed). Các mức lồng nhau (mục 4.3)."""
    if attack not in config.ATTACK_TYPES:
        raise ValueError(f"attack phải thuộc {config.ATTACK_TYPES}, nhận {attack!r}")
    if level not in config.ATTACK_LEVELS:
        raise ValueError(f"level phải thuộc {config.ATTACK_LEVELS}, nhận {level!r}")

    real = train[train["user_id"] >= 0]
    if real.empty:
        raise ValueError("train không có tương tác của user thật")

    n_real_users = int(real["user_id"].nunique())
    n_fake = max(1, int(round(level * n_real_users)))
    f_size = filler_size(real)
    pop = item_popularity(real)

    target_ids = targets["product_id"].to_numpy(dtype=np.int64)
    if len(target_ids) == 0:
        raise ValueError("targets rỗng")
    target_set = set(target_ids.tolist())

    pool, probs = _filler_pool(pop, target_set, attack)
    actual_f = f_size
    if len(pool) < f_size:
        log.warning(
            "Số sản phẩm đệm khả dụng (%d) ít hơn F (%d) cho kiểu %s; lấy tối đa %d.",
            len(pool), f_size, attack, len(pool),
        )
        actual_f = len(pool)

    ts_min = int(real["ts"].min())
    ts_max = int(real["ts"].max())
    gap_sec = config.OBSERVED_GAP_MIN * 60
    n_templates = len(config.OBSERVED_TEMPLATES)

    # Mỗi (seed, attack) có luồng ngẫu nhiên riêng; lặp theo thứ tự hồ sơ j=0..n_fake-1
    # nên mức nhỏ hơn luôn là n_fake hồ sơ đầu tiên của mức lớn hơn (lồng nhau).
    attack_idx = config.ATTACK_TYPES.index(attack)
    rng = np.random.default_rng(np.random.SeedSequence([int(seed), attack_idx]))

    inter_rows: list[tuple[int, int, int, int, int, bool]] = []
    review_rows: list[tuple[int, int, int, str, str, int, bool]] = []
    review_id = -1

    for j in range(n_fake):
        uid = config.FAKE_USER_ID_START - j
        target_pid = int(target_ids[j % len(target_ids)])
        if actual_f > 0:
            fillers = rng.choice(pool, size=actual_f, replace=False, p=probs).tolist()
        else:
            fillers = []
        items = [target_pid] + [int(p) for p in fillers]
        n_items = len(items)

        if attack == "observed":
            span = (n_items - 1) * gap_sec
            max_start = max(ts_min, ts_max - span)
            start_ts = int(rng.integers(ts_min, max_start + 1))
            timestamps = [min(ts_max, start_ts + m * gap_sec) for m in range(n_items)]
            tpl_indices = rng.integers(0, n_templates, size=n_items)
            contents = [config.OBSERVED_TEMPLATES[int(i)] for i in tpl_indices]
        else:
            timestamps = rng.integers(ts_min, ts_max + 1, size=n_items).tolist()
            contents = [""] * n_items

        for pid, ts, content in zip(items, timestamps, contents):
            ts_int = int(ts)
            inter_rows.append((uid, pid, ts_int, 5, 1, True))
            review_rows.append((review_id, uid, pid, "", content, ts_int, False))
            review_id -= 1

    interactions = pd.DataFrame(inter_rows, columns=list(INTERACTION_COLUMNS.keys()))
    interactions = interactions.astype(INTERACTION_COLUMNS)
    validate_interactions(interactions, "attack_interactions")

    reviews = pd.DataFrame(review_rows, columns=list(REVIEW_FLAG_COLUMNS))
    reviews = reviews.astype({
        "review_id": "int64",
        "user_id": "int64",
        "product_id": "int64",
        "title": "object",
        "content": "object",
        "created_at": "int64",
        "had_phone": "bool",
    })

    info = {
        "attack": attack,
        "level": float(level),
        "seed": int(seed),
        "n_real_users": n_real_users,
        "n_fake": n_fake,
        "filler_size": actual_f,
        "n_interactions": int(len(interactions)),
        "n_targets": int(len(target_ids)),
        "targets": [int(p) for p in target_ids],
    }
    return AttackData(interactions=interactions, reviews=reviews, info=info)


def inject(train: pd.DataFrame, attack: AttackData) -> pd.DataFrame:
    """Ghép train sạch + dòng giả; gọi schema.validate_interactions trước khi trả về."""
    out = pd.concat([train, attack.interactions], ignore_index=True)
    for col, dtype in INTERACTION_COLUMNS.items():
        if col in out.columns:
            out[col] = out[col].astype(dtype)
    validate_interactions(out, "injected_train")
    return out


# ---------------------------------------------------------------- CLI
def _check_guardrails(star: str, k: int) -> str | None:
    """Chốt chặn chống đánh giá vòng tròn (mục 5.4). Trả thông báo lỗi nếu bị chặn, ngược lại None."""
    if config.TRUST_LAMBDA_IS_PROVISIONAL:
        return "λ còn TẠM — không sinh dữ liệu tấn công thật."
    s1_path = config.RESULTS_DIR / "stage1" / "stage1_summary.json"
    if not s1_path.exists():
        return f"Chưa có {s1_path} — không sinh dữ liệu tấn công thật."
    s1 = json.loads(s1_path.read_text(encoding="utf-8"))
    if s1.get("tam_thoi", True):
        return "Giai đoạn 1 chưa chốt bản dữ liệu (tam_thoi = true)."
    variant = f"{star}_{k}core"
    if variant != s1.get("chosen"):
        return f"Bản dữ liệu {variant} khác bản giai đoạn 1 đã chọn: {s1.get('chosen')}"
    return None


def load_t_val(prep_summary_path: Path = config.PREP_SUMMARY_PATH) -> int:
    """Đọc mốc thời gian t_val từ prep_summary.json để cắt cửa sổ thời gian train (A2)."""
    if not prep_summary_path.exists():
        raise FileNotFoundError(f"Không tìm thấy {prep_summary_path} để đọc t_val")
    data = json.loads(prep_summary_path.read_text(encoding="utf-8"))
    cutoffs = data.get("cutoffs") or {}
    if "t_val" not in cutoffs:
        raise KeyError(f"Thiếu khóa cutoffs.t_val trong {prep_summary_path}")
    return int(cutoffs["t_val"])


def _flag_counts_on_combined(
    real_reviews: pd.DataFrame,
    fake_reviews: pd.DataFrame,
    t_val: int,
) -> dict[str, int]:
    """Chạy flag_reviews() theo đúng thứ tự A2 (train_window -> gộp giả < t_val -> gắn cờ)
    và đếm số dòng giả bị từng cờ bật."""
    if t_val is None:
        raise ValueError("B4 bắt buộc truyền t_val khi gắn cờ để tránh rò rỉ thời gian")
    cols = list(REVIEW_FLAG_COLUMNS)
    flagged = flag_reviews(real_reviews[cols], t_val=int(t_val), fake_reviews=fake_reviews[cols])
    fake_mask = flagged["user_id"] < 0
    fake_flagged = flagged[fake_mask]
    counts = {c: int(fake_flagged[c].sum()) for c in config.FLAG_NAMES}
    counts["any"] = int(fake_flagged[list(config.FLAG_NAMES)].any(axis=1).sum())
    counts["n_fake_reviews"] = int(len(fake_flagged))
    return counts


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Sinh dữ liệu tấn công (4 kiểu × 3 mức) cho các seed.")
    p.add_argument("--star", choices=config.STAR_VARIANTS, required=True)
    p.add_argument("--k", type=int, choices=config.KCORE_LEVELS, required=True)
    p.add_argument("--seeds", type=int, nargs="+", default=list(config.SEEDS_STAGE2))
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args(argv)

    err = _check_guardrails(args.star, args.k)
    if err is not None:
        log.error("%s", err)
        return 1

    variant = f"{args.star}_{args.k}core"
    train_path = config.split_dir(args.star, args.k) / "train.parquet"
    train = pd.read_parquet(train_path)
    real_reviews = pd.read_parquet(config.REVIEWS_CLEAN_PATH, columns=list(REVIEW_FLAG_COLUMNS))
    t_val = load_t_val()

    out_dir = config.ATTACKS_DIR / variant
    out_dir.mkdir(parents=True, exist_ok=True)
    res_dir = config.RESULTS_DIR / "attacks" / variant
    res_dir.mkdir(parents=True, exist_ok=True)

    f_size = filler_size(train)
    n_real_users = int(train[train["user_id"] >= 0]["user_id"].nunique())
    n_fake_by_level = {
        f"{lvl:g}": max(1, int(round(lvl * n_real_users))) for lvl in config.ATTACK_LEVELS
    }

    summary: dict = {
        "variant": variant,
        "t_val": int(t_val),
        "n_real_users": n_real_users,
        "filler_size": f_size,
        "n_fake_by_level": n_fake_by_level,
        "seeds": [int(s) for s in args.seeds],
        "targets_by_seed": {},
        "flag_counts": {},
    }

    for seed in args.seeds:
        targets = select_targets(train, seed=seed)
        targets.to_parquet(out_dir / f"s{seed}_targets.parquet", index=False)
        summary["targets_by_seed"][str(seed)] = targets.to_dict(orient="records")

        for attack in config.ATTACK_TYPES:
            for level in config.ATTACK_LEVELS:
                atk = generate_attack(train, targets, attack=attack, level=level, seed=seed)
                stem = f"{attack}_{level:g}_s{seed}"
                atk.interactions.to_parquet(out_dir / f"{stem}_interactions.parquet", index=False)
                atk.reviews.to_parquet(out_dir / f"{stem}_reviews.parquet", index=False)

                fc = _flag_counts_on_combined(real_reviews, atk.reviews, t_val=t_val)
                summary["flag_counts"][stem] = fc
                log.info(
                    "Đã sinh %s: %d hồ sơ (%d dòng), cờ giả=%s",
                    stem, atk.info["n_fake"], atk.info["n_interactions"], fc,
                )

    summary_path = res_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("Đã ghi tổng hợp vào %s", summary_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
