"""Test script chạy chính thức: danh sách lệnh phủ đúng 300 lượt, validate/sync/merge/pack/check_code."""
from __future__ import annotations

import hashlib
import io
import json
import subprocess
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd
import pytest

from recsys.experiments import stage2
from scripts import stage2_chay_chinh_thuc as runner


def _valid_payloads(run_id: str, value: float = 0.5, *, commit: str = runner.LOCKED_COMMIT) -> dict[str, bytes]:
    summary = {
        "run_id": run_id,
        "git_commit": commit,
        "metrics": {"ndcg@10": value, "hit@10": 0., "hit_unpop@10": 0., "hit_mid@10": 0., "macro_hit@10": 0.},
    }
    buf_u, buf_ut, buf_t = io.BytesIO(), io.BytesIO(), io.BytesIO()
    pd.DataFrame({"user_hash": ["u0"], "ndcg@10": [value], "recall@10": [value],
                  "target_score@0": [0.4], "hit@10": [0.0]}).to_parquet(buf_u, index=False)
    pd.DataFrame({"user_hash": ["u0"], "hit_unpop@10": [0.0], "hit_mid@10": [0.0]}).to_parquet(buf_ut, index=False)
    pd.DataFrame({"product_id": [1], "group": ["mid"], "denom": [1],
                  "hits@10": [0], "hit_rate@10": [0.0]}).to_parquet(buf_t, index=False)
    return {
        "summary.json": json.dumps(summary).encode("utf-8"),
        "per_user.parquet": buf_u.getvalue(),
        "per_user_targets.parquet": buf_ut.getvalue(),
        "per_target_hits.parquet": buf_t.getvalue(),
    }


def _env(machine="cpu_a", group="cpu"):
    return json.dumps({"nhom": group, **dict.fromkeys(runner.SAME_KEYS[group], "v1"), group: machine}).encode()


def _archive(path, rid, payloads, *, env=_env(), env_name="moi_truong_cpu_s0.json", manifest=True):
    files = {f"stage2/{rid}/{key}": data for key, data in payloads.items()}
    if env is not None:
        files[env_name] = env
    with zipfile.ZipFile(path, "w") as z:
        for key, data in files.items():
            z.writestr(key, data)
        if manifest:
            z.writestr("manifest.json", json.dumps({
                "locked_commit": runner.LOCKED_COMMIT, "n_runs": 1,
                "files": {k: {"size": len(v), "sha256": hashlib.sha256(v).hexdigest()} for k, v in files.items()},
            }))
    return str(path)


def _write_run(base: Path, run_id: str, value: float = 0.5, *, commit: str = runner.LOCKED_COMMIT) -> Path:
    d = base / "stage2" / run_id
    d.mkdir(parents=True, exist_ok=True)
    for f, data in _valid_payloads(run_id, value, commit=commit).items():
        (d / f).write_bytes(data)
    return d


def test_jobs_cover_exactly_locked_list() -> None:
    seen: Counter[str] = Counter()
    for group, jobs in runner.JOBS.items():
        for job in [f"{j} --seeds {s}" for s in runner.SEEDS for j in jobs]:
            a = stage2.parse_args(job.split())
            assert a.eval_split == "test" and a.device == ("cuda" if group == "gpu" else "cpu")
            cfgs = stage2.filter_configs(
                stage2.stage2_configs(a.part, seeds=a.seeds, star="all", k=0, eval_split=a.eval_split),
                models=a.models, attacks=a.attacks, levels=a.levels, mitigations=a.mitigations)
            assert cfgs and all((c.model in ("mf_bce", "bpr")) == (group == "gpu") for c in cfgs)
            seen.update(c.run_id for c in cfgs)
    assert len(seen) == 300 and max(seen.values()) == 1
    assert set(seen) == {c.run_id for c in runner._expected()}


