#!/usr/bin/env python3
"""Run (or record) Lean build/axiom audits for one KZO project.

Usage:
  python3 scripts/kzo_lean_audit.py --list
  python3 scripts/kzo_lean_audit.py --project dlog

Each run writes runs/lean/<project>.log and merges a record into
evidence/lean_build.json (projects:<name>). Failures are recorded, never hidden.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kzo_common import ROOT, load_json, save_json, utcnow  # noqa: E402

REPO = "repo/kzoacn-math"

PROJECTS = {
    "dlog": {
        "cwd": f"{REPO}/lean/dlog",
        "steps": [
            {"name": "cache", "cmd": ["lake", "exe", "cache", "get"], "timeout": 3600},
            {"name": "build", "cmd": ["lake", "build"], "timeout": 7200, "env": {"LEAN_NUM_THREADS": "16"}},
            {"name": "audit", "cmd": ["lake", "env", "lean", "-DwarningAsError=true", "Audit.lean"], "timeout": 3600},
        ],
    },
    "binary-dlog": {
        "cwd": f"{REPO}/lean/binary-dlog/formal",
        "steps": [
            {"name": "cache", "cmd": ["lake", "exe", "cache", "get"], "timeout": 3600},
            {"name": "build", "cmd": ["lake", "build", "BinaryPT.Solve"], "timeout": 7200, "env": {"LEAN_NUM_THREADS": "16"}},
            {"name": "checks", "cmd": ["lake", "env", "bash", "../checks/check.sh"], "timeout": 3600},
        ],
    },
    "ec-dlog-lean": {
        "cwd": f"{REPO}/lean/ec-dlog-lean",
        "steps": [
            {"name": "update", "cwd": f"{REPO}/lean/ec-dlog-lean/certified", "cmd": ["lake", "update"], "timeout": 1800},
            {"name": "cache", "cwd": f"{REPO}/lean/ec-dlog-lean/certified", "cmd": ["lake", "exe", "cache", "get"], "timeout": 3600},
            {"name": "check", "cmd": ["python3", "-BS", "certified/check.py", "certified/.lake/packages", "--jobs", "4"], "timeout": 10800},
        ],
    },
    "ec-dlog-sqrt12": {
        "cwd": f"{REPO}/lean/ec-dlog-sqrt12",
        "steps": [
            {"name": "audit", "cmd": ["python3", "-IBS", "check_rate.py", "../ec-dlog-lean/certified/.lake/packages", "--audit-all"], "timeout": 3600},
        ],
    },
}


def run_project(root: Path, name: str) -> dict:
    spec = PROJECTS[name]
    log_path = root / "runs/lean" / f"{name}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    steps_out = []
    ok = True
    with open(log_path, "w", encoding="utf-8") as logf:
        for step in spec["steps"]:
            cwd = root / step.get("cwd", spec["cwd"])
            env = dict(os.environ)
            env.update(step.get("env", {}))
            logf.write(f"\n===== [{step['name']}] cwd={cwd} cmd={' '.join(step['cmd'])} =====\n")
            logf.flush()
            t0 = time.time()
            try:
                proc = subprocess.run(step["cmd"], cwd=str(cwd), env=env, timeout=step["timeout"], capture_output=True, text=True)
                rc, out, err = proc.returncode, proc.stdout, proc.stderr
            except subprocess.TimeoutExpired as exc:
                rc, out, err = 124, (exc.stdout or "") if isinstance(exc.stdout, str) else "", f"timeout after {step['timeout']}s"
            except Exception as exc:  # noqa: BLE001
                rc, out, err = 125, "", f"{type(exc).__name__}: {exc}"
            dur = round(time.time() - t0, 1)
            logf.write(out or "")
            logf.write(err or "")
            logf.write(f"\n----- exit={rc} duration_s={dur} -----\n")
            steps_out.append({"name": step["name"], "cmd": step["cmd"], "exit_code": rc, "duration_s": dur,
                              "tail": ((out or "") + (err or ""))[-1500:]})
            if rc != 0:
                ok = False
                break
    record = {
        "project": name,
        "ok": ok,
        "finished_utc": utcnow(),
        "duration_s": round(time.time() - started, 1),
        "steps": steps_out,
        "log": log_path.relative_to(root).as_posix(),
    }
    path = root / "evidence/lean_build.json"
    data = load_json(path) if path.exists() else {"schema": "kzo-lean-build-v1", "projects": {}}
    data.setdefault("projects", {})[name] = record
    data["updated_utc"] = utcnow()
    save_json(path, data)
    return record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", choices=sorted(PROJECTS))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    if args.list or not args.project:
        print(json.dumps({k: v["steps"] for k, v in PROJECTS.items()}, ensure_ascii=False, indent=1))
        return 0
    rec = run_project(Path(args.root).resolve(), args.project)
    print(json.dumps({"project": rec["project"], "ok": rec["ok"], "duration_s": rec["duration_s"]}, ensure_ascii=False))
    return 0 if rec["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
