"""Kiểm tra B1 cục bộ. Chỉ xuất số gộp cho ba cờ cố định."""
import argparse
import csv
import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

FLAGS = ("dup_content", "promo", "burst")
FIELDS = ["dau_hieu", "review_id", "nhan"]
UNKNOWN = ("missing_id", "unmatched", "invalid_time", "conflicting_time")


def cutoff(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))["cutoffs"]
    t = data["t_val"]
    if type(t) is not int or not 0 < t < 10**10:
        raise ValueError
    iso = data["t_val_iso"]
    if not isinstance(iso, str):
        raise ValueError
    text = iso.strip()
    if not text:
        raise ValueError
    try:
        if text.endswith(" UTC"):
            parsed = datetime.strptime(text, "%Y-%m-%d %H:%M:%S UTC")
            parsed = parsed.replace(tzinfo=timezone.utc)
        else:
            if text.endswith(("Z", "z")):
                text = text[:-1] + "+00:00"
            parsed = datetime.fromisoformat(text)
    except ValueError:
        raise ValueError from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError
    if parsed.astimezone(timezone.utc) != datetime.fromtimestamp(t, timezone.utc):
        raise ValueError
    return t


def read_labels(path):
    import pandas as pd

    with path.open(encoding="utf-8-sig", newline="") as stream:
        header = stream.readline()
        for sep in (",", ";"):
            names = next(csv.reader([header], delimiter=sep))
            if all(names.count(name) == 1 for name in FIELDS):
                stream.seek(0)
                return pd.read_csv(stream, sep=sep, usecols=FIELDS,
                                   dtype="string", na_filter=False)
    raise ValueError


def ids(series):
    import pandas as pd

    if pd.api.types.is_float_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise ValueError
    if pd.api.types.is_object_dtype(series) and any(
            isinstance(value, (float, bool)) for value in series.dropna()):
        raise ValueError
    values = series.astype("string").str.strip().fillna("")
    return values.mask(values.eq(""))


def lookup(reviews, t):
    import pandas as pd

    keys = ids(reviews.review_id)
    raw = reviews.created_at
    if pd.api.types.is_datetime64_any_dtype(raw):
        raise ValueError
    seconds = pd.to_numeric(raw, errors="coerce")
    if seconds.ge(10**10).any():
        raise ValueError  # Xác minh đơn vị trước khi so sánh.
    valid = seconds.where(seconds.gt(0) & seconds.mod(1).eq(0))
    stats = valid.groupby(keys, sort=False).agg(["size", "count", "min", "max"])
    stats["period"] = "before"
    stats.loc[stats["min"].ge(t), "period"] = "from_cutoff"
    stats.loc[stats["min"].ne(stats["max"]), "period"] = "conflicting_time"
    stats.loc[stats["count"].ne(stats["size"]), "period"] = "invalid_time"
    return stats[["period"]]


def counts(frame):
    quality = frame.quality.value_counts()
    timing = frame.period.value_counts()
    valid = frame.loc[frame.quality.eq("valid"), "period"].value_counts()
    before, after = (int(valid.get(k, 0)) for k in ("before", "from_cutoff"))
    known = before + after
    groups = frame.loc[frame.review_id.notna()].groupby("review_id", sort=False)
    valid_groups = frame.loc[
        frame.review_id.notna() & frame.quality.eq("valid")
        & frame.number.isin([0, 1])
    ].groupby("review_id", sort=False)
    conflicts = int(valid_groups.number.nunique().gt(1).sum())
    reasons = {k: int(timing.get(k, 0)) for k in UNKNOWN}
    total = len(frame)
    n_valid = int(quality.get("valid", 0))
    periods = {k: int(timing.get(k, 0)) for k in ("before", "from_cutoff")}
    periods["unknown"] = sum(reasons.values())
    labels = {k: int(quality.get(k, 0)) for k in ("valid", "blank", "invalid")}
    unknown_valid = sum(int(valid.get(k, 0)) for k in UNKNOWN)
    if not (sum(periods.values()) == total == sum(labels.values())
            and known + unknown_valid == n_valid):
        raise ValueError
    return dict(total=total, **periods, **labels, valid_before=before,
                valid_from_cutoff=after, valid_unknown=unknown_valid,
                ratio=after / known if known else "N/A", reasons=reasons,
                duplicate_keys=int(groups.size().gt(1).sum()),
                conflicting_labels=conflicts, suspended=bool(conflicts))


def audit(labels, reviews, t):
    import pandas as pd

    rows = labels.copy()
    rows["review_id"] = ids(rows.review_id)
    text = rows.nhan.astype("string").str.strip().fillna("")
    rows["number"] = pd.to_numeric(text, errors="coerce")
    rows["quality"] = "invalid"
    rows.loc[text.eq(""), "quality"] = "blank"
    rows.loc[rows.number.isin([0, 1]), "quality"] = "valid"
    joined = rows.merge(lookup(reviews, t), how="left", left_on="review_id",
                        right_index=True, validate="many_to_one")
    if len(rows) != len(joined):
        raise ValueError
    joined["period"] = joined.period.fillna("unmatched")
    joined.loc[joined.review_id.isna(), "period"] = "missing_id"
    flags = {f: counts(joined[joined.dau_hieu.eq(f)]) for f in FLAGS}
    outside = int((~joined.dau_hieu.isin(FLAGS)).sum())
    return dict(t_val=t, source=len(rows), joined=len(joined), outside=outside, flags=flags)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", type=Path, default=Path("data/labels/mau_gan_nhan.csv"))
    parser.add_argument("--reviews", type=Path, default=Path("data/processed/reviews_clean.parquet"))
    parser.add_argument("--prep", type=Path, default=Path("results/prep_summary.json"))
    args = parser.parse_args(argv)
    try:
        missing = [key for key, path in vars(args).items() if not path.is_file()]
        if missing:
            print("CHỜ DỮ LIỆU", *missing)
            return 2
        if args.labels.name.lower() == "mau_gan_nhan_cheo.csv":
            raise ValueError
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            import pandas as pd

            t = cutoff(args.prep)
            labels = read_labels(args.labels)
            reviews = pd.read_parquet(args.reviews, columns=["review_id", "created_at"])
            result = audit(labels, reviews, t)
            print(json.dumps(result, allow_nan=False))
    except ImportError:
        print("Cần pandas và thư viện đọc Parquet.")
        return 3
    except Exception:
        # Không chuyển tiếp ngoại lệ có thể chứa dữ liệu nguồn.
        print("CẦN XÁC MINH nguồn, kiểu dữ liệu, đơn vị thời gian và đối soát.")
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
