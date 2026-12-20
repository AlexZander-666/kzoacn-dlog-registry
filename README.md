# KZOACN-DLOG-REGISTRY

**Independent Lean 4 re-verification of the three discrete-logarithm results in `kzoacn/math`, a Lean-verified asymptotic corollary, and a self-evolving audit pipeline.**

**Bowen Zuo and Xiaojuan Luo**

East China University of Science and Technology

Correspondence to Xiaojuan Luo, luoxj@ecust.edu.cn

**Version 1.0.0, 20 December 2026.** No external peer review or priority is claimed.

---

## What this is

In December 2026 Kaiyi Zhang (`kzoacn`) published, in the repository [`kzoacn/math`](https://github.com/kzoacn/math), three preprints on discrete logarithms together with Lean 4 formalizations:

| Family | Release tag | Claimed bound | Lean project |
|---|---|---|---|
| General finite fields (lattice Gaussian sums) | `dlog-v2.4` | $L_q[1/2, 2\sqrt{6}]$ (≈ 4.899) | `lean/dlog` |
| Binary fields | `binary-dlog-v1.3` | $\widetilde O(n^{14})$ time, $\widetilde O(n^{9})$ space | `lean/binary-dlog` |
| Elliptic curves | `ec-dlog-lean-v1`, `ec-dlog-sqrt12-v1` | $L_q[1/2, c]$ (Theorem 1.1); $L_q[1/2, \sqrt{12}]$ (Theorem 1.2) | `lean/ec-dlog-lean`, `lean/ec-dlog-sqrt12` |

This repository contains our **independent machine re-verification** of those Lean formalizations, a small **original Lean-verified corollary** built on their complexity-rate predicate, and the **self-evolving automation** that produced the audit trail. It is a verification and formalization artifact; it is not a new cryptanalytic algorithm.

Upstream state verified: `kzoacn/math` HEAD `35a9c813a692d6082cd4529753c92be8271028f2` (2026-12-18), tags `dlog-v2.4`, `binary-dlog-v1.3`, `ec-dlog-sqrt12-v1`, `ec-dlog-lean-v1`.

## Results at a glance

| Item | Result | Evidence |
|---|---|---|
| Source integrity | HEAD, 4 tags and 16 pinned file SHA-256 match the frozen baseline | `evidence/source_manifest.json` |
| Claim checks | 31/31 text claims verified (whitespace-insensitive substring, fail-closed) | `evidence/claims.json`, `evidence/claims.csv` |
| Lean hygiene | 0 `sorry`, 0 `admit`, 0 `axiom` declarations, 0 `native_decide` in 2,058 project `.lean` files (comment-only mentions excluded) | `evidence/lean_scan.json` |
| `lean/dlog` | `lake build` 8,980 jobs exit 0; `Audit.lean` exit 0; all declarations depend only on `propext`, `Classical.choice`, `Quot.sound` | `runs/lean/dlog.log` |
| `lean/binary-dlog` | `lake build BinaryPT.Solve` + `checks/check.sh` exit 0; "Axioms [Quot.sound, Classical.choice, propext], unsafe 0, partial 0"; public statement checks passed | `runs/lean/binary-dlog.log` |
| `lean/ec-dlog-lean` | `certified/check.py ... --jobs 4` exit 0 (508-module main entry + axiom audit) | `runs/lean/ec-dlog-lean.log` |
| `lean/ec-dlog-sqrt12` (PR #7 Theorem 1.2) | 85/85 `Sqrt12.*` modules rebuilt with `-DwarningAsError=true`; `Sqrt12.Audit` shows the three Theorem 1.2 theorems depend only on `propext`, `Classical.choice`, `Quot.sound`; `leanchecker --verbose Sqrt12.Theorem12` local replay exit 0 | `runs/lean/sqrt12_parallel.log`, `runs/lean/sqrt12_Sqrt12.Audit.log`, `runs/lean/sqrt12_leanchecker_local.log` |
| Original Lean result | 5 theorems, no `sorry`, only standard axioms | `experiments/KZO-ORIG-001/` |

### A discrepancy we found and resolved

`README.md` of `kzoacn/math` still says *"The √12 bound awaits full formal verification."* (and `lean/ec-dlog-sqrt12/README.md` says the checked implications do not establish `SearchAt (Real.sqrt 12)`), **but** HEAD already contains PR #7 (`jacobalansussman`, merged 2026-12-17), which adds `lean/ec-dlog-sqrt12/Sqrt12/Theorem12.lean` with

```lean
theorem theorem_1_2_search : ECSolve.Specification.SearchAt (Real.sqrt 12) := by
theorem theorem_1_2_order_and_search : ECSolve.Specification.OrderAndSearchAt (Real.sqrt 12) := by
theorem theorem_1_2_all_fields.{u} : ECSolve.Specification.AllFieldsAt.{u} (Real.sqrt 12) := ...
```

Our independent rebuild confirms the PR #7 claim at the kernel level: all 85 modules compile, and the audit reports only the three standard axioms. The two READMEs are simply stale relative to the merged PR. Full analysis: [`reports/GAP_ANALYSIS.md`](reports/GAP_ANALYSIS.md), [`reports/INDEPENDENT_VERIFICATION.md`](reports/INDEPENDENT_VERIFICATION.md).

One check was **not** completed: `leanchecker --verbose --fresh Sqrt12.Theorem12` (full fresh kernel replay of all imports) was killed by its 4-hour timeout under heavy host load. The local `leanchecker` replay and the warnings-as-errors compilation did complete. This is recorded as a limitation, not as a pass.

## Original Lean-verified result

File: [`experiments/KZO-ORIG-001/KzoOriginal.lean`](experiments/KZO-ORIG-001/KzoOriginal.lean). It is compiled against Lean 4.33.1 and Mathlib rev `0df444a360eaa60ab8c11dca51a86af692955474` (the `lean/dlog` pin); the definition of `rate` is a verbatim copy of `ECSolve.Specification.rate` from `lean/ec-dlog-lean/certified/ECSolve/Specification.lean`.

```lean
def rate (t : ℕ → ℕ) (c : ℝ) : Prop :=
  Tendsto (fun q => Real.log (t q) / Real.sqrt (Real.log q * Real.log (Real.log q))) atTop (nhds c) ∧
  ∀ ε : ℝ, 0 < ε → ∀ᶠ q in atTop,
    (t q : ℝ) ≤ Real.exp ((c + ε) * Real.sqrt (Real.log q * Real.log (Real.log q)))

theorem rate_subpolynomial {t : ℕ → ℕ} {c : ℝ} (hc : 0 < c) (h : rate t c) :
    ∀ ε : ℝ, 0 < ε → ∀ᶠ q in atTop, (t q : ℝ) ≤ (q : ℝ) ^ ε

theorem rate_lt_half {t : ℕ → ℕ} {c : ℝ} (hc : 0 < c) (h : rate t c) :
    ∀ᶠ q in atTop, (t q : ℝ) ≤ (q : ℝ) ^ ((1 : ℝ) / 2)

theorem sqrt12_lt_two_sqrt6 : Real.sqrt 12 < 2 * Real.sqrt 6
```

Proof idea: `log x / x → 0` at infinity, hence `log log q / log q → 0`; take `K = ε/(c+ε/2)` and get `log log q ≤ K² log q` eventually, so `√(log q · log log q) ≤ K log q`, so `(c+ε/2)·√(…) ≤ ε log q`, so `t q ≤ exp(ε log q) = q^ε`. The second theorem is the special case `ε = 1/2`: any positive-`c` rate-`c` machine is asymptotically below the `q^{1/2}` Pollard-rho benchmark.

All five theorems in the file were checked with `#print axioms` (`experiments/KZO-ORIG-001/axioms_check.txt`): only `propext`, `Classical.choice`, `Quot.sound`. No `sorry`, `admit`, custom `axiom`, or `native_decide`.

The novelty is modest and stated as such: this is a complexity-class corollary that makes the meaning of the `L[1/2,c]` rate explicit and compares it with `q^{1/2}`; it improves no constant and claims nothing about practical security parameters.

## The self-evolving audit pipeline

The repository keeps the automation that produced the evidence, following the `SVP-SPARK-DEEPSEEK-MAX` pattern:

- `AGENTS.md`, `GOAL.md`, `CODEX_START_PROMPT.md` — working agreement, goal and acceptance criteria, startup prompt.
- `scripts/` — `kzo_controller.py` (cycle controller with single-writer lock and deadline), `kzo_verify.py` (source/claim checks), `kzo_scan.py` (Lean hygiene scan), `kzo_lean_audit.py` (rebuild/audit), `kzo_build.py` (deliverables), `evolve.py` (self-evolution), `evolution_ledger.py` (append-only hash-chained ledger with promotion gates), `validate_skills.py`, `watchdog.py`.
- `.agents/skills/` — 12 project skills. Each cycle `evolve.py` appends claim lessons to the responsible skill (append-only, idempotent, `<!-- claim:ID:STATUS -->` markers), validates the candidate, records a `doc_change` event, updates `config/skills_registry.json`, `skills_history/CHANGELOG.md` and the auto-maintained block in `AGENTS.md`.
- `config/` — frozen campaign/claims/records/source manifest/skills registry.
- `reports/` — `STATUS.md`, `GAP_ANALYSIS.md`, `INDEPENDENT_VERIFICATION.md`, `ASTRA_CONSULT.md`, `incidents.md`, reviews.

Cycle 1 appended 7 `doc_change` events (skills bumped 0.1.0 → 0.1.1); cycles 2–5 regenerated deliverables. `python3 scripts/evolution_ledger.py verify` returns `{"ok": true, "problems": []}` and `python3 scripts/validate_skills.py` returns `{"ok": true, "skills": 12}`.

## Reproduction

The upstream clone is not included. From the repository root:

```bash
git clone https://github.com/kzoacn/math.git repo/kzoacn-math
git -C repo/kzoacn-math checkout 35a9c813a692d6082cd4529753c92be8271028f2

python3 scripts/validate_skills.py
python3 scripts/evolution_ledger.py verify --db .state/evolution.sqlite3
python3 scripts/kzo_controller.py --once        # verify -> scan -> evolve -> build -> package
sha256sum -c output/KZO_RESULT.zip.sha256

python3 scripts/kzo_lean_audit.py --project dlog          # Lean 4.33.1, Mathlib 0df444a...
python3 scripts/kzo_lean_audit.py --project binary-dlog
python3 scripts/kzo_lean_audit.py --project ec-dlog-lean  # Lean 4.30.0-rc2, Mathlib 5450b53e...
python3 scripts/kzo_lean_audit.py --project ec-dlog-sqrt12
```

The full `Sqrt12` (PR #7) rebuild is driven by `experiments/KZO-SQRT12-VERIFY/build_sqrt12_parallel.py` (it needs the `ECIdentity` objects of `lean/ec-dlog/formal`, the `ECIdentity.HalfGrid`/`ShortWindow` research modules, and the `lean/ec-dlog-lean` v1 objects — see the script and `reports/INDEPENDENT_VERIFICATION.md`).

The original Lean result is checked with:

```bash
cd repo/kzoacn-math/lean/dlog && lake env lean /abs/path/to/experiments/KZO-ORIG-001/KzoOriginal.lean
```

Notes: the Lean toolchain and Mathlib revisions are pinned by the upstream `lean-toolchain` / `lakefile.toml` files; the first build needs network access (`lake exe cache get`). On aarch64 the v4.30.0-rc2 toolchain shipped an x86-64 `leantar`; we replaced it with the aarch64 `leantar` from v4.33.1 (see `reports/incidents.md`, incident INC-20261220-01).

## Layout

```
AGENTS.md  GOAL.md  CODEX_START_PROMPT.md  README.md
config/      frozen campaign, claims (31), records, source manifest, skills registry
docs/        scope, evidence protocol, Lean audit plan, evolution/ledger protocols
.agents/skills/   12 project skills (auto-updated lessons)
scripts/     controller, verify, scan, lean audit, build, evolve, ledger, validate, watchdog
reports/     STATUS, GAP_ANALYSIS, INDEPENDENT_VERIFICATION, ASTRA_CONSULT, incidents, reviews
evidence/    source_manifest, claims, lean_scan, lean_build, original_result, package_check
experiments/ KZO-ORIG-001 (original Lean result), KZO-SQRT12-VERIFY (PR #7 runner), astra-probes (prompts + log)
output/      KZO_RESULT.zip + .sha256, KZO_REPORT.md, KZO_STATUS.csv, KZO_records.csv, KZO_ORIGINAL_RESULT.md
runs/        cycles.jsonl and Lean build logs
evolution.sqlite3   append-only hash-chained evolution ledger
```

## Limitations

- Lean kernel checks establish type-correctness and axiom dependence, not the semantic correctness of the informal paper statements.
- Unmodified Mathlib axioms are taken on trust.
- `--fresh` full kernel replay of `Sqrt12.Theorem12` was not completed (timeout under load); local replay and warnings-as-errors compilation were.
- The original corollary is a complexity-class statement; it does not improve any constant.
- The upstream preprints are not peer-reviewed (as their own README states); the elliptic-curve and binary-field papers are described upstream as primarily AI-generated. This repository is an independent machine check, not a human expert review.

## Attribution and disclosure

- The three discrete-logarithm results and their Lean formalizations are by Kaiyi Zhang (`kzoacn`) and contributors; the PR #7 `Sqrt12` formalization is by `jacobalansussman`. We only re-verified them from the pinned public repository.
- Our verification, automation and the original corollary: Bowen Zuo and Xiaojuan Luo (East China University of Science and Technology).
- AI disclosure: the verification pipeline and this artifact were produced with AI assistance (GPT-6.3-Astra via Codex CLI for methodology consultation; Codex for tooling). The Lean kernel checks are mechanical and do not depend on the AI narrative.
- No general open-source licence is granted; see `LICENSE`. Upstream dependencies remain under their own licences.
