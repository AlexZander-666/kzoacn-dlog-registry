#!/usr/bin/env python3
"""Lean source hygiene scan for KZOACN-DLOG-REGISTRY.

Strips Lean comments (-- and nested /- -/) then counts code-level tokens:
sorry, admit, axiom declarations, native_decide, unsafe, implemented_by.
Writes evidence/lean_scan.json. Token counting is not a Lean parser: final
trust is the kernel audit (Audit.lean / leanchecker).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kzo_common import ROOT, load_campaign, save_json, strip_lean_comments, utcnow  # noqa: E402

TOKENS = {
    "sorry": r"\bsorry\b",
    "admit": r"\badmit\b",
    "native_decide": r"\bnative_decide\b",
    "unsafe": r"\bunsafe\b",
    "implemented_by": r"\bimplemented_by\b",
}
AXIOM_DECL = re.compile(r"(?m)^\s*(?:private\s+|protected\s+|noncomputable\s+)*axiom\s+\S")
THEOREM = re.compile(r"(?m)^\s*(?:private\s+|protected\s+|noncomputable\s+)*(?:theorem|lemma)\s+\S")

PROJECTS = ["lean/dlog", "lean/binary-dlog", "lean/ec-dlog", "lean/ec-dlog-lean", "lean/ec-dlog-sqrt12"]


def scan(root=ROOT):
    root = Path(root).resolve()
    cfg = load_campaign(root)
    lean_root = root / cfg["repo"]["path"] / "lean"
    per = {p: {"lean_files": 0, "theorems": 0, "axiom_decls": 0, **{k: 0 for k in TOKENS}, "comment_only_sorry": 0} for p in PROJECTS}
    total_files = 0
    for f in sorted(lean_root.rglob("*.lean")):
        if ".lake" in f.parts:
            continue  # dependency sources (mathlib) are not project code
        rel = f.relative_to(root).as_posix()
        proj = next((p for p in PROJECTS if rel.startswith("repo/kzoacn-math/" + p + "/")), None)
        if proj is None:
            continue
        total_files += 1
        text = f.read_text(encoding="utf-8", errors="replace")
        code = strip_lean_comments(text)
        d = per[proj]
        d["lean_files"] += 1
        d["theorems"] += len(THEOREM.findall(code))
        d["axiom_decls"] += len(AXIOM_DECL.findall(code))
        for key, pat in TOKENS.items():
            d[key] += len(re.findall(pat, code))
        if "sorry" in text and "sorry" not in code:
            d["comment_only_sorry"] += 1
    totals = {k: sum(d[k] for d in per.values()) for k in ("sorry", "admit", "axiom_decls", "native_decide", "unsafe", "implemented_by")}
    payload = {
        "scanned_utc": utcnow(),
        "lean_root": "repo/kzoacn-math/lean",
        "total_lean_files": total_files,
        "projects": per,
        "totals": totals,
        "clean": all(totals[k] == 0 for k in ("sorry", "admit", "axiom_decls", "native_decide", "implemented_by")),
        "note": "comment-only mentions of sorry counted separately; token scan is not a Lean parser",
    }
    save_json(root / "evidence/lean_scan.json", payload)
    return payload


if __name__ == "__main__":
    p = scan()
    print({"total_lean_files": p["total_lean_files"], "totals": p["totals"], "clean": p["clean"]})
    for k, v in p["projects"].items():
        print(k, {kk: vv for kk, vv in v.items() if vv})
