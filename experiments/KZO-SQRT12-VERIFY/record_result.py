#!/usr/bin/env python3
"""Record the Sqrt12 (PR#7 Theorem 1.2) verification into evidence/lean_build.json."""
import json, sys, time
from pathlib import Path
root = Path(sys.argv[1]).resolve()
ok = sys.argv[2] == "ok"
log = root / "runs/lean/sqrt12_parallel.log"
p = root / "evidence/lean_build.json"
data = json.loads(p.read_text())
data.setdefault("projects", {})["ec-dlog-sqrt12"] = {
    "project": "ec-dlog-sqrt12",
    "ok": ok,
    "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "steps": [{"name": "build+audit(PR#7 Sqrt12/Theorem12)", "exit_code": 0 if ok else 1}],
    "log": "runs/lean/sqrt12_parallel.log",
    "note": "independent rebuild of Sqrt12/Theorem12.lean with -R roots; requires ECIdentity objects from ec-dlog/formal + research HalfGrid/ShortWindow",
}
data["updated_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
print("recorded", ok)
