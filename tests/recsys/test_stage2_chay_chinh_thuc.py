"""Test script chạy chính thức: danh sách lệnh phủ đúng 300 lượt, không trùng; chép dự phòng chỉ lấy lượt đủ file."""
from __future__ import annotations

import json
import zipfile
from collections import Counter
from pathlib import Path

import pytest

from recsys.experiments import stage2
from scripts import stage2_chay_chinh_thuc as runner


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


def test_sync_copies_only_complete_runs(tmp_path: Path) -> None:
    src, dst = tmp_path / "a", tmp_path / "b"
    for name, files in (("du", runner.REQUIRED), ("thieu", runner.REQUIRED[:2])):
        (src / "stage2" / name).mkdir(parents=True)
        for f in files:
            (src / "stage2" / name / f).write_text("x")
    runner.sync(src, dst)
    assert sorted(p.name for p in (dst / "stage2").iterdir()) == ["du"]


def test_same_machine_checked_per_seed(tmp_path: Path, monkeypatch) -> None:
    """Đổi máy giữa hai seed thì được, giữa chừng một seed thì dừng."""
    (tmp_path / "results").mkdir()
    env = {"gpu": "T4", "torch": "2.8", "numpy": "1.26", "cpu": "x"}
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path)
    monkeypatch.setattr(runner, "environment", lambda g: dict(env))
    runner.check_same_machine("gpu", 0)
    env["cpu"] = "y"   # nhóm gpu không phụ thuộc tên CPU
    runner.check_same_machine("gpu", 0)
    env["gpu"] = "RTX 3050"
    runner.check_same_machine("gpu", 1)
    with pytest.raises(SystemExit, match="seed 0"):
        runner.check_same_machine("gpu", 0)


def test_merge_adds_missing_and_refuses_conflict(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(runner, "RUN_DIR", tmp_path / "run")
    monkeypatch.setattr(runner, "check_code", lambda: None)
    (tmp_path / "run" / "results").mkdir(parents=True)
    rid = runner._expected()[0].run_id
    def make(name: str, value: int) -> str:
        path = tmp_path / name
        with zipfile.ZipFile(path, "w") as z:
            for f in runner.REQUIRED:
                z.writestr(f"stage2/{rid}/{f}", json.dumps({"v": value}))
            z.writestr("stage2/khong_co_trong_danh_sach/summary.json", "{}")
            z.writestr("../ra_ngoai.txt", "x")
        return str(path)
    runner.main(["gop", make("a.zip", 1)])
    assert [p.name for p in (tmp_path / "run/results/stage2").iterdir()] == [rid]
    runner.main(["gop", make("a2.zip", 1)])
    with pytest.raises(SystemExit, match="khác nhau"):
        runner.main(["gop", make("b.zip", 2)])