def test_finished_and_sync_reject_empty_or_garbage_and_stray_files(tmp_path: Path, monkeypatch) -> None:
    """E2 & E3: _finished và sync từ chối tệp rỗng/rác và chỉ chép đúng 4 tệp whitelist."""
    src, dst = tmp_path / "src", tmp_path / "dst"
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path / "run")
    res_s2 = tmp_path / "run" / "results" / "stage2"

    # Tạo 1 lượt hợp lệ có kèm tệp lạ
    rid = "popular__all_0core__s0__test"
    valid_dir = _write_run(src, rid, 0.5)
    (src / "moi_truong_cpu_s0.json").write_bytes(_env())
    (valid_dir / "stray.txt").write_text("junk", encoding="utf-8")

    # Tạo 1 lượt thiếu tệp, 1 lượt 0 byte, 1 lượt parquet rác
    (src / "stage2" / "thieu").mkdir(parents=True)
    for f in runner.REQUIRED[:2]:
        (src / "stage2" / "thieu" / f).write_text("x", encoding="utf-8")
    (src / "stage2" / "rong").mkdir(parents=True)
    for f in runner.REQUIRED:
        (src / "stage2" / "rong" / f).write_bytes(b"")
    (src / "stage2" / "rac").mkdir(parents=True)
    for f in runner.REQUIRED:
        (src / "stage2" / "rac" / f).write_bytes(b"not-valid")

    runner.sync(src, dst)
    assert sorted(p.name for p in (dst / "stage2").iterdir()) == [rid]
    assert sorted(p.name for p in (dst / "stage2" / rid).iterdir()) == sorted(runner.REQUIRED)

    _write_run(tmp_path / "run" / "results", "ok", 0.5)
    (res_s2 / "empty").mkdir(parents=True)
    for f in runner.REQUIRED:
        (res_s2 / "empty" / f).write_bytes(b"")
    assert runner._finished("ok") is True
    assert runner._finished("empty") is False


def test_same_machine_checked_per_seed_including_python_and_os(tmp_path: Path, monkeypatch) -> None:
    """E4: Đổi máy giữa hai seed thì được; đổi GPU, python hoặc hệ điều hành trong cùng seed thì dừng."""
    (tmp_path / "results").mkdir()
    env = {"gpu": "T4", "torch": "2.8", "numpy": "1.26", "cpu": "x", "python": "3.11.0", "he_dieu_hanh": "Linux"}
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path)
    monkeypatch.setattr(runner, "environment", lambda g: dict(env))
    runner.check_same_machine("gpu", 0)
    env["cpu"] = "y"   # nhóm gpu không phụ thuộc tên CPU
    runner.check_same_machine("gpu", 0)
    env["gpu"] = "RTX 3050"
    runner.check_same_machine("gpu", 1)
    with pytest.raises(SystemExit, match="seed 0"):
        runner.check_same_machine("gpu", 0)
    env["gpu"] = "T4"
    env["python"] = "3.12.0"
    with pytest.raises(SystemExit, match="python"):
        runner.check_same_machine("gpu", 0)
    env["python"] = "3.11.0"
    env["he_dieu_hanh"] = "Windows"
    with pytest.raises(SystemExit, match="he_dieu_hanh"):
        runner.check_same_machine("gpu", 0)


def test_merge_checks_all_four_files_and_rejects_corrupt_zip(tmp_path: Path, monkeypatch) -> None:
    """E1: merge so SHA-256 cả 4 tệp (bắt trường hợp summary giống hệt nhưng parquet khác) và chặn tệp hỏng."""
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path / "run")
    monkeypatch.setattr(runner, "check_code", lambda: None)
    (tmp_path / "run" / "results").mkdir(parents=True)
    rid = runner._expected()[0].run_id

    def make(name: str, payloads: dict[str, bytes]) -> str:
        path = tmp_path / name
        _archive(path, rid, payloads)
        with zipfile.ZipFile(path, "a") as z:
            z.writestr("stage2/khong_co_trong_danh_sach/summary.json", "{}")
            z.writestr("../ra_ngoai.txt", "x")
        return str(path)

    base_p = _valid_payloads(rid, 0.5)
    runner.main(["gop", make("a.zip", base_p)])
    assert [p.name for p in (tmp_path / "run/results/stage2").iterdir()] == [rid]
    runner.main(["gop", make("a2.zip", base_p)])

    # Cùng summary.json nhưng khác per_user.parquet -> PHẢI DỪNG
    diff_parquet = dict(base_p)
    diff_parquet["per_user.parquet"] = _valid_payloads(rid, 0.9)["per_user.parquet"]
    with pytest.raises(SystemExit, match="per_user.parquet"):
        runner.main(["gop", make("b.zip", diff_parquet)])

    # Tệp rác ở lượt mới -> PHẢI DỪNG
    rid2 = "als__all_0core__s0__test"
    bad_zip = _archive(tmp_path / "bad.zip", rid2, dict.fromkeys(runner.REQUIRED, b"corrupt"))
    with pytest.raises(SystemExit, match="hỏng"):
        runner.main(["gop", str(bad_zip)])


