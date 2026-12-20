---
name: kzo-statement-scope
description: 论文复杂度声明与 Lean 定理陈述范围的对应：常量存在性、√12 常数、复杂度量词与模型。
---
# KZO 陈述范围比对

## 职责
- 对照论文/README 的复杂度声明与 Lean 定理的量词、常数、模型（单带 TM0）与复杂度度量。

## 触发
- claim KZO-C04..C14；`kzo_gap_analysis` 复核。

## 步骤
1. 读 `DiscreteLog.lean#main`、`Verification.lean#elliptic_discrete_logarithm`、`PublicStatement.lean`、`Theorem12.lean`。
2. 记录：dlog 的 `main` 是加权运算复杂度（非位复杂度）；ec-dlog-lean 是 ∃ c>0；HEAD PR#7 声称 √12 端到端。
3. 发现 README 与 HEAD 冲突（README 仍写 √12 待形式化）时写入 gap 记录。

## 适用条件与例外
- 不得把 ∃c>0 说成显式常数结论；不得把单带模型与多带混用。

## 证据
- `evidence/claims.json`、`reports/` 分析报告。

## 自动学习记录（evolve.py 追加；勿手工删除）
<!-- claim:KZO-C04:VERIFIED --> - KZO-C04（VERIFIED，README·Results / Discrete logarithms，观察 2026-12-20T10:21:11Z）：README：椭圆曲线 Lean 定理只断言存在某个 c>0。原文：
<!-- claim:KZO-C05:VERIFIED --> - KZO-C05（VERIFIED，README·Results / Discrete logarithms，观察 2026-12-20T10:21:11Z）：README 仍称 √12 界等待完整形式化（与 HEAD 的 PR #7 冲突）。原文：
<!-- claim:KZO-C06:VERIFIED --> - KZO-C06（VERIFIED，README·Results / Discrete logarithms，观察 2026-12-20T10:21:11Z）：README：预印本尚待独立评审。原文：
<!-- claim:KZO-C07:VERIFIED --> - KZO-C07（VERIFIED，dlog main theorem·lean/dlog，观察 2026-12-20T10:21:11Z）：dlog 主定理 main 的完整陈述存在。原文：
<!-- claim:KZO-C08:VERIFIED --> - KZO-C08（VERIFIED，dlog main theorem·lean/dlog，观察 2026-12-20T10:21:11Z）：dlog main 的加权运算复杂度界是 L[1/2,2√6]。原文：
<!-- claim:KZO-C09:VERIFIED --> - KZO-C09（VERIFIED，ec-dlog-lean theorem·lean/ec-dlog-lean，观察 2026-12-20T10:21:11Z）：ECDLP 存在性定理（∃ c>0, SearchAt c）。原文：
<!-- claim:KZO-C10:VERIFIED --> - KZO-C10（VERIFIED，ec-dlog-lean theorem·lean/ec-dlog-lean，观察 2026-12-20T10:21:11Z）：single_tape 展开陈述存在。原文：
<!-- claim:KZO-C11:VERIFIED --> - KZO-C11（VERIFIED，binary-dlog statement·lean/binary-dlog，观察 2026-12-20T10:21:11Z）：特征二 DLP 多项式时间谓词 PolynomialTime。原文：
<!-- claim:KZO-C12:VERIFIED --> - KZO-C12（VERIFIED，ec-dlog-sqrt12 rate·lean/ec-dlog-sqrt12，观察 2026-12-20T10:21:11Z）：sqrt12 速率定理给出 √12 常数。原文：
<!-- claim:KZO-C13:VERIFIED --> - KZO-C13（VERIFIED，PR#7 Theorem12·lean/ec-dlog-sqrt12，观察 2026-12-20T10:21:11Z）：HEAD PR#7 声称无条件 SearchAt(√12)。原文：
<!-- claim:KZO-C14:VERIFIED --> - KZO-C14（VERIFIED，PR#7 Theorem12·lean/ec-dlog-sqrt12，观察 2026-12-20T10:21:11Z）：HEAD PR#7 声称 AllFieldsAt(√12)。原文：
