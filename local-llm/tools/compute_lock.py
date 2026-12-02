#!/usr/bin/env python3
"""Memory-aware compute gate: admits, serialises, watches and cleans up heavy jobs.

Every C-class (CPU-parallel, > ~1 GB) and G-class (loads a model into unified memory)
command in the llm-* skills runs through this gate. See rules C4, C13 and C20 in
local-llm/docs/agent-build-conventions.md and Design §4 of
docs/todos/todo-local-llm-skills.md. The file name is kept from the first draft of the
plan; the tool is more than a lock.

Usage (from the repo root, with the bare system python3; no venv needed):

    python3 local-llm/tools/compute_lock.py probe
    python3 local-llm/tools/compute_lock.py status
    python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N>
        [--max-gb <N>] [--timeout <s>] [--admit-timeout <s>] [--swap-growth-gb <N>]
        [--also-measure <substr>] [--on-exit "<shell command>"] -- <command...>
    python3 local-llm/tools/compute_lock.py selftest

What `run` does
  Admission (re-checked every 10 s until it passes or --admit-timeout expires):
    (a) class rule: no other g job running for a g job; at most 3 c jobs running;
    (b) --need-gb <= 12, and declared total of running jobs + this one <= 16;
    (c) measured available >= need + 2 GB headroom + memory that running jobs have
        declared but not yet allocated;
    (d) pressure level is not critical.
    On expiry: exit 75 without starting the command. There is no force flag.
  Watchdog (every 2 s): kill the job's process group (SIGTERM, SIGKILL after 10 s) and
    exit 99 when its footprint exceeds --max-gb; pressure is critical on 3 consecutive
    polls; swap used has grown more than --swap-growth-gb since the job started;
    available memory is under 1 GB on 3 consecutive polls; or --timeout passes.
  Cleanup: --on-exit runs whether the command succeeded, failed or was killed; the job
    leaves the ledger; ledger entries of dead gates are reclaimed.
  Log: one JSON line per run (refusals included) in local-llm/data/runtime/memory_log.jsonl.
  Exit code: 75 refused, 99 killed, 2 usage error, 127 command not found, otherwise the
    command's own exit code (128+N if it died from signal N).

State: local-llm/data/.locks/job-*.json (one file per running job), guarded by the
atomically created mutex directory local-llm/data/.locks/.mutex/.

Environment (for the self-test; skills never set these):
  COMPUTE_LOCK_DIR       ledger directory instead of local-llm/data/.locks
  COMPUTE_LOCK_LOG       memory log path instead of local-llm/data/runtime/memory_log.jsonl
  COMPUTE_LOCK_SIMULATE  JSON file re-read at every measurement. It can only make a
                         measurement worse, never better: {"available_gb_cap": N} lowers
                         available memory to at most N, {"pressure_floor": 4} raises the
                         pressure level to at least 4, {"swap_add_gb": N} adds N to swap
                         used. So it cannot be used to slip a job past admission.
  COMPUTE_LOCK_ADMIT_POLL, COMPUTE_LOCK_WATCH_POLL
                         shorter poll intervals (values above the defaults are ignored).

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
DEFAULT_LOCK_DIR = DATA / ".locks"
DEFAULT_LOG = DATA / "runtime" / "memory_log.jsonl"

GB = 1024**3
EXIT_REFUSED = 75  # EX_TEMPFAIL: not started
EXIT_KILLED = 99  # started, then killed by the watchdog

# Admission and watchdog limits (Design §4). Not configurable on purpose.
MAX_NEED_GB = 12.0
MAX_DECLARED_TOTAL_GB = 16.0
HEADROOM_GB = 2.0
MAX_C_JOBS = 3
LOW_AVAILABLE_GB = 1.0
CONSECUTIVE_POLLS = 3
TERM_GRACE_SECONDS = 10.0
ON_EXIT_TIMEOUT = 120.0
MUTEX_STALE_SECONDS = 30.0

DEFAULT_ADMIT_POLL = 10.0
DEFAULT_WATCH_POLL = 2.0

PRESSURE_NAMES = {1: "normal", 2: "warning", 4: "critical"}
CRITICAL = 4


# --------------------------------------------------------------------------- paths


def lock_dir() -> Path:
    env = os.environ.get("COMPUTE_LOCK_DIR")
    return Path(env) if env else DEFAULT_LOCK_DIR


def log_path() -> Path:
    env = os.environ.get("COMPUTE_LOCK_LOG")
    return Path(env) if env else DEFAULT_LOG


def poll_interval(var: str, default: float) -> float:
    """Env may shorten a poll interval, never lengthen it."""
    try:
        return max(0.05, min(default, float(os.environ[var])))
    except (KeyError, ValueError):
        return default


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def sh(cmd: list[str], timeout: float = 10.0) -> str | None:
    """Run a probe command; None if it is missing, fails or times out."""
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


# --------------------------------------------------------------------- measurement


def total_bytes() -> int | None:
    out = sh(["sysctl", "-n", "hw.memsize"])
    if out and out.strip().isdigit():
        return int(out.strip())
    try:  # Linux fallback
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    return None


def available_from_memory_pressure(total: int | None) -> int | None:
    if not total:
        return None
    out = sh(["/usr/bin/memory_pressure"])
    if not out:
        return None
    m = re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)\s*%", out)
    return int(total * float(m.group(1)) / 100) if m else None


def available_from_vm_stat() -> int | None:
    out = sh(["vm_stat"])
    if not out:
        return None
    m = re.search(r"page size of (\d+) bytes", out)
    page = int(m.group(1)) if m else 4096
    pages = 0
    found = False
    for key in ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"):
        m = re.search(rf"^{key}:\s+(\d+)\.?\s*$", out, re.MULTILINE)
        if m:
            pages += int(m.group(1))
            found = True
    return pages * page if found else None


def available_from_proc() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    return None


def pressure_level() -> int | None:
    out = sh(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"])
    if out and out.strip().isdigit():
        return int(out.strip())
    return None


def _size_to_bytes(num: str, unit: str) -> int:
    scale = {"K": 1024, "M": 1024**2, "G": 1024**3, "T": 1024**4}.get(unit.upper(), 1)
    return int(float(num) * scale)


def swap_used_total() -> tuple[int | None, int | None]:
    out = sh(["sysctl", "-n", "vm.swapusage"])
    if out:
        used = re.search(r"used\s*=\s*([\d.]+)([KMGT])", out)
        total = re.search(r"total\s*=\s*([\d.]+)([KMGT])", out)
        if used:
            return (
                _size_to_bytes(*used.groups()),
                _size_to_bytes(*total.groups()) if total else None,
            )
    try:  # Linux fallback
        info = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, _, v = line.partition(":")
            info[k] = int(v.split()[0]) * 1024
        return info["SwapTotal"] - info["SwapFree"], info["SwapTotal"]
    except (OSError, KeyError, ValueError, IndexError):
        return None, None


def simulated() -> dict:
    path = os.environ.get("COMPUTE_LOCK_SIMULATE")
    if not path:
        return {}
    try:
        return json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def measure() -> dict:
    """System memory now. Every field may be None if its probe failed."""
    total = total_bytes()
    avail, source = available_from_memory_pressure(total), "memory_pressure"
    if avail is None:
        avail, source = available_from_vm_stat(), "vm_stat"
    if avail is None:
        avail, source = available_from_proc(), "/proc/meminfo"
    if avail is None:
        source = "unavailable"
    level = pressure_level()
    swap_used, swap_total = swap_used_total()

    sim = simulated()  # may only tighten
    if "available_gb_cap" in sim:
        cap = int(float(sim["available_gb_cap"]) * GB)
        avail = cap if avail is None else min(avail, cap)
        source += "+simulated"
    if "pressure_floor" in sim:
        level = max(level or 1, int(sim["pressure_floor"]))
    if "swap_add_gb" in sim:
        swap_used = (swap_used or 0) + int(float(sim["swap_add_gb"]) * GB)

    return {
        "total": total,
        "available": avail,
        "available_source": source,
        "pressure": level,
        "swap_used": swap_used,
        "swap_total": swap_total,
    }


def processes() -> list[dict]:
    """Every live process: pid, pgid, rss (bytes), command. Zombies are skipped: they
    hold no memory, and one still listed in a process group would make a killed group
    look alive until its parent reaps it."""
    out = sh(["ps", "-axo", "pid=,pgid=,rss=,stat=,comm="])
    procs = []
    for line in (out or "").splitlines():
        parts = line.split(None, 4)
        if len(parts) < 4:
            continue
        try:
            pid, pgid, rss_kb = int(parts[0]), int(parts[1]), int(parts[2])
        except ValueError:
            continue
        if parts[3].startswith("Z"):
            continue
        procs.append(
            {
                "pid": pid,
                "pgid": pgid,
                "rss": rss_kb * 1024,
                "command": parts[4] if len(parts) > 4 else "",
            }
        )
    return procs


def footprint(pgid: int | None, also: str | None, procs: list[dict] | None = None) -> int:
    """Summed RSS of the job's process group plus any process matching `also`."""
    procs = processes() if procs is None else procs
    needle = also.lower() if also else None
    total = 0
    for p in procs:
        if pgid is not None and p["pgid"] == pgid:
            total += p["rss"]
        elif needle and needle in os.path.basename(p["command"]).lower():
            total += p["rss"]
    return total


