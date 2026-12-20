#!/usr/bin/env python3
"""Parallel topological build of Sqrt12.* modules (lean -R, -o OUT)."""
import os, re, subprocess, sys, time
from pathlib import Path

root = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
conc = int(sys.argv[3]) if len(sys.argv) > 3 else 6
jobs_per = sys.argv[4] if len(sys.argv) > 4 else "2"

repo = root / "repo/kzoacn-math"
sq = repo / "lean/ec-dlog-sqrt12"
packages = repo / "lean/ec-dlog-lean/certified/.lake/packages"
v1 = repo / "lean/ec-dlog-lean/certified/.lake/build/lib/lean"
libs = [str(out), str(v1)] + [str(p) for p in packages.glob("*/.lake/build/lib/lean")]
env = dict(os.environ, LEAN_PATH=":".join(libs))

mods = {}
for p in sorted((sq / "Sqrt12").glob("*.lean")):
    name = "Sqrt12." + p.stem
    imps = re.findall(r"^import\s+(Sqrt12\.[A-Za-z0-9_]+)", p.read_text(), re.M)
    mods[name] = set(imps)

done = set()
for m in mods:
    if (out / (m.replace(".", "/") + ".olean")).exists():
        done.add(m)
pending = set(mods) - done
running = {}  # proc -> module
t0 = time.time()
fail = False
while pending or running:
    # launch ready modules
    for m in sorted(list(pending)):
        if len(running) >= conc:
            break
        if mods[m] <= done:
            target = out / (m.replace(".", "/") + ".olean")
            target.parent.mkdir(parents=True, exist_ok=True)
            cmd = ["lean", "-R", str(sq), "-j", jobs_per, "-DwarningAsError=true",
                   "-o", str(target), str(sq / (m.replace(".", "/") + ".lean"))]
            logf = open(root / "runs/lean" / f"sqrt12_{m}.log", "w")
            proc = subprocess.Popen(cmd, cwd=str(sq), env=env, stdout=logf, stderr=subprocess.STDOUT)
            running[proc] = m
            pending.discard(m)
    if not running:
        if pending:
            print("deadlock; remaining:", sorted(pending)[:5], flush=True)
        break
    time.sleep(2)
    for proc, m in list(running.items()):
        rc = proc.poll()
        if rc is not None:
            if rc == 0:
                done.add(m)
                print(f"[ok] {m} ({len(done)}/{len(mods)}, {time.time()-t0:.0f}s)", flush=True)
            else:
                fail = True
                print(f"[FAIL] {m} rc={rc}", flush=True)
            del running[proc]
    if fail:
        break
print("DONE" if not pending and not running else "INCOMPLETE", flush=True)
sys.exit(0 if not fail and not pending else 1)
