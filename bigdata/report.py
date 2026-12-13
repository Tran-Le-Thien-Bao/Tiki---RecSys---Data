"""Kiểm tra kết quả IE212 trước khi xuất các bảng tổng hợp và biểu đồ."""
from __future__ import annotations

import json
import math
import zipfile
from pathlib import Path
from typing import Any

from bigdata.visobert import REVISION

BASE_FILES = (
    "etl_summary.json", "parity_check.json", "spark_als_summary.json",
    "runner_summary.json", "benchmark_summary.json", "ai_enrichment_summary.json",
    "figures/bd1_pandas_vs_spark.png", "figures/bd2_spark_tuning.png",
    "figures/bd3_core_scaling.png", "figures/bd4_ai_spark_scaling.png",
    "figures/bd5_ai_enrichment_overview.png",
)
STAGE1_FILES = ("runner_speedup.json", "figures/bd4_runner_speedup.png")


def read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def check_etl(root: Path) -> dict:
    """Không chấp nhận parity rỗng khi thiếu hai file tham chiếu."""
    parity = read(root / "parity_check.json")
    etl = read(root / "etl_summary.json")
    require(parity == etl["parity"] and parity["all_match"] and not parity["mismatches"]
            and parity["checked_fields"] >= 115 and len(etl["splits"]) == 8,
            "ETL lệch hoặc thiếu dữ liệu tham chiếu. Xem parity_check.json.")
    return etl


def als_table(root: Path) -> list[dict]:
    """Đối chiếu hai thư viện ALS với cả hai tập train."""
    als = read(root / "spark_als_summary.json")
    require(als["seeds"] == [0, 1], "Thiếu seed ALS.")
    rows = []
    for k in (0, 2):
        entry = als["configs"][f"all_{k}core"]
        for suffix, name in [("goc", "Gốc"), ("loc", "Lọc")]:
            score = entry[f"spark_als_ndcg@10_{suffix}"]["mean"]
            ref = entry[f"implicit_als_ref_ndcg@10_{suffix}"]["mean"]
            require(0 < ref <= 1 and ref / 10 <= score <= 1, "Kiểm tra lại NDCG@10 của Spark ALS.")
            rows.append({"k-core": k, "Train": name, "Spark ALS": score, "implicit": ref})
    return rows


def pilot_table(root: Path, baseline: Path) -> list[dict]:
    """Kiểm tra 12 cấu hình, so sánh NDCG@10 gốc và lọc của Popular và ItemKNN."""
    summary = read(root / "runner_summary.json")
    ref = read(baseline)["configs"]
    runs = {r["run_id"]: r for r in summary["runs"]}
    require(summary["mode"] == "spark" and not summary["n_skipped"]
            and len(runs) == summary["n_configs"] == 12, "Pilot thiếu cấu hình hoặc đã dùng cache.")
    rows = []
    for k in (0, 2):
        for model in ("popular", "itemknn", "als"):
            entry = ref[f"all_{k}core"]["models"][model]
            for suffix, metric in [("", "goc"), ("__filter", "loc")]:
                rid = f"{model}__all_{k}core__s0__val{suffix}"
                observed = runs[rid]["mean"]["ndcg@10"]
                expected = entry[f"ndcg@10_{metric}"]["mean"]
                require(0 <= observed <= 1, f"NDCG@10 không hợp lệ ở {rid}.")
                if model != "als":
                    require(round(observed, 4) == round(expected, 4), f"NDCG@10 lệch ở {rid}.")
                rows.append({"Mô hình": model, "k-core": k, "Train": "Lọc" if suffix else "Gốc",
                             "Pilot": expected, "Runner": observed})
    return rows


def benchmark_table(root: Path) -> list[dict]:
    """Kiểm tra số dòng và cờ trước khi so thời gian."""
    bench = read(root / "benchmark_summary.json")
    n = read(root / "etl_summary.json")["counts"]["reviews_unique"]
    results = bench["pandas_vs_spark"]
    require([r["scale"] for r in results] == [1, 5, 10], "Thiếu quy mô benchmark.")
    require(len(bench["spark_tuning"]) == 3 and all(r["status"] == "ok" for r in bench["spark_tuning"]),
            "Thiếu kết quả tối ưu Spark.")
    rows = []
    for r in results:
        a, b = r["pandas"], r["pyspark"]
        require(a["status"] == b["status"] == "ok" and a["n_rows"] == n * r["scale"]
                and a["n_2core"] == b["n_2core"] and a["n_flagged_pairs"] == b["n_flagged_pairs"],
                f"Kiểm tra benchmark ở quy mô {r['scale']}×.")
        rows.append({"Quy mô": r["scale"], "Pandas (s)": a["elapsed_s"], "Spark (s)": b["elapsed_s"],
                     "Tăng tốc": a["elapsed_s"] / b["elapsed_s"]})
    return rows