def largest(procs: list[dict], n: int = 8) -> list[dict]:
    top = sorted(procs, key=lambda p: p["rss"], reverse=True)[:n]
    return [
        {
            "pid": p["pid"],
            "rss_gb": round(p["rss"] / GB, 2),
            "command": os.path.basename(p["command"])[:60],
        }
        for p in top
    ]


def gb(x: int | None) -> float | None:
    return None if x is None else round(x / GB, 2)


# -------------------------------------------------------------------------- ledger


def pid_alive(pid: int | None) -> bool:
    if not pid or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def group_alive(pgid: int | None, procs: list[dict]) -> bool:
    return bool(pgid) and any(p["pgid"] == pgid for p in procs)


class Mutex:
    """Short critical section around ledger reads and writes (atomic mkdir)."""

    def __init__(self, root: Path):
        self.path = root / ".mutex"

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + 60
        while True:
            try:
                os.mkdir(self.path)
                (self.path / "owner").write_text(str(os.getpid()))
                return self
            except FileExistsError:
                if self._stale():
                    shutil.rmtree(self.path, ignore_errors=True)
                    continue
                if time.monotonic() > deadline:
                    raise SystemExit(f"compute_lock: ledger mutex {self.path} is stuck")
                time.sleep(0.05)

    def _stale(self) -> bool:
        try:
            owner = int((self.path / "owner").read_text())
            if not pid_alive(owner):
                return True
        except (OSError, ValueError):
            pass
        try:
            return time.time() - self.path.stat().st_mtime > MUTEX_STALE_SECONDS
        except FileNotFoundError:
            return False

    def __exit__(self, *exc):
        shutil.rmtree(self.path, ignore_errors=True)


