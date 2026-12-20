import re, subprocess, sys
from graphlib import TopologicalSorter
from pathlib import Path

root = Path(sys.argv[1]).resolve()   # project root
out = Path(sys.argv[2]).resolve()
repo = root / "repo/kzoacn-math"
base = repo / "lean/ec-dlog/formal"
sq = repo / "lean/ec-dlog-sqrt12"
packages = repo / "lean/ec-dlog-lean/certified/.lake/packages"
v1 = repo / "lean/ec-dlog-lean/certified/.lake/build/lib/lean"

libs = [str(out), str(v1)] + [str(p) for p in packages.glob("*/.lake/build/lib/lean")]
env = dict(__import__("os").environ, LEAN_PATH=":".join(libs))

files = sorted((base / "ECIdentity").glob("*.lean"))
graph = TopologicalSorter()
for f in files:
    mods = re.findall(r"^import (ECIdentity\.\w+)\s*$", f.read_text(), re.M)
    graph.add(f, *(base / (m.replace(".", "/") + ".lean") for m in mods))
for f in graph.static_order():
    target = out / "ECIdentity" / (f.stem + ".olean")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        continue
    cmd = ["lean", "-R", str(base), "-j", "4", "-DwarningAsError=true",
           "-o", str(target), str(f)]
    r = subprocess.run(cmd, cwd=str(sq), env=env, capture_output=True, text=True)
    print(f"[ecid] {f.stem} rc={r.returncode}", flush=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:], flush=True)
        break