def check_ai(root: Path) -> dict:
    """Kiểm tra checkpoint, tổng số review, phân bố cờ và mẫu dùng đo CPU."""
    ai = read(root / "ai_enrichment_summary.json")
    meta = ai["run_meta"]
    require(meta["checkpoint_revision"] == REVISION and meta["strict_state_dict"]
            and meta["tensors"] == 201, "Sai phiên bản hoặc thiếu trọng số ViSoBERT.")
    n = read(root / "etl_summary.json")["counts"]["reviews_unique"]
    total = ai["n_reviews_with_text"]
    require(total + ai["n_reviews_empty_text"] == n == ai["n_reviews_total"], "Số review AI lệch ETL.")
    require(0 < ai["n_ai_flagged"] < total, "ViSoBERT chỉ dự đoán một lớp.")
    scale = ai["core_scaling"]
    expected = [c for c in (1, 2, 4) if c <= meta["cpu_count"]]
    require([r["cores"] for r in scale] == expected and all(r["n_sample"] == 1200 for r in scale)
            and len({r["n_ai_flagged"] for r in scale}) == 1, "Kiểm tra lại benchmark CPU ViSoBERT.")
    return ai


def check_b3(baseline: dict, directory: Path) -> None:
    """So NDCG@10 từng cấu hình tất định với summary.json do B3 cung cấp."""
    for run in baseline["runs"]:
        if run["config"]["model"] in ("popular", "itemknn"):
            ref = read(directory / run["run_id"] / "summary.json")
            require(math.isclose(ref["mean"]["ndcg@10"], run["mean"]["ndcg@10"],
                                 rel_tol=0, abs_tol=1e-12), f"Lệch B3 ở {run['run_id']}.")


def compare_stage1(reports: dict[str, dict]) -> dict:
    """Đối chiếu cùng danh sách run_id và metric tất định giữa các cách chạy."""
    require(set(reports) == {"sequential", "spark_1", "spark_2", "spark_4"}, "Thiếu lượt đo Stage 1.")
    ref = reports["sequential"]
    ids = {r["run_id"] for r in ref["runs"]}
    scores = {r["run_id"]: r["mean"]["ndcg@10"] for r in ref["runs"]
              if r["config"]["model"] in ("popular", "itemknn")}
    timings = {}
    for key, item in reports.items():
        indexed = {r["run_id"]: r for r in item["runs"]}
        require(not item["n_skipped"] and item["elapsed_s"] > 0 and indexed.keys() == ids
                and len(ids) == len(item["runs"]) == item["n_configs"], f"Lượt đo {key} không đầy đủ.")
        require(bool(scores) and all(math.isclose(indexed[rid]["mean"]["ndcg@10"], value,
                rel_tol=0, abs_tol=1e-12) for rid, value in scores.items()), f"Metric khác ở {key}.")
        timings[key] = item["elapsed_s"]
    return {"n_configs": len(ids), "elapsed_s": timings,
            "speedup": {k: timings["sequential"] / t for k, t in timings.items() if k != "sequential"},
            "metrics_identical_popular_itemknn": True}


def save_stage1(root: Path, result: dict) -> None:
    """Biểu đồ riêng của Runner, không ghi đè biểu đồ tăng tốc AI."""
    import matplotlib.pyplot as plt

    values = [result["speedup"][f"spark_{k}"] for k in (1, 2, 4)]
    fig, ax = plt.subplots(figsize=(7, 3.6), layout="constrained")
    bars = ax.bar(["1 lõi", "2 lõi", "4 lõi"], values, width=0.5, color="#0F7C8C")
    ax.bar_label(bars, fmt="%.2f×", padding=3)
    ax.axhline(1, color="#14213D", linestyle="--", label="Tuần tự")
    ax.set(title=f"Runner Stage 1 · {result['n_configs']} cấu hình", ylabel="Tăng tốc so với tuần tự")
    ax.margins(y=0.2)
    ax.legend()
    fig.savefig(root / STAGE1_FILES[1], dpi=200)
    plt.close(fig)
    (root / STAGE1_FILES[0]).write_text(json.dumps(result, indent=2), encoding="utf-8")


def export_results(root: Path, dest: Path, stage1: bool = False) -> None:
    """Chỉ đóng gói các file được phép, không duyệt đệ quy thư mục kết quả."""
    names = BASE_FILES + (STAGE1_FILES if stage1 else ())
    for name in names:
        if not (root / name).stat().st_size:
            raise ValueError(f"File rỗng: {name}")
    tmp = dest.with_suffix(".zip.part")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.write(root / name, f"results/bigdata/{name}")
    with zipfile.ZipFile(tmp) as archive:
        require(archive.testzip() is None, "ZIP bị lỗi.")
    tmp.replace(dest)