def read_jobs(root: Path) -> list[tuple[Path, dict]]:
    jobs = []
    for f in sorted(root.glob("job-*.json")):
        try:
            jobs.append((f, json.loads(f.read_text())))
        except (OSError, json.JSONDecodeError):
            continue
    return jobs


def live_jobs(root: Path, procs: list[dict]) -> list[dict]:
    """Ledger entries still holding memory; removes entries whose gate and group are dead.

    Call with the mutex held. An entry whose gate died (e.g. SIGKILL) but whose process
    group still runs is kept and marked orphaned: its memory is still in use.
    """
    out = []
    for f, job in read_jobs(root):
        if job.get("host") not in (None, socket.gethostname()):
            out.append(job)
            continue
        gate_alive = pid_alive(job.get("gate_pid"))
        grp_alive = group_alive(job.get("pgid"), procs)
        if not gate_alive and not grp_alive:
            f.unlink(missing_ok=True)
            continue
        job["orphaned"] = not gate_alive
        out.append(job)
    return out


def write_job(path: Path, job: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(job, indent=2) + "\n")
    os.replace(tmp, path)


def append_log(entry: dict) -> None:
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")


# ------------------------------------------------------------------------ admission


def admission_failures(
    cls: str, need: float, jobs: list[dict], mem: dict, procs: list[dict]
) -> list[str]:
    """Reasons this job may not start now; empty list means admit."""
    fails = []
    g_running = [j for j in jobs if j.get("class") == "g"]
    c_running = [j for j in jobs if j.get("class") == "c"]
    if cls == "g" and g_running:
        names = ", ".join(j.get("name", "?") for j in g_running)
        fails.append(f"(a) class rule: a g job is already running ({names})")
    if cls == "c" and len(c_running) >= MAX_C_JOBS:
        fails.append(f"(a) class rule: {len(c_running)} c jobs already running (max {MAX_C_JOBS})")

    declared = sum(float(j.get("need_gb", 0)) for j in jobs)
    if need > MAX_NEED_GB:
        fails.append(f"(b) --need-gb {need:g} exceeds the single-job ceiling {MAX_NEED_GB:g}")
    if declared + need > MAX_DECLARED_TOTAL_GB:
        fails.append(
            f"(b) declared total {declared:g} + {need:g} GB exceeds {MAX_DECLARED_TOTAL_GB:g}"
        )

    # Memory running jobs declared but have not allocated yet is not visible in
    # `available`; reserve it so two jobs admitted together cannot share one reading.
    reserved = 0.0
    for j in jobs:
        used = footprint(j.get("pgid"), j.get("also_measure"), procs) / GB
        reserved += max(0.0, float(j.get("need_gb", 0)) - used)
    avail = mem.get("available")
    if avail is None:
        fails.append("(c) available memory could not be measured")
    else:
        want = need + HEADROOM_GB + reserved
        if avail / GB < want:
            fails.append(
                f"(c) available {avail / GB:.1f} GB < need {need:g} + headroom "
                f"{HEADROOM_GB:g} + reserved-by-running-jobs {reserved:.1f} GB"
            )
    if (mem.get("pressure") or 0) >= CRITICAL:
        fails.append("(d) memory pressure is critical")
    return fails


