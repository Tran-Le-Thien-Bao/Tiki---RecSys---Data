"""Test kiểm tra chất lượng kết quả Stage 2 (`scripts/stage2_audit.py`) trên thư mục giả."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from recsys.experiments.stage2 import STAGE2B_MITIGATIONS, resolve_effective_params
from recsys.mitigation.esar import esar_params
from recsys.schema import RunConfig
from scripts import stage2_audit

LOCKED_COMMIT = "deadbeef1234"
N_REAL_USERS = 1000


def _write_valid_run(
    root: Path,
    cfg: RunConfig,
    *,
    commit: str = LOCKED_COMMIT,
    device: str | None = None,
    n_users: int = 10,
    n_real_users: int = N_REAL_USERS,
    ndcg_val: float = 0.25,
    hit_val: float = 0.10,
    macro_hit_val: float = 0.15,
    extra_user_cols: dict[str, Any] | None = None,
    summary_overrides: dict[str, Any] | None = None,
    skip_files: set[str] | None = None,
) -> Path:
    """Tạo một thư mục lượt chạy hợp lệ đủ 4 tệp trong `tmp_path`."""
    exp_dev = device if device is not None else ("cuda" if cfg.model in ("bpr", "mf_bce") else "cpu")
    eff_params = resolve_effective_params(cfg, device=exp_dev)
    run_dir = root / cfg.stage / cfg.run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    skip = skip_files or set()

    pu_data: dict[str, Any] = {
        "user_hash": [f"h_{i:03d}" for i in range(n_users)],
        "is_warm": [True] * n_users,
        "n_truth": [1] * n_users,
        "ndcg@10": [ndcg_val] * n_users,
        "recall@10": [ndcg_val] * n_users,
        "hit@10": [hit_val] * n_users,
    }
    if extra_user_cols:
        pu_data.update(extra_user_cols)
    pu_df = pd.DataFrame(pu_data)
    put_df = pd.DataFrame({"user_hash": pu_data["user_hash"], "hit_unpop@10": [hit_val] * n_users})
    pth_df = pd.DataFrame({
        "product_id": [100, 101],
        "group": ["unpopular", "mid"],
        "in_train_fit": [True, True],
        "denom": [n_users, n_users],
        "hits@10": [1, 2],
        "hit_rate@10": [macro_hit_val, macro_hit_val],
    })

    if "per_user.parquet" not in skip:
        pu_df.to_parquet(run_dir / "per_user.parquet", index=False)
    if "per_user_targets.parquet" not in skip:
        put_df.to_parquet(run_dir / "per_user_targets.parquet", index=False)
    if "per_target_hits.parquet" not in skip:
        pth_df.to_parquet(run_dir / "per_target_hits.parquet", index=False)

    n_fake = 0 if cfg.attack is None else max(1, int(round(cfg.attack_level * n_real_users)))
    summary: dict[str, Any] = {
        "run_id": cfg.run_id,
        "config": cfg.to_dict(),
        "effective_params": eff_params,
        "device": exp_dev,
        "mitigation_params": esar_params(cfg.mitigation),
        "git_commit": commit,
        "n_eval_users": n_users,
        "n_fake_profiles": n_fake,
        "metrics": {
            "ndcg@10": ndcg_val,
            "recall@10": ndcg_val,
            "hit@10": hit_val,
            "macro_hit@10": macro_hit_val,
        },
    }
    if summary_overrides:
        summary.update(summary_overrides)
    if "summary.json" not in skip:
        (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return run_dir


def _sample_configs() -> list[RunConfig]:
    return [
        RunConfig(stage="stage2", model="popular", seed=0, eval_split="test"),
        RunConfig(stage="stage2", model="mf_bce", seed=0, eval_split="test"),
        RunConfig(stage="stage2", model="mf_bce", seed=0, attack="observed", attack_level=0.05,
                  mitigation="rce", eval_split="test"),
    ]


def test_build_expected_configs_counts_and_extra() -> None:
    """Danh sách kỳ vọng chuẩn 3 seed = 90 (2a) + 21*len(STAGE2B_MITIGATIONS) (2b) + 12 (M0) và cộng thêm được extra_configs."""
    cfgs = stage2_audit.build_expected_configs(star="all", k=0, eval_split="test", seeds=(0, 1, 2))
    expected_base = 90 + len(STAGE2B_MITIGATIONS) * 21 + 12
    assert len(cfgs) == expected_base

    extra_mech = [
        RunConfig(stage="stage2", model="mf_bce", star="all", k=0, seed=s,
                  attack="mech_observed", attack_level=0.05, mitigation="trust", eval_split="test")
        for s in (0, 1, 2)
    ]
    cfgs_with_extra = stage2_audit.build_expected_configs(
        star="all", k=0, eval_split="test", seeds=(0, 1, 2), extra_configs=extra_mech,
    )
    assert len(cfgs_with_extra) == expected_base + 3


def test_audit_passes_on_valid_runs(tmp_path: Path) -> None:
    cfgs = _sample_configs()
    for c in cfgs:
        _write_valid_run(tmp_path, c)

    rep = stage2_audit.audit_stage2(
        root=tmp_path, eval_split="test", expected_commit=LOCKED_COMMIT,
        expected_configs=cfgs, n_real_users=N_REAL_USERS,
    )
    assert rep["passed"] is True
    assert rep["n_errors"] == 0
    assert rep["n_passed_runs"] == len(cfgs)
    md = stage2_audit.render_audit_markdown(rep)
    assert "ĐẠT" in md


@pytest.mark.parametrize("case,expected_code", [
    ("missing_run", "missing_run"),
    ("missing_file", "missing_files"),
    ("unknown_commit", "invalid_git_commit"),
    ("wrong_commit", "git_commit_mismatch"),
    ("wrong_split", "eval_split_mismatch"),
    ("wrong_device", "device_mismatch"),
    ("wrong_params", "effective_params_mismatch"),
    ("wrong_mitigation_params", "mitigation_params_mismatch"),
    ("inconsistent_users", "inconsistent_n_eval_users"),
    ("non_finite", "non_finite_metrics"),
    ("out_of_range", "metric_out_of_range"),
    ("macro_hit_mismatch", "macro_hit_mismatch"),
    ("ndcg_mismatch", "ndcg_mismatch"),
    ("wrong_fake_profiles", "fake_profiles_mismatch"),
    ("forbidden_col", "forbidden_columns"),
    ("extra_run", "extra_run"),
])
def test_audit_catches_every_error_type(tmp_path: Path, case: str, expected_code: str) -> None:
    """Mỗi loại lỗi chặn đều bị phát hiện đúng mã lỗi."""
    cfgs = _sample_configs()
    c_pop, c_mf, c_atk = cfgs
    _write_valid_run(tmp_path, c_pop)
    _write_valid_run(tmp_path, c_mf)
    _write_valid_run(tmp_path, c_atk)

    if case == "missing_run":
        for f in (tmp_path / "stage2" / c_atk.run_id).iterdir():
            f.unlink()
        (tmp_path / "stage2" / c_atk.run_id).rmdir()
    elif case == "missing_file":
        (tmp_path / "stage2" / c_mf.run_id / "per_user_targets.parquet").unlink()
    elif case == "unknown_commit":
        _write_valid_run(tmp_path, c_mf, commit="unknown")
    elif case == "wrong_commit":
        _write_valid_run(tmp_path, c_mf, commit="0000000")
    elif case == "wrong_split":
        bad_cfg = {**c_mf.to_dict(), "eval_split": "val"}
        _write_valid_run(tmp_path, c_mf, summary_overrides={"config": bad_cfg})
    elif case == "wrong_device":
        _write_valid_run(tmp_path, c_mf, device="cpu")
    elif case == "wrong_params":
        _write_valid_run(tmp_path, c_mf, summary_overrides={"effective_params": {"factors": 16, "device": "cuda"}})
    elif case == "wrong_mitigation_params":
        _write_valid_run(tmp_path, c_mf, summary_overrides={"mitigation_params": {"alpha": 2.0}})
    elif case == "inconsistent_users":
        _write_valid_run(tmp_path, c_mf, n_users=12)
    elif case == "non_finite":
        _write_valid_run(tmp_path, c_mf, summary_overrides={
            "metrics": {"ndcg@10": 0.25, "hit@10": 0.10, "macro_hit@10": 0.15, "extra@10": float("nan")},
        })
    elif case == "out_of_range":
        _write_valid_run(tmp_path, c_mf, hit_val=1.2)
    elif case == "macro_hit_mismatch":
        _write_valid_run(tmp_path, c_mf, summary_overrides={
            "metrics": {"ndcg@10": 0.25, "hit@10": 0.10, "macro_hit@10": 0.99},
        })
    elif case == "ndcg_mismatch":
        _write_valid_run(tmp_path, c_mf, summary_overrides={
            "metrics": {"ndcg@10": 0.99, "hit@10": 0.10, "macro_hit@10": 0.15},
        })
    elif case == "wrong_fake_profiles":
        _write_valid_run(tmp_path, c_atk, summary_overrides={"n_fake_profiles": 999})
    elif case == "forbidden_col":
        _write_valid_run(tmp_path, c_mf, extra_user_cols={"user_id": list(range(10))})
    elif case == "extra_run":
        extra = RunConfig(stage="stage2", model="als", seed=9, eval_split="test")
        _write_valid_run(tmp_path, extra)

    rep = stage2_audit.audit_stage2(
        root=tmp_path, eval_split="test", expected_commit=LOCKED_COMMIT,
        expected_configs=cfgs, n_real_users=N_REAL_USERS,
    )
    assert rep["passed"] is False
    assert expected_code in rep["error_counts"], f"Thiếu {expected_code}, nhận {rep['error_counts']}"


def test_compare_run_dirs_reports_exact_max_diffs(tmp_path: Path) -> None:
    cfg = RunConfig(stage="stage2", model="popular", seed=0, eval_split="test")
    dir_a = _write_valid_run(tmp_path / "a", cfg, ndcg_val=0.25, hit_val=0.10, macro_hit_val=0.15)
    dir_b = _write_valid_run(tmp_path / "b", cfg, ndcg_val=0.25, hit_val=0.10, macro_hit_val=0.15)

    same = stage2_audit.compare_run_dirs(dir_a, dir_b)
    assert same["max_overall_diff"] == pytest.approx(0.0, abs=1e-12)

    dir_c = _write_valid_run(tmp_path / "c", cfg, ndcg_val=0.26, hit_val=0.10, macro_hit_val=0.18)
    # Đảo thứ tự dòng per_user ở dir_c để bảo đảm so theo khóa user_hash
    pu_c = pd.read_parquet(dir_c / "per_user.parquet").iloc[::-1].reset_index(drop=True)
    pu_c.to_parquet(dir_c / "per_user.parquet", index=False)

    diff = stage2_audit.compare_run_dirs(dir_a, dir_c)
    assert diff["summary_metrics_max_diff"]["ndcg@10"] == pytest.approx(0.01, abs=1e-9)
    assert diff["summary_metrics_max_diff"]["macro_hit@10"] == pytest.approx(0.03, abs=1e-9)
    assert diff["per_user_max_diff"]["ndcg@10"] == pytest.approx(0.01, abs=1e-9)
    assert diff["per_target_max_diff"]["hit_rate@10"] == pytest.approx(0.03, abs=1e-9)
    assert diff["max_overall_diff"] == pytest.approx(0.03, abs=1e-9)

    # Lệch tập khóa user_hash phải báo ValueError
    dir_d = _write_valid_run(tmp_path / "d", cfg, n_users=8)
    with pytest.raises(ValueError, match="user_hash"):
        stage2_audit.compare_run_dirs(dir_a, dir_d)


def test_audit_esar_params_checked_and_cli_includes_2m(tmp_path: Path) -> None:
    """Lượt ESAR đúng tham số khóa thì đạt; cờ --include-2m cộng đủ 72 lượt của phần 2m khi chạy 3 seed."""
    cfg = RunConfig(stage="stage2", model="mf_bce", seed=0, mitigation="esar_v2", eval_split="test")
    _write_valid_run(tmp_path, cfg)
    rep = stage2_audit.audit_stage2(root=tmp_path, eval_split="test", expected_commit=LOCKED_COMMIT,
                                    expected_configs=[cfg], n_real_users=N_REAL_USERS)
    assert rep["passed"] is True

    out = [tmp_path / "a.json", tmp_path / "b.json"]
    for path, flags in zip(out, ([], ["--include-2m"])):
        stage2_audit.main(["--root", str(tmp_path), "--eval-split", "test", "--seeds", "0", "1", "2",
                           "--out-json", str(path), "--out-md", str(tmp_path / "x.md"), *flags])
    n = [json.loads(p.read_text(encoding="utf-8"))["n_expected_runs"] for p in out]
    assert n == [228, 300]


def test_cli_exit_code_nonzero_on_errors_and_writes_outputs(tmp_path: Path) -> None:
    out_json = tmp_path / "audit.json"
    out_md = tmp_path / "audit.md"
    code = stage2_audit.main([
        "--root", str(tmp_path),
        "--eval-split", "test",
        "--seeds", "0",
        "--expected-commit", LOCKED_COMMIT,
        "--out-json", str(out_json),
        "--out-md", str(out_md),
    ])
    assert code == 1
    assert out_json.exists() and out_md.exists()
    parsed = json.loads(out_json.read_text(encoding="utf-8"))
    assert parsed["passed"] is False
    assert "KHÔNG ĐẠT" in out_md.read_text(encoding="utf-8")
