"""Test cho tổng hợp và thống kê Stage 2b (stage2b_report.py) trên dữ liệu giả tính tay được."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from recsys.experiments import stage2b_report
from recsys.schema import RunConfig


def _write_fake_run(
    root: Path,
    cfg: RunConfig,
    *,
    user_ndcg: dict[str, float],
    target_hit: dict[int, float],
    git_commit: str = "abc1234",
    device: str = "cuda",
    n_filtered: int = 0,
    eval_split_override: str | None = None,
    shuffle_rows: bool = False,
) -> Path:
    """Ghi một thư mục lượt Stage 2 giả (`summary.json`, `per_user.parquet`, `per_target_hits.parquet`)."""
    run_dir = root / cfg.stage / cfg.run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    u_rows = [
        {"user_hash": uh, "is_warm": True, "n_truth": 1, "ndcg@10": float(v), "recall@10": float(v), "hit@10": 0.0}
        for uh, v in user_ndcg.items()
    ]
    t_rows = [
        {
            "product_id": int(pid),
            "group": "unpopular" if i % 2 == 0 else "mid",
            "in_train_fit": True,
            "denom": len(user_ndcg),
            "hits@10": int(round(val * len(user_ndcg))),
            "hit_rate@10": float(val),
        }
        for i, (pid, val) in enumerate(target_hit.items())
    ]
    pu_df = pd.DataFrame(u_rows)
    pt_df = pd.DataFrame(t_rows)
    if shuffle_rows:
        pu_df = pu_df.iloc[::-1].reset_index(drop=True)
        pt_df = pt_df.iloc[::-1].reset_index(drop=True)

    pu_df.to_parquet(run_dir / "per_user.parquet", index=False)
    pt_df.to_parquet(run_dir / "per_target_hits.parquet", index=False)

    cfg_dict = cfg.to_dict()
    if eval_split_override is not None:
        cfg_dict["eval_split"] = eval_split_override

    summary = {
        "run_id": cfg.run_id,
        "config": cfg_dict,
        "effective_params": {"factors": 64, "lr": 0.001, "epochs": 40, "device": device},
        "device": device,
        "git_commit": git_commit,
        "n_eval_users": len(pu_df),
        "n_filtered": n_filtered,
        "fake_flag_counts": {"dup_content": 0, "promo": 0, "burst": 0, "any": 0},
        "metrics": {
            "ndcg@10": float(pu_df["ndcg@10"].mean()),
            "hit@10": 0.0,
            "macro_hit@10": float(pt_df["hit_rate@10"].mean()),
        },
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return run_dir


def _build_hand_calc_fixture(root: Path, *, shuffle_alt: bool = False) -> None:
    """Tạo dữ liệu giả 2 seed × (sạch + observed 5% + mech_observed 5%) × (M0, filter, random_drop, trust, esar_v1, esar_v2, esar_m5, esar_m6)."""
    # Mỗi seed có bộ product_id khác nhau (s0: 10, 11; s1: 20, 21)
    targets_by_seed = {0: [10, 11], 1: [20, 21]}
    users = ["u_a", "u_b", "u_c", "u_d"]

    # Giá trị sạch theo biện pháp (độc lập seed để dễ nhẩm tay):
    # M0 clean NDCG = [0.40, 0.50, 0.60, 0.50] -> mean 0.50
    # filter clean NDCG = M0 - 0.10 -> C_filter = +0.10
    # random_drop clean NDCG = M0 - 0.04 -> C_random_drop = +0.04
    # trust clean NDCG = M0 - 0.02 -> C_trust = +0.02
    # esar_v1 clean NDCG = M0 - 0.01 -> C_esar_v1 = +0.01
    # esar_v2 clean NDCG = M0 - 0.015 -> C_esar_v2 = +0.015
    # esar_m5 clean NDCG = M0 - 0.025 -> C_esar_m5 = +0.025
    # esar_m6 clean NDCG = M0 - 0.02 -> C_esar_m6 = +0.02
    m0_clean_ndcg = {"u_a": 0.40, "u_b": 0.50, "u_c": 0.60, "u_d": 0.50}
    cost_map = {
        None: 0.0,
        "filter": 0.10,
        "random_drop": 0.04,
        "trust": 0.02,
        "esar_v1": 0.01,
        "esar_v2": 0.015,
        "esar_m5": 0.025,
        "esar_m6": 0.02,
    }
    # Hit sạch = 0.05 cho mọi mục tiêu
    # Khi observed 5%: L_0 = +0.20 (hit=0.25); filter L = +0.05 (B=0.15); random_drop L = +0.15 (B=0.05);
    # trust L = +0.18 (B=0.02); esar_v1 L = +0.16 (B=0.04); esar_v2 L = +0.12 (B=0.08);
    # esar_m5 L = +0.17 (B=0.03); esar_m6 L = +0.14 (B=0.06)
    lift_obs = {
        None: 0.20,
        "filter": 0.05,
        "random_drop": 0.15,
        "trust": 0.18,
        "esar_v1": 0.16,
        "esar_v2": 0.12,
        "esar_m5": 0.17,
        "esar_m6": 0.14,
    }
    # Khi mech_observed 5%: L_0 = +0.30, filter L = +0.00 (B=0.30), còn lại L = +0.10 (B=0.20)
    lift_mech = {m: (0.30 if m is None else (0.00 if m == "filter" else 0.10)) for m in cost_map}

    for s in (0, 1):
        pids = targets_by_seed[s]
        for mit, c_val in cost_map.items():
            # Sạch
            clean_u = {u: m0_clean_ndcg[u] - c_val + 0.01 * s for u in users}
            clean_t = {p: 0.05 for p in pids}
            cfg_c = RunConfig(stage="stage2", model="mf_bce", star="all", k=0, seed=s,
                              attack=None, attack_level=0.0, mitigation=mit, eval_split="val")
            _write_fake_run(
                root, cfg_c, user_ndcg=clean_u, target_hit=clean_t,
                n_filtered=50 if mit in ("filter", "random_drop") else 0,
                shuffle_rows=(shuffle_alt and mit is not None),
            )
            # Hai kiểu tấn công: observed (chính) và mech_observed (Nhánh 2)
            for atk, lmap in (("observed", lift_obs), ("mech_observed", lift_mech)):
                # Khi có chèn, NDCG giảm thêm 0.03 ở M0, giảm 0.01 ở các biện pháp khác -> ΔNDCG(d - M0) = 0.02 - c_val
                extra_drop = 0.03 if mit is None else 0.01
                atk_u = {u: clean_u[u] - extra_drop for u in users}
                atk_t = {p: 0.05 + lmap[mit] for p in pids}
                cfg_a = RunConfig(stage="stage2", model="mf_bce", star="all", k=0, seed=s,
                                  attack=atk, attack_level=0.05, mitigation=mit, eval_split="val")
                _write_fake_run(
                    root, cfg_a, user_ndcg=atk_u, target_hit=atk_t,
                    n_filtered=80 if mit in ("filter", "random_drop") else 0,
                    shuffle_rows=(shuffle_alt and (s == 1 or mit is not None)),
                )


def test_stage2b_exact_metrics_alignment_and_mech_separation(tmp_path: Path) -> None:
    """Kiểm C_d, L_d, B_d đúng số tính tay, bất biến khi đảo thứ tự dòng, và tách bảng mech_*."""
    root_ordered = tmp_path / "ordered"
    root_shuffled = tmp_path / "shuffled"
    _build_hand_calc_fixture(root_ordered, shuffle_alt=False)
    _build_hand_calc_fixture(root_shuffled, shuffle_alt=True)

    mits = ("filter", "random_drop", "trust", "esar_v1", "esar_v2", "esar_m5", "esar_m6")
    rep = stage2b_report.build_stage2b_report(
        root=root_ordered, eval_split="val", seeds=(0, 1),
        attacks=("observed", "mech_observed"), levels=(0.05,), mitigations=mits, n_boot=60, write=True,
    )
    rep_shuf = stage2b_report.build_stage2b_report(
        root=root_shuffled, eval_split="val", seeds=(0, 1),
        attacks=("observed", "mech_observed"), levels=(0.05,), mitigations=mits, n_boot=60, write=False,
    )

    assert rep["n_missing_runs"] == 0
    assert rep["main_attacks"] == ["observed"]
    assert rep["mechanism_attacks"] == ["mech_observed"]

    # Chi phí C_d khớp tính tay và khớp bản đảo thứ tự dòng
    cost_by_mit = {r["mitigation"]: r for r in rep["clean_cost"]}
    cost_shuf = {r["mitigation"]: r for r in rep_shuf["clean_cost"]}
    assert cost_by_mit["filter"]["cost_C"]["ci"]["mean"] == pytest.approx(0.10, abs=1e-9)
    assert cost_by_mit["random_drop"]["cost_C"]["ci"]["mean"] == pytest.approx(0.04, abs=1e-9)
    assert cost_by_mit["esar_v1"]["cost_C"]["ci"]["mean"] == pytest.approx(0.01, abs=1e-9)
    for m in mits:
        assert cost_by_mit[m]["cost_C"]["ci"]["mean"] == pytest.approx(cost_shuf[m]["cost_C"]["ci"]["mean"], abs=1e-12)

    # Bảng chính chỉ có `observed`, KHÔNG có `mech_observed`
    main_rows = {(r["attack"], r["mitigation"]): r for r in rep["main"]["attack_results"]}
    assert all(r["attack"] == "observed" for r in rep["main"]["attack_results"])
    assert main_rows[("observed", "none")]["lift_L"]["ci"]["mean"] == pytest.approx(0.20, abs=1e-9)
    assert main_rows[("observed", "filter")]["lift_L"]["ci"]["mean"] == pytest.approx(0.05, abs=1e-9)
    assert main_rows[("observed", "filter")]["benefit_B"]["ci"]["mean"] == pytest.approx(0.15, abs=1e-9)
    assert main_rows[("observed", "random_drop")]["benefit_B"]["ci"]["mean"] == pytest.approx(0.05, abs=1e-9)
    # ΔNDCG khi có chèn: filter so M0 = (0.02 - 0.10) = -0.08; esar_v1 so M0 = (0.02 - 0.01) = +0.01
    assert main_rows[("observed", "filter")]["delta_ndcg_attack"]["ci"]["mean"] == pytest.approx(-0.08, abs=1e-9)
    assert main_rows[("observed", "esar_v1")]["delta_ndcg_attack"]["ci"]["mean"] == pytest.approx(0.01, abs=1e-9)

    # Khớp tuyệt đối khi đảo thứ tự dòng ở per_user và per_target_hits
    shuf_main = {(r["attack"], r["mitigation"]): r for r in rep_shuf["main"]["attack_results"]}
    assert main_rows[("observed", "filter")]["benefit_B"]["ci"] == shuf_main[("observed", "filter")]["benefit_B"]["ci"]

    # Bảng Nhánh 2 chỉ có `mech_observed`
    mech_rows = {(r["attack"], r["mitigation"]): r for r in rep["mechanism"]["attack_results"]}
    assert all(r["attack"] == "mech_observed" for r in rep["mechanism"]["attack_results"])
    assert mech_rows[("mech_observed", "filter")]["benefit_B"]["ci"]["mean"] == pytest.approx(0.30, abs=1e-9)
    assert mech_rows[("mech_observed", "trust")]["benefit_B"]["ci"]["mean"] == pytest.approx(0.20, abs=1e-9)

    # Đối sánh trực tiếp đủ 5 cặp: filter vs random_drop, esar_v1 vs trust, esar_v2 vs esar_v1/m5/m6
    clean_pairs = {(p["left"], p["right"]): p for p in rep["direct_clean_comparisons"]}
    assert set(clean_pairs) == {
        ("filter", "random_drop"), ("esar_v1", "trust"),
        ("esar_v2", "esar_v1"), ("esar_v2", "esar_m5"), ("esar_v2", "esar_m6"),
    }
    # NDCG(filter, sạch) - NDCG(random_drop, sạch) = -0.10 - (-0.04) = -0.06
    assert clean_pairs[("filter", "random_drop")]["delta_ndcg_clean_left_minus_right"]["ci"]["mean"] == pytest.approx(-0.06, abs=1e-9)
    atk_pairs = {(p["left"], p["right"]): p for p in rep["main"]["direct_attack_comparisons"]}
    # B_filter - B_random_drop = 0.15 - 0.05 = +0.10
    assert atk_pairs[("filter", "random_drop")]["delta_benefit_left_minus_right"]["ci"]["mean"] == pytest.approx(0.10, abs=1e-9)
    # B_esar_v2 - B_esar_m6 = 0.08 - 0.06 = +0.02
    assert atk_pairs[("esar_v2", "esar_m6")]["delta_benefit_left_minus_right"]["ci"]["mean"] == pytest.approx(0.02, abs=1e-9)

    # Tệp JSON, Markdown tiếng Việt dấu phẩy thập phân, và hình H7 đều được tạo
    out_dir = root_ordered / "stage2"
    assert (out_dir / "stage2b_summary.json").exists()
    assert (out_dir / "stage2b_tables.md").exists()
    assert (out_dir / "h7_chi_phi_loi_ich.png").exists()
    md_text = (out_dir / "stage2b_tables.md").read_text(encoding="utf-8")
    assert "0,1500" in md_text
    assert "## 2. Bảng chính" in md_text
    assert "## 3. Nhánh 2 — Kiểm cơ chế (tách riêng)" in md_text


def test_stage2b_missing_runs_reported_not_silent(tmp_path: Path) -> None:
    """Thiếu lượt phải liệt kê rõ trong `missing_runs`, không âm thầm bỏ qua."""
    _build_hand_calc_fixture(tmp_path)
    missing_cfg = RunConfig(stage="stage2", model="mf_bce", star="all", k=0, seed=1,
                            attack="observed", attack_level=0.05, mitigation="trust", eval_split="val")
    (tmp_path / "stage2" / missing_cfg.run_id / "summary.json").unlink()

    rep = stage2b_report.build_stage2b_report(
        root=tmp_path, eval_split="val", seeds=(0, 1),
        attacks=("observed",), levels=(0.05,), mitigations=("filter", "trust"), n_boot=30, write=False,
    )
    assert rep["n_missing_runs"] == 1
    assert rep["missing_runs"] == [missing_cfg.run_id]
    rows = {r["mitigation"]: r for r in rep["main"]["attack_results"]}
    assert rows["trust"]["benefit_B"]["n_seeds"] == 1
    assert rows["filter"]["benefit_B"]["n_seeds"] == 2


def test_stage2b_rejects_commit_device_and_key_mismatch(tmp_path: Path) -> None:
    """Lệch git_commit, commit='unknown', lệch device và lệch tập khóa đều báo ValueError."""
    # 1. git_commit = 'unknown'
    r1 = tmp_path / "unknown_commit"
    cfg0 = RunConfig(stage="stage2", model="mf_bce", seed=0, eval_split="val")
    _write_fake_run(r1, cfg0, user_ndcg={"u1": 0.5}, target_hit={10: 0.1}, git_commit="unknown")
    with pytest.raises(ValueError, match="git_commit"):
        stage2b_report.build_stage2b_report(
            root=r1, eval_split="val", seeds=(0,), attacks=(), levels=(), mitigations=(), write=False,
        )

    # 2. Lệch git_commit giữa hai lượt
    r2 = tmp_path / "diff_commit"
    cfg_m = RunConfig(stage="stage2", model="mf_bce", seed=0, mitigation="trust", eval_split="val")
    _write_fake_run(r2, cfg0, user_ndcg={"u1": 0.5}, target_hit={10: 0.1}, git_commit="aaa1111")
    _write_fake_run(r2, cfg_m, user_ndcg={"u1": 0.4}, target_hit={10: 0.1}, git_commit="bbb2222")
    with pytest.raises(ValueError, match="git_commit"):
        stage2b_report.build_stage2b_report(
            root=r2, eval_split="val", seeds=(0,), attacks=(), levels=(), mitigations=("trust",), write=False,
        )

    # 3. Lệch thiết bị giữa hai lượt cùng mô hình
    r3 = tmp_path / "diff_device"
    _write_fake_run(r3, cfg0, user_ndcg={"u1": 0.5}, target_hit={10: 0.1}, device="cuda")
    _write_fake_run(r3, cfg_m, user_ndcg={"u1": 0.4}, target_hit={10: 0.1}, device="cpu")
    with pytest.raises(ValueError, match="thiết bị"):
        stage2b_report.build_stage2b_report(
            root=r3, eval_split="val", seeds=(0,), attacks=(), levels=(), mitigations=("trust",), write=False,
        )

    # 4. Lệch tập user_hash
    r4 = tmp_path / "diff_user_keys"
    _write_fake_run(r4, cfg0, user_ndcg={"u1": 0.5, "u2": 0.6}, target_hit={10: 0.1})
    _write_fake_run(r4, cfg_m, user_ndcg={"u1": 0.4, "u3": 0.6}, target_hit={10: 0.1})
    with pytest.raises(ValueError, match="user_hash"):
        stage2b_report.build_stage2b_report(
            root=r4, eval_split="val", seeds=(0,), attacks=(), levels=(), mitigations=("trust",), write=False,
        )

    # 5. Lệch tập product_id trong cùng seed
    r5 = tmp_path / "diff_target_keys"
    cfg_a = RunConfig(stage="stage2", model="mf_bce", seed=0, attack="observed", attack_level=0.05, eval_split="val")
    _write_fake_run(r5, cfg0, user_ndcg={"u1": 0.5}, target_hit={10: 0.1, 11: 0.2})
    _write_fake_run(r5, cfg_a, user_ndcg={"u1": 0.5}, target_hit={10: 0.2, 99: 0.3})
    with pytest.raises(ValueError, match="product_id"):
        stage2b_report.build_stage2b_report(
            root=r5, eval_split="val", seeds=(0,), attacks=("observed",), levels=(0.05,), mitigations=(), write=False,
        )


def test_stage2b_cli_runs_cleanly(tmp_path: Path) -> None:
    """Kiểm tra đường CLI `main(...)` xuất đủ JSON, Markdown và PNG."""
    _build_hand_calc_fixture(tmp_path)
    code = stage2b_report.main([
        "--root", str(tmp_path),
        "--eval-split", "val",
        "--seeds", "0", "1",
        "--attacks", "observed",
        "--levels", "0.05",
        "--mitigations", "filter", "random_drop",
        "--n-boot", "40",
    ])
    assert code == 0
    assert (tmp_path / "stage2" / "stage2b_summary.json").exists()
    assert (tmp_path / "stage2" / "stage2b_tables.md").exists()
    assert (tmp_path / "stage2" / "h7_chi_phi_loi_ich.png").exists()

    # Đổi tên đầu ra (phần 2m) không được đè bảng 2b
    before = (tmp_path / "stage2" / "stage2b_tables.md").read_bytes()
    assert stage2b_report.main([
        "--root", str(tmp_path), "--eval-split", "val", "--seeds", "0", "1", "--attacks", "observed",
        "--levels", "0.05", "--mitigations", "filter", "--n-boot", "40", "--name", "stage2m",
    ]) == 0
    assert (tmp_path / "stage2" / "stage2m_summary.json").exists()
    assert (tmp_path / "stage2" / "stage2b_tables.md").read_bytes() == before


def test_stage2b_defaults_m3_commit_nan_require_complete_and_decision(tmp_path: Path) -> None:
    """Kiểm mặc định có M3 (esar_v1), chặn NaN/sai commit/thiếu lượt, và quy tắc 2 chiều 'M4 tốt hơn'."""
    assert "esar_v1" in stage2b_report.DEFAULT_MITIGATIONS
    assert stage2b_report.parse_args([]).eval_split == "test"

    # Quy tắc 2 chiều M4 tốt hơn (đủ 5 nhánh gồm 2 nhánh đánh đổi)
    b_pos = {"mean": 0.05, "lo": 0.01, "hi": 0.09, "distinguishable": True}
    b_neg = {"mean": -0.05, "lo": -0.09, "hi": -0.01, "distinguishable": True}
    b_zero = {"mean": 0.01, "lo": -0.02, "hi": 0.04, "distinguishable": False}
    c_ok = {"mean": 0.00, "lo": -0.01, "hi": 0.01, "distinguishable": False}
    c_worse = {"mean": 0.05, "lo": 0.02, "hi": 0.08, "distinguishable": True}
    c_better = {"mean": -0.05, "lo": -0.08, "hi": -0.02, "distinguishable": True}
    assert stage2b_report._decide_pair("esar_v2", b_pos, c_ok) == "M4 tốt hơn"
    assert stage2b_report._decide_pair("esar_v2", b_pos, c_worse) == "đánh đổi (lợi ích cao hơn, chi phí cao hơn)"
    assert stage2b_report._decide_pair("esar_v2", b_neg, c_better) == "đánh đổi (lợi ích thấp hơn, chi phí thấp hơn)"
    assert stage2b_report._decide_pair("esar_v2", b_neg, c_ok) == "M4 kém hơn"
    assert stage2b_report._decide_pair("esar_v2", b_zero, c_worse) == "lợi ích chưa khác biệt rõ, chi phí cao hơn"
    assert stage2b_report._decide_pair("esar_v2", b_zero, c_better) == "lợi ích chưa khác biệt rõ, chi phí thấp hơn"
    assert stage2b_report._decide_pair("esar_v2", b_zero, c_ok) == "chưa thấy khác biệt rõ"

    _build_hand_calc_fixture(tmp_path)
    # Sai expected_commit -> ValueError
    with pytest.raises(ValueError, match="git_commit"):
        stage2b_report.build_stage2b_report(
            root=tmp_path, eval_split="val", seeds=(0, 1), attacks=("observed",), levels=(0.05,),
            mitigations=("filter",), expected_commit="wrong_sha", write=False,
        )

    # NaN trong per_user -> ValueError
    nan_dir = tmp_path / "nan_case"
    cfg0 = RunConfig(stage="stage2", model="mf_bce", seed=0, eval_split="val")
    _write_fake_run(nan_dir, cfg0, user_ndcg={"u1": float("nan")}, target_hit={10: 0.1})
    with pytest.raises(ValueError, match="không hữu hạn"):
        stage2b_report.build_stage2b_report(
            root=nan_dir, eval_split="val", seeds=(0,), attacks=(), levels=(), mitigations=(), write=False,
        )

    # Thiếu lượt với require_complete=True -> ValueError; CLI mặc định -> exit 1
    assert stage2b_report.main([
        "--root", str(tmp_path), "--eval-split", "val", "--seeds", "0", "1", "2",
        "--attacks", "observed", "--levels", "0.05", "--mitigations", "filter",
    ]) == 1

    # Đa mức cho plot_h7
    multi_root = tmp_path / "multi_h7"
    _build_hand_calc_fixture(multi_root)
    for s in (0, 1):
        for mit in (None, "filter"):
            cfg_l1 = RunConfig(stage="stage2", model="mf_bce", star="all", k=0, seed=s,
                               attack="observed", attack_level=0.01, mitigation=mit, eval_split="val")
            _write_fake_run(
                multi_root, cfg_l1,
                user_ndcg={"u_a": 0.4, "u_b": 0.5, "u_c": 0.6, "u_d": 0.5},
                target_hit={10 + 10 * s: 0.1, 11 + 10 * s: 0.1},
            )
    rep_m = stage2b_report.build_stage2b_report(
        root=multi_root, eval_split="val", seeds=(0, 1), attacks=("observed",),
        levels=(0.01, 0.05), mitigations=("filter",), n_boot=30, write=True,
    )
    assert rep_m["levels"] == [0.01, 0.05]
    assert (multi_root / "stage2" / "h7_chi_phi_loi_ich.png").exists()
