"""Test script chạy chính thức: danh sách lệnh phủ đúng 300 lượt, không trùng; chép dự phòng chỉ lấy lượt đủ file."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from recsys.experiments import stage2
from scripts import stage2_chay_chinh_thuc as runner


def test_jobs_cover_exactly_locked_list() -> None:
    seen: Counter[str] = Counter()
    for group, jobs in runner.JOBS.items():
        for job in jobs:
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
