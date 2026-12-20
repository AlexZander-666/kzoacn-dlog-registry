#!/usr/bin/env bash
# Recompile the KZO original Lean theorems against the pinned lean/dlog Mathlib
# (Lean 4.33.1, mathlib rev 0df444a360eaa60ab8c11dca51a86af692955474).
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
root="$(cd -- "$here/../.." && pwd)"
cd "$root/repo/kzoacn-math/lean/dlog"
lake env lean "$here/KzoOriginal.lean"
