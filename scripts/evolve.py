#!/usr/bin/env python3
"""Self-evolution driver for the KZOACN-DLOG-REGISTRY project.

After each verification cycle it appends claim lessons to the responsible skill's
`## 自动学习记录` section (append-only), validates the candidate, records a
`doc_change` event in the evolution ledger, then applies the change and updates
the skill registry, CHANGELOG and the AGENTS.md auto-maintained block.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evolution_ledger as ledger  # noqa: E402
import validate_skills  # noqa: E402
from kzo_common import ROOT, load_campaign, load_json, save_json, sha256_file, utcnow  # noqa: E402

LESSONS_HEADING = "## 自动学习记录（evolve.py 追加；勿手工删除）"
BEGIN = "<!-- KZO:AUTO-EVOLVE:BEGIN -->"
END = "<!-- KZO:AUTO-EVOLVE:END -->"


def bump_version(version: str) -> str:
    parts = version.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"invalid semantic version: {version}")
    parts[2] = str(int(parts[2]) + 1)
    return ".".join(parts)


def parse_frontmatter(text: str):
    parts = text.split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        return None
    fields = {}
    for line in parts[1].strip().splitlines():
        key, sep, value = line.partition(":")
        if not sep or key in fields:
            return None
        fields[key.strip()] = value.strip()
    return fields


def claim_marker(claim_id: str, status: str) -> str:
    return f"<!-- claim:{claim_id}:{status} -->"


def lesson_line(claim) -> str:
    marker = claim_marker(claim["claim_id"], claim["status"])
    if claim["status"] == "VERIFIED":
        q = " / ".join(claim.get("quotes") or [])
        if len(q) > 150:
            q = q[:147] + "..."
        return (
            f"{marker} - {claim['claim_id']}（VERIFIED，{claim['source_id']}·{claim['section']}，"
            f"观察 {claim['observed_utc']}）：{claim['title']}。原文：{q}"
        )
    missing = "; ".join(claim.get("missing") or [])
    return (
        f"{marker} - {claim['claim_id']}（UNVERIFIED，{claim['source_id']}·{claim['section']}，"
        f"观察 {claim['observed_utc']}）：{claim['title']}。未匹配：{missing}"
    )


def candidate_text(old: str, claims) -> str:
    new = old
    if LESSONS_HEADING not in new:
        new = new.rstrip("\n") + "\n\n" + LESSONS_HEADING + "\n"
    for claim in claims:
        marker = claim_marker(claim["claim_id"], claim["status"])
        if marker in new:
            continue
        new = new.rstrip("\n") + "\n" + lesson_line(claim) + "\n"
    return new


def validate_candidate(root, skill, old_text, cand_text, new_version, registry):
    checks = {
        "append_only": cand_text.startswith(old_text),
        "frontmatter": False,
        "sections": bool(re.search(r"^##\s", cand_text, re.M)),
        "tree_validate": False,
    }
    fields = parse_frontmatter(cand_text)
    checks["frontmatter"] = bool(
        fields and set(fields) == {"name", "description"} and fields["name"] == skill and fields["description"]
    )
    errors = []
    with tempfile.TemporaryDirectory(prefix="w3-evolve-") as td:
        t = Path(td)
        shutil.copytree(Path(root) / ".agents/skills", t / ".agents/skills")
        (t / ".agents/skills" / skill / "SKILL.md").write_text(cand_text, encoding="utf-8")
        reg2 = json.loads(json.dumps(registry))
        for rec in reg2["skills"]:
            if rec["name"] == skill:
                rec["version"] = new_version
                rec["content_sha256"] = ledger.sha_bytes(cand_text.encode("utf-8"))
        save_json(t / "config/skills_registry.json", reg2)
        tree_errors, _ = validate_skills.check(t)
        checks["tree_validate"] = not tree_errors
        errors = tree_errors
    passed = all(checks.values())
    return {
        "pass": passed,
        "checks": checks,
        "errors": errors,
        "skill": skill,
        "new_version": new_version,
        "candidate_sha256": ledger.sha_bytes(cand_text.encode("utf-8")),
        "validated_utc": utcnow(),
    }


def existing_gap_incident(root, ids: str) -> bool:
    con = ledger.connect(Path(root) / ".state/evolution.sqlite3")
    for row in con.execute("SELECT payload_json FROM events WHERE kind='incident'"):
        if json.loads(row["payload_json"]).get("summary") == f"unverified claims: {ids}":
            return True
    return False


def run_cycle_evolve(root=ROOT, cycle: int = 1):
    root = Path(root).resolve()
    cfg = load_campaign(root)
    claims_payload = load_json(root / "evidence/claims.json")
    cfg_claims = load_json(root / "config/claims.json")["claims"]
    skill_of = {c["id"]: c["skill"] for c in cfg_claims}
    reg_path = root / cfg["paths"]["registry"]
    registry = load_json(reg_path)
    skills_dir = root / cfg["paths"]["skills"]
    by_skill: dict[str, list] = {}
    for claim in claims_payload["claims"]:
        sk = skill_of.get(claim["claim_id"])
        if sk:
            by_skill.setdefault(sk, []).append(claim)
    stats = {
        "cycle": cycle,
        "doc_changes": 0,
        "skills_updated": [],
        "changelog_updates": 0,
        "agents_updated": False,
        "gaps": [c["claim_id"] for c in claims_payload["claims"] if c["status"] != "VERIFIED"],
        "skills_summary": "; ".join(f"{r['name']} {r['version']}" for r in registry["skills"]),
    }
    applied = []
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for skill, items in sorted(by_skill.items()):
        skill_file = skills_dir / skill / "SKILL.md"
        old_text = skill_file.read_text(encoding="utf-8")
        new_text = candidate_text(old_text, items)
        if new_text == old_text:
            continue
        entry = next(r for r in registry["skills"] if r["name"] == skill)
        new_version = bump_version(entry["version"])
        validation = validate_candidate(root, skill, old_text, new_text, new_version, registry)
        exp = root / "experiments" / f"exp-{stamp}-{skill}"
        cand = exp / "skills" / skill / "SKILL.md"
        cand.parent.mkdir(parents=True, exist_ok=True)
        cand.write_text(new_text, encoding="utf-8")
        rel_target = skill_file.relative_to(root).as_posix()
        patch = "".join(
            difflib.unified_diff(
                old_text.splitlines(True), new_text.splitlines(True),
                fromfile=f"a/{rel_target}", tofile=f"b/{rel_target}",
            )
        )
        (exp / "change.patch").write_text(patch, encoding="utf-8")
        val_path = exp / "validation.json"
        save_json(val_path, validation)
        (exp / "context.json").write_text(
            json.dumps({"cycle": cycle, "claims": [c["claim_id"] for c in items], "created_utc": utcnow()}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        if not validation["pass"]:
            print(json.dumps({"skill": skill, "applied": False, "reason": "validation failed", "errors": validation["errors"]}), file=sys.stderr)
            continue
        reason = (
            f"cycle {cycle} claim lessons: " + ",".join(c["claim_id"] for c in items)
            + f"（学习记录追加；版本 {entry['version']} -> {new_version}）"
        )
        proc = subprocess.run(
            [
                sys.executable, str(root / "scripts/evolution_ledger.py"), "--root", str(root),
                "--db", str(root / ".state/evolution.sqlite3"), "doc-change",
                "--target", rel_target, "--candidate", cand.relative_to(root).as_posix(),
                "--actor", "evolve.py", "--reason", reason,
                "--evidence", "evidence/claims.json", "--evidence", "evidence/package_check.json",
                "--validation", val_path.relative_to(root).as_posix(),
            ],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            print(json.dumps({"skill": skill, "applied": False, "ledger_error": proc.stdout.strip() or proc.stderr.strip()}), file=sys.stderr)
            continue
        event = json.loads(proc.stdout)
        skill_file.write_text(new_text, encoding="utf-8")
        if sha256_file(skill_file) != validation["candidate_sha256"]:
            raise RuntimeError("applied skill hash does not match validated candidate")
        old_sha = entry["content_sha256"]
        entry.setdefault("prior_revisions", []).append({"version": entry["version"], "content_sha256": old_sha})
        entry["prior_content_sha256"] = old_sha
        entry["version"] = new_version
        entry["content_sha256"] = validation["candidate_sha256"]
        entry["status"] = "auto_revised"
        entry["change_reason"] = reason
        ev = entry.setdefault("evidence", [])
        for ref in ("evidence/claims.json", f"experiments/{exp.name}/validation.json"):
            if ref not in ev:
                ev.append(ref)
        stats["doc_changes"] += 1
        stats["skills_updated"].append({"skill": skill, "version": new_version, "event_id": event["event_id"], "experiment": exp.name})
        applied.append((skill, new_version, event["entity_id"], exp.name))
    if stats["doc_changes"]:
        save_json(reg_path, registry)
        stats["skills_summary"] = "; ".join(f"{r['name']} {r['version']}" for r in registry["skills"])
        changelog = root / "skills_history/CHANGELOG.md"
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        text = changelog.read_text(encoding="utf-8") if changelog.exists() else "# 技能版本记录\n"
        for skill, new_version, entity, exp_name in applied:
            text += (
                f"\n## {new_version} — {day}\n\n"
                f"- `{skill}`：cycle {cycle} 自动学习记录追加。doc_change `{entity}`；"
                f"候选 `experiments/{exp_name}/skills/{skill}/SKILL.md`；"
                f"证据 `evidence/claims.json`、`experiments/{exp_name}/validation.json`。\n"
            )
            stats["changelog_updates"] += 1
        changelog.write_text(text, encoding="utf-8")
    # gap incident (deduplicated by the exact unverified id set)
    if stats["gaps"] and (root / ".state/evolution.sqlite3").exists():
        ids = ",".join(sorted(stats["gaps"]))
        if not existing_gap_incident(root, ids):
            subprocess.run(
                [
                    sys.executable, str(root / "scripts/evolution_ledger.py"), "--root", str(root),
                    "--db", str(root / ".state/evolution.sqlite3"), "record-incident",
                    "--kind", "gap", "--summary", f"unverified claims: {ids}",
                    "--actor", "evolve.py", "--evidence", "evidence/claims.csv",
                ],
                capture_output=True, text=True,
            )
    # AGENTS.md auto block
    agents = root / cfg["paths"]["agents_md"]
    if agents.exists():
        text = agents.read_text(encoding="utf-8")
        if text.count(BEGIN) == 1 and text.count(END) == 1:
            b = text.index(BEGIN)
            e = text.index(END) + len(END)
            open_gaps = ", ".join(stats["gaps"]) if stats["gaps"] else "无"
            block = "\n".join(
                [
                    BEGIN,
                    "_本块由 scripts/evolve.py 每周期自动覆盖；不要手工编辑；上文规则与验收口径不在自动块内。_",
                    "",
                    f"- 最近周期：第 {cycle} 周期（{utcnow()}）",
                    f"- claims：VERIFIED {claims_payload['verified']}/{claims_payload['total']}；未决：{open_gaps}",
                    f"- 技能版本：{stats['skills_summary']}",
                    f"- 本轮自动学习追加：doc_change {stats['doc_changes']} 条；累计记录见 `skills_history/CHANGELOG.md`",
                    f"- 账本：`.state/evolution.sqlite3`（`python3 scripts/evolution_ledger.py verify` 校验链）",
                    END,
                ]
            )
            new_text = text[:b] + block + text[e:]
            if new_text != text:
                agents.write_text(new_text, encoding="utf-8")
                stats["agents_updated"] = True
    # evolution summary
    summary = root / "reports/evolution_summary.md"
    if not summary.exists():
        summary.parent.mkdir(parents=True, exist_ok=True)
        summary.write_text("# KZOACN-DLOG 自进化摘要\n\n由 scripts/evolve.py 每个周期追加。\n\n", encoding="utf-8")
    with open(summary, "a", encoding="utf-8") as fh:
        fh.write(
            f"- {utcnow()} cycle={cycle}: claims {claims_payload['verified']}/{claims_payload['total']}; "
            f"doc_changes={stats['doc_changes']}; skills={[s['skill'] + '@' + s['version'] for s in stats['skills_updated']]}; "
            f"agents_block_updated={stats['agents_updated']}; gaps={stats['gaps']}\n"
        )
    return stats


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--cycle", type=int, default=1)
    args = parser.parse_args(argv)
    stats = run_cycle_evolve(args.root, args.cycle)
    print(json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
