#!/usr/bin/env python3
"""Validate KZOACN-DLOG skill identities, frontmatter and registered content hashes."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


def check(root) -> tuple[list[str], int]:
    root = Path(root).resolve()
    registry = json.loads((root / "config/skills_registry.json").read_text(encoding="utf-8"))
    errors: list[str] = []
    seen: set[str] = set()
    for record in registry["skills"]:
        name = record["name"]
        if not re.fullmatch(r"[a-z0-9-]{1,64}", name) or name in seen:
            errors.append(f"invalid or duplicate skill identity: {name}")
            continue
        seen.add(name)
        file = (root / record["path"]).resolve()
        if not file.is_relative_to(root / ".agents/skills"):
            errors.append(f"{name}: skill path must stay in .agents/skills")
            continue
        if not file.exists():
            errors.append(f"{name}: missing file {record['path']}")
            continue
        text = file.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        if len(parts) != 3 or parts[0].strip():
            errors.append(f"{name}: missing YAML frontmatter")
            continue
        fields = {}
        for line in parts[1].strip().splitlines():
            key, separator, value = line.partition(":")
            if not separator or key in fields:
                errors.append(f"{name}: invalid frontmatter line")
                continue
            fields[key] = value.strip()
        if set(fields) != {"name", "description"} or fields["name"] != name or not fields["description"]:
            errors.append(f"{name}: invalid identity or description")
        if not re.search(r"^##\s", text, re.M):
            errors.append(f"{name}: no section heading")
        actual = hashlib.sha256(file.read_bytes()).hexdigest()
        if actual != record["content_sha256"]:
            errors.append(f"{name}: file changed; evaluate and register a new version before release")
    discovered = {p.parent.name for p in (root / ".agents/skills").glob("*/SKILL.md")}
    if discovered != seen:
        errors.append(f"unregistered or missing skill dirs: {sorted(discovered ^ seen)}")
    return errors, len(seen)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    errors, count = check(args.root)
    print(json.dumps({"ok": not errors, "skills": count, "errors": errors, "note": "Structural check only; not proof of workflow effectiveness."}, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