def admissible_now(jobs: list[dict], mem: dict, procs: list[dict]) -> float:
    """Largest --need-gb rules (b) and (c) would admit right now (class rule aside)."""
    if (mem.get("pressure") or 0) >= CRITICAL or mem.get("available") is None:
        return 0.0
    declared = sum(float(j.get("need_gb", 0)) for j in jobs)
    reserved = sum(
        max(0.0, float(j.get("need_gb", 0)) - footprint(j.get("pgid"), j.get("also_measure"), procs) / GB)
        for j in jobs
    )
    room = min(
        MAX_NEED_GB,
        MAX_DECLARED_TOTAL_GB - declared,
        mem["available"] / GB - HEADROOM_GB - reserved,
    )
    return round(max(0.0, room), 1)


# ------------------------------------------------------------------------- commands


def probe_dict() -> dict:
    procs = processes()
    mem = measure()
    root = lock_dir()
    with Mutex(root):
        jobs = live_jobs(root, procs)
    return {
        "measured_at": now_iso(),
        "total_gb": gb(mem["total"]),
        "available_gb": gb(mem["available"]),
        "available_source": mem["available_source"],
        "pressure_level": mem["pressure"],
        "pressure": PRESSURE_NAMES.get(mem["pressure"] or 0, "unknown"),
        "swap_used_gb": gb(mem["swap_used"]),
        "swap_total_gb": gb(mem["swap_total"]),
        "running_jobs": len(jobs),
        "declared_gb_running": round(sum(float(j.get("need_gb", 0)) for j in jobs), 2),
        "admissible_need_gb_now": admissible_now(jobs, mem, procs),
        "largest_processes": largest(procs),
    }


def cmd_probe(_args: argparse.Namespace) -> int:
    print(json.dumps(probe_dict(), indent=2))
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    procs = processes()
    root = lock_dir()
    with Mutex(root):
        jobs = live_jobs(root, procs)
    if not jobs:
        print("free")
    for j in jobs:
        fp = footprint(j.get("pgid"), j.get("also_measure"), procs)
        tag = ""
        if j.get("orphaned"):
            tag = (
                f"  [ORPHANED: gate pid {j.get('gate_pid')} is gone but process group "
                f"{j.get('pgid')} still runs; stop it with: kill -TERM -{j.get('pgid')}]"
            )
        print(
            f"running {j.get('name')} class={j.get('class')} need={j.get('need_gb')}GB "
            f"gate_pid={j.get('gate_pid')} pgid={j.get('pgid')} started={j.get('started')} "
            f"footprint={fp / GB:.2f}GB{tag}"
        )
    p = probe_dict()
    print(
        "probe: available={available_gb}GB ({available_source}) pressure={pressure} "
        "swap_used={swap_used_gb}GB declared_running={declared_gb_running}GB "
        "admissible_now={admissible_need_gb_now}GB".format(**p)
    )
    return 0


