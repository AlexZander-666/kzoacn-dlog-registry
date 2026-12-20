#!/usr/bin/env python3
"""Keep the KZO controller alive until .state/deadline_epoch; honor .state/STOP.

Reads .state/controller_args.json (list of kzo_controller.py arguments) on every
restart so argument changes are picked up. Never starts a second controller while
the recorded PID is alive (zombie-aware via /proc).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".state"
PIDFILE = ROOT / "runs/controller.pid"
WATCHDOG_PID = ROOT / "runs/watchdog.pid"
LOG = ROOT / "runs/controller.log"
DEADLINE = STATE / "deadline_epoch"
ARGS = STATE / "controller_args.json"
STOP = STATE / "STOP"
POLL_SECONDS = 10


def alive(pid: int) -> bool:
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return False
    try:
        state = stat.rsplit(")", 1)[1].split()[0]
    except IndexError:
        return False
    if state in ("Z", "X"):
        try:
            os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            pass
        return False
    return b"kzo_controller.py" in cmdline


def main() -> int:
    deadline = float(DEADLINE.read_text().strip())
    WATCHDOG_PID.parent.mkdir(parents=True, exist_ok=True)
    WATCHDOG_PID.write_text(str(os.getpid()) + "\n", encoding="utf-8")
    (ROOT / "runs").mkdir(exist_ok=True)
    (STATE / "controller_args.json").exists() or ARGS.write_text('["--loop"]\n', encoding="utf-8")
    while time.time() < deadline:
        if STOP.exists():
            print("STOP file present; watchdog exits", flush=True)
            return 0
        try:
            pid = int(PIDFILE.read_text().strip())
        except (OSError, ValueError):
            pid = None
        if pid and alive(pid):
            time.sleep(POLL_SECONDS)
            continue
        args = json.loads(ARGS.read_text(encoding="utf-8"))
        cmd = [sys.executable, str(ROOT / "scripts/kzo_controller.py")] + args
        with open(LOG, "ab") as logf:
            proc = subprocess.Popen(cmd, cwd=str(ROOT), stdout=logf, stderr=logf, start_new_session=True)
        PIDFILE.write_text(str(proc.pid) + "\n", encoding="utf-8")
        print(
            f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} restarted controller pid={proc.pid}",
            flush=True,
        )
        time.sleep(POLL_SECONDS)
    print("deadline reached; watchdog exits", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
