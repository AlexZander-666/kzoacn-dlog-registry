#!/usr/bin/env python3
"""KZOACN-DLOG-REGISTRY cycle controller: verify -> scan -> evolve -> build -> package -> report.

Single-writer lock (.state/controller.lock). The absolute deadline is stored in
.state/deadline_epoch on first start and never reset by a restart.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evolution_ledger as ledger  # noqa: E402
import evolve  # noqa: E402
import kzo_build  # noqa: E402
import kzo_scan  # noqa: E402
import kzo_verify  # noqa: E402
from kzo_common import ROOT, load_campaign, load_json, save_json, utcnow  # noqa: E402


def ensure_deadline(root: Path, cfg, budget_hours=None) -> float:
    path = root / ".state/deadline_epoch"
    if not path.exists():
        hours = budget_hours if budget_hours is not None else cfg["budget"]["max_wall_hours"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{time.time() + float(hours) * 3600:.3f}\n", encoding="utf-8")
    return float(path.read_text(encoding="utf-8").strip())


def ensure_ledger(root: Path, cfg) -> Path:
    db = root / ".state/evolution.sqlite3"
    con = ledger.connect(db)
    if con.execute("SELECT COUNT(*) c FROM events").fetchone()["c"] == 0:
        manifest = {
            "schema": "kzo-baseline-v1",
            "created_utc": utcnow(),
            "window": "KZO",
            "source_manifest": load_json(root / "evidence/source_manifest.json"),
            "skills": {r["name"]: r["content_sha256"] for r in load_json(root / cfg["paths"]["registry"])["skills"]},
        }
        mp = root / "artifacts/baseline/manifest.json"
        save_json(mp, manifest)
        rc = ledger.main(
            [
                "--root", str(root), "--db", str(db), "init",
                "--baseline-manifest", "artifacts/baseline/manifest.json",
                "--release-id", "baseline", "--actor", "kzo_controller",
            ]
        )
        if rc != 0:
            raise RuntimeError("ledger init failed")
    return db


def ledger_counts(root: Path):
    con = ledger.connect(root / ".state/evolution.sqlite3")
    counts = {r["kind"]: r["c"] for r in con.execute("SELECT kind, COUNT(*) c FROM events GROUP BY kind")}
    chain_ok = not ledger.verify_chain(con)
    active = ledger.get_meta(con, "active_release")
    return counts, chain_ok, active


def write_status(root: Path, cfg, cycle: int, summary: dict):
    counts, chain_ok, active = ledger_counts(root)
    deadline = float((root / ".state/deadline_epoch").read_text(encoding="utf-8").strip())
    remaining_h = max(0.0, (deadline - time.time()) / 3600.0)
    registry = load_json(root / cfg["paths"]["registry"])
    versions = "; ".join(f"{r['name']} {r['version']}" for r in registry["skills"])
    lines = [
        "# KZOACN-DLOG-REGISTRY — STATUS",
        "",
        f"Updated (UTC): {utcnow()}",
        "",
        "## State",
        f"- cycle: {cycle}",
        f"- deadline_utc: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(deadline))} | remaining_h: {remaining_h:.2f}",
        f"- last result: state={summary['state']} claims={summary['claims_verified']}/{summary['claims_total']} scan_clean={summary['scan_clean']} source_ok={summary['source_ok']}",
        f"- output zip: {summary['zip_path']} sha256={summary['zip_sha256']}",
        f"- evidence_basis: 本地源核验 + SHA-256 静态核对 + 实际执行脚本/Lean 构建；旧包摘录仅作对照",
        "",
        "## Self-evolution",
        f"- ledger active_release: {active} | chain_ok: {chain_ok} | doc_change events: {counts.get('doc_change', 0)} | incidents: {counts.get('incident', 0)}",
        f"- skills: {versions}",
        f"- this cycle: doc_changes={summary['doc_changes']} skills_updated={summary['skills_updated']} agents_block_updated={summary['agents_updated']}",
        "",
        "## Next",
        "- 周期由 watchdog/controller 继续；claim 未验或扫描命中则保持 PARTIAL 并记 gap incident，不自动放宽断言。",
        "",
    ]
    (root / "reports/STATUS.md").write_text("\n".join(lines), encoding="utf-8")


def write_review(root: Path, cycle: int, summary: dict):
    rdir = root / "reports/reviews"
    rdir.mkdir(parents=True, exist_ok=True)
    claims = load_json(root / "evidence/claims.json")
    rows = "\n".join(
        f"| {c['claim_id']} | {c['status']} | {c['source_id']} | {c['section']} | {c['observed_utc']} |"
        for c in claims["claims"]
    )
    text = "\n".join(
        [
            f"# 周期复核 — 第 {cycle} 周期",
            "",
            f"- UTC: {utcnow()}",
            f"- state: {summary['state']} | verified: {claims['verified']}/{claims['total']} | scan_clean: {summary['scan_clean']} | source_ok: {summary['source_ok']}",
            f"- zip sha256: {summary['zip_sha256']}",
            f"- doc_changes this cycle: {summary['doc_changes']} | skills: {summary['skills_updated']}",
            "",
            "## Claims",
            "",
            "| claim | status | source | section | observed_utc |",
            "|---|---|---|---|---|",
            rows,
            "",
            "## 未决",
            "",
            "- " + (", ".join(c["claim_id"] for c in claims["claims"] if c["status"] != "VERIFIED") or "无"),
            "",
        ]
    )
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    (rdir / f"REVIEW_{stamp}.md").write_text(text, encoding="utf-8")
    (rdir / "LATEST.md").write_text(text, encoding="utf-8")


def run_cycle(root: Path, cycle: int) -> dict:
    cfg = load_campaign(root)
    src = kzo_verify.verify_source(root)
    claims = kzo_verify.verify_claims(root)
    scan = kzo_scan.scan(root)
    ensure_ledger(root, cfg)
    ev = evolve.run_cycle_evolve(root, cycle)
    rollout = {
        "skills_summary": ev["skills_summary"],
        "doc_changes": ev["doc_changes"],
        "agents_updated": ev["agents_updated"],
        "changelog_updates": ev["changelog_updates"],
    }
    built = kzo_build.build_all(root, rollout=rollout)
    summary = {
        "cycle": cycle,
        "utc": utcnow(),
        "state": built["state"],
        "claims_verified": claims["verified"],
        "claims_total": claims["total"],
        "scan_clean": scan["clean"],
        "source_ok": src["ok"],
        "doc_changes": ev["doc_changes"],
        "skills_updated": [s["skill"] + "@" + s["version"] for s in ev["skills_updated"]],
        "agents_updated": ev["agents_updated"],
        "zip_path": built["zip"]["path"],
        "zip_sha256": built["zip"]["sha256"],
    }
    state_path = root / ".state/campaign.json"
    prev = load_json(state_path) if state_path.exists() else {"started_utc": utcnow(), "deadline_epoch": ensure_deadline(root, cfg)}
    prev.update(
        {
            "cycles": cycle,
            "last_cycle_utc": summary["utc"],
            "last_state": summary["state"],
            "last_zip_sha256": summary["zip_sha256"],
            "claims_verified": summary["claims_verified"],
            "claims_total": summary["claims_total"],
            "scan_clean": summary["scan_clean"],
            "source_ok": summary["source_ok"],
        }
    )
    save_json(state_path, prev)
    with open(root / "runs/cycles.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False) + "\n")
    with open(root / "evidence/run_cycle.log", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, ensure_ascii=False) + "\n")
    write_status(root, cfg, cycle, summary)
    write_review(root, cycle, summary)
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--once", action="store_true", help="run exactly one cycle")
    parser.add_argument("--loop", action="store_true", help="run cycles until the deadline")
    parser.add_argument("--interval", type=int, default=None, help="seconds between cycles in --loop mode")
    parser.add_argument("--max-cycles", type=int, default=0)
    parser.add_argument("--deadline-hours", type=float, default=None, help="only applied when creating the deadline file")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    cfg = load_campaign(root)
    (root / ".state").mkdir(parents=True, exist_ok=True)
    (root / "runs").mkdir(parents=True, exist_ok=True)
    lock_fh = open(root / ".state/controller.lock", "w", encoding="utf-8")
    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(json.dumps({"skipped": "another controller holds the lock"}), flush=True)
        return 0
    pidfile = root / "runs/controller.pid"
    pidfile.write_text(str(os.getpid()) + "\n", encoding="utf-8")
    try:
        deadline = ensure_deadline(root, cfg, args.deadline_hours)
        state_path = root / ".state/campaign.json"
        prev_cycles = load_json(state_path).get("cycles", 0) if state_path.exists() else 0
        cycle = int(prev_cycles)
        interval = int(args.interval if args.interval is not None else cfg["budget"]["cycle_interval_seconds"])
        run_once = args.once or not args.loop
        while True:
            cycle += 1
            try:
                summary = run_cycle(root, cycle)
                print(json.dumps({"cycle": cycle, **summary}, ensure_ascii=False), flush=True)
            except Exception:
                tb = traceback.format_exc()
                with open(root / "runs/errors.log", "a", encoding="utf-8") as fh:
                    fh.write(f"[{utcnow()}] cycle {cycle}\n{tb}\n")
                print(tb, file=sys.stderr, flush=True)
                if run_once:
                    return 1
            if run_once:
                return 0
            if args.max_cycles and cycle >= args.max_cycles:
                return 0
            deadline = float((root / ".state/deadline_epoch").read_text(encoding="utf-8").strip())
            if time.time() >= deadline:
                return 0
            stop = root / ".state/STOP"
            if stop.exists():
                print(json.dumps({"stopped": "STOP file present"}), flush=True)
                return 0
            time.sleep(max(1.0, min(interval, deadline - time.time())))
    finally:
        try:
            if pidfile.exists() and pidfile.read_text(encoding="utf-8").strip() == str(os.getpid()):
                pidfile.unlink()
        except OSError:
            pass
        lock_fh.close()


if __name__ == "__main__":
    raise SystemExit(main())
