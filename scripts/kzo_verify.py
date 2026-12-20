#!/usr/bin/env python3
"""Source-integrity and claim verification for KZOACN-DLOG-REGISTRY.

- verify_source(): HEAD, tag commits and 16 pinned file SHA-256 against
  config/source_manifest.json (fail closed, never rewrites the baseline).
- verify_claims(): each config/claims.json claim is a whitespace-insensitive
  substring match against a file in the repo; misses stay UNVERIFIED.
"""
from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kzo_common import ROOT, compact, load_campaign, load_json, save_json, sha256_file, utcnow  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout.strip()


def verify_source(root=ROOT):
    root = Path(root).resolve()
    cfg = load_campaign(root)
    repo = root / cfg["repo"]["path"]
    baseline = load_json(root / cfg["source_manifest"])
    checked_utc = utcnow()
    result = {"checked_utc": checked_utc, "repo": cfg["repo"]["url"], "ok": True, "mismatches": []}

    head = _git(repo, "rev-parse", "HEAD")
    result["head"] = {"expected": baseline["head"], "actual": head, "ok": head == baseline["head"]}
    if not result["head"]["ok"]:
        result["ok"] = False
        result["mismatches"].append("HEAD")

    tags = {}
    for tag, want in baseline["tags"].items():
        try:
            got = _git(repo, "rev-parse", f"{tag}^{{commit}}")
        except Exception as exc:  # noqa: BLE001
            got = f"error: {exc}"
        ok = got == want
        tags[tag] = {"expected": want, "actual": got, "ok": ok}
        if not ok:
            result["ok"] = False
            result["mismatches"].append(f"tag:{tag}")
    result["tags"] = tags

    files = {}
    for rel, want in baseline["files"].items():
        p = repo / rel
        got = sha256_file(p) if p.exists() else "missing"
        ok = got == want
        files[rel] = {"expected": want, "actual": got, "ok": ok}
        if not ok:
            result["ok"] = False
            result["mismatches"].append(f"file:{rel}")
    result["files"] = files

    save_json(root / "evidence/source_manifest.json", result)
    save_json(
        root / "evidence/package_check.json",
        {"checked_utc": checked_utc, "source_manifest_ok": result["ok"], "mismatches": result["mismatches"]},
    )
    return result


def verify_claims(root=ROOT):
    root = Path(root).resolve()
    cfg = load_json(root / "config/claims.json")
    out = []
    for c in cfg["claims"]:
        p = root / c["file"]
        quote_c = compact(c["quote"])
        status, missing = "UNVERIFIED", ["file missing"]
        if p.exists():
            text_c = compact(p.read_text(encoding="utf-8", errors="replace"))
            if quote_c and quote_c in text_c:
                status, missing = "VERIFIED", []
            else:
                missing = [f"quote not found in {c['file']}"]
        out.append(
            {
                "claim_id": c["id"],
                "title": c["title"],
                "skill": c["skill"],
                "source_id": c["source_id"],
                "section": c["section"],
                "file": c["file"],
                "quote": c["quote"],
                "status": status,
                "missing": missing,
                "observed_utc": utcnow(),
            }
        )
    verified = sum(1 for r in out if r["status"] == "VERIFIED")
    payload = {"checked_utc": utcnow(), "total": len(out), "verified": verified, "unverified": len(out) - verified, "claims": out}
    save_json(root / "evidence/claims.json", payload)
    csv_path = root / "evidence/claims.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["claim_id", "status", "skill", "source_id", "section", "file", "quote", "observed_utc"])
        for r in out:
            w.writerow([r["claim_id"], r["status"], r["skill"], r["source_id"], r["section"], r["file"], r["quote"], r["observed_utc"]])
    return payload


if __name__ == "__main__":
    r = verify_source()
    c = verify_claims()
    print({"source_ok": r["ok"], "mismatches": r["mismatches"], "claims": f"{c['verified']}/{c['total']}"})