def _write_valid_official_run(results: Path, cfg, *, ndcg_summary: float = 0.25) -> Path:
    from recsys.mitigation.esar import esar_params
    dev = "cuda" if cfg.model in ("bpr", "mf_bce") else "cpu"
    d = results / "stage2" / cfg.run_id
    d.mkdir(parents=True, exist_ok=True)
    n_users = 20
    pu = pd.DataFrame({
        "user_hash": [f"u{i:02d}" for i in range(n_users)],
        "ndcg@10": [0.25] * n_users,
        "recall@10": [0.25] * n_users,
        "target_score@0": [0.4] * n_users,
        "hit@10": [0.0] * n_users,
    })
    put = pd.DataFrame({
        "user_hash": pu["user_hash"],
        "hit_unpop@10": [0.0] * n_users,
        "hit_mid@10": [0.0] * n_users,
    })
    pth = pd.DataFrame({
        "product_id": list(range(100, 120)),
        "group": ["unpopular"] * 10 + ["mid"] * 10,
        "in_train_fit": [True] * 20,
        "denom": [n_users] * 20,
        "hits@10": [0] * 20,
        "hit_rate@10": [0.0] * 20,
    })
    pu.to_parquet(d / "per_user.parquet", index=False)
    put.to_parquet(d / "per_user_targets.parquet", index=False)
    pth.to_parquet(d / "per_target_hits.parquet", index=False)
    summary = {
        "run_id": cfg.run_id,
        "config": cfg.to_dict(),
        "effective_params": stage2.resolve_effective_params(cfg, device=dev),
        "device": dev,
        "mitigation_params": esar_params(cfg.mitigation),
        "git_commit": runner.LOCKED_COMMIT,
        "t_val": 1_699_293_264,
        "n_eval_users": n_users,
        "n_fake_profiles": 0 if cfg.attack is None else max(1, int(round(cfg.attack_level * 198_339))),
        "per_target_hits": pth.to_dict(orient="records"),
        "metrics": {
            "ndcg@10": ndcg_summary, "recall@10": 0.25, "hit@10": 0.0,
            "hit_unpop@10": 0.0, "hit_mid@10": 0.0, "macro_hit@10": 0.0,
        },
    }
    (d / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    return d


def test_pack_whitelist_and_manifest(tmp_path: Path, monkeypatch) -> None:
    """E5 & V4: cmd_pack --van-gui chỉ cho phép missing_run, chặn sai số liệu/file lạ, tạo manifest.json hợp lệ."""
    repo_fake = tmp_path / "repo"
    repo_fake.mkdir()
    run_dir = tmp_path / "stage2_run"
    results = run_dir / "results"
    results.mkdir(parents=True)
    monkeypatch.setattr(runner, "REPO", repo_fake)
    monkeypatch.setattr(runner, "RUN_DIR", run_dir)
    monkeypatch.setattr(runner, "check_code", lambda: None)

    cfg = next(c for c in runner._expected() if c.model == "popular" and c.seed == 0 and c.attack is None)
    rid = cfg.run_id
    # V5: 0 lượt hoàn tất -> --van-gui PHẢI DỪNG, không tạo ZIP 0 lượt
    with pytest.raises(SystemExit, match="Chưa có lượt hợp lệ"):
        runner.main(["dong-goi", "--van-gui"])
    assert list(tmp_path.glob("stage2_ket_qua_0_luot.zip")) == []

    d = _write_valid_official_run(results, cfg, ndcg_summary=0.25)

    # Tệp lạ -> --van-gui PHẢI DỪNG
    stray = d / "stray.txt"
    stray.write_text("should-not-be-packed", encoding="utf-8")
    with pytest.raises(SystemExit, match="extra_file"):
        runner.main(["dong-goi", "--van-gui"])
    stray.unlink()

    # Sai số liệu NDCG (summary 0.99 vs parquet 0.25) -> --van-gui PHẢI DỪNG
    bad_results = tmp_path / "bad_run" / "results"
    _write_valid_official_run(bad_results, cfg, ndcg_summary=0.99)
    (bad_results / "moi_truong_cpu_s0.json").write_bytes(_env())
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path / "bad_run")
    with pytest.raises(SystemExit, match="ndcg_mismatch"):
        runner.main(["dong-goi", "--van-gui"])

    # Lượt hợp lệ nhưng thiếu moi_truong -> PHẢI DỪNG; có đủ -> đóng gói thành công chỉ khi chỉ còn missing_run
    monkeypatch.setattr(runner, "RUN_DIR", run_dir)
    with pytest.raises(SystemExit, match="moi_truong"):
        runner.main(["dong-goi", "--van-gui"])
    (results / "moi_truong_cpu_s0.json").write_bytes(_env())
    runner.main(["dong-goi", "--van-gui"])
    zips = list(tmp_path.glob("stage2_ket_qua_*_luot.zip"))
    assert len(zips) == 1
    with zipfile.ZipFile(zips[0]) as z:
        names = set(z.namelist())
        assert f"stage2/{rid}/stray.txt" not in names
        for f in runner.REQUIRED:
            assert f"stage2/{rid}/{f}" in names
        assert "manifest.json" in names
        manifest = json.loads(z.read("manifest.json").decode("utf-8"))
        assert manifest["locked_commit"] == runner.LOCKED_COMMIT
        assert manifest["n_runs"] == 1
        assert f"stage2/{rid}/summary.json" in manifest["files"]


