#!/usr/bin/env bash
# Runner for lean/ec-dlog-sqrt12/build_sqrt12.sh with -R (root) flags, because
# Lean 4.30.0-rc2 rejects a source file outside the current root directory
# (the repo script builds ../ec-dlog/formal/ECIdentity/Shell.lean from cwd).
set -euo pipefail
ROOT="${1:?project root}"
OUT="${2:?out dir}"
JOBS="${3:-4}"
REPO="$ROOT/repo/kzoacn-math"
SQ="$REPO/lean/ec-dlog-sqrt12"
PACKAGES="$REPO/lean/ec-dlog-lean/certified/.lake/packages"
V1="$REPO/lean/ec-dlog-lean/certified/.lake/build/lib/lean"
LIBS="$OUT:$V1"
for d in "$PACKAGES"/*/.lake/build/lib/lean; do LIBS="$LIBS:$d"; done
export LEAN_PATH="$LIBS"
cd "$SQ"

build_one() {  # $1 src (relative to $SQ)  $2 module  $3 rootdir
  local src="$1" mod="$2" rootdir="$3"
  local rel="${mod//.//}"
  local target="$OUT/$rel.olean"
  if [ -f "$target" ]; then return 0; fi
  mkdir -p "$(dirname "$target")"
  echo "[build] $mod (root=$rootdir)"
  lean -R "$rootdir" -j "$JOBS" -DwarningAsError=true -o "$target" "$src"
}

# 1. prerequisite modules (Shell lives outside the sqrt12 root)
build_one "../ec-dlog/formal/ECIdentity/Shell.lean" "ECIdentity.Shell" "$REPO/lean/ec-dlog/formal"
build_one "LocalTape.lean" "LocalTape" "$SQ"
build_one "RateSqrtTwelve.lean" "RateSqrtTwelve" "$SQ"
build_one "AgainstV1.lean" "AgainstV1" "$SQ"

# 2. topologically ordered Sqrt12.* modules
python3 - <<'PY' | while read -r mod; do
import glob, os
from collections import defaultdict, deque
mods = {}
for p in sorted(glob.glob("Sqrt12/*.lean")):
    name = "Sqrt12." + os.path.basename(p)[:-5]
    import re
    imps = re.findall(r"^import\s+(Sqrt12\.[A-Za-z0-9_]+)", open(p).read(), re.M)
    mods[name] = imps
indeg = {m: 0 for m in mods}; rev = defaultdict(list)
for m, imps in mods.items():
    for dep in imps:
        indeg[m] += 1; rev[dep].append(m)
q = deque(sorted([m for m, d in indeg.items() if d == 0]))
while q:
    u = q.popleft(); print(u)
    for v in sorted(rev[u]):
        indeg[v] -= 1
        if indeg[v] == 0: q.append(v)
PY
  rel="${mod//.//}"
  build_one "${rel}.lean" "$mod" "$SQ"
done

echo "[verify] leanchecker --verbose --fresh Sqrt12.Theorem12"
leanchecker --verbose --fresh Sqrt12.Theorem12
echo "[ok] Theorem 1.2 verified cleanly!"
