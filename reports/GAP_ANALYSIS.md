# 独立复核：论文/README 声明 与 Lean 陈述范围 的缺口分析

状态：初版（cycle 1，2026-12-20）；随构建与独立复核更新。

## 数据基线

- 仓库：`kzoacn/math`，HEAD `35a9c813a692d6082cd4529753c92be8271028f2`（2026-12-18 03:59:02 +0800 merge PR #7）。
- 四个 release tag：`dlog-v2.4`、`binary-dlog-v1.3`、`ec-dlog-sqrt12-v1`、`ec-dlog-lean-v1`。
- 31 条 claim 均 VERIFIED（`evidence/claims.json`）；Lean 源码去注释扫描 clean（`evidence/lean_scan.json`）。

## G1 — README 仍写“√12 待完整形式化”，但 HEAD 已合入 PR #7

- `README.md:22`：`The √12 bound awaits full formal verification.`
- `lean/ec-dlog-sqrt12/README.md:33`：`The checked implications do not establish SearchAt (Real.sqrt 12) or OrderAndSearchAt (Real.sqrt 12).`
- 但 HEAD（merge PR #7 `jacobalansussman`，2026-12-17T19:59:03Z，87 files / +134784）新增
  `lean/ec-dlog-sqrt12/Sqrt12/Theorem12.lean`：
  `theorem theorem_1_2_search : ECSolve.Specification.SearchAt (Real.sqrt 12) := by`
  `theorem theorem_1_2_order_and_search : ECSolve.Specification.OrderAndSearchAt (Real.sqrt 12) := by`
  `theorem theorem_1_2_all_fields.{u} : ECSolve.Specification.AllFieldsAt.{u} (Real.sqrt 12) := ...`
  并且 `lean/ec-dlog-sqrt12/THEOREM12_README.md` 宣称零 `sorry`、零自定义 axiom、只依赖三条标准公理。
- PR #7 无 review_comments（0），只有 2 条 issue 评论：其一为作者后续说明（提到 L[1/2,2] 扩展），其一为 kzoacn 的致谢。
- 结论：**两份 README 未随 PR #7 更新**（它们仍是 PR #7 之前的 “待形式化” 表述）。
- **独立重建结论（2026-12-20）**：`Sqrt12/Theorem12.lean` 已在本地独立重建成功：
  85 个 `Sqrt12.*` 模块在 `-DwarningAsError=true` 下全部通过（exit 0，约 10265s）；
  `Sqrt12/Audit.lean` 输出显示三条 Theorem 1.2 声明均成立且只依赖
  `[propext, Classical.choice, Quot.sound]`；`leanchecker --verbose Sqrt12.Theorem12`
  本地重放通过（21s）。`--fresh` 全量内核重放因宿主负载在 4h 超时内未完成（无结论）。
  证据：`evidence/lean_build.json`（ec-dlog-sqrt12）、`runs/lean/sqrt12_parallel.log`、
  `runs/lean/sqrt12_Sqrt12.Audit.log`、`runs/lean/sqrt12_leanchecker_local.log`。
  因此 G1 的结论是：**README 过时，但 PR #7 的形式化声明经本地重建与公理审计成立（fresh 全量重放未完成）。**

## G2 — dlog（一般有限域）的位复杂度与峰值空间界未在 Lean 中

- `lean/dlog/README`/`formalization.yaml`（fidelity）：“The paper proves the explicit remainder, the bit-time bound and the full peak-space bound by hand.”
- Lean 已证：正确性、块大小多项式界、加权运算量 `main`（L[1/2,2√6]），以及 `Resources`/`FaceHeight` 的部分规模界。
- `main` 的复杂度量词是加权运算复杂度 `operations R A a`，不是位复杂度。

## G3 — ec-dlog-lean（Theorem 1.1）的常数是存在性

- `ECSolve.elliptic_discrete_logarithm : ∃ c : ℝ, 0 < c ∧ SearchAt c`。
- README: “The compiler gives an existential exponent.” 具体常数未给出。
- 这个 `c` 可能远大于 √12；`SearchAt c` 对 c 的量词是存在性，不能读成显式常数结论。

## G4 — 声明性质与评审状态

- `README.md`: “These preprints await independent review. The elliptic curve and binary field papers are primarily AI-generated.”
- `lean/dlog/formalization.yaml` review.status = `agent-reviewed`，independent human review unconfirmed.
- 结论：这些是预印本 + Lean 形式化，尚未经过人类专家完整审查。

## 核验进展（cycle 3）

- `lean/dlog`：cache get + `lake build`（8980 jobs，exit 0）+ `Audit.lean`（exit 0）→ **ok**。
- `lean/binary-dlog/formal`：`lake build BinaryPT.Solve` + `checks/check.sh` → **ok**，公理仅三条标准公理。
- `lean/ec-dlog-lean/certified`：`check.py ... --jobs 4` → **ok**（508-module 主入口）。
- `lean/ec-dlog-sqrt12`（PR#7 Theorem 1.2）：**ok**（85 模块重建 + Audit + 本地 leanchecker 重放；fresh 全量重放超时未完成）。
- 我们的原创 Lean 结论：见 `output/KZO_ORIGINAL_RESULT.md` 与 `experiments/KZO-ORIG-001/`。

## 待补检查

1. `--fresh` 全量内核重放（当前因负载超时；可在低负载时重跑 `leanchecker --verbose --fresh Sqrt12.Theorem12`）。
2. 人工/专家对论文语义的审查（本仓库只做机器核验）。
