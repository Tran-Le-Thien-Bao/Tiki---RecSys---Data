"""Làm giàu dữ liệu văn bản phân tán bằng PySpark mapInPandas + Transformer có sẵn (IE212).

Trọng tâm Big Data (IE212):
- Đọc tầng Silver (reviews_clean.parquet), lọc sớm ~60,5% review không có nội dung ngay ở Spark SQL.
- Dùng PySpark `mapInPandas` (Apache Arrow) để nạp model đúng 1 lần trên mỗi worker, chạy suy luận
  theo mini-batch trên toàn bộ review có nội dung (~139 nghìn dòng), xuất ra tầng Gold Parquet
  (chỉ lưu metadata + điểm số, tuyệt đối không lưu hay in nội dung review).
- Đo hiệu năng xử lý văn bản phân tán (throughput review/giây, speedup theo 1–2–4 cores) và đối chiếu
  số liệu tổng hợp với 3 cờ thủ công + nhãn tay B1 (nếu có).

Chạy:
    python -m bigdata.spark_ai --device auto --bench-cores 1 2 4 --bench-sample 1200
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterator

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import rankdata

from bigdata import visobert
from bigdata.config import build_spark, resolve_paths
from recsys import config as recsys_config

if TYPE_CHECKING:
    from pyspark.sql import DataFrame, SparkSession

log = logging.getLogger(__name__)

DEFAULT_MODEL_NAME = visobert.MODEL_ID
DEFAULT_THRESHOLD = 0.5
DEFAULT_MAX_LENGTH = 128
DEFAULT_BATCH_SIZE = 64

NAVY, TEAL, ORANGE, GREY = "#14213D", "#0F7C8C", "#F2A65A", "#9AA5B4"

# Cache model theo tiến trình worker để tránh nạp lại nhiều lần giữa các partition
_WORKER_MODEL_CACHE: dict[tuple[str, str], tuple[Any, Any]] = {}


def _resolve_device(device: str) -> str:
    """Chọn thiết bị chạy suy luận ('cuda' hoặc 'cpu')."""
    if device in ("cpu", "cuda"):
        return device
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def _load_hf_model(model_name: str, device: str) -> tuple[Any, Any]:
    """Nạp tokenizer và model phân loại chuỗi (có cache theo worker)."""
    key = (model_name, device)
    if key in _WORKER_MODEL_CACHE:
        return _WORKER_MODEL_CACHE[key]

    import torch
    from transformers import AutoTokenizer

    if device == "cpu":
        torch.set_num_threads(1)

    if model_name == DEFAULT_MODEL_NAME:
        root = visobert.snapshot(local_only=True)
        tokenizer = AutoTokenizer.from_pretrained(root, local_files_only=True)
        model = visobert.load_classifier(root)
    else:
        from transformers import AutoModelForSequenceClassification

        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model, info = AutoModelForSequenceClassification.from_pretrained(
            model_name, output_loading_info=True
        )
        if info["missing_keys"] or info["mismatched_keys"]:
            raise ValueError("Checkpoint thiếu trọng số hoặc không khớp mô hình phân loại.")
    model.eval()
    model.to(device)
    _WORKER_MODEL_CACHE[key] = (tokenizer, model)
    return tokenizer, model


def predownload_model(model_name: str = DEFAULT_MODEL_NAME) -> dict[str, Any]:
    """Kiểm tra mô hình trên CPU trước khi chạy Spark, chỉ trả metadata tổng hợp."""
    if model_name == DEFAULT_MODEL_NAME:
        visobert.snapshot(local_only=False)
    tokenizer, model = _load_hf_model(model_name, "cpu")
    try:
        if model_name != DEFAULT_MODEL_NAME:
            return {}
        tensors = len(model.state_dict())
        if tensors != 201:
            raise ValueError(f"ViSoBERT cần 201 tensor, đã nạp {tensors}.")
        scores = score_texts_with_model(
            ["Pin dùng được hai ngày.", "Giảm giá hôm nay, mua ngay!"], tokenizer, model
        )
        if not np.isfinite(scores).all():
            raise ValueError("ViSoBERT trả về điểm không hữu hạn.")
        log.info("ViSoBERT đã nạp đủ %d tensor, thử suy luận trên CPU thành công.", tensors)
        return {
            "checkpoint_revision": visobert.REVISION, "strict_state_dict": True,
            "tensors": tensors, "loader": "XLMRobertaModel + CLS + Linear(768,2)",
        }
    finally:
        _WORKER_MODEL_CACHE.pop((model_name, "cpu"), None)


def score_texts_with_model(
    texts: list[str],
    tokenizer: Any,
    model: Any,
    device: str = "cpu",
    batch_size: int = DEFAULT_BATCH_SIZE,
    max_length: int = DEFAULT_MAX_LENGTH,
    spam_class_idx: int = 1,
) -> np.ndarray:
    """Chấm xác suất rác (p_spam ∈ [0, 1]) theo mini-batch bằng PyTorch inference_mode."""
    if not texts:
        return np.empty(0, dtype=np.float32)

    import torch

    probs_list: list[np.ndarray] = []
    use_amp = device == "cuda"

    with torch.inference_mode():
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            enc = tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            )
            enc = {k: v.to(device) for k, v in enc.items()}
            if use_amp:
                amp_ctx = (
                    torch.amp.autocast("cuda")
                    if hasattr(torch, "amp") and hasattr(torch.amp, "autocast")
                    else torch.cuda.amp.autocast()
                )
                with amp_ctx:
                    logits = model(**enc).logits
            else:
                logits = model(**enc).logits
            probs = torch.softmax(logits.float(), dim=-1)[:, spam_class_idx]
            probs_list.append(probs.detach().cpu().numpy().astype(np.float32))

    return np.concatenate(probs_list, axis=0)


# ---------------------------------------------------------------- PySpark mapInPandas
def spark_score_reviews_ai(
    spark: "SparkSession",
    reviews_df: "DataFrame",
    model_name: str = DEFAULT_MODEL_NAME,
    device: str = "cpu",
    batch_size: int = DEFAULT_BATCH_SIZE,
    max_length: int = DEFAULT_MAX_LENGTH,
    threshold: float = DEFAULT_THRESHOLD,
    num_partitions: int | None = None,
) -> tuple["DataFrame", dict[str, Any]]:
    """Làm giàu bảng review tầng Silver bằng PySpark mapInPandas, trả bảng Gold không chứa text.

    Tối ưu Big Data:
    1) Lọc bỏ ~60,5% review không có nội dung ngay bằng Spark SQL (không gửi sang Python/PyTorch).
    2) Repartition cân bằng tải giữa các worker.
    3) Dùng mapInPandas (Apache Arrow) để nạp model đúng 1 lần trên mỗi worker process.
    """
    from pyspark.sql import functions as F
    from pyspark.sql import types as T

    out_schema = T.StructType([
        T.StructField("review_id", T.LongType(), False),
        T.StructField("user_id", T.LongType(), False),
        T.StructField("product_id", T.LongType(), False),
        T.StructField("rating", T.IntegerType(), False),
        T.StructField("created_at", T.LongType(), False),
        T.StructField("has_text", T.BooleanType(), False),
        T.StructField("p_spam", T.FloatType(), True),
        T.StructField("ai_flag", T.BooleanType(), False),
    ])

    base = reviews_df.select(
        F.col("review_id").cast("long").alias("review_id"),
        F.col("user_id").cast("long").alias("user_id"),
        F.col("product_id").cast("long").alias("product_id"),
        F.col("rating").cast("int").alias("rating"),
        F.col("created_at").cast("long").alias("created_at"),
        F.trim(F.coalesce(F.col("content").cast("string"), F.lit(""))).alias("_clean_text"),
    )

    has_text_cond = F.length(F.col("_clean_text")) > 0
    non_empty = base.filter(has_text_cond)
    empty = base.filter(~has_text_cond).select(
        "review_id",
        "user_id",
        "product_id",
        "rating",
        "created_at",
        F.lit(False).alias("has_text"),
        F.lit(None).cast("float").alias("p_spam"),
        F.lit(False).alias("ai_flag"),
    )

    # Nếu dùng 1 GPU duy nhất trên Colab/Kaggle, gom về 1 partition để tránh tranh chấp VRAM
    if num_partitions is None:
        num_partitions = 1 if device == "cuda" else max(2, spark.sparkContext.defaultParallelism * 2)
    non_empty = non_empty.repartition(int(num_partitions))

    def _score_partition(batches: Iterator[pd.DataFrame]) -> Iterator[pd.DataFrame]:
        tokenizer, model = _load_hf_model(model_name, device)
        for pdf in batches:
            if pdf.empty:
                continue
            texts = pdf["_clean_text"].astype(str).tolist()
            p_spam = score_texts_with_model(
                texts,
                tokenizer=tokenizer,
                model=model,
                device=device,
                batch_size=batch_size,
                max_length=max_length,
            )
            yield pd.DataFrame({
                "review_id": pdf["review_id"].astype("int64"),
                "user_id": pdf["user_id"].astype("int64"),
                "product_id": pdf["product_id"].astype("int64"),
                "rating": pdf["rating"].astype("int32"),
                "created_at": pdf["created_at"].astype("int64"),
                "has_text": np.ones(len(pdf), dtype=bool),
                "p_spam": p_spam.astype(np.float32),
                "ai_flag": (p_spam >= threshold).astype(bool),
            })

    scored_text = non_empty.mapInPandas(_score_partition, schema=out_schema)
    combined = scored_text.unionByName(empty)
    meta = {
        "model_name": model_name,
        "device": device,
        "batch_size": int(batch_size),
        "max_length": int(max_length),
        "threshold": float(threshold),
        "num_partitions": int(num_partitions),
    }
    return combined, meta


def spark_aggregate_pair_ai(review_ai_df: "DataFrame") -> "DataFrame":
    """Gộp điểm nghi rác AI theo cặp (user_id, product_id) ở tầng Gold bằng Spark SQL."""
    from pyspark.sql import functions as F

    return review_ai_df.groupBy("user_id", "product_id").agg(
        F.max("p_spam").cast("float").alias("max_p_spam"),
        F.avg("p_spam").cast("float").alias("mean_p_spam"),
        F.sum(F.col("has_text").cast("int")).cast("int").alias("n_scored_reviews"),
        F.max(F.col("ai_flag").cast("int")).cast("boolean").alias("any_ai_flag"),
    )


# ---------------------------------------------------------------- Tổng hợp & đối chiếu (không phụ thuộc Spark)
def aggregate_pair_ai_pandas(review_scores: pd.DataFrame) -> pd.DataFrame:
    """Bản pandas tương đương spark_aggregate_pair_ai (dùng cho unit test và kiểm tra parity)."""
    g = review_scores.groupby(["user_id", "product_id"], as_index=False).agg(
        max_p_spam=("p_spam", "max"),
        mean_p_spam=("p_spam", "mean"),
        n_scored_reviews=("has_text", "sum"),
        any_ai_flag=("ai_flag", "any"),
    )
    g["n_scored_reviews"] = g["n_scored_reviews"].astype("int32")
    g["any_ai_flag"] = g["any_ai_flag"].astype(bool)
    return g


def compute_binary_metrics(y_true: np.ndarray, p_score: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    """Tính Precision, Recall, F1, ROC-AUC từ nhãn 0/1 và xác suất (chỉ trả số tổng hợp)."""
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(p_score, dtype=float)
    pred = (p >= threshold).astype(int)

    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    n_pos = int((y == 1).sum())
    n_neg = int((y == 0).sum())
    roc_auc: float | None = None
    if n_pos > 0 and n_neg > 0:
        ranks = rankdata(p)
        roc_auc = round(float((ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)), 4)

    return {
        "n_eval": int(len(y)),
        "n_pos": n_pos,
        "n_neg": n_neg,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "roc_auc": roc_auc,
    }


def _read_manual_labels(path: Path) -> pd.DataFrame:
    """Đọc file nhãn tay (tự nhận ',' hoặc ';'); chỉ lấy review_id, dau_hieu, nhan (KHÔNG đọc content)."""
    with open(path, encoding="utf-8-sig") as f:
        header = f.readline()
    sep = ";" if header.count(";") > header.count(",") else ","
    df = pd.read_csv(path, encoding="utf-8-sig", sep=sep, usecols=["dau_hieu", "review_id", "nhan"])
    df["review_id"] = pd.to_numeric(df["review_id"], errors="coerce")
    df["nhan"] = pd.to_numeric(df["nhan"], errors="coerce")
    df = df.dropna(subset=["review_id", "nhan"])
    df = df[df["nhan"].isin([0, 1])].copy()
    df["review_id"] = df["review_id"].astype("int64")
    df["nhan"] = df["nhan"].astype("int8")
    return df


def summarize_ai_enrichment(
    review_scores: pd.DataFrame,
    review_flags: pd.DataFrame | None = None,
    labels_path: Path | None = None,
    threshold: float = DEFAULT_THRESHOLD,
) -> dict[str, Any]:
    """Tạo bảng tổng hợp toàn bộ kết quả làm giàu AI (chỉ số tổng hợp, tuyệt đối không lộ text/user_id)."""
    df = review_scores.copy()
    has_text = df["has_text"].astype(bool)
    scored = df.loc[has_text].dropna(subset=["p_spam"])
    p = scored["p_spam"].to_numpy(dtype=float)

    n_total = int(len(df))
    n_text = int(len(scored))
    n_empty = n_total - n_text
    n_flagged = int((p >= threshold).sum()) if n_text > 0 else 0

    p_stats: dict[str, Any] = {}
    if n_text > 0:
        p_stats = {
            "mean": round(float(np.mean(p)), 4),
            "median": round(float(np.median(p)), 4),
            "p75": round(float(np.quantile(p, 0.75)), 4),
            "p90": round(float(np.quantile(p, 0.90)), 4),
            "p95": round(float(np.quantile(p, 0.95)), 4),
            "p99": round(float(np.quantile(p, 0.99)), 4),
            "rate_ge_05": round(float(np.mean(p >= 0.5)), 4),
            "rate_ge_07": round(float(np.mean(p >= 0.7)), 4),
            "rate_ge_09": round(float(np.mean(p >= 0.9)), 4),
        }

    # Phân bố theo số sao (1★..5★)
    by_rating: dict[str, dict[str, Any]] = {}
    if "rating" in df.columns:
        for r_val, g in df.groupby("rating"):
            gt = g[g["has_text"].astype(bool)].dropna(subset=["p_spam"])
            n_g_text = int(len(gt))
            n_g_ai = int((gt["p_spam"] >= threshold).sum()) if n_g_text > 0 else 0
            by_rating[str(int(r_val))] = {
                "n_total": int(len(g)),
                "n_with_text": n_g_text,
                "n_ai_flagged": n_g_ai,
                "ai_flag_rate": round(n_g_ai / n_g_text, 4) if n_g_text > 0 else 0.0,
                "mean_p_spam": round(float(gt["p_spam"].mean()), 4) if n_g_text > 0 else 0.0,
            }

    out: dict[str, Any] = {
        "n_reviews_total": n_total,
        "n_reviews_with_text": n_text,
        "n_reviews_empty_text": n_empty,
        "pct_with_text": round(n_text / n_total, 4) if n_total > 0 else 0.0,
        "threshold": float(threshold),
        "n_ai_flagged": n_flagged,
        "pct_ai_flagged_of_text": round(n_flagged / n_text, 4) if n_text > 0 else 0.0,
        "pct_ai_flagged_of_all": round(n_flagged / n_total, 4) if n_total > 0 else 0.0,
        "p_spam_stats": p_stats,
        "by_rating": by_rating,
    }

    # Đối chiếu với 3 cờ thủ công (tầng Gold review_flags)
    if review_flags is not None and not review_flags.empty:
        flag_cols = [c for c in recsys_config.FLAG_NAMES if c in review_flags.columns]
        merged = df[["review_id", "has_text", "p_spam", "ai_flag"]].merge(
            review_flags[["review_id", *flag_cols]],
            on="review_id",
            how="inner",
        )
        any_manual = merged[flag_cols].any(axis=1)
        groups: dict[str, pd.Series] = {c: merged[c].astype(bool) for c in flag_cols}
        groups["any_manual_flag"] = any_manual
        groups["no_manual_flag"] = ~any_manual

        vs_flags: dict[str, dict[str, Any]] = {}
        for name, mask in groups.items():
            sub = merged.loc[mask]
            sub_t = sub[sub["has_text"].astype(bool)].dropna(subset=["p_spam"])
            n_sub_t = int(len(sub_t))
            n_sub_ai = int((sub_t["p_spam"] >= threshold).sum()) if n_sub_t > 0 else 0
            vs_flags[name] = {
                "n_reviews": int(len(sub)),
                "n_with_text": n_sub_t,
                "n_ai_flagged": n_sub_ai,
                "ai_flag_rate": round(n_sub_ai / n_sub_t, 4) if n_sub_t > 0 else 0.0,
                "mean_p_spam": round(float(sub_t["p_spam"].mean()), 4) if n_sub_t > 0 else 0.0,
            }
        out["vs_manual_flags"] = vs_flags

    # Đối chiếu với nhãn tay B1 (nếu file cục bộ tồn tại)
    if labels_path is not None and Path(labels_path).exists():
        lbl = _read_manual_labels(Path(labels_path))
        if not lbl.empty:
            m_lbl = lbl.merge(
                df[["review_id", "has_text", "p_spam"]],
                on="review_id",
                how="inner",
            )
            m_text = m_lbl[m_lbl["has_text"].astype(bool)].dropna(subset=["p_spam"])
            # Gộp theo review_id duy nhất (nếu 1 review thuộc nhiều dấu hiệu thì lấy max nhãn)
            uniq = m_text.groupby("review_id", as_index=False).agg(
                nhan=("nhan", "max"),
                p_spam=("p_spam", "first"),
            )
            vs_labels: dict[str, Any] = {
                "overall_unique_with_text": compute_binary_metrics(
                    uniq["nhan"].to_numpy(), uniq["p_spam"].to_numpy(), threshold=threshold
                ),
                "by_manual_flag": {},
            }
            for flag_name, g in m_text.groupby("dau_hieu"):
                vs_labels["by_manual_flag"][str(flag_name)] = {
                    "manual_rule_precision": round(float(g["nhan"].mean()), 4),
                    "ai_metrics": compute_binary_metrics(
                        g["nhan"].to_numpy(), g["p_spam"].to_numpy(), threshold=threshold
                    ),
                }
            out["vs_manual_labels"] = vs_labels

    return out


# ---------------------------------------------------------------- Benchmark scaling (IE212)
def check_cpu_flags(
    rows: list[tuple[int, bool]], expected_ids: set[int], reference: set[int] | None,
) -> set[int]:
    """Đối chiếu từng cờ theo review_id trong bộ nhớ, không lưu ID vào báo cáo."""
    if len(rows) != len(expected_ids) or {rid for rid, _ in rows} != expected_ids:
        raise ValueError("Mẫu CPU có review trùng, thiếu hoặc khác mẫu gốc.")
    flagged = {rid for rid, flag in rows if flag}
    if reference is not None and flagged != reference:
        raise ValueError(f"Có {len(flagged ^ reference)} review khác cờ giữa các mức CPU.")
    return flagged


def benchmark_ai_core_scaling(
    silver_reviews_pq: Path,
    model_name: str = DEFAULT_MODEL_NAME,
    sample_size: int = 1200,
    cores_list: list[int] | None = None,
    batch_size: int = 32,
    max_length: int = DEFAULT_MAX_LENGTH,
    seed: int = 2026,
    threshold: float = DEFAULT_THRESHOLD,
) -> list[dict[str, Any]]:
    """Đo throughput (review/giây) và speedup của PySpark mapInPandas trên CPU theo 1, 2, 4 cores."""
    max_c = os.cpu_count() or 2
    target_cores = [c for c in (cores_list or [1, 2, 4]) if c <= max_c]
    if not target_cores:
        target_cores = [1]

    # Tạo mẫu cố định các review có nội dung để mọi mức core chạy đúng cùng dữ liệu
    base_pdf = pd.read_parquet(
        silver_reviews_pq,
        columns=["review_id", "user_id", "product_id", "rating", "created_at", "content"],
    )
    non_empty_pdf = base_pdf[base_pdf["content"].fillna("").astype(str).str.strip().str.len() > 0]
    n_take = min(int(sample_size), len(non_empty_pdf))
    sample_pdf = non_empty_pdf.sort_values("review_id").sample(n=n_take, random_state=seed).reset_index(drop=True)
    del base_pdf, non_empty_pdf

    rows: list[dict[str, Any]] = []
    t1: float | None = None
    expected_ids = set(sample_pdf["review_id"].tolist())
    reference = None
    for cores in target_cores:
        spark = build_spark(
            app_name=f"IE212-AI-Scale-{cores}c",
            master=f"local[{cores}]",
            shuffle_partitions=max(4, cores * 2),
        )
        try:
            sdf = spark.createDataFrame(sample_pdf)
            t0 = time.perf_counter()
            scored_df, _ = spark_score_reviews_ai(
                spark,
                sdf,
                model_name=model_name,
                device="cpu",
                batch_size=batch_size,
                max_length=max_length,
                threshold=threshold,
                num_partitions=max(2, cores * 2),
            )
            # Chỉ thu hai cột của mẫu benchmark, không thu văn bản về driver.
            predictions = scored_df.select("review_id", "ai_flag").collect()
            elapsed = round(time.perf_counter() - t0, 3)
            reference = check_cpu_flags(predictions, expected_ids, reference)
            n_flagged = len(reference)
            if t1 is None:
                t1 = elapsed
            speedup = round(t1 / elapsed, 3) if elapsed > 0 else 0.0
            eff = round(speedup / cores, 3) if cores > 0 else 0.0
            throughput = round(n_take / elapsed, 2) if elapsed > 0 else 0.0
            rows.append({
                "cores": int(cores),
                "n_sample": int(n_take),
                "n_ai_flagged": n_flagged,
                "elapsed_s": elapsed,
                "throughput_reviews_per_s": throughput,
                "speedup": speedup,
                "efficiency": eff,
            })
            log.info(
                "AI Scaling local[%d] | n=%d | %.2fs | %.1f rev/s | speedup=%.2fx",
                cores, n_take, elapsed, throughput, speedup,
            )
        finally:
            spark.stop()
    return rows


# ---------------------------------------------------------------- Biểu đồ IE212 (bd4, bd5)
def _style_ax(ax: Any) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", alpha=0.25, linestyle="--")


def plot_ai_enrichment(summary: dict[str, Any], out_dir: Path) -> list[Path]:
    """Xuất biểu đồ IE212: bd4_ai_spark_scaling.png và bd5_ai_enrichment_overview.png."""
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI"]
    plt.rcParams["axes.unicode_minus"] = False
    created: list[Path] = []

    # 1. Biểu đồ bd4: PySpark mapInPandas Throughput & Strong Scaling
    scaling = summary.get("core_scaling") or []
    if scaling:
        fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.7))
        cores = [r["cores"] for r in scaling]
        thr = [r["throughput_reviews_per_s"] for r in scaling]
        speedups = [r["speedup"] for r in scaling]

        bars = axes[0].bar([str(c) for c in cores], thr, color=TEAL, width=0.52)
        for b, v in zip(bars, thr):
            axes[0].annotate(
                f"{v:.1f}",
                (b.get_x() + b.get_width() / 2, b.get_height()),
                ha="center", va="bottom", xytext=(0, 3), textcoords="offset points", color=NAVY,
            )
        axes[0].margins(y=0.18)
        axes[0].set_xlabel("Số lõi CPU")
        axes[0].set_ylabel("Review mỗi giây")
        axes[0].set_title("Thông lượng ViSoBERT", color=NAVY)
        _style_ax(axes[0])

        axes[1].plot(cores, speedups, marker="o", color=TEAL, lw=2, label="Thực tế")
        axes[1].plot(cores, cores, ls="--", color=GREY, lw=1.2, label="Lý tưởng (tuyến tính)")
        axes[1].set_xticks(cores)
        axes[1].set_xlabel("Số lõi CPU")
        axes[1].set_ylabel("Speedup (T₁ / Tₙ)")
        axes[1].set_title("Tăng tốc so với 1 lõi", color=NAVY)
        axes[1].legend(frameon=False)
        _style_ax(axes[1])

        fig.tight_layout()
        p4 = out_dir / "bd4_ai_spark_scaling.png"
        fig.savefig(p4, dpi=200)
        plt.close(fig)
        created.append(p4)

    # 2. Biểu đồ bd5: Đối chiếu AI theo nhóm cờ thủ công & phân bố theo số sao
    vs_flags = summary.get("vs_manual_flags") or {}
    by_rating = summary.get("by_rating") or {}
    if vs_flags or by_rating:
        n_panels = int(bool(vs_flags)) + int(bool(by_rating))
        fig, axes_raw = plt.subplots(1, n_panels, figsize=(4.8 * n_panels, 3.8))
        axes = [axes_raw] if n_panels == 1 else list(axes_raw)
        idx = 0

        if vs_flags:
            ax = axes[idx]
            idx += 1
            order = [k for k in ("dup_content", "promo", "burst", "no_manual_flag") if k in vs_flags]
            labels_map = {
                "dup_content": "Nội dung lặp",
                "promo": "Quảng cáo",
                "burst": "Đăng dồn dập",
                "no_manual_flag": "Không bị gắn cờ",
            }
            xs = [labels_map.get(k, k) for k in order]
            ys = [vs_flags[k]["ai_flag_rate"] * 100.0 for k in order]
            colors = [ORANGE if k != "no_manual_flag" else TEAL for k in order]
            bars = ax.bar(xs, ys, color=colors, width=0.55)
            for b, v in zip(bars, ys):
                ax.annotate(
                    f"{v:.1f}%",
                    (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", xytext=(0, 3), textcoords="offset points", color=NAVY,
                )
            ax.margins(y=0.18)
            ax.set_ylabel("Tỉ lệ AI gắn cờ nghi rác (%)")
            ax.set_title("Theo nhóm quy tắc", color=NAVY)
            ax.tick_params(axis="x", rotation=12)
            _style_ax(ax)

        if by_rating:
            ax = axes[idx]
            stars = sorted(by_rating.keys(), key=lambda s: int(s))
            ys = [by_rating[s]["ai_flag_rate"] * 100.0 for s in stars]
            bars = ax.bar(stars, ys, color=NAVY, width=0.55)
            for b, v in zip(bars, ys):
                ax.annotate(
                    f"{v:.1f}%",
                    (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", xytext=(0, 3), textcoords="offset points", color=NAVY,
                )
            ax.set_xlabel("Số sao đánh giá")
            ax.margins(y=0.18)
            ax.set_ylabel("Tỉ lệ AI gắn cờ nghi rác (%)")
            ax.set_title("Theo số sao", color=NAVY)
            _style_ax(ax)

        fig.tight_layout()
        p5 = out_dir / "bd5_ai_enrichment_overview.png"
        fig.savefig(p5, dpi=200)
        plt.close(fig)
        created.append(p5)

    return created


# ---------------------------------------------------------------- Pipeline tổng
def run_spark_ai_enrichment(
    data_dir: str | Path | None = None,
    results_dir: str | Path | None = None,
    model_name: str = DEFAULT_MODEL_NAME,
    device: str = "auto",
    batch_size: int = DEFAULT_BATCH_SIZE,
    max_length: int = DEFAULT_MAX_LENGTH,
    threshold: float = DEFAULT_THRESHOLD,
    num_partitions: int | None = None,
    master: str = "local[*]",
    labels_path: str | Path | None = None,
    bench_cores: list[int] | None = None,
    bench_sample: int = 1200,
    skip_benchmark: bool = False,
) -> dict[str, Any]:
    """Chạy toàn bộ pipeline làm giàu dữ liệu văn bản bằng PySpark + ViSoBERT (IE212)."""
    paths = resolve_paths(data_dir=data_dir, results_dir=results_dir)
    silver_pq = paths["silver_reviews"] if paths["silver_reviews"].exists() else recsys_config.REVIEWS_CLEAN_PATH
    if not silver_pq.exists():
        raise FileNotFoundError(f"Không tìm thấy bảng review tầng Silver: {silver_pq}")

    resolved_device = _resolve_device(device)
    checkpoint = predownload_model(model_name)

    spark_master = "local[1]" if resolved_device == "cuda" else master
    spark = build_spark("IE212-Spark-AI-Enrichment", master=spark_master)
    t0 = time.perf_counter()
    try:
        rev_df = spark.read.parquet(str(silver_pq))
        scored_df, run_meta = spark_score_reviews_ai(
            spark,
            rev_df,
            model_name=model_name,
            device=resolved_device,
            batch_size=batch_size,
            max_length=max_length,
            threshold=threshold,
            num_partitions=num_partitions,
        )
        paths["gold_dir"].mkdir(parents=True, exist_ok=True)
        scored_df.write.mode("overwrite").parquet(str(paths["gold_review_ai"]))
        # Đọc lại bảng Gold vừa ghi để tổng hợp theo cặp — bảo đảm không chạy lại inference
        saved_review_ai = spark.read.parquet(str(paths["gold_review_ai"]))
        pair_df = spark_aggregate_pair_ai(saved_review_ai)
        pair_df.write.mode("overwrite").parquet(str(paths["gold_pair_ai"]))
        elapsed = round(time.perf_counter() - t0, 3)

        # Đọc bảng Gold vừa ghi (KHÔNG có cột văn bản) để tổng hợp số liệu
        review_scores_pd = pd.read_parquet(paths["gold_review_ai"])
    finally:
        spark.stop()

    review_flags_pd: pd.DataFrame | None = None
    if paths["gold_review_flags"].exists():
        review_flags_pd = pd.read_parquet(paths["gold_review_flags"])

    lbl_p = Path(labels_path) if labels_path is not None else (paths["data_dir"] / "labels" / "mau_gan_nhan.csv")
    summary = summarize_ai_enrichment(
        review_scores_pd,
        review_flags=review_flags_pd,
        labels_path=lbl_p if lbl_p.exists() else None,
        threshold=threshold,
    )
    summary["run_meta"] = {
        **run_meta,
        **checkpoint,
        "spark_master": spark_master,
        "elapsed_s": elapsed,
        "throughput_reviews_per_s": round(summary["n_reviews_with_text"] / elapsed, 2) if elapsed > 0 else 0.0,
        "cpu_count": os.cpu_count(),
    }

    if not skip_benchmark and bench_sample > 0:
        summary["core_scaling"] = benchmark_ai_core_scaling(
            silver_pq,
            model_name=model_name,
            sample_size=bench_sample,
            cores_list=bench_cores,
            batch_size=min(batch_size, 32),
            threshold=threshold,
            max_length=max_length,
        )
    else:
        summary["core_scaling"] = []

    paths["results_dir"].mkdir(parents=True, exist_ok=True)
    out_json = paths["results_dir"] / "ai_enrichment_summary.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    figs = plot_ai_enrichment(summary, paths["figures_dir"])
    log.info(
        "Xong Spark AI Enrichment: %d/%d review có nội dung (%.2fs, %.1f rev/s) → %s + %d hình",
        summary["n_reviews_with_text"],
        summary["n_reviews_total"],
        elapsed,
        summary["run_meta"]["throughput_reviews_per_s"],
        out_json,
        len(figs),
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="PySpark mapInPandas AI Enrichment (IE212)")
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--results-dir", default=None)
    ap.add_argument("--model", default=DEFAULT_MODEL_NAME)
    ap.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    ap.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    ap.add_argument("--max-length", type=int, default=DEFAULT_MAX_LENGTH)
    ap.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    ap.add_argument("--partitions", type=int, default=None)
    ap.add_argument("--master", default="local[*]")
    ap.add_argument("--labels-path", default=None)
    ap.add_argument("--bench-cores", nargs="+", type=int, default=[1, 2, 4])
    ap.add_argument("--bench-sample", type=int, default=1200)
    ap.add_argument("--skip-benchmark", action="store_true")
    args = ap.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    run_spark_ai_enrichment(
        data_dir=args.data_dir,
        results_dir=args.results_dir,
        model_name=args.model,
        device=args.device,
        batch_size=args.batch_size,
        max_length=args.max_length,
        threshold=args.threshold,
        num_partitions=args.partitions,
        master=args.master,
        labels_path=args.labels_path,
        bench_cores=args.bench_cores,
        bench_sample=args.bench_sample,
        skip_benchmark=args.skip_benchmark,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
