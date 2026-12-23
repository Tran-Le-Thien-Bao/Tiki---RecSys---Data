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

    # Căn chỉnh denom <= n_users và hits/denom == hit_rate
    denom = n_users
    if n_users == 10 and abs(macro_hit_val - 0.15) < 1e-9:
        h0, h1 = 1, 2
    else:
        total_hits = macro_hit_val * denom * 2.0
        h0 = int(total_hits // 2)
        h1 = int(round(total_hits - h0))

    if 0.0 <= hit_val <= 1.0:
        unpop_vec = [1.0] * min(h0, n_users) + [0.0] * max(0, n_users - h0)
        mid_vec = [1.0] * min(h1, n_users) + [0.0] * max(0, n_users - h1)
        hit_vec = [1.0 if (u == 1.0 or m == 1.0) else 0.0 for u, m in zip(unpop_vec, mid_vec)]
        actual_hit_mean = float(sum(hit_vec) / n_users)
        actual_unpop_mean = float(sum(unpop_vec) / n_users)
        actual_mid_mean = float(sum(mid_vec) / n_users)
    else:
        unpop_vec = [0.0] * n_users
        mid_vec = [0.0] * n_users
        hit_vec = [hit_val] * n_users
        actual_hit_mean = float(hit_val)
        actual_unpop_mean = 0.0
        actual_mid_mean = 0.0

    pu_data: dict[str, Any] = {
        "user_hash": [f"h_{i:03d}" for i in range(n_users)],
        "is_warm": [True] * n_users,
        "n_truth": [1] * n_users,
        "ndcg@10": [ndcg_val] * n_users,
        "recall@10": [ndcg_val] * n_users,
        "target_score@0": [0.7] * n_users,
        "hit@10": hit_vec,
    }
    if extra_user_cols:
        pu_data.update(extra_user_cols)
    pu_df = pd.DataFrame(pu_data)
    put_df = pd.DataFrame({
        "user_hash": pu_data["user_hash"],
        "hit_unpop@10": unpop_vec,
        "hit_mid@10": mid_vec,
    })
    pth_df = pd.DataFrame({
        "product_id": [100, 101],
        "group": ["unpopular", "mid"],
        "in_train_fit": [True, True],
        "denom": [denom, denom],
        "hits@10": [h0, h1],
        "hit_rate@10": [h0 / denom, h1 / denom],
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
        "t_val": 1_700_000_000,
        "n_eval_users": n_users,
        "n_fake_profiles": n_fake,
        "per_target_hits": pth_df.to_dict(orient="records"),
        "metrics": {
            "ndcg@10": ndcg_val,
            "recall@10": ndcg_val,
            "hit@10": actual_hit_mean,
            "hit_unpop@10": actual_unpop_mean,
            "hit_mid@10": actual_mid_mean,
            "macro_hit@10": float((h0 + h1) / (2.0 * denom)),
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


@pytest.mark.parametrize("case,code", [
    ("target_score@0", "missing_user_column"),
    ("recall@10", "missing_user_column"),
    ("swap", "group_hit_mismatch"),
    ("summary", "group_mean_mismatch"),
    ("null", "invalid_user_hash"),
    ("blank", "invalid_user_hash"),
])
def test_v3_audit_and_report_reject_incomplete_or_inconsistent_rows(tmp_path, case, code):
    from recsys.experiments.stage2_report import _load_run

    cfg = _sample_configs()[0]
    d = _write_valid_run(tmp_path, cfg)
    users, groups = d / "per_user.parquet", d / "per_user_targets.parquet"
    u, g = pd.read_parquet(users), pd.read_parquet(groups)
    if case == "swap":  # Tổng mỗi cột giữ nguyên nhưng hit thuộc người khác
        g["hit_unpop@10"] = g["hit_unpop@10"].iloc[::-1].to_numpy()
    elif case == "summary":
        path = d / "summary.json"
        s = json.loads(path.read_bytes())
        s["metrics"]["hit_mid@10"] = 0.7
        path.write_text(json.dumps(s), encoding="utf-8")
    elif case in ("null", "blank"):
        u.loc[0, "user_hash"] = g.loc[0, "user_hash"] = None if case == "null" else " "
    else:
        u = u.drop(columns=case)
    u.to_parquet(users, index=False)
    g.to_parquet(groups, index=False)
    rep = stage2_audit.audit_stage2(tmp_path, expected_configs=[cfg], expected_commit=LOCKED_COMMIT)
    assert code in rep["error_counts"]
    with pytest.raises(ValueError, match=cfg.run_id):
        _load_run(tmp_path, cfg, require_target_files=True)


def test_v3_hit_or_allows_overlap_reordering_and_missing_score_value(tmp_path):
    cfg = _sample_configs()[0]
    d = _write_valid_run(
        tmp_path, cfg, macro_hit_val=0.10,
        extra_user_cols={"target_score@0": [float("nan")] + [0.2] * 9},
    )
    path = d / "per_user_targets.parquet"
    pd.read_parquet(path).iloc[::-1].to_parquet(path, index=False)
    rep = stage2_audit.audit_stage2(tmp_path, expected_configs=[cfg], expected_commit=LOCKED_COMMIT)
    assert rep["passed"], rep["errors"]


def test_v4_audit_catches_user_target_hit_inconsistency(tmp_path: Path) -> None:
    """P1: 0 người trúng nhóm mid nhưng sản phẩm mid ghi 2 lượt trúng phải bị chặn."""
    cfg = _sample_configs()[0]
    d = _write_valid_run(tmp_path, cfg, macro_hit_val=0.15)
    ut_p = d / "per_user_targets.parquet"
    u_p = d / "per_user.parquet"
    s_p = d / "summary.json"
    ut = pd.read_parquet(ut_p)
    u = pd.read_parquet(u_p)
    ut["hit_mid@10"] = 0.0
    u["hit@10"] = ut["hit_unpop@10"].to_numpy(dtype=float)
    ut.to_parquet(ut_p, index=False)
    u.to_parquet(u_p, index=False)
    s = json.loads(s_p.read_text(encoding="utf-8"))
    s["metrics"]["hit_mid@10"] = 0.0
    s["metrics"]["hit@10"] = float(u["hit@10"].mean())
    s_p.write_text(json.dumps(s), encoding="utf-8")

    rep = stage2_audit.audit_stage2(tmp_path, expected_configs=[cfg], expected_commit=LOCKED_COMMIT)
    assert rep["passed"] is False
    assert "user_target_hit_inconsistency" in rep["error_counts"]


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
    ("recall_mismatch", "recall_mismatch"),
    ("wrong_fake_profiles", "fake_profiles_mismatch"),
    ("forbidden_col", "forbidden_columns"),
    ("extra_run", "extra_run"),
    ("corrupt_per_user_targets", "parquet_read_error"),
    ("empty_file", "empty_file"),
    ("missing_run_id", "run_id_mismatch"),
    ("forged_config", "config_mismatch"),
    ("invalid_t_val", "invalid_t_val"),
    ("duplicate_user_hash", "duplicate_user_hash"),
    ("duplicate_target_id", "duplicate_target_id"),
    ("target_rate_mismatch", "target_rate_mismatch"),
    ("hit_mismatch", "hit_mismatch"),
    ("user_targets_mismatch", "user_targets_mismatch"),
    ("nan_in_per_target", "invalid_target_stats"),
    ("nan_in_per_user", "non_finite_per_user"),
    ("extra_file_in_run", "extra_file"),
    ("extra_file_top", "extra_file"),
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
            "metrics": {"ndcg@10": 0.99, "recall@10": 0.25, "hit@10": 0.10, "macro_hit@10": 0.15},
        })
    elif case == "recall_mismatch":
        _write_valid_run(tmp_path, c_mf, summary_overrides={
            "metrics": {"ndcg@10": 0.25, "recall@10": 0.99, "hit@10": 0.10, "macro_hit@10": 0.15},
        })
    elif case == "wrong_fake_profiles":
        _write_valid_run(tmp_path, c_atk, summary_overrides={"n_fake_profiles": 999})
    elif case == "forbidden_col":
        _write_valid_run(tmp_path, c_mf, extra_user_cols={"user_id": list(range(10))})
    elif case == "extra_run":
        extra = RunConfig(stage="stage2", model="als", seed=9, eval_split="test")
        _write_valid_run(tmp_path, extra)
    elif case == "corrupt_per_user_targets":
        (tmp_path / "stage2" / c_mf.run_id / "per_user_targets.parquet").write_bytes(b"not-a-parquet")
    elif case == "empty_file":
        (tmp_path / "stage2" / c_mf.run_id / "per_user_targets.parquet").write_bytes(b"")
    elif case == "missing_run_id":
        p = tmp_path / "stage2" / c_mf.run_id / "summary.json"
        s = json.loads(p.read_text(encoding="utf-8"))
        s.pop("run_id")
        p.write_text(json.dumps(s), encoding="utf-8")
    elif case == "forged_config":
        bad_cfg = {**c_mf.to_dict(), "seed": 99}
        _write_valid_run(tmp_path, c_mf, summary_overrides={"config": bad_cfg})
    elif case == "invalid_t_val":
        _write_valid_run(tmp_path, c_mf, summary_overrides={"t_val": 0})
    elif case == "duplicate_user_hash":
        p = tmp_path / "stage2" / c_mf.run_id / "per_user.parquet"
        df = pd.read_parquet(p)
        df.loc[1, "user_hash"] = df.loc[0, "user_hash"]
        df.to_parquet(p, index=False)
    elif case == "duplicate_target_id":
        p = tmp_path / "stage2" / c_mf.run_id / "per_target_hits.parquet"
        df = pd.read_parquet(p)
        df.loc[1, "product_id"] = df.loc[0, "product_id"]
        df.to_parquet(p, index=False)
    elif case == "target_rate_mismatch":
        p = tmp_path / "stage2" / c_mf.run_id / "per_target_hits.parquet"
        df = pd.read_parquet(p)
        df.loc[0, "hit_rate@10"] = 0.99
        df.to_parquet(p, index=False)
    elif case == "hit_mismatch":
        p = tmp_path / "stage2" / c_mf.run_id / "per_user.parquet"
        df = pd.read_parquet(p)
        df["hit@10"] = 0.0
        df.to_parquet(p, index=False)
    elif case == "user_targets_mismatch":
        p = tmp_path / "stage2" / c_mf.run_id / "per_user_targets.parquet"
        df = pd.read_parquet(p)
        df.loc[0, "user_hash"] = "h_other"
        df.to_parquet(p, index=False)
    elif case == "nan_in_per_target":
        p = tmp_path / "stage2" / c_mf.run_id / "per_target_hits.parquet"
        df = pd.read_parquet(p)
        df.loc[0, "hit_rate@10"] = float("nan")
        df.to_parquet(p, index=False)
    elif case == "nan_in_per_user":
        p = tmp_path / "stage2" / c_mf.run_id / "per_user.parquet"
        df = pd.read_parquet(p)
        df.loc[0, "ndcg@10"] = float("nan")
        df.to_parquet(p, index=False)
    elif case == "extra_file_in_run":
        (tmp_path / "stage2" / c_mf.run_id / "stray.txt").write_text("junk", encoding="utf-8")
    elif case == "extra_file_top":
        (tmp_path / "stage2" / "stray_top.txt").write_text("junk", encoding="utf-8")

    rep = stage2_audit.audit_stage2(
        root=tmp_path, eval_split="test", expected_commit=LOCKED_COMMIT,
        expected_configs=cfgs, n_real_users=N_REAL_USERS,
    )
    assert rep["passed"] is False
    assert expected_code in rep["error_counts"], f"Thiếu {expected_code}, nhận {rep['error_counts']}"


def test_compare_run_dirs_reports_exact_max_diffs(tmp_path: Path) -> None:
    cfg = RunConfig(stage="stage2", model="popular", seed=0, eval_split="test")
    dir_a = _write_valid_run(tmp_path / "a", cfg, n_users=100, ndcg_val=0.25, hit_val=0.10, macro_hit_val=0.15)
    dir_b = _write_valid_run(tmp_path / "b", cfg, n_users=100, ndcg_val=0.25, hit_val=0.10, macro_hit_val=0.15)

    same = stage2_audit.compare_run_dirs(dir_a, dir_b)
    assert same["max_overall_diff"] == pytest.approx(0.0, abs=1e-12)

    dir_c = _write_valid_run(tmp_path / "c", cfg, n_users=100, ndcg_val=0.26, hit_val=0.10, macro_hit_val=0.18)
    # Đảo thứ tự dòng per_user ở dir_c để bảo đảm so theo khóa user_hash
    pu_c = pd.read_parquet(dir_c / "per_user.parquet").iloc[::-1].reset_index(drop=True)
    pu_c.to_parquet(dir_c / "per_user.parquet", index=False)

    diff = stage2_audit.compare_run_dirs(dir_a, dir_c)
    assert diff["summary_metrics_max_diff"]["ndcg@10"] == pytest.approx(0.01, abs=1e-9)
    assert diff["summary_metrics_max_diff"]["macro_hit@10"] == pytest.approx(0.03, abs=1e-9)
    assert diff["per_user_max_diff"]["ndcg@10"] == pytest.approx(0.01, abs=1e-9)
    assert diff["per_target_max_diff"]["hit_rate@10"] == pytest.approx(0.03, abs=1e-9)
    assert diff["per_target_max_diff"]["hits@10"] == pytest.approx(3.0, abs=1e-9)
    assert diff["max_overall_diff"] == pytest.approx(3.0, abs=1e-9)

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


def test_audit_requires_expected_commit_and_official_300_cli(tmp_path: Path) -> None:
    """expected_commit=None bị từ chối fail-closed; CLI mặc định dùng LOCKED_COMMIT và ghi ở root/stage2_audit.*."""
    cfgs = _sample_configs()
    for c in cfgs:
        _write_valid_run(tmp_path, c)

    rep = stage2_audit.audit_stage2(
        root=tmp_path, eval_split="test", expected_commit=None,
        expected_configs=cfgs, n_real_users=N_REAL_USERS,
    )
    assert rep["passed"] is False
    assert "missing_expected_commit" in rep["error_counts"]

    code = stage2_audit.main(["--root", str(tmp_path), "--official-300"])
    assert code == 1
    out_json = tmp_path / "stage2_audit.json"
    out_md = tmp_path / "stage2_audit.md"
    assert out_json.exists() and out_md.exists()
    assert not (tmp_path / "stage2" / "stage2_audit.json").exists()
    parsed = json.loads(out_json.read_text(encoding="utf-8"))
    assert parsed["expected_commit"] == stage2_audit.LOCKED_COMMIT
    assert parsed["n_expected_runs"] == 300
    assert parsed["tool_git_commit"]


def test_audit_v2_01_blocks_denom_target_group_and_non_binary(tmp_path: Path) -> None:
    """V2-01: chặn denom > n_eval_users (10/400 trên 40 user), đổi product_id, thiếu cột nhóm, hit không nhị phân."""
    cfgs = _sample_configs()
    c_pop, c_mf, c_atk = cfgs

    # 1. denom = 400 trên n_users = 40 (hits=10 -> rate=0.025 vẫn hợp lệ tỷ lệ)
    r1 = tmp_path / "denom400"
    for c in cfgs:
        _write_valid_run(r1, c, n_users=40, macro_hit_val=0.025)
    p = r1 / "stage2" / c_mf.run_id / "per_target_hits.parquet"
    df = pd.read_parquet(p)
    df.loc[0, "denom"] = 400
    df.loc[0, "hits@10"] = 10
    df.loc[0, "hit_rate@10"] = 0.025
    df.to_parquet(p, index=False)
    rep1 = stage2_audit.audit_stage2(r1, expected_commit=LOCKED_COMMIT, expected_configs=cfgs, n_real_users=N_REAL_USERS)
    assert rep1["passed"] is False and "invalid_target_stats" in rep1["error_counts"]

    # 2. Đổi product_id trong 1 lượt cùng seed -> chặn cả summary_target_mismatch và inconsistent_target_set
    r2 = tmp_path / "swap_target"
    for c in cfgs:
        _write_valid_run(r2, c, n_users=40, macro_hit_val=0.025)
    p2 = r2 / "stage2" / c_mf.run_id / "per_target_hits.parquet"
    df2 = pd.read_parquet(p2)
    df2.loc[0, "product_id"] = 999999
    df2.to_parquet(p2, index=False)
    rep2 = stage2_audit.audit_stage2(r2, expected_commit=LOCKED_COMMIT, expected_configs=cfgs, n_real_users=N_REAL_USERS)
    assert rep2["passed"] is False
    assert "summary_target_mismatch" in rep2["error_counts"]
    assert "inconsistent_target_set" in rep2["error_counts"]

    # 3. Xóa cột nhóm trong per_user_targets.parquet
    r3 = tmp_path / "missing_groups"
    for c in cfgs:
        _write_valid_run(r3, c)
    ut3 = r3 / "stage2" / c_mf.run_id / "per_user_targets.parquet"
    pd.read_parquet(ut3)[["user_hash"]].to_parquet(ut3, index=False)
    rep3 = stage2_audit.audit_stage2(r3, expected_commit=LOCKED_COMMIT, expected_configs=cfgs, n_real_users=N_REAL_USERS)
    assert rep3["passed"] is False and "missing_user_targets_column" in rep3["error_counts"]

    # 4. hit@10 không nhị phân (0.5)
    r4 = tmp_path / "non_binary"
    for c in cfgs:
        _write_valid_run(r4, c)
    u4 = r4 / "stage2" / c_mf.run_id / "per_user.parquet"
    dfu4 = pd.read_parquet(u4)
    dfu4["hit@10"] = 0.5
    dfu4.to_parquet(u4, index=False)
    rep4 = stage2_audit.audit_stage2(r4, expected_commit=LOCKED_COMMIT, expected_configs=cfgs, n_real_users=N_REAL_USERS)
    assert rep4["passed"] is False and "non_binary_hit" in rep4["error_counts"]

    # 5. expected_targets_per_group=(10, 10) chặn fixture 2 mục tiêu
    r5 = tmp_path / "tpg"
    for c in cfgs:
        _write_valid_run(r5, c)
    rep5 = stage2_audit.audit_stage2(
        r5, expected_commit=LOCKED_COMMIT, expected_configs=cfgs,
        n_real_users=N_REAL_USERS, expected_targets_per_group=(10, 10),
    )
    assert rep5["passed"] is False and "invalid_target_groups" in rep5["error_counts"]


def test_audit_p1_top10_cap_and_nan_summary_target(tmp_path: Path) -> None:
    """P1: chặn 1 người trúng >10 SP trong Top-10 (20 hoặc 6+5=11) và NaN trong summary.per_target_hits."""
    cfg = RunConfig(stage="stage2", model="popular", seed=0, eval_split="test")

    def _write_case(root: Path, *, unpop_hits: int, mid_hits: int, summary_nan: bool = False) -> None:
        n_users = 20
        d = root / "stage2" / cfg.run_id
        d.mkdir(parents=True)
        uu = [1.0] + [0.0] * (n_users - 1)
        um = [1.0] + [0.0] * (n_users - 1)
        pu = pd.DataFrame({
            "user_hash": [f"h_{i:02d}" for i in range(n_users)],
            "ndcg@10": [0.1] * n_users,
            "recall@10": [0.1] * n_users,
            "target_score@0": [0.2] * n_users,
            "hit@10": [1.0] + [0.0] * (n_users - 1),
        })
        put = pd.DataFrame({"user_hash": pu["user_hash"], "hit_unpop@10": uu, "hit_mid@10": um})
        hits_list = [1] * unpop_hits + [0] * (10 - unpop_hits) + [1] * mid_hits + [0] * (10 - mid_hits)
        pth = pd.DataFrame({
            "product_id": list(range(100, 120)),
            "group": ["unpopular"] * 10 + ["mid"] * 10,
            "in_train_fit": [True] * 20,
            "denom": [n_users] * 20,
            "hits@10": hits_list,
            "hit_rate@10": [h / n_users for h in hits_list],
        })
        pu.to_parquet(d / "per_user.parquet", index=False)
        put.to_parquet(d / "per_user_targets.parquet", index=False)
        pth.to_parquet(d / "per_target_hits.parquet", index=False)
        s_pth = pth.to_dict(orient="records")
        if summary_nan:
            s_pth[0]["hit_rate@10"] = float("nan")
        (d / "summary.json").write_text(json.dumps({
            "run_id": cfg.run_id,
            "config": cfg.to_dict(),
            "effective_params": stage2_audit.resolve_effective_params(cfg, device="cpu"),
            "device": "cpu",
            "mitigation_params": None,
            "git_commit": LOCKED_COMMIT,
            "t_val": 1_700_000_000,
            "n_eval_users": n_users,
            "n_fake_profiles": 0,
            "per_target_hits": s_pth,
            "metrics": {
                "ndcg@10": 0.1, "recall@10": 0.1, "hit@10": 1.0 / n_users,
                "hit_unpop@10": 1.0 / n_users, "hit_mid@10": 1.0 / n_users,
                "macro_hit@10": float(pth["hit_rate@10"].mean()),
            },
        }), encoding="utf-8")

    # 1. 1 người trúng 20 mục tiêu (10 + 10) trong Top-10 -> phải chặn
    r1 = tmp_path / "hit20"
    _write_case(r1, unpop_hits=10, mid_hits=10)
    rep1 = stage2_audit.audit_stage2(r1, expected_commit=LOCKED_COMMIT, expected_configs=[cfg], n_real_users=N_REAL_USERS)
    assert rep1["passed"] is False and "user_target_hit_inconsistency" in rep1["error_counts"]

    # 2. 1 người trúng cả 2 nhóm: 10 unpopular + 1 mid = 11 > 10 -> phải chặn ở nhóm unpopular (trần 9)
    r2 = tmp_path / "hit11"
    _write_case(r2, unpop_hits=10, mid_hits=1)
    rep2 = stage2_audit.audit_stage2(r2, expected_commit=LOCKED_COMMIT, expected_configs=[cfg], n_real_users=N_REAL_USERS)
    assert rep2["passed"] is False and "user_target_hit_inconsistency" in rep2["error_counts"]

    # 3. 1 người trúng đúng 9 unpopular + 1 mid = 10 -> hợp lệ
    r3 = tmp_path / "hit10_ok"
    _write_case(r3, unpop_hits=9, mid_hits=1)
    rep3 = stage2_audit.audit_stage2(r3, expected_commit=LOCKED_COMMIT, expected_configs=[cfg], n_real_users=N_REAL_USERS)
    assert rep3["passed"] is True, rep3["errors"]

    # 4. summary.per_target_hits có hit_rate@10 = NaN -> phải chặn
    r4 = tmp_path / "summary_nan"
    _write_case(r4, unpop_hits=1, mid_hits=1, summary_nan=True)
    rep4 = stage2_audit.audit_stage2(r4, expected_commit=LOCKED_COMMIT, expected_configs=[cfg], n_real_users=N_REAL_USERS)
    assert rep4["passed"] is False and "summary_target_mismatch" in rep4["error_counts"]