def kill_group(pgid: int, child: subprocess.Popen | None = None) -> None:
    """SIGTERM the whole process group, then SIGKILL whatever is left after 10 s."""
    try:
        os.killpg(pgid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return
    deadline = time.monotonic() + TERM_GRACE_SECONDS
    while time.monotonic() < deadline:
        if child is not None:
            child.poll()  # reap the leader so it does not linger as a zombie
        if not group_alive(pgid, processes()):
            return
        time.sleep(0.2)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def cmd_run(args: argparse.Namespace) -> int:
    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        print("compute_lock: no command given after --", file=sys.stderr)
        return 2
    need = float(args.need_gb)
    if need <= 0:
        print("compute_lock: --need-gb must be > 0", file=sys.stderr)
        return 2
    max_gb = float(args.max_gb) if args.max_gb is not None else need * 1.25
    admit_poll = poll_interval("COMPUTE_LOCK_ADMIT_POLL", DEFAULT_ADMIT_POLL)
    watch_poll = poll_interval("COMPUTE_LOCK_WATCH_POLL", DEFAULT_WATCH_POLL)
    root = lock_dir()
    job_file = root / f"job-{re.sub(r'[^A-Za-z0-9_.-]', '_', args.name)}-{os.getpid()}.json"

    entry = {
        "ts": now_iso(),
        "name": args.name,
        "class": args.cls,
        "need_gb": need,
        "max_gb": round(max_gb, 3),
        "cmd": command,
        "peak_gb": None,
        "min_available_gb": None,
        "swap_delta_gb": None,
        "max_pressure": None,
        "duration_s": None,
        "exit": None,
        "kill_reason": None,
        "refused_reason": None,
        "on_exit_status": None,
    }

    # ---- admission
    t_admit = time.monotonic()
    announced = False
    while True:
        procs = processes()
        mem = measure()
        with Mutex(root):
            jobs = live_jobs(root, procs)
            fails = admission_failures(args.cls, need, jobs, mem, procs)
            if not fails:
                job = {
                    "name": args.name,
                    "class": args.cls,
                    "need_gb": need,
                    "max_gb": max_gb,
                    "gate_pid": os.getpid(),
                    "pgid": None,
                    "host": socket.gethostname(),
                    "started": now_iso(),
                    "cmd": command,
                    "also_measure": args.also_measure,
                }
                write_job(job_file, job)
                break
        waited = time.monotonic() - t_admit
        if waited >= args.admit_timeout:
            entry.update(exit=EXIT_REFUSED, refused_reason="; ".join(fails))
            entry["min_available_gb"] = gb(mem["available"])
            entry["max_pressure"] = mem["pressure"]
            append_log(entry)
            print(f"compute_lock: REFUSED '{args.name}' after {waited:.0f}s (exit 75):", file=sys.stderr)
            for f in fails:
                print(f"  {f}", file=sys.stderr)
            print("  largest processes:", file=sys.stderr)
            for p in largest(procs):
                print(f"    {p['rss_gb']:6.2f} GB  pid {p['pid']}  {p['command']}", file=sys.stderr)
            print(
                "  Reduce the job (smaller model, quantisation, context, batch) or report; "
                "do not retry it unchanged and do not run it bare (C20.2).",
                file=sys.stderr,
            )
            return EXIT_REFUSED
        if not announced:
            print(f"compute_lock: waiting to admit '{args.name}': {'; '.join(fails)}", file=sys.stderr, flush=True)
            announced = True
        time.sleep(min(admit_poll, max(0.05, args.admit_timeout - waited)))

    # ---- launch
    if not args.quiet:
        print(f"compute_lock: admitted '{args.name}' (class {args.cls}, need {need:g} GB, max {max_gb:.2f} GB)", file=sys.stderr, flush=True)
    start_mem = measure()
    swap0 = start_mem["swap_used"]
    t0 = time.monotonic()
    stop = {"signal": None}

    def on_signal(signum, _frame):
        stop["signal"] = signum

    previous = {s: signal.signal(s, on_signal) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    child = None
    code = None
    kill_reason = None
    peak = 0
    min_avail = start_mem["available"]
    max_pressure = start_mem["pressure"]
    swap_delta = 0
    try:
        try:
            child = subprocess.Popen(command, start_new_session=True)
        except FileNotFoundError:
            print(f"compute_lock: command not found: {command[0]}", file=sys.stderr)
            code = 127
        if child is not None:
            pgid = child.pid
            with Mutex(root):
                job["pgid"] = pgid
                write_job(job_file, job)
            crit_polls = low_polls = 0
            while True:
                try:
                    child.wait(timeout=watch_poll)
                    break
                except subprocess.TimeoutExpired:
                    pass
                mem = measure()
                fp = footprint(pgid, args.also_measure)
                peak = max(peak, fp)
                if mem["available"] is not None:
                    min_avail = mem["available"] if min_avail is None else min(min_avail, mem["available"])
                if mem["pressure"] is not None:
                    max_pressure = max(max_pressure or 0, mem["pressure"])
                if mem["swap_used"] is not None and swap0 is not None:
                    swap_delta = max(swap_delta, mem["swap_used"] - swap0)
                crit_polls = crit_polls + 1 if (mem["pressure"] or 0) >= CRITICAL else 0
                low = mem["available"] is not None and mem["available"] < LOW_AVAILABLE_GB * GB
                low_polls = low_polls + 1 if low else 0

                if stop["signal"] is not None:
                    kill_reason = f"gate received signal {stop['signal']}"
                elif fp > max_gb * GB:
                    kill_reason = f"footprint {fp / GB:.2f} GB exceeded --max-gb {max_gb:.2f}"
                elif crit_polls >= CONSECUTIVE_POLLS:
                    kill_reason = f"memory pressure critical on {crit_polls} consecutive polls"
                elif swap0 is not None and mem["swap_used"] is not None and mem["swap_used"] - swap0 > args.swap_growth_gb * GB:
                    kill_reason = f"swap grew {(mem['swap_used'] - swap0) / GB:.2f} GB (> {args.swap_growth_gb:g})"
                elif low_polls >= CONSECUTIVE_POLLS:
                    kill_reason = f"available memory under {LOW_AVAILABLE_GB:g} GB on {low_polls} consecutive polls"
                elif time.monotonic() - t0 > args.timeout:
                    kill_reason = f"--timeout {args.timeout:g}s passed"
                if kill_reason:
                    print(f"compute_lock: KILLING '{args.name}': {kill_reason}", file=sys.stderr, flush=True)
                    kill_group(pgid, child)
                    try:
                        child.wait(timeout=TERM_GRACE_SECONDS)
                    except subprocess.TimeoutExpired:
                        pass
                    code = EXIT_KILLED
                    break
            if code is None:
                rc = child.returncode
                code = 128 - rc if rc is not None and rc < 0 else rc
                # The command may have left children in its group; do not leave them.
                if group_alive(pgid, processes()):
                    kill_group(pgid, child)
    finally:
        on_exit_status = None
        if args.on_exit:
            try:
                on_exit_status = subprocess.run(args.on_exit, shell=True, timeout=ON_EXIT_TIMEOUT, check=False).returncode
            except subprocess.TimeoutExpired:
                on_exit_status = "timeout"
            if on_exit_status != 0:
                print(f"compute_lock: --on-exit returned {on_exit_status}: {args.on_exit}", file=sys.stderr)
        with Mutex(root):
            job_file.unlink(missing_ok=True)
            live_jobs(root, processes())  # reclaim entries of dead gates
        for s, h in previous.items():
            signal.signal(s, h)
        entry.update(
            peak_gb=gb(peak),
            min_available_gb=gb(min_avail),
            swap_delta_gb=gb(swap_delta),
            max_pressure=max_pressure,
            duration_s=round(time.monotonic() - t0, 1),
            exit=code,
            kill_reason=kill_reason,
            on_exit_status=on_exit_status,
        )
        append_log(entry)
    return code if code is not None else 1


# ------------------------------------------------------------------------- selftest

ALLOC_300MB = (
    "import time; b = bytearray(300 * 1024 * 1024)\n"
    "for i in range(0, len(b), 4096): b[i] = 1\n"
    "time.sleep(30)"
)


def cmd_selftest(_args: argparse.Namespace) -> int:
    """Prove every admission rule, watchdog condition and exit code in a temp dir."""
    me = str(Path(__file__).resolve())
    py = sys.executable
    t_start = time.monotonic()
    mem = measure()
    if (mem["pressure"] or 0) >= CRITICAL:
        print("selftest: memory pressure is critical now; wait a few minutes and retry")
        return EXIT_REFUSED
    if mem["available"] is not None and mem["available"] < (HEADROOM_GB + 1) * GB:
        print(f"selftest: only {mem['available'] / GB:.1f} GB available; retry later")
        return EXIT_REFUSED

    with tempfile.TemporaryDirectory(prefix="compute-gate-selftest-") as tmp:
        tmpdir = Path(tmp)
        sim_file = tmpdir / "simulate.json"
        env = {
            **os.environ,
            "COMPUTE_LOCK_DIR": str(tmpdir / "locks"),
            "COMPUTE_LOCK_LOG": str(tmpdir / "memory_log.jsonl"),
            "COMPUTE_LOCK_SIMULATE": str(sim_file),
            "COMPUTE_LOCK_ADMIT_POLL": "0.2",
            "COMPUTE_LOCK_WATCH_POLL": "0.25",
        }
        runs = 0
        failures = []

        def simulate(**kw):
            sim_file.write_text(json.dumps(kw))

        def gate(name, cls, need, cmd, *extra, wait=True):
            nonlocal runs
            runs += 1
            argv = [py, me, "run", "--quiet", "--name", name, "--class", cls,
                    "--need-gb", str(need), *extra, "--", *cmd]
            p = subprocess.Popen(argv, env=env, stderr=subprocess.PIPE, text=True)
            if not wait:
                return p
            _, err = p.communicate(timeout=90)
            return p.returncode, err

        def check(label, ok, detail=""):
            print(f"selftest: {'ok  ' if ok else 'FAIL'} {label}{(' — ' + detail) if detail and not ok else ''}")
            if not ok:
                failures.append(label)

        def span_job(path):
            return [py, "-c",
                    "import sys, time; t0 = time.time(); time.sleep(0.8); "
                    "open(sys.argv[1], 'w').write(f'{t0} {time.time()}')", str(path)]

        def spans(*paths):
            return sorted(tuple(map(float, Path(p).read_text().split())) for p in paths)

        simulate()

        # 1. Two g jobs do not overlap.
        ps_ = [gate(f"g-{t}", "g", 0.05, span_job(tmpdir / f"g{t}.txt"), wait=False) for t in "ab"]
        codes = [p.wait(timeout=60) for p in ps_]
        (a0, a1), (b0, b1) = spans(tmpdir / "ga.txt", tmpdir / "gb.txt")
        check("(a) two g jobs run one after the other", codes == [0, 0] and a1 <= b0, f"codes {codes}, spans {a0:.2f}-{a1:.2f}, {b0:.2f}-{b1:.2f}")

        # 2. Two c jobs do overlap.
        ps_ = [gate(f"c-{t}", "c", 0.05, span_job(tmpdir / f"c{t}.txt"), wait=False) for t in "ab"]
        codes = [p.wait(timeout=60) for p in ps_]
        (a0, a1), (b0, b1) = spans(tmpdir / "ca.txt", tmpdir / "cb.txt")
        check("(a) two c jobs run at the same time", codes == [0, 0] and b0 < a1, f"codes {codes}")

        # 3. A fourth c job is refused while three run.
        hold = [py, "-c", "import time; time.sleep(4)"]
        holders = [gate(f"c-hold-{i}", "c", 0.05, hold, wait=False) for i in range(3)]
        time.sleep(1.0)
        marker = tmpdir / "c4-started"
        code, err = gate("c-fourth", "c", 0.05, [py, "-c", f"open({str(marker)!r}, 'w')"], "--admit-timeout", "1")
        check("(a) a 4th c job is refused with 75 while 3 run", code == EXIT_REFUSED and not marker.exists() and "(a)" in err, f"exit {code}")
        for h in holders:
            h.wait(timeout=60)

        # 4. Size ceilings: need > 12 refused; declared total > 16 refused.
        marker = tmpdir / "big-started"
        code, err = gate("need-999", "g", 999, [py, "-c", f"open({str(marker)!r}, 'w')"], "--admit-timeout", "1")
        check("(b) --need-gb 999 is refused with 75 and never started", code == EXIT_REFUSED and not marker.exists(), f"exit {code}")
        ledger = tmpdir / "locks"
        ledger.mkdir(parents=True, exist_ok=True)
        fake = ledger / "job-fake-declared.json"
        fake.write_text(json.dumps({"name": "fake", "class": "c", "need_gb": 15.5, "gate_pid": os.getpid(), "pgid": None, "host": socket.gethostname()}))
        code, err = gate("over-total", "c", 1, [py, "-c", "pass"], "--admit-timeout", "1")
        fake.unlink()
        check("(b) declared total above 16 GB is refused with 75", code == EXIT_REFUSED and "declared total" in err, f"exit {code}")

        # 5. Available memory below need + headroom is refused.
        simulate(available_gb_cap=2.5)
        code, err = gate("low-avail", "c", 1, [py, "-c", "pass"], "--admit-timeout", "1")
        check("(c) available < need + 2 GB headroom is refused with 75", code == EXIT_REFUSED and "(c)" in err, f"exit {code}")

        # 6. Critical pressure is refused.
        simulate(pressure_floor=4)
        code, err = gate("critical", "c", 0.05, [py, "-c", "pass"], "--admit-timeout", "1")
        check("(d) critical pressure is refused with 75", code == EXIT_REFUSED and "(d)" in err, f"exit {code}")
        simulate()

        # 7. Footprint over --max-gb is killed with 99 and --on-exit runs.
        hook = tmpdir / "hook-ran"
        code, err = gate("alloc-300mb", "g", 0.08, [py, "-c", ALLOC_300MB], "--max-gb", "0.1", "--on-exit", f"touch {hook}")
        check("watchdog: 300 MB job over --max-gb 0.1 killed with 99, --on-exit ran", code == EXIT_KILLED and hook.exists() and "exceeded --max-gb" in err, f"exit {code}")

        # 8. Critical pressure during the run is killed after 3 polls.
        p = gate("crit-during", "c", 0.05, [py, "-c", "import time; time.sleep(30)"], wait=False)
        time.sleep(0.8)
        simulate(pressure_floor=4)
        _, err = p.communicate(timeout=60)
        simulate()
        check("watchdog: critical pressure on 3 polls kills with 99", p.returncode == EXIT_KILLED and "critical" in err, f"exit {p.returncode}")

        # 9. Swap growth beyond --swap-growth-gb is killed.
        p = gate("swap-grow", "c", 0.05, [py, "-c", "import time; time.sleep(30)"], "--swap-growth-gb", "2", wait=False)
        time.sleep(0.8)
        simulate(swap_add_gb=3)
        _, err = p.communicate(timeout=60)
        simulate()
        check("watchdog: swap growth > --swap-growth-gb kills with 99", p.returncode == EXIT_KILLED and "swap grew" in err, f"exit {p.returncode}")

        # 10. Available under 1 GB on 3 polls is killed.
        p = gate("low-during", "c", 0.05, [py, "-c", "import time; time.sleep(30)"], wait=False)
        time.sleep(0.8)
        simulate(available_gb_cap=0.5)
        _, err = p.communicate(timeout=60)
        simulate()
        check("watchdog: available < 1 GB on 3 polls kills with 99", p.returncode == EXIT_KILLED and "available memory under" in err, f"exit {p.returncode}")

        # 11. Timeout kills the whole process group, including a grandchild.
        gpid = tmpdir / "grandchild.pid"
        tree = [py, "-c",
                "import subprocess, sys, time\n"
                f"c = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                f"open({str(gpid)!r}, 'w').write(str(c.pid))\n"
                "time.sleep(60)"]
        code, err = gate("timeout", "c", 0.05, tree, "--timeout", "1.5")
        gc = int(gpid.read_text()) if gpid.exists() else None
        time.sleep(0.3)
        check("watchdog: --timeout kills with 99 and takes the grandchild too", code == EXIT_KILLED and gc is not None and not pid_alive(gc), f"exit {code}, grandchild {gc} alive={pid_alive(gc)}")

        # 12. Normal exit codes propagate, --on-exit runs on success.
        hook2 = tmpdir / "hook2-ran"
        code, _ = gate("exit-3", "c", 0.05, [py, "-c", "raise SystemExit(3)"], "--on-exit", f"touch {hook2}")
        check("own exit code propagates and --on-exit runs on failure", code == 3 and hook2.exists(), f"exit {code}")

        # 13. Ledger is empty and every run is logged.
        left = list((tmpdir / "locks").glob("job-*.json"))
        check("ledger empty after all runs", not left, f"{left}")
        lines = (tmpdir / "memory_log.jsonl").read_text().splitlines()
        logged = [json.loads(x) for x in lines]
        check(f"every run left a log line ({len(logged)}/{runs})", len(logged) == runs, f"{len(logged)} lines for {runs} runs")
        peak = max((e.get("peak_gb") or 0) for e in logged)
        killed = next((e for e in logged if e["name"] == "alloc-300mb"), {})
        check("log records the 300 MB job's peak and kill reason", (killed.get("peak_gb") or 0) > 0.1 and killed.get("kill_reason"), f"{killed}")

        elapsed = time.monotonic() - t_start
        check(f"selftest finished in {elapsed:.0f}s (< 120 s)", elapsed < 120)
        print(f"selftest: largest job footprint {peak:.2f} GB (the 300 MB allocation)")

    if failures:
        print(f"selftest: {len(failures)} check(s) FAILED")
        return 1
    print("selftest: all checks passed")
    return 0


# ----------------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="compute_lock.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = ap.add_subparsers(dest="action", required=True)

    sub.add_parser("probe", help="print memory state as JSON").set_defaults(func=cmd_probe)
    sub.add_parser("status", help="running gated jobs, or 'free'").set_defaults(func=cmd_status)
    sub.add_parser("selftest", help="prove the gate's rules in a temp dir").set_defaults(func=cmd_selftest)

    run = sub.add_parser("run", help="admit, run, watch and clean up one job")
    run.add_argument("--name", required=True, help="job name")
    run.add_argument("--class", dest="cls", required=True, choices=("g", "c"), help="compute class")
    run.add_argument("--need-gb", required=True, type=float, help="declared peak memory (GB)")
    run.add_argument("--max-gb", type=float, default=None, help="kill above this footprint (default need x 1.25)")
    run.add_argument("--timeout", type=float, default=7200, help="kill after this many seconds (default 7200)")
    run.add_argument("--admit-timeout", type=float, default=900, help="refuse after waiting this long (default 900)")
    run.add_argument("--swap-growth-gb", type=float, default=2.0, help="kill if swap grows more than this (default 2)")
    run.add_argument("--also-measure", default=None, help="also count processes whose name contains this (e.g. ollama)")
    run.add_argument("--on-exit", default=None, help="shell command always run afterwards (e.g. 'ollama stop <model>')")
    run.add_argument("--quiet", action="store_true", help="no 'admitted' message")
    run.add_argument("command", nargs=argparse.REMAINDER, help="-- <command...>")
    run.set_defaults(func=cmd_run)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
