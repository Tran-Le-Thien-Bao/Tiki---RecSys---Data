"""Chạy 300 lượt Stage 2 chính thức trên máy của người được giao. Hướng dẫn: docs/DS300_Huong_dan_chay_300_luot.md

    python scripts/stage2_chay_chinh_thuc.py chuan-bi        # tạo bản mã khóa, kiểm dữ liệu, chạy thử trên validation
    python scripts/stage2_chay_chinh_thuc.py chay --nhom gpu # hoặc cpu; bị ngắt thì gõ lại đúng lệnh này
    python scripts/stage2_chay_chinh_thuc.py tinh-trang
    python scripts/stage2_chay_chinh_thuc.py gop FILE.zip    # nhận kết quả từ máy khác
    python scripts/stage2_chay_chinh_thuc.py dong-goi

Mã huấn luyện luôn chạy từ thư mục riêng `../stage2_run`, đứng ở đúng commit khóa.
Các lượt chạy lần lượt theo seed. Trong một nhóm, mỗi seed phải chạy trọn trên một loại máy.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time
import zipfile
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from recsys.experiments.stage2_checks import REQUIRED_COLUMNS

LOCKED_COMMIT = "f64702be47a78904669279d9865187b28a1b2c16"
RUN_DIR = REPO.parent / "stage2_run"
SEEDS = (0, 1, 2)
TEST = "--eval-split test"
# Mỗi dòng chạy cho một seed; `--seeds` được thêm lúc chạy
JOBS: dict[str, list[str]] = {
    "gpu": [
        f"--part 2a --models mf_bce --levels 0 0.05 {TEST} --device cuda",
        f"--part 2a --models bpr --levels 0 0.05 {TEST} --device cuda",
        f"--part 2a --models mf_bce --attacks observed bandwagon --levels 0.01 0.03 {TEST} --device cuda",
        *(f"--part 2b --attacks clean observed bandwagon --mitigations {m} {TEST} --device cuda"
          for m in ("filter", "random_drop", "trust", "esar_v1", "rce", "tce")),
        *(f"--part 2m --mitigations {m} {TEST} --device cuda"
          for m in ("none", "filter", "trust", "esar_v1", "esar_v2", "esar_m5", "esar_m6")),
    ],
    "cpu": [f"--part 2a --models {m} --levels 0 0.05 {TEST} --device cpu"
            for m in ("popular", "itemknn", "als", "lightfm")],
}
# (đường dẫn trong data/, số dòng, dấu vân tay nội dung)
DATA_FILES: tuple[tuple[str, int, str], ...] = (
    ("splits/all_0core/train.parquet", 278_320, "19b8718bffb8"),
    ("splits/all_0core/val.parquet", 29_694, "8aafe14c21d2"),
    ("splits/all_0core/test.parquet", 19_829, "98ff1d747e01"),
    ("processed/reviews_clean.parquet", 353_035, "84c8449e1380"),
    ("processed/products.parquet", 15_336, "12612200dbac"),
)
# Trường phải giống nhau giữa các phiên của cùng nhóm và seed
SAME_KEYS = {
    "gpu": ("gpu", "torch", "numpy", "python", "he_dieu_hanh"),
    "cpu": ("cpu", "torch", "numpy", "scipy", "python", "he_dieu_hanh"),
}
REQUIRED = ("summary.json", "per_user.parquet", "per_user_targets.parquet", "per_target_hits.parquet")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _artifact_error(filename: str, data: bytes, run_id: str) -> str | None:
    """Kiểm cấu trúc trước khi dùng cache hoặc nhập ZIP, không đọc toàn bộ bảng."""
    if not data:
        return f"{filename} rỗng"
    if filename == "summary.json":
        try:
            obj = json.loads(data)
        except (UnicodeDecodeError, json.JSONDecodeError):
            return f"{filename} hỏng"
        if not isinstance(obj, dict) or not isinstance(obj.get("metrics"), dict):
            return f"{filename} thiếu metrics"
        if obj.get("run_id") != run_id or obj.get("git_commit") != LOCKED_COMMIT:
            return f"{filename} sai run_id hoặc commit"
    else:
        import pyarrow.parquet as pq
        try:
            meta = pq.read_metadata(io.BytesIO(data))
        except Exception:  # noqa: BLE001
            return f"{filename} hỏng"
        if not meta.num_rows:
            return f"{filename} không có dòng"
        missing = set(REQUIRED_COLUMNS[filename]) - set(meta.schema.names)
        if missing:
            return f"{filename} thiếu cột {', '.join(sorted(missing))}"
    return None


def _run_error(d: Path) -> str | None:
    for fname in REQUIRED:
        try:
            error = _artifact_error(fname, (d / fname).read_bytes(), d.name)
        except OSError:
            return f"thiếu hoặc không đọc được {fname}"
        if error:
            return error
    return None


def _is_valid_run_dir(d: Path) -> bool:
    return d.is_dir() and _run_error(d) is None


def _verify_existing_runs_clean(results_dir: Path, run_ids: Sequence[str] | None = None) -> None:
    """Chặn sớm nếu có thư mục kết quả đã tồn tại nhưng rỗng/hỏng/sai commit để tránh f64702b skip nhầm."""
    s2 = results_dir / "stage2"
    if not s2.exists():
        return
    allowed = set(run_ids) if run_ids is not None else None
    bad: list[str] = []
    for d in sorted(s2.iterdir()):
        if not d.is_dir() or d.name.endswith(".tam"):
            continue
        if allowed is not None and d.name not in allowed:
            continue
        error = _run_error(d)
        if error:
            bad.append(f"{d.name} ({error})")
    if bad:
        stop(
            f"Phát hiện {len(bad)} thư mục kết quả không hợp lệ/rỗng/sai commit (tránh cache cũ bỏ qua): "
            f"{', '.join(bad[:5])}. Cô lập thư mục này rồi chạy lại."
        )


def _current_tool_git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    except Exception:  # noqa: BLE001
        return None


def stop(msg: str) -> None:
    """Dừng với thông báo lỗi dễ đọc."""
    raise SystemExit(f"\nDỪNG: {msg}")


def fingerprint(path: Path) -> tuple[int, str]:
    """Số dòng và dấu vân tay nội dung (không phụ thuộc cách nén parquet)."""
    import pandas as pd
    df = pd.read_parquet(path)
    df = df[sorted(df.columns)].astype(str)
    return len(df), hashlib.sha256(pd.util.hash_pandas_object(df, index=False).to_numpy().tobytes()).hexdigest()[:12]


def environment(group: str) -> dict[str, str]:
    """Phần cứng và phiên bản thư viện, để ghi vào báo cáo."""
    import numpy
    import scipy
    import torch
    env = {"nhom": group, "python": platform.python_version(), "he_dieu_hanh": platform.platform(),
           "cpu": platform.processor() or platform.machine(), "torch": torch.__version__,
           "numpy": numpy.__version__, "scipy": scipy.__version__}
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                env["cpu"] = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    if group == "gpu":
        if not torch.cuda.is_available():
            stop("PyTorch không thấy GPU NVIDIA. Cài bản torch có CUDA (xem hướng dẫn, mục 2).")
        env["gpu"] = torch.cuda.get_device_name(0)
    return env


def _environment_index() -> dict[str, str]:
    """Tra từ danh sách đã khóa, không lấy nhóm/seed do tệp gửi đến tự khai."""
    index = {}
    for cfg in _expected():
        group = "gpu" if cfg.model in ("mf_bce", "bpr") else "cpu"
        index[cfg.run_id] = f"moi_truong_{group}_s{cfg.seed}.json"
    return index


def _environment_info(name: str, raw: bytes) -> dict[str, str]:
    try:
        info = json.loads(raw)
    except (ValueError, UnicodeError):
        stop(f"{name} không đọc được.")
    group = name.split("_")[2]
    if not isinstance(info, dict) or info.get("nhom") != group:
        stop(f"{name} thiếu hoặc sai nhóm máy.")
    for key in SAME_KEYS[group]:
        if not isinstance(info.get(key), str) or not info[key].strip():
            stop(f"{name} thiếu thông tin {key}.")
    return info


def _add_environment(envs: dict[str, bytes], name: str, raw: bytes) -> None:
    info = _environment_info(name, raw)
    if name in envs:
        ref = _environment_info(name, envs[name])
        diff = [k for k in SAME_KEYS[info["nhom"]] if ref[k] != info[k]]
        if diff:
            stop(f"Xung đột {name} ({', '.join(diff)}). Không gộp các máy khác nhau trong cùng seed.")
    else:
        envs[name] = raw


def _local_environments(root: Path, names: set[str]) -> dict[str, bytes]:
    envs = {}
    for name in sorted(names):
        path = root / name
        if not path.is_file():
            stop(f"Thiếu {path} cho lượt đã có. Cần khôi phục tệp môi trường gốc.")
        _add_environment(envs, name, path.read_bytes())
    return envs


def _existing_environments(root: Path, index: dict[str, str]) -> dict[str, bytes]:
    stage = root / "stage2"
    names = {index[d.name] for d in stage.iterdir() if d.name in index} if stage.exists() else set()
    names.update(name for name in set(index.values()) if (root / name).exists())
    return _local_environments(root, names)


def _save_environments(root: Path, envs: dict[str, bytes]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for name, data in envs.items():
        path = root / name
        if not path.exists():
            path.write_bytes(data)


def check_same_machine(group: str, seed: int) -> None:
    """Mọi lượt của một seed trong một nhóm phải chạy trên cùng loại phần cứng và phiên bản."""
    now, path = environment(group), RUN_DIR / "results" / f"moi_truong_{group}_s{seed}.json"
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        diff = [k for k in SAME_KEYS[group] if old.get(k) != now[k]]
        if diff:
            stop(f"Máy hoặc thư viện khác lần chạy trước của seed {seed} ({', '.join(diff)}): "
                 f"{[old.get(k) for k in diff]} so với {[now[k] for k in diff]}. Mỗi seed phải chạy trọn trên một loại máy.")
    else:
        path.write_text(json.dumps(now, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Môi trường:", now)


def check_code() -> None:
    """Bản mã chạy phải đứng ở commit khóa và chưa bị sửa (ngoài thư mục results/)."""
    if not (RUN_DIR / ".git").exists():
        stop("Chưa có bản mã khóa. Chạy lệnh chuan-bi trước.")
    git = lambda *a: subprocess.check_output(["git", *a], cwd=RUN_DIR, text=True).strip()  # noqa: E731
    if git("rev-parse", "HEAD") != LOCKED_COMMIT:
        stop(f"{RUN_DIR} không đứng ở commit khóa {LOCKED_COMMIT[:7]}.")
    dirty = git("status", "--porcelain", "--", ".", ":(exclude)results")
    if dirty:
        stop(f"Mã hoặc tệp trong {RUN_DIR} đã bị sửa (ngoài results/):\n{dirty}")


def check_data(root: Path) -> None:
    """Dữ liệu phải trùng với dữ liệu nhóm đã dùng."""
    for rel, n_rows, digest in DATA_FILES:
        path = root / rel
        if not path.exists():
            stop(f"Thiếu file {path}")
        if fingerprint(path) != (n_rows, digest):
            stop(f"{rel} khác dữ liệu của nhóm. Xin lại file từ Thiên Bảo hoặc An Bình.")
    print("Dữ liệu: đúng cả 5 file.")


def run_stage2(args: str, log_name: str, after_run: Callable[[], None] | None = None) -> None:
    """Chạy một lệnh stage2 trong bản mã khóa, vừa in vừa ghi log; gọi `after_run` sau mỗi lượt xong."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "CUBLAS_WORKSPACE_CONFIG": ":4096:8"}
    env.pop("PYTHONPATH", None)
    log = RUN_DIR / "results" / f"nhat_ky_{log_name}.txt"
    with log.open("a", encoding="utf-8") as f:
        f.write(f"### {time.strftime('%Y-%m-%d %H:%M:%S')} {args}\n")
        proc = subprocess.Popen([sys.executable, "-m", "recsys.experiments.stage2", *args.split()], cwd=RUN_DIR, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        for line in proc.stdout:
            print(line, end="", flush=True)
            f.write(line)
            f.flush()
            if after_run and " xong (" in line:
                after_run()
    if proc.wait():
        stop(f"Lệnh bị lỗi, xem {log}. Sửa nguyên nhân rồi gõ lại đúng lệnh cũ, lượt đã xong không chạy lại.")


def move_runs(pattern: str, dest: str) -> int:
    """Chuyển thư mục/file kết quả khớp mẫu sang thư mục khác trong results/ (không xóa)."""
    target, n = RUN_DIR / "results" / dest, 0
    for p in sorted((RUN_DIR / "results" / "stage2").glob(pattern)):
        target.mkdir(parents=True, exist_ok=True)
        if (target / p.name).exists():
            stop(f"{target / p.name} đã tồn tại; đổi tên thư mục đó rồi chạy lại.")
        shutil.move(str(p), str(target / p.name))
        n += 1
    return n


def _move_legacy_runs() -> int:
    """Chuyển kết quả thăm dò cũ (git_commit != LOCKED_COMMIT hoặc thiếu summary) sang stage2_tham_do."""
    s2 = RUN_DIR / "results" / "stage2"
    if not s2.exists():
        return 0
    moved = 0
    has_locked_official = False
    for d in sorted(s2.iterdir()):
        if not d.is_dir() or d.name.endswith(".tam"):
            continue
        sp = d / "summary.json"
        commit = None
        if sp.is_file():
            try:
                commit = json.loads(sp.read_text(encoding="utf-8")).get("git_commit")
            except (OSError, json.JSONDecodeError):
                commit = None
        if commit == LOCKED_COMMIT:
            has_locked_official = True
            continue
        if "__test" in d.name:
            target = RUN_DIR / "results" / "stage2_tham_do"
            target.mkdir(parents=True, exist_ok=True)
            if (target / d.name).exists():
                stop(f"{target / d.name} đã tồn tại; đổi tên thư mục đó rồi chạy lại.")
            shutil.move(str(d), str(target / d.name))
            moved += 1
    if not has_locked_official:
        moved += sum(move_runs(p, "stage2_tham_do") for p in ("stage2a_*", "h6_hit_ratio.png"))
    return moved


def cmd_prepare(a: argparse.Namespace) -> None:
    """Tạo bản mã khóa, chép và kiểm dữ liệu, cất kết quả cũ, chạy thử trên validation."""
    data = Path(a.data).resolve()
    check_data(data)
    if not RUN_DIR.exists():
        subprocess.check_call(["git", "worktree", "add", "--detach", str(RUN_DIR), LOCKED_COMMIT], cwd=REPO)
    n = _move_legacy_runs()
    if n:
        print(f"Đã cất {n} mục kết quả thăm dò cũ sang stage2_tham_do.")
    check_code()
    for rel, _, _ in DATA_FILES:
        dst = RUN_DIR / "data" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(data / rel, dst)
    check_data(RUN_DIR / "data")

    groups = ("gpu", "cpu") if a.nhom == "tat-ca" else (a.nhom,)
    for g in groups:
        model, dev, ref, tol = ("mf_bce", "cuda", 0.0162, 0.0015) if g == "gpu" else ("popular", "cpu", 0.0024, 0.0001)
        environment(g)
        t0 = time.time()
        trial_dir = RUN_DIR / f"results/stage2/{model}__all_0core__s0__val"
        if trial_dir.exists():
            stop(f"Đã có sẵn thư mục kết quả validation {trial_dir}; hãy di chuyển hoặc cô lập trước khi chạy chuan-bi.")
        try:
            run_stage2(f"--part 2a --models {model} --attacks clean --levels 0 --seeds 0 --eval-split val --device {dev}", "chay_thu")
            s = json.loads((trial_dir / "summary.json").read_text(encoding="utf-8"))
            ndcg = s.get("metrics", {}).get("ndcg@10")
            ndcg_ok = (
                not isinstance(ndcg, bool)
                and isinstance(ndcg, (int, float))
                and math.isfinite(float(ndcg))
                and abs(float(ndcg) - ref) <= tol
            )
            if s.get("git_commit") != LOCKED_COMMIT or s.get("device") != dev or not ndcg_ok:
                stop(f"Lượt thử {model} không như mong đợi: NDCG@10 = {ndcg!r} (cần khoảng {ref}), device = {s.get('device')}. Báo Thiên Bảo.")
            print(f"Lượt thử {model}: NDCG@10 = {float(ndcg):.4f}, đạt, mất {time.time() - t0:.0f} giây.")
        finally:
            if trial_dir.exists():
                shutil.rmtree(trial_dir)   # lượt thử do chính lệnh này tạo
    print("\nCHUẨN BỊ XONG. Chưa có lượt test nào chạy.")


def sync(src: Path, dst: Path, known: set[str] | None = None) -> None:
    """Chép các lượt hợp lệ (đúng 4 tệp whitelist) từ src sang dst; dừng nếu hai bản hợp lệ khác nhau."""
    known = set() if known is None else known
    if not (src / "stage2").exists():
        return
    index = _environment_index()
    runs = [d for d in (src / "stage2").iterdir()
            if d.name in index and d.name not in known and _is_valid_run_dir(d)]
    envs = _existing_environments(dst, index)
    for name, data in _local_environments(src, {index[d.name] for d in runs}).items():
        _add_environment(envs, name, data)

    pending = []
    for d in runs:
        target = dst / "stage2" / d.name
        if target.exists():
            if not _is_valid_run_dir(target):
                stop(f"Lượt đích {target} hỏng, cần cô lập trước khi đồng bộ.")
            diff = [f for f in REQUIRED if (d / f).read_bytes() != (target / f).read_bytes()]
            if diff:
                stop(f"Xung đột đồng bộ ở lượt {d.name} ({', '.join(diff)}). Không tự ghi đè.")
        else:
            pending.append(d)
    _save_environments(dst, envs)
    for d in pending:
        _write_run(dst, d.name, {f: (d / f).read_bytes() for f in REQUIRED})
    known.update(d.name for d in runs)
    for f in src.glob("nhat_ky_*.txt"):
        if not (dst / f.name).exists() or f.stat().st_size > (dst / f.name).stat().st_size:
            shutil.copy2(f, dst / f.name)


def _write_run(root: Path, rid: str, payloads: dict[str, bytes]) -> None:
    part = root / "stage2" / f"{rid}.tam"
    if part.exists():
        shutil.rmtree(part)
    part.mkdir(parents=True)
    for fname, raw in payloads.items():
        (part / fname).write_bytes(raw)
    part.rename(root / "stage2" / rid)


def cmd_run(a: argparse.Namespace) -> None:
    """Chạy một nhóm lượt; chặn sớm cache hỏng và xác nhận đủ lượt sau khi xong mỗi seed."""
    check_code()
    check_data(RUN_DIR / "data")
    results, backup = RUN_DIR / "results", Path(a.sao_luu).resolve() if a.sao_luu else None
    known: set[str] = set()
    if backup:
        sync(backup, results)
    _verify_existing_runs_clean(results)
    _existing_environments(results, _environment_index())
    save = (lambda: sync(results, backup, known)) if backup else None
    if os.name == "nt":   # giữ máy không tự ngủ trong lúc chạy, không đổi cài đặt máy
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    expected = _expected()
    for seed in a.seed:
        check_same_machine(a.nhom, seed)
        for i, job in enumerate(JOBS[a.nhom], 1):
            _verify_existing_runs_clean(results)
            print(f"\n=== Nhóm {a.nhom}, seed {seed}, lệnh {i}/{len(JOBS[a.nhom])}: {job}", flush=True)
            run_stage2(f"{job} --seeds {seed}", f"{a.nhom}_s{seed}", save)
        if save:
            save()
        seed_cfgs = [c for c in expected if (c.model in ("mf_bce", "bpr")) == (a.nhom == "gpu") and c.seed == seed]
        missing = [c.run_id for c in seed_cfgs if not _finished(c.run_id)]
        if missing:
            stop(f"Nhóm {a.nhom}, seed {seed} chưa hoàn tất hợp lệ ({len(missing)}/{len(seed_cfgs)} lượt thiếu/hỏng): {', '.join(missing[:5])}")
    print(f"\nNHÓM {a.nhom.upper()}, SEED {' '.join(map(str, a.seed))} ĐÃ XONG.")
    cmd_status(a)


def _expected() -> list:
    from recsys.experiments.stage2 import stage2_configs
    from scripts.stage2_audit import build_expected_configs
    return build_expected_configs(extra_configs=stage2_configs("2m", seeds=(0, 1, 2), star="all", k=0, eval_split="test"))


def _finished(run_id: str) -> bool:
    return _is_valid_run_dir(RUN_DIR / "results/stage2" / run_id)


def cmd_status(_: argparse.Namespace) -> None:
    """In số lượt đã xong của từng nhóm và seed."""
    expected = _expected()
    for g in ("gpu", "cpu"):
        parts = []
        for s in SEEDS:
            cfgs = [c for c in expected if (c.model in ("mf_bce", "bpr")) == (g == "gpu") and c.seed == s]
            parts.append(f"seed {s}: {sum(_finished(c.run_id) for c in cfgs)}/{len(cfgs)}")
        print(f"Nhóm {g}: {', '.join(parts)}")


def _check_manifest(z: zipfile.ZipFile, runs: set[str], env_names: set[str]) -> None:
    members = set(z.namelist())
    if "manifest.json" not in members:
        stop(f"Thiếu manifest.json trong {z.filename}. Hãy đóng gói lại từ máy nguồn.")
    try:
        manifest = json.loads(z.read("manifest.json"))
    except (UnicodeError, ValueError) as exc:
        stop(f"manifest.json trong {z.filename} không đọc được: {exc}")
    if not isinstance(manifest, dict) or manifest.get("locked_commit") != LOCKED_COMMIT:
        stop(f"manifest.json trong {z.filename} sai locked_commit.")
    files = manifest.get("files")
    if not isinstance(files, dict) or manifest.get("n_runs") != len(runs):
        stop(f"manifest.json trong {z.filename} sai files hoặc n_runs.")
    required = {f"stage2/{rid}/{f}" for rid in runs for f in REQUIRED} | env_names
    missing = required - (members & files.keys())
    if missing:
        stop(f"{z.filename} hoặc manifest.json thiếu tệp: {', '.join(sorted(missing)[:5])}.")
    for name, meta in files.items():
        if name not in members:
            stop(f"manifest.json trong {z.filename} khai báo tệp thiếu: {name}")
        raw = z.read(name)
        if not isinstance(meta, dict) or meta.get("size") != len(raw) or meta.get("sha256") != _sha256_bytes(raw):
            stop(f"manifest.json trong {z.filename} sai size/sha256 ở tệp {name}")


def cmd_merge(a: argparse.Namespace) -> None:
    """Kiểm mọi ZIP, kể cả xung đột giữa các ZIP, trước khi ghi kết quả."""
    check_code()
    results = RUN_DIR / "results"
    index = _environment_index()
    envs = _existing_environments(results, index)
    staged: dict[str, dict[str, bytes]] = {}
    logs: dict[str, bytes] = {}
    for name in a.file:
        with zipfile.ZipFile(name) as z:
            members = z.namelist()
            if len(members) != len(set(members)):
                stop(f"File zip {name} có tên thành viên trùng lặp.")
            runs = set()
            for member in members:
                parts = member.split("/")
                if len(parts) == 3 and parts[0] == "stage2" and parts[1] in index:
                    runs.add(parts[1])
            env_names = {index[rid] for rid in runs}
            _check_manifest(z, runs, env_names)
            for env_name in sorted(env_names):
                _add_environment(envs, env_name, z.read(env_name))
            for rid in sorted(runs):
                data = {f: z.read(f"stage2/{rid}/{f}") for f in REQUIRED}
                for f, raw in data.items():
                    error = _artifact_error(f, raw, rid)
                    if error:
                        stop(f"Lượt {rid} trong {name} có tệp hỏng: {error}.")
                target = results / "stage2" / rid
                previous = staged.get(rid)
                if target.exists():
                    if not _is_valid_run_dir(target):
                        stop(f"Lượt đích {target} hỏng, cần cô lập trước khi gộp.")
                    previous = {f: (target / f).read_bytes() for f in REQUIRED}
                if previous is not None:
                    diff = [f for f in REQUIRED if data[f] != previous[f]]
                    if diff:
                        stop(f"Lượt {rid} khác nhau ({', '.join(diff)}). Không gộp tự động.")
                else:
                    staged[rid] = data
            for member in members:
                if member.startswith("nhat_ky_") and member.endswith(".txt") and Path(member).name == member:
                    logs.setdefault(member, z.read(member))

    _save_environments(results, envs)
    for rid, data in staged.items():
        _write_run(results, rid, data)
    for name, raw in logs.items():
        if not (results / name).exists():
            (results / name).write_bytes(raw)
    print(f"Đã thêm {len(staged)} lượt.")
    cmd_status(a)


def cmd_pack(a: argparse.Namespace) -> None:
    """Kiểm tra toàn bộ rồi nén đúng danh sách whitelist kèm manifest.json để gửi lại."""
    from recsys.experiments.stage2 import stage2_configs
    from scripts.stage2_audit import EXPECTED_T_VAL_BY_VARIANT, audit_stage2, render_audit_markdown
    check_code()
    results = RUN_DIR / "results"
    expected = _expected()
    rep = audit_stage2(
        results,
        expected_commit=LOCKED_COMMIT,
        expected_targets_per_group=(10, 10),
        expected_t_val=EXPECTED_T_VAL_BY_VARIANT.get("all_0core"),
        extra_configs=stage2_configs("2m", seeds=(0, 1, 2), star="all", k=0, eval_split="test"),
    )
    (results / "stage2_audit.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    (results / "stage2_audit.md").write_text(render_audit_markdown(rep), encoding="utf-8")
    print(f"Kiểm tra: {rep['n_passed_runs']}/{rep['n_expected_runs']} lượt đạt, {rep['n_errors']} lỗi {rep['error_counts']}")
    non_missing_errors = {k: v for k, v in rep["error_counts"].items() if k != "missing_run"}
    if non_missing_errors:
        stop(
            f"Phát hiện lỗi nghiêm trọng không thể bỏ qua dù dùng --van-gui: {non_missing_errors}. "
            f"Xem {results / 'stage2_audit.md'}."
        )
    if not rep["passed"] and not a.van_gui:
        stop(f"Chưa đạt đủ 300 lượt, xem {results / 'stage2_audit.md'}. Muốn gửi phần hợp lệ đang có thì thêm --van-gui.")
    completed = [c for c in expected if _finished(c.run_id)]
    n_done = len(completed)
    if n_done == 0:
        stop("Chưa có lượt hợp lệ nào để đóng gói.")
    index = _environment_index()
    envs = _local_environments(results, {index[c.run_id] for c in completed})
    out = REPO.parent / f"stage2_ket_qua_{n_done}_luot.zip"
    manifest_files: dict[str, dict[str, Any]] = {}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for cfg in completed:
            run_dir = results / "stage2" / cfg.run_id
            for fname in REQUIRED:
                fpath = run_dir / fname
                arcname = f"stage2/{cfg.run_id}/{fname}"
                data = fpath.read_bytes()
                z.writestr(arcname, data)
                manifest_files[arcname] = {"size": len(data), "sha256": _sha256_bytes(data)}
        for f in sorted([*(results / name for name in envs), *results.glob("nhat_ky_*.txt"), *results.glob("stage2_audit.*")]):
            data = f.read_bytes()
            z.writestr(f.name, data)
            manifest_files[f.name] = {"size": len(data), "sha256": _sha256_bytes(data)}
        manifest = {
            "locked_commit": LOCKED_COMMIT,
            "tool_git_commit": _current_tool_git_commit(),
            "n_runs": n_done,
            "files": manifest_files,
        }
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f"ĐÃ ĐÓNG GÓI: {out} ({out.stat().st_size / 1e6:.0f} MB). Gửi file này qua kênh riêng của nhóm.")


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="lenh", required=True)
    q = sub.add_parser("chuan-bi")
    q.add_argument("--data", default=str(REPO / "data"))
    q.add_argument("--nhom", choices=("gpu", "cpu", "tat-ca"), default="tat-ca")
    q.set_defaults(func=cmd_prepare)
    q = sub.add_parser("chay")
    q.add_argument("--nhom", choices=("gpu", "cpu"), required=True)
    q.add_argument("--seed", type=int, nargs="+", choices=SEEDS, default=list(SEEDS))
    q.add_argument("--sao-luu", default=None, help="Thư mục chép dự phòng sau mỗi lượt (cần khi dùng Colab)")
    q.set_defaults(func=cmd_run)
    sub.add_parser("tinh-trang").set_defaults(func=cmd_status)
    q = sub.add_parser("gop")
    q.add_argument("file", nargs="+")
    q.set_defaults(func=cmd_merge)
    q = sub.add_parser("dong-goi")
    q.add_argument("--van-gui", action="store_true")
    q.set_defaults(func=cmd_pack)
    a = p.parse_args(argv)
    a.func(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
