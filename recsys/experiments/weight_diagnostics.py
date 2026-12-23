"""Chẩn đoán trọng số B4.5 — hiện có phần KIỂM TRA ĐẦU PHIẾU E2 (docs/DS300_E2_Mau_B45.md).

Chạy CLI:
    python -m recsys.experiments.weight_diagnostics --star all --k 0 --seeds 0

Hai phép kiểm (chỉ ghi số đếm tổng hợp, không in khóa cá nhân hay nội dung review):
1. Cửa sổ thời gian: mọi review chèn có `created_at` đọc được và `< t_val`. Không đạt thì DỪNG, không tính cờ.
2. Cặp thiếu bản ghi cờ: |K_train \\ K_cờ| đếm TRƯỚC `attach_flags` (hàm này ép cặp thiếu thành False).

Cờ đi đúng chuỗi train_window -> gộp review giả -> flag_reviews (qua trust.pair_flags) -> attach_flags,
không đọc `is_fake`.
Vai trò (gốc / chèn / mục tiêu / đệm) chỉ dùng để chia phạm vi kiểm toán, sau khi cờ đã tính xong.

Số "cặp đủ bản ghi nhưng mọi cờ tắt" cho biết độ phủ cờ, tức là một số đo B4.5: mặc định không xuất,
chỉ bật `--include-flags-off` sau khi ngưỡng A/B/C đã được khóa (việc 2.0).
"""
from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys

import pandas as pd

from recsys import config
from recsys.attacks.generate import (
    REVIEW_FLAG_COLUMNS,
    generate_attack,
    inject,
    load_t_val,
    select_targets,
)
from recsys.mitigation.trust import attach_flags, pair_flags
from recsys.schema import PAIR_KEY

log = logging.getLogger(__name__)

SCOPES: tuple[str, ...] = ("goc", "chen_toan_bo", "chen_muc_tieu", "chen_dem")


def check_fake_window(fake_reviews: pd.DataFrame, t_val: int) -> dict:
    """Đếm review chèn: hợp lệ (< t_val), thiếu/sai mốc, >= t_val. `created_at` là unix giây (UTC)."""
    total = int(len(fake_reviews))
    if "created_at" in fake_reviews.columns:
        ts = pd.to_numeric(fake_reviews["created_at"], errors="coerce")
    else:
        ts = pd.Series(float("nan"), index=fake_reviews.index)
    invalid = int(ts.isna().sum())
    valid = int((ts < t_val).sum())
    late = int((ts >= t_val).sum())
    assert total == valid + invalid + late, "đối soát cửa sổ thời gian không khớp"
    if total == 0:
        status = "Chưa kiểm chứng"
    elif invalid or late:
        status = "Dừng"
    else:
        status = "Đạt"
    return {"total": total, "valid": valid, "invalid": invalid, "ge_t_val": late, "status": status}


def count_missing_flags(train: pd.DataFrame, flags: pd.DataFrame) -> dict:
    """N = số cặp phân biệt của train; missing = |K_train \\ K_cờ|; all_off = có bản ghi nhưng 3 cờ tắt.

    `flags` phải là bảng cờ CHƯA điền mặc định, mỗi cặp tối đa một dòng.
    """
    keys = list(PAIR_KEY)
    cols = list(config.FLAG_NAMES)
    if flags.duplicated(keys).any():
        raise ValueError("Bảng cờ có khóa cặp trùng — dừng, không đếm")
    pairs = train[keys].drop_duplicates()
    joined = pairs.merge(flags[keys + cols], on=keys, how="left", indicator=True, validate="one_to_one")
    found = joined["_merge"] == "both"
    if joined.loc[found, cols].isna().any().any():
        raise ValueError("Bảng cờ có giá trị thiếu — không phân biệt được cặp thiếu với cờ tắt")
    n = int(len(pairs))
    missing = int((~found).sum())
    all_off = int((~joined.loc[found, cols].astype(bool).any(axis=1)).sum())
    assert n == int(found.sum()) + missing, "đối soát khóa cặp không khớp"
    return {"n_pairs": n, "missing": missing, "all_off": all_off}


