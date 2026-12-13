"""Kiểm tra notebook IE212, không tải dữ liệu hay mô hình từ mạng."""
import json
import zipfile
from pathlib import Path

import pytest


def test_visobert_exact_checkpoint(tmp_path):
    """CLS đi qua đúng một lớp tuyến tính và không được thiếu bất kỳ trọng số nào."""
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from safetensors.torch import save_file
    from transformers import XLMRobertaConfig, XLMRobertaModel

    from bigdata.visobert import load_classifier

    config = XLMRobertaConfig(
        vocab_size=24, num_hidden_layers=1, hidden_size=8, intermediate_size=16,
        num_attention_heads=2, id2label={0: "Non-spam", 1: "Spam"},
    )
    config.save_pretrained(tmp_path)
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(2026)
        encoder = XLMRobertaModel(config).eval()
    weights = {f"encoder.{name}": t for name, t in encoder.state_dict().items()}
    weights["classifier.weight"] = torch.eye(2, 8)
    weights["classifier.bias"] = torch.tensor([0.25, -0.5])
    path = tmp_path / "model.safetensors"
    save_file(weights, path)
    inputs = {"input_ids": torch.tensor([[0, 8, 2], [0, 3, 2]])}
    model = load_classifier(tmp_path)
    assert not model.training
    expected = encoder(**inputs).last_hidden_state[:, 0, :2] + weights["classifier.bias"]
    torch.testing.assert_close(model(**inputs).logits, expected)
    del weights["classifier.bias"]
    save_file(weights, path)
    with pytest.raises(RuntimeError, match="classifier.bias"):
        load_classifier(tmp_path)


def test_different_flagged_reviews_with_equal_counts_are_rejected():
    from bigdata.spark_ai import check_cpu_flags

    flags = check_cpu_flags([(11, True), (22, False)], {11, 22}, None)
    assert check_cpu_flags([(22, False), (11, True)], {11, 22}, flags) == flags
    with pytest.raises(ValueError):
        check_cpu_flags([(11, False), (22, True)], {11, 22}, flags)
    with pytest.raises(ValueError):
        check_cpu_flags([(11, False), (11, False)], {11, 22}, None)


def test_notebook_compiles_without_saved_results():
    path = Path(__file__).parents[2] / "bigdata/notebooks/ie212_colab.ipynb"
    notebook = json.loads(path.read_text(encoding="utf-8"))
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            assert cell["outputs"] == [] and cell["execution_count"] is None
            compile("".join(cell["source"]), path.name, "exec")


def test_zip_only_exports_aggregate_results(tmp_path):
    from bigdata.report import BASE_FILES, export_results

    (tmp_path / "figures").mkdir()
    for name in BASE_FILES:
        (tmp_path / name).write_bytes(b"{}" if name.endswith(".json") else b"\x89PNG\r\n\x1a\n")
    for other in ("per_user.parquet", "mau_gan_nhan.csv", "old.json", "runner_speedup.json"):
        (tmp_path / other).write_text("PRIVATE")
    dest = tmp_path / "result.zip"
    export_results(tmp_path, dest)
    with zipfile.ZipFile(dest) as archive:
        assert len(archive.namelist()) == 11
        assert all(b"PRIVATE" not in archive.read(n) for n in archive.namelist())
    (tmp_path / "parity_check.json").unlink()
    with pytest.raises(FileNotFoundError):
        export_results(tmp_path, dest)


def test_stage1_comparison_checks_run_ids_and_metrics():
    from bigdata.report import compare_stage1

    def report(value):
        return {"n_skipped": 0, "n_configs": 2, "elapsed_s": 5.0, "runs": [
            {"run_id": name, "config": {"model": name}, "mean": {"ndcg@10": value}}
            for name in ("popular", "itemknn")
        ]}

    runs = {k: report(0.1) for k in ("sequential", "spark_1", "spark_2", "spark_4")}
    runs["spark_4"]["runs"].reverse()
    assert compare_stage1(runs)["speedup"]["spark_4"] == 1.0
    runs["spark_2"]["n_skipped"] = 1
    with pytest.raises(ValueError):
        compare_stage1(runs)
    runs["spark_2"] = report(0.15)
    with pytest.raises(ValueError):
        compare_stage1(runs)


def test_ai_report_detects_broken_checkpoint_and_collapsed_predictions(tmp_path):
    from bigdata.report import check_ai
    from bigdata.visobert import REVISION

    (tmp_path / "etl_summary.json").write_text(json.dumps({"counts": {"reviews_unique": 1500}}))
    path = tmp_path / "ai_enrichment_summary.json"
    summary = {
        "n_reviews_total": 1500, "n_reviews_with_text": 1200, "n_reviews_empty_text": 300,
        "n_ai_flagged": 1200,
        "run_meta": {"cpu_count": 4, "checkpoint_revision": REVISION,
                     "strict_state_dict": True, "tensors": 201},
        "core_scaling": [{"cores": k, "n_sample": 1200, "n_ai_flagged": 20} for k in (1, 2, 4)],
    }
    path.write_text(json.dumps(summary))
    with pytest.raises(ValueError):
        check_ai(tmp_path)
    summary["n_ai_flagged"] = 20
    path.write_text(json.dumps(summary))
    assert check_ai(tmp_path)["n_ai_flagged"] == 20
    summary["run_meta"]["strict_state_dict"] = False
    path.write_text(json.dumps(summary))
    with pytest.raises(ValueError):
        check_ai(tmp_path)


def test_b3_reference_compares_ndcg_per_run(tmp_path):
    from bigdata.report import check_b3

    item = {"run_id": "popular-test", "config": {"model": "popular"}, "mean": {"ndcg@10": 0.03}}
    path = tmp_path / "popular-test" / "summary.json"
    path.parent.mkdir()
    path.write_text(json.dumps(item))
    check_b3({"runs": [item]}, tmp_path)
    item["mean"]["ndcg@10"] = 0.02
    with pytest.raises(ValueError):
        check_b3({"runs": [item]}, tmp_path)