def test_move_legacy_runs_even_when_run_dir_exists(tmp_path: Path, monkeypatch) -> None:
    """E6: _move_legacy_runs dọn lượt thăm dò cũ kể cả khi RUN_DIR đã tồn tại, giữ nguyên lượt đúng commit khóa."""
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path)
    s2 = tmp_path / "results" / "stage2"
    _write_run(tmp_path / "results", "popular__all_0core__s0__test", 0.5, commit="unknown")
    _write_run(tmp_path / "results", "als__all_0core__s0__test", 0.5, commit=runner.LOCKED_COMMIT)
    (s2 / "stage2a_summary.json").write_text("{}", encoding="utf-8")

    moved = runner._move_legacy_runs()
    assert moved == 1
    assert not (s2 / "popular__all_0core__s0__test").exists()
    assert (tmp_path / "results" / "stage2_tham_do" / "popular__all_0core__s0__test").exists()
    assert (s2 / "als__all_0core__s0__test").exists()
    assert (s2 / "stage2a_summary.json").exists()


def test_check_code_detects_dirty_outside_recsys(tmp_path: Path, monkeypatch) -> None:
    """E7: check_code dừng khi có tệp sửa ngoài recsys/ (ví dụ scripts/), nhưng bỏ qua results/."""
    run_dir = tmp_path / "run"
    (run_dir / "scripts").mkdir(parents=True)
    (run_dir / "results").mkdir(parents=True)
    script = run_dir / "scripts" / "helper.py"
    script.write_text("print(1)\n", encoding="utf-8")
    subprocess.check_call(["git", "init"], cwd=run_dir, stdout=subprocess.DEVNULL)
    subprocess.check_call(["git", "config", "user.email", "t@example.com"], cwd=run_dir)
    subprocess.check_call(["git", "config", "user.name", "T"], cwd=run_dir)
    subprocess.check_call(["git", "add", "."], cwd=run_dir)
    subprocess.check_call(["git", "commit", "-m", "init"], cwd=run_dir, stdout=subprocess.DEVNULL)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=run_dir, text=True).strip()

    monkeypatch.setattr(runner, "RUN_DIR", run_dir)
    monkeypatch.setattr(runner, "LOCKED_COMMIT", head)
    runner.check_code()

    # Sửa results/ vẫn hợp lệ
    (run_dir / "results" / "ok.txt").write_text("data", encoding="utf-8")
    runner.check_code()

    # Sửa scripts/ phải bị chặn
    script.write_text("print(2)\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="đã bị sửa"):
        runner.check_code()


def test_v2_02_and_v2_03_stale_precheck_manifest_and_sync_conflict(tmp_path: Path, monkeypatch) -> None:
    """V2-02 & V2-03: _finished chặn sai run_id/commit, chặn cache hỏng, kiểm manifest ZIP, chặn xung đột sync."""
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path / "run")
    monkeypatch.setattr(runner, "check_code", lambda: None)
    results = tmp_path / "run" / "results"
    results.mkdir(parents=True)
    rid = runner._expected()[0].run_id

    # 1. summary sai run_id hoặc commit unknown -> _finished False
    stale = _write_run(results, rid, 0.5, commit="unknown")
    assert runner._finished(rid) is False
    # 2. _verify_existing_runs_clean dừng ngay khi có thư mục rỗng/hỏng (chặn f64702b skip nhầm)
    _write_run(results, rid, 0.5, commit=runner.LOCKED_COMMIT)
    (stale / "per_user.parquet").write_bytes(b"")
    with pytest.raises(SystemExit, match="không hợp lệ"):
        runner._verify_existing_runs_clean(results)

    # 3. cmd_merge chặn manifest sai commit/size/sha256 và chấp nhận manifest đúng
    target_empty = tmp_path / "empty_run"
    (target_empty / "results").mkdir(parents=True)
    monkeypatch.setattr(runner, "RUN_DIR", target_empty)
    payloads = _valid_payloads(rid, 0.5)
    bad_manifest_zip = tmp_path / "bad_manifest.zip"
    with zipfile.ZipFile(bad_manifest_zip, "w") as z:
        for f, raw in payloads.items():
            z.writestr(f"stage2/{rid}/{f}", raw)
        z.writestr("manifest.json", json.dumps({
            "locked_commit": "WRONG",
            "n_runs": 1,
            "files": {f"stage2/{rid}/per_user.parquet": {"size": 1, "sha256": "0" * 64}},
        }))
    with pytest.raises(SystemExit, match="locked_commit"):
        runner.main(["gop", str(bad_manifest_zip)])

    # Chặn lượt thiếu tệp (3/4) trong ZIP
    partial_zip = tmp_path / "partial.zip"
    _archive(partial_zip, rid, {f: payloads[f] for f in runner.REQUIRED[:3]})
    with pytest.raises(SystemExit, match="thiếu tệp"):
        runner.main(["gop", str(partial_zip)])

    # 4. sync dừng báo xung đột khi cả nguồn và đích đều hợp lệ nhưng khác nội dung
    src, dst = tmp_path / "src_sync", tmp_path / "dst_sync"
    _write_run(src, rid, 0.5)
    _write_run(dst, rid, 0.9)
    for base in (src, dst):
        (base / "moi_truong_cpu_s0.json").write_bytes(_env())
    with pytest.raises(SystemExit, match="Xung đột đồng bộ"):
        runner.sync(src, dst)