def scope_frames(train: pd.DataFrame, targets: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    """Chia train trước lọc thành 4 phạm vi. Hồ sơ chèn nhận diện bằng user_id âm (chỉ để kiểm toán)."""
    fake = train["user_id"] < 0
    ids = [] if targets is None else targets["product_id"]
    is_target = train["product_id"].isin(ids)
    return {
        "goc": train[~fake],
        "chen_toan_bo": train[fake],
        "chen_muc_tieu": train[fake & is_target],
        "chen_dem": train[fake & ~is_target],
    }


def header_check(
    train: pd.DataFrame,
    real_reviews: pd.DataFrame,
    t_val: int,
    *,
    fake_reviews: pd.DataFrame | None = None,
    targets: pd.DataFrame | None = None,
) -> dict:
    """Kiểm một lượt. `train` là train trước lọc (đã chèn nếu có tấn công)."""
    cols = list(REVIEW_FLAG_COLUMNS)
    window = None
    if fake_reviews is not None:
        window = check_fake_window(fake_reviews, t_val)
        if window["status"] != "Đạt":
            return {"window": window, "scopes": None}
        fake_reviews = fake_reviews[cols]
    flags = pair_flags(real_reviews[cols], t_val=int(t_val), fake_reviews=fake_reviews)
    frames = scope_frames(train, targets)
    scopes = {s: count_missing_flags(frames[s], flags) for s in SCOPES}
    # Bước cuối của chuỗi: gắn cờ vào train (chỉ sau khi đã đếm cặp thiếu).
    flagged = attach_flags(train, flags)
    if len(flagged) != len(train) or not flagged.index.equals(train.index):
        raise RuntimeError("attach_flags làm đổi số dòng hoặc thứ tự của train")
    return {"window": window, "scopes": scopes}


def passed(result: dict) -> bool:
    """Đạt khi cửa sổ thời gian đạt (nếu có chèn) và cả 4 phạm vi không thiếu cặp cờ nào."""
    if result["scopes"] is None:
        return False
    return all(s["missing"] == 0 for s in result["scopes"].values())


def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=config.ROOT, check=True,
                              capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def run_header_checks(star: str, k: int, seeds: list[int]) -> dict:
    """Điều kiện sạch + 4 kiểu × 3 mức × seed. Bộ sinh tất định nên trùng dữ liệu của generate CLI."""
    train = pd.read_parquet(config.split_dir(star, k) / "train.parquet")
    reviews = pd.read_parquet(config.REVIEWS_CLEAN_PATH, columns=list(REVIEW_FLAG_COLUMNS))
    t_val = load_t_val()
    runs = {"clean": header_check(train, reviews, t_val)}
    for seed in seeds:
        targets = select_targets(train, seed=seed)
        for attack in config.ATTACK_TYPES:
            for level in config.ATTACK_LEVELS:
                atk = generate_attack(train, targets, attack=attack, level=level, seed=seed)
                runs[f"{attack}_{level:g}_s{seed}"] = header_check(
                    inject(train, atk), reviews, t_val, fake_reviews=atk.reviews, targets=targets)
    return {"variant": f"{star}_{k}core", "t_val": t_val, "seeds": seeds,
            "git_commit": _git_commit(), "passed": all(passed(r) for r in runs.values()), "runs": runs}


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser(description="Kiểm tra đầu phiếu B4.5 (cặp thiếu cờ, cửa sổ thời gian).")
    p.add_argument("--star", choices=config.STAR_VARIANTS, required=True)
    p.add_argument("--k", type=int, choices=config.KCORE_LEVELS, required=True)
    p.add_argument("--seeds", type=int, nargs="+", default=[0])
    p.add_argument("--include-flags-off", action="store_true",
                   help="xuất thêm số cặp mọi cờ tắt (chỉ sau khi đã khóa ngưỡng A/B/C)")
    args = p.parse_args(argv)

    out = run_header_checks(args.star, args.k, args.seeds)
    for name, run in out["runs"].items():
        if not args.include_flags_off:
            for scope in (run["scopes"] or {}).values():
                del scope["all_off"]
        log.info("%s: %s | cửa sổ=%s | phạm vi=%s", name, "Đạt" if passed(run) else "DỪNG",
                 run["window"], run["scopes"])

    res_dir = config.RESULTS_DIR / "b45" / out["variant"]
    res_dir.mkdir(parents=True, exist_ok=True)
    path = res_dir / "header_checks.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("Tổng thể: %s. Đã ghi %s", "Đạt" if out["passed"] else "DỪNG", path)
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
