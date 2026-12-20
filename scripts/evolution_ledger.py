#!/usr/bin/env python3
"""Append-only evolution ledger for the KZOACN-DLOG-REGISTRY project.

Events form a hash chain in SQLite. The ledger verifies evidence files by content
hash and applies promotion gates; it never runs experiments or edits files itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL,
  entity_id TEXT NOT NULL,
  created_utc TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  prev_hash TEXT NOT NULL,
  hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS releases (
  release_id TEXT PRIMARY KEY,
  parent TEXT,
  manifest_path TEXT,
  manifest_sha256 TEXT,
  created_utc TEXT NOT NULL,
  note TEXT
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""

ALLOWED_KINDS = {
    "init",
    "incident",
    "proposal",
    "evaluation",
    "promotion_rejected",
    "promote",
    "rollback",
    "doc_change",
}


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def changes_digest(changes) -> str:
    """Digest over the change manifest; must match between propose and evaluation."""
    items = [{"path": c["path"], "sha256": c["sha256"]} for c in changes]
    return hashlib.sha256(canon(items).encode("utf-8")).hexdigest()


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path) -> str:
    return sha_bytes(Path(path).read_bytes())


def connect(db) -> sqlite3.Connection:
    db = Path(db)
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def events(con):
    return con.execute("SELECT * FROM events ORDER BY seq").fetchall()


def last_hash(con) -> str:
    row = con.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
    return row["hash"] if row else ""


def chain_hash(prev: str, event: dict) -> str:
    body = {
        "event_id": event["event_id"],
        "kind": event["kind"],
        "entity_id": event["entity_id"],
        "created_utc": event["created_utc"],
        "payload": event["payload"],
    }
    return sha_bytes((prev + "\n" + canon(body)).encode("utf-8"))


def get_meta(con, key, default=None):
    row = con.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_meta(con, key, value):
    con.execute("INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def append(con, kind: str, entity_id: str, payload: dict, event_id: str | None = None):
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"unknown event kind {kind}")
    prev = last_hash(con) or "GENESIS"
    ev = {
        "event_id": event_id or f"ev-{uuid.uuid4().hex[:12]}",
        "kind": kind,
        "entity_id": entity_id,
        "created_utc": utcnow(),
        "payload": payload,
    }
    h = chain_hash(prev, ev)
    con.execute(
        "INSERT INTO events(event_id,kind,entity_id,created_utc,payload_json,prev_hash,hash) VALUES(?,?,?,?,?,?,?)",
        (ev["event_id"], kind, entity_id, ev["created_utc"], canon(payload), prev, h),
    )
    con.commit()
    return ev


def record_file(root, path) -> dict:
    p = Path(path)
    rp = (p if p.is_absolute() else Path(root) / p).resolve()
    if not rp.exists() or not rp.is_file():
        raise FileNotFoundError(f"evidence file missing: {path}")
    if rp.stat().st_size == 0:
        raise ValueError(f"evidence file empty: {path}")
    rootr = Path(root).resolve()
    rel = rp.relative_to(rootr).as_posix() if rp.is_relative_to(rootr) else str(rp)
    return {"path": rel, "sha256": sha_file(rp), "bytes": rp.stat().st_size}


def verify_file_record(root, rec) -> list[str]:
    problems = []
    p = Path(rec.get("path", ""))
    rp = (p if p.is_absolute() else Path(root) / p).resolve()
    if not rp.exists() or not rp.is_file():
        return [f"missing evidence file: {rec.get('path')}"]
    if rp.stat().st_size == 0:
        problems.append(f"empty evidence file: {rec.get('path')}")
    if sha_file(rp) != rec.get("sha256"):
        problems.append(f"evidence hash mismatch: {rec.get('path')}")
    return problems


def find_event(con, entity_id: str, kind: str | None = None):
    rows = con.execute(
        "SELECT * FROM events WHERE entity_id=?", (entity_id,)
    ).fetchall()
    for row in reversed(rows):
        if kind is None or row["kind"] == kind:
            return row
    return None


def parse_payload(row) -> dict:
    return json.loads(row["payload_json"])


def verify_chain(con) -> list[str]:
    problems = []
    prev = "GENESIS"
    for row in events(con):
        ev = {
            "event_id": row["event_id"],
            "kind": row["kind"],
            "entity_id": row["entity_id"],
            "created_utc": row["created_utc"],
            "payload": json.loads(row["payload_json"]),
        }
        h = chain_hash(prev, ev)
        if row["prev_hash"] != prev:
            problems.append(f"seq {row['seq']}: prev_hash mismatch")
        if row["hash"] != h:
            problems.append(f"seq {row['seq']}: hash mismatch")
        prev = row["hash"]
    return problems


def make_entity(con, prefix: str) -> str:
    while True:
        cand = f"{prefix}-{uuid.uuid4().hex[:10]}"
        if not con.execute("SELECT 1 FROM events WHERE entity_id=?", (cand,)).fetchone():
            return cand


def cmd_init(args, root) -> int:
    con = connect(args.db)
    if con.execute("SELECT COUNT(*) c FROM events").fetchone()["c"]:
        print(json.dumps({"error": "ledger already initialized"}, ensure_ascii=False))
        return 2
    manifest = record_file(root, args.baseline_manifest)
    con.execute(
        "INSERT OR REPLACE INTO releases(release_id,parent,manifest_path,manifest_sha256,created_utc,note) VALUES(?,?,?,?,?,?)",
        (args.release_id, None, manifest["path"], manifest["sha256"], utcnow(), args.actor),
    )
    set_meta(con, "active_release", args.release_id)
    con.commit()
    ev = append(con, "init", args.release_id, {"actor": args.actor, "baseline_manifest": manifest, "release_id": args.release_id})
    print(json.dumps({"event_id": ev["event_id"], "active_release": args.release_id, "baseline_manifest": manifest}, ensure_ascii=False))
    return 0


def cmd_record_incident(args, root) -> int:
    con = connect(args.db)
    if not args.evidence:
        print(json.dumps({"error": "at least one --evidence file is required"}, ensure_ascii=False))
        return 2
    evid = [record_file(root, p) for p in args.evidence]
    entity = make_entity(con, "i")
    ev = append(
        con,
        "incident",
        entity,
        {"incident_kind": args.kind, "summary": args.summary, "actor": args.actor, "evidence": evid},
    )
    print(json.dumps({"event_id": ev["event_id"], "entity_id": entity}, ensure_ascii=False))
    return 0


def cmd_propose(args, root) -> int:
    con = connect(args.db)
    active = get_meta(con, "active_release")
    if args.parent != active:
        print(json.dumps({"error": f"parent must equal active release {active}", "parent": args.parent}, ensure_ascii=False))
        return 2
    if not args.change:
        print(json.dumps({"error": "at least one --change file is required"}, ensure_ascii=False))
        return 2
    changes = [record_file(root, p) for p in args.change]
    evidence = [record_file(root, p) for p in args.evidence] if args.evidence else []
    incident_ids = list(args.incident or [])
    for iid in incident_ids:
        if not find_event(con, iid, "incident"):
            print(json.dumps({"error": f"unknown incident {iid}"}, ensure_ascii=False))
            return 2
    if not evidence and not incident_ids:
        print(json.dumps({"error": "at least one --evidence or --incident is required"}, ensure_ascii=False))
        return 2
    entity = make_entity(con, "p")
    payload = {
        "parent_release": args.parent,
        "author": args.author,
        "summary": args.summary,
        "changes": changes,
        "changes_sha256": changes_digest(changes),
        "evidence": evidence,
        "incident_ids": incident_ids,
    }
    ev = append(con, "proposal", entity, payload)
    print(json.dumps({"event_id": ev["event_id"], "entity_id": entity, "changes_sha256": payload["changes_sha256"], "parent_release": args.parent}, ensure_ascii=False))
    return 0


def _resolve_relative(root, report_path, rel):
    p = Path(rel)
    if p.is_absolute():
        return p
    return (Path(report_path).resolve().parent / p).resolve()


def cmd_record_evaluation(args, root) -> int:
    con = connect(args.db)
    prop = find_event(con, args.proposal, "proposal")
    if not prop:
        print(json.dumps({"error": f"unknown proposal {args.proposal}"}, ensure_ascii=False))
        return 2
    report_path = Path(args.report)
    if not report_path.is_absolute():
        report_path = (Path(root) / report_path).resolve()
    if not report_path.exists():
        print(json.dumps({"error": "report missing"}, ensure_ascii=False))
        return 2
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("proposal_id") != args.proposal:
        print(json.dumps({"error": "proposal_id in report does not match --proposal"}, ensure_ascii=False))
        return 2
    if report.get("changes_sha256") != parse_payload(prop)["changes_sha256"]:
        print(json.dumps({"error": "changes_sha256 in report does not match proposal"}, ensure_ascii=False))
        return 2
    entity = make_entity(con, "e")
    ev = append(
        con,
        "evaluation",
        entity,
        {
            "proposal_id": args.proposal,
            "report": record_file(root, report_path),
            "report_json": report,
            "changes_sha256": report.get("changes_sha256"),
        },
    )
    print(json.dumps({"event_id": ev["event_id"], "entity_id": entity}, ensure_ascii=False))
    return 0


def _numeric(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def cmd_promote(args, root) -> int:
    con = connect(args.db)
    reasons = []
    active = get_meta(con, "active_release")
    prop = find_event(con, args.proposal, "proposal")
    eva = find_event(con, args.evaluation, "evaluation")
    if not prop:
        reasons.append("proposal not found")
    if not eva:
        reasons.append("evaluation not found")
    if prop and eva:
        pp = parse_payload(prop)
        ep = parse_payload(eva)
        report = ep.get("report_json") or {}
        if pp["parent_release"] != active:
            reasons.append(f"proposal parent {pp['parent_release']} != active {active}")
        if ep.get("proposal_id") != args.proposal:
            reasons.append("evaluation proposal mismatch")
        if ep.get("changes_sha256") != pp["changes_sha256"]:
            reasons.append("evaluation changes mismatch")
        reasons += [f"proposal change: {p}" for p in _check_files(root, pp["changes"])]
        correctness = report.get("correctness") or {}
        if correctness.get("status") != "pass":
            reasons.append("correctness not pass")
        for ev in correctness.get("evidence", []):
            p = _resolve_relative(root, report_path_of(ep, root), ev)
            if not p.exists() or p.stat().st_size == 0:
                reasons.append(f"correctness evidence missing/empty: {ev}")
        review = report.get("review") or {}
        if review.get("status") != "pass":
            reasons.append("review not pass")
        if review.get("independent") is not True:
            reasons.append("review not independent")
        if not review.get("reviewer"):
            reasons.append("reviewer missing")
        elif review.get("reviewer") == pp.get("author"):
            reasons.append("reviewer equals proposal author")
        for ev in review.get("evidence", []):
            p = _resolve_relative(root, report_path_of(ep, root), ev)
            if not p.exists() or p.stat().st_size == 0:
                reasons.append(f"review evidence missing/empty: {ev}")
        benchmark = report.get("benchmark") or {}
        if benchmark.get("comparable") is not True:
            reasons.append("benchmark not comparable")
        if benchmark.get("baseline_release") != pp["parent_release"]:
            reasons.append("benchmark baseline_release != proposal parent")
        direction = benchmark.get("direction")
        if direction not in ("higher", "lower"):
            reasons.append("benchmark direction invalid")
        b, c = benchmark.get("baseline_value"), benchmark.get("candidate_value")
        if not (_numeric(b) and _numeric(c)) or b <= 0 or c < 0:
            reasons.append("benchmark values invalid")
        else:
            contexts = (
                benchmark.get("baseline_context") or {},
                benchmark.get("candidate_context") or {},
            )
            if contexts[0] != contexts[1] or not contexts[0]:
                reasons.append("benchmark contexts differ or empty")
            if contexts[0].get("repetitions", 0) < args.min_repetitions:
                reasons.append(f"repetitions {contexts[0].get('repetitions', 0)} < {args.min_repetitions}")
            cfiles = benchmark.get("context_files") or {}
            for field in ("environment_sha256", "workload_sha256", "protocol_sha256"):
                want = contexts[0].get(field)
                rel = cfiles.get(field)
                if not want or not rel:
                    reasons.append(f"context {field} missing")
                    continue
                p = _resolve_relative(root, report_path_of(ep, root), rel)
                if not p.exists():
                    reasons.append(f"context file missing: {rel}")
                elif sha_file(p) != want:
                    reasons.append(f"context hash mismatch: {field}")
            if direction == "higher":
                gain = (c - b) / b
                regression = (b - c) / b
            else:
                gain = (b - c) / b
                regression = (c - b) / b
            failure_fix = report.get("failure_fix") or {}
            fix_ok = False
            if failure_fix:
                if failure_fix.get("status") != "demonstrated":
                    reasons.append("failure_fix not demonstrated")
                else:
                    for iid in failure_fix.get("incident_ids", []):
                        if not find_event(con, iid, "incident"):
                            reasons.append(f"failure_fix incident missing: {iid}")
                    for ev in failure_fix.get("evidence", []):
                        p = _resolve_relative(root, report_path_of(ep, root), ev)
                        if not p.exists() or p.stat().st_size == 0:
                            reasons.append(f"failure_fix evidence missing/empty: {ev}")
                    if not (failure_fix.get("reproduced_before") is True and failure_fix.get("passed_after") is True):
                        reasons.append("failure_fix before/after not demonstrated")
                    else:
                        fix_ok = True
            if fix_ok:
                if regression > args.max_regression:
                    reasons.append(f"regression {regression:.4f} > {args.max_regression}")
            else:
                if gain < args.min_gain or (args.min_gain <= 0 and gain <= 0):
                    reasons.append(f"gain {gain:.4f} below min_gain {args.min_gain}")
                if regression > args.max_regression:
                    reasons.append(f"regression {regression:.4f} > {args.max_regression}")
    if reasons:
        ev = append(con, "promotion_rejected", args.proposal, {"reasons": reasons, "actor": args.actor, "evaluation": args.evaluation})
        print(json.dumps({"accepted": False, "rejection_reasons": reasons, "event_id": ev["event_id"]}, ensure_ascii=False))
        return 3
    pp = parse_payload(prop)
    new_release = make_entity(con, "r")
    con.execute(
        "INSERT INTO releases(release_id,parent,manifest_path,manifest_sha256,created_utc,note) VALUES(?,?,?,?,?,?)",
        (new_release, pp["parent_release"], None, pp["changes_sha256"], utcnow(), args.reason),
    )
    set_meta(con, "active_release", new_release)
    con.commit()
    ev = append(
        con,
        "promote",
        new_release,
        {"proposal_id": args.proposal, "evaluation_id": args.evaluation, "actor": args.actor, "reason": args.reason, "parent_release": pp["parent_release"], "changes_sha256": pp["changes_sha256"]},
    )
    print(json.dumps({"accepted": True, "release_id": new_release, "parent_release": pp["parent_release"], "event_id": ev["event_id"]}, ensure_ascii=False))
    return 0


def report_path_of(ep, root):
    p = Path(ep["report"]["path"])
    return p if p.is_absolute() else Path(root) / p


def _check_files(root, recs):
    out = []
    for rec in recs:
        out += verify_file_record(root, rec)
    return out


def cmd_rollback(args, root) -> int:
    con = connect(args.db)
    active = get_meta(con, "active_release")
    target = con.execute("SELECT * FROM releases WHERE release_id=?", (args.to,)).fetchone()
    if not target:
        print(json.dumps({"error": f"unknown release {args.to}"}, ensure_ascii=False))
        return 2
    cur = con.execute("SELECT * FROM releases WHERE release_id=?", (active,)).fetchone()
    ok = False
    seen = set()
    while cur and cur["release_id"] not in seen:
        seen.add(cur["release_id"])
        if cur["release_id"] == args.to:
            ok = True
            break
        cur = con.execute("SELECT * FROM releases WHERE release_id=?", (cur["parent"],)).fetchone() if cur["parent"] else None
    if not ok:
        print(json.dumps({"error": f"{args.to} is not an ancestor of {active}"}, ensure_ascii=False))
        return 2
    if target["manifest_sha256"] and target["manifest_sha256"] == "unset":
        pass
    set_meta(con, "active_release", args.to)
    con.commit()
    ev = append(con, "rollback", args.to, {"from": active, "to": args.to, "actor": args.actor, "reason": args.reason})
    print(json.dumps({"rolled_back": True, "active_release": args.to, "event_id": ev["event_id"]}, ensure_ascii=False))
    return 0


def cmd_doc_change(args, root, db) -> int:
    con = connect(db)
    rootr = Path(root).resolve()
    target_rel = args.target
    target = (rootr / target_rel).resolve()
    try:
        rel = target.relative_to(rootr).as_posix()
    except ValueError:
        print(json.dumps({"error": "target outside project root"}, ensure_ascii=False))
        return 2
    cfg = json.loads((rootr / "config/campaign.json").read_text(encoding="utf-8"))
    allow = cfg["evolution"]["doc_change_allow_prefixes"]
    deny = cfg["evolution"]["doc_change_deny_prefixes"]
    if not any(rel == p or rel.startswith(p) for p in allow):
        print(json.dumps({"error": f"target {rel} not in allowlist"}, ensure_ascii=False))
        return 2
    if any(rel == p or rel.startswith(p) for p in deny):
        print(json.dumps({"error": f"target {rel} is frozen"}, ensure_ascii=False))
        return 2
    if not target.exists():
        print(json.dumps({"error": "target missing"}, ensure_ascii=False))
        return 2
    cand = Path(args.candidate)
    if not cand.is_absolute():
        cand = (rootr / cand).resolve()
    if not cand.exists() or cand.stat().st_size == 0:
        print(json.dumps({"error": "candidate missing or empty"}, ensure_ascii=False))
        return 2
    before = sha_file(target)
    after = sha_file(cand)
    if before == after:
        print(json.dumps({"error": "no change"}, ensure_ascii=False))
        return 2
    if not cand.read_text(encoding="utf-8").startswith(target.read_text(encoding="utf-8")):
        print(json.dumps({"error": "append-only invariant violated"}, ensure_ascii=False))
        return 2
    if not args.evidence:
        print(json.dumps({"error": "at least one --evidence file is required"}, ensure_ascii=False))
        return 2
    evidence = [record_file(root, p) for p in args.evidence]
    if not args.validation:
        print(json.dumps({"error": "--validation json is required"}, ensure_ascii=False))
        return 2
    vp = Path(args.validation)
    if not vp.is_absolute():
        vp = (rootr / vp).resolve()
    if not vp.exists():
        print(json.dumps({"error": "validation file missing"}, ensure_ascii=False))
        return 2
    validation = json.loads(vp.read_text(encoding="utf-8"))
    if validation.get("pass") is not True:
        print(json.dumps({"error": "validation did not pass"}, ensure_ascii=False))
        return 2
    entity = make_entity(con, "d")
    payload = {
        "target": rel,
        "target_before_sha256": before,
        "candidate_sha256": after,
        "candidate_path": cand.relative_to(rootr).as_posix() if cand.is_relative_to(rootr) else str(cand),
        "evidence": evidence,
        "validation": {"path": vp.relative_to(rootr).as_posix() if vp.is_relative_to(rootr) else str(vp), "sha256": sha_file(vp), "pass": True},
        "reason": args.reason,
        "actor": args.actor,
        "append_only": True,
    }
    ev = append(con, "doc_change", entity, payload)
    print(json.dumps({"event_id": ev["event_id"], "entity_id": entity, "target": rel, "candidate_sha256": after}, ensure_ascii=False))
    return 0


def cmd_status(args, root) -> int:
    con = connect(args.db)
    counts = {}
    for row in con.execute("SELECT kind, COUNT(*) c FROM events GROUP BY kind"):
        counts[row["kind"]] = row["c"]
    chain = verify_chain(con)
    active = get_meta(con, "active_release")
    releases = [
        {"release_id": r["release_id"], "parent": r["parent"], "created_utc": r["created_utc"]}
        for r in con.execute("SELECT * FROM releases ORDER BY created_utc").fetchall()
    ]
    last = events(con)[-5:]
    print(
        json.dumps(
            {
                "active_release": active,
                "event_counts": counts,
                "releases": releases,
                "chain_ok": not chain,
                "chain_problems": chain[:10],
                "chain_head": last_hash(con),
                "recent_entities": [{"kind": r["kind"], "entity_id": r["entity_id"], "created_utc": r["created_utc"]} for r in last],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_verify(args, root) -> int:
    con = connect(args.db)
    problems = verify_chain(con)
    print(json.dumps({"ok": not problems, "problems": problems}, ensure_ascii=False))
    return 0 if not problems else 1


def build_parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--db", type=Path, default=None)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("init")
    s.add_argument("--baseline-manifest", required=True)
    s.add_argument("--release-id", default="baseline")
    s.add_argument("--actor", default="controller")

    s = sub.add_parser("record-incident")
    s.add_argument("--kind", required=True)
    s.add_argument("--summary", required=True)
    s.add_argument("--actor", default="controller")
    s.add_argument("--evidence", action="append", default=[])

    s = sub.add_parser("propose")
    s.add_argument("--parent", required=True)
    s.add_argument("--author", required=True)
    s.add_argument("--summary", required=True)
    s.add_argument("--change", action="append", default=[])
    s.add_argument("--evidence", action="append", default=[])
    s.add_argument("--incident", action="append", default=[])

    s = sub.add_parser("record-evaluation")
    s.add_argument("--proposal", required=True)
    s.add_argument("--report", required=True)

    s = sub.add_parser("promote")
    s.add_argument("--proposal", required=True)
    s.add_argument("--evaluation", required=True)
    s.add_argument("--actor", default="controller")
    s.add_argument("--reason", required=True)
    s.add_argument("--min-gain", type=float, default=0.0)
    s.add_argument("--max-regression", type=float, default=0.02)
    s.add_argument("--min-repetitions", type=int, default=1)

    s = sub.add_parser("rollback")
    s.add_argument("--to", required=True)
    s.add_argument("--actor", default="controller")
    s.add_argument("--reason", required=True)

    s = sub.add_parser("doc-change")
    s.add_argument("--target", required=True)
    s.add_argument("--candidate", required=True)
    s.add_argument("--actor", default="evolve.py")
    s.add_argument("--reason", required=True)
    s.add_argument("--evidence", action="append", default=[])
    s.add_argument("--validation", required=True)

    sub.add_parser("status")
    sub.add_parser("verify")
    return p


def main(argv=None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    # allow --root/--db before or after the subcommand, as documented
    for flag in ("--root", "--db"):
        while flag in raw:
            i = raw.index(flag)
            if i + 1 >= len(raw):
                break
            pair = raw[i:i + 2]
            del raw[i:i + 2]
            raw = pair + raw
            break
    parser = build_parser()
    args = parser.parse_args(raw)
    root = args.root.resolve()
    if args.db is None:
        args.db = root / ".state/evolution.sqlite3"
    if args.command == "init":
        return cmd_init(args, root)
    if args.command == "record-incident":
        return cmd_record_incident(args, root)
    if args.command == "propose":
        return cmd_propose(args, root)
    if args.command == "record-evaluation":
        return cmd_record_evaluation(args, root)
    if args.command == "promote":
        return cmd_promote(args, root)
    if args.command == "rollback":
        return cmd_rollback(args, root)
    if args.command == "doc-change":
        return cmd_doc_change(args, root, args.db)
    if args.command == "status":
        return cmd_status(args, root)
    if args.command == "verify":
        return cmd_verify(args, root)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