@pytest.fixture
def local_runner(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path)
    monkeypatch.setattr(runner, "check_code", lambda: None)
    return tmp_path / "results"


def test_v3_missing_column_rejected_by_cache_and_zip(local_runner, tmp_path):
    rid = "popular__all_0core__s0__test"
    payloads = _valid_payloads(rid)
    u = pd.read_parquet(io.BytesIO(payloads["per_user.parquet"]))
    payloads["per_user.parquet"] = u.drop(columns="target_score@0").to_parquet(index=False)
    archive = _archive(tmp_path / "missing.zip", rid, payloads)
    with pytest.raises(SystemExit, match="target_score@0"):
        runner.main(["gop", archive])
    d = _write_run(local_runner, rid)
    (d / "per_user.parquet").write_bytes(payloads["per_user.parquet"])
    assert not runner._finished(rid)
    with pytest.raises(SystemExit, match="target_score@0"):
        runner._verify_existing_runs_clean(local_runner)


@pytest.mark.parametrize("opts", [{"manifest": False}, {"env": None}, {"env": b"{}"}])
def test_v3_merge_requires_manifest_and_environment(local_runner, tmp_path, opts):
    rid = "popular__all_0core__s0__test"
    archive = _archive(tmp_path / "bad.zip", rid, _valid_payloads(rid), **opts)
    with pytest.raises(SystemExit, match="manifest|moi_truong"):
        runner.main(["gop", archive])
    assert not (local_runner / "stage2" / rid).exists()


def test_v3_merge_checks_all_sources_and_destination_before_writing(local_runner, tmp_path):
    a, b = "popular__all_0core__s0__test", "als__all_0core__s0__test"
    za = _archive(tmp_path / "a.zip", a, _valid_payloads(a))
    zb = _archive(tmp_path / "b.zip", b, _valid_payloads(b), env=_env("cpu_b"))
    with pytest.raises(SystemExit, match="moi_truong_cpu_s0"):
        runner.main(["gop", za, zb])
    assert not (local_runner / "stage2").exists()
    runner.main(["gop", za])
    with pytest.raises(SystemExit, match="moi_truong_cpu_s0"):
        runner.main(["gop", zb])
    assert not runner._finished(b)
    for rid, group, seed in [("popular__all_0core__s1__test", "cpu", 1), ("bpr__all_0core__s0__test", "gpu", 0)]:
        archive = _archive(tmp_path / "other.zip", rid, _valid_payloads(rid),
                           env=_env("other", group), env_name=f"moi_truong_{group}_s{seed}.json")
        runner.main(["gop", archive])
        assert runner._finished(rid)


def test_v3_sync_rejects_missing_and_conflicting_environment(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    a, b = "popular__all_0core__s0__test", "als__all_0core__s0__test"
    _write_run(src, a)
    _write_run(dst, b)
    name = "moi_truong_cpu_s0.json"
    (dst / name).write_bytes(_env())
    with pytest.raises(SystemExit, match=name):
        runner.sync(src, dst)
    (src / name).write_bytes(_env("other"))
    with pytest.raises(SystemExit, match=name):
        runner.sync(src, dst)
    assert not (dst / "stage2" / a).exists()
    assert (dst / name).read_bytes() == _env()
    (src / name).write_bytes(_env())
    runner.sync(src, dst)
    assert (dst / "stage2" / a).is_dir()


def test_prepare_preserves_existing_val_dir_and_rejects_nan_ndcg(tmp_path: Path, monkeypatch) -> None:
    """P1: chuan-bi không xóa thư mục val có sẵn khi lỗi, và từ chối NDCG@10 = NaN."""
    data_dir = tmp_path / "data"
    run_dir = tmp_path / "stage2_run"
    (run_dir / ".git").mkdir(parents=True)
    data_dir.mkdir(parents=True)
    monkeypatch.setattr(runner, "RUN_DIR", run_dir)
    monkeypatch.setattr(runner, "check_data", lambda _p: None)
    monkeypatch.setattr(runner, "check_code", lambda: None)
    monkeypatch.setattr(runner, "_move_legacy_runs", lambda: 0)
    monkeypatch.setattr(runner, "environment", lambda _g: {"nhom": _g})
    monkeypatch.setattr(runner, "DATA_FILES", ())

    # 1. Thư mục val có sẵn từ trước -> PHẢI DỪNG và giữ nguyên tệp cũ
    trial_dir = run_dir / "results/stage2/popular__all_0core__s0__val"
    trial_dir.mkdir(parents=True)
    sentinel = trial_dir / "keep.txt"
    sentinel.write_text("existing-val", encoding="utf-8")
    monkeypatch.setattr(runner, "run_stage2", lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("không được chạy đè")))
    with pytest.raises(SystemExit, match="Đã có sẵn"):
        runner.main(["chuan-bi", "--data", str(data_dir), "--nhom", "cpu"])
    assert sentinel.read_text(encoding="utf-8") == "existing-val"

    # 2. Lượt thử mới tạo trả NDCG@10 = NaN -> PHẢI DỪNG (không in đạt) và dọn thư mục thử
    import shutil
    shutil.rmtree(trial_dir)

    def _fake_run_nan(_args: str, _log: str) -> None:
        trial_dir.mkdir(parents=True)
        (trial_dir / "summary.json").write_text(json.dumps({
            "git_commit": runner.LOCKED_COMMIT,
            "device": "cpu",
            "metrics": {"ndcg@10": float("nan")},
        }), encoding="utf-8")

    monkeypatch.setattr(runner, "run_stage2", _fake_run_nan)
    with pytest.raises(SystemExit, match="không như mong đợi"):
        runner.main(["chuan-bi", "--data", str(data_dir), "--nhom", "cpu"])
    assert not trial_dir.exists()
