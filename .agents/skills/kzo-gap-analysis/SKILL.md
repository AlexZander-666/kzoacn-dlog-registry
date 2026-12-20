---
name: kzo-gap-analysis
description: 缺口分析：哪些复杂度/空间/位复杂度结论仍未被 Lean 形式化，以及 README 与 HEAD 的不一致。
---
# KZO 缺口分析

## 职责
- 列出已形式化 vs 未形式化的边界，并跟踪可补的缺口。

## 触发
- claim KZO-C29..C31；每周期复核。

## 步骤
1. 核对 dlog：位复杂度、峰值空间界由论文推出、未 Lean 化（KZO-C31）。
2. 核对 ec-dlog-lean：`∃ c>0` 为存在性常数（KZO-C29/C30）。
3. 核对 HEAD PR#7 与 README 的 √12 声明冲突。

## 适用条件与例外
- 缺口不当作错误；除非有反例或证明断裂证据。

## 证据
- `evidence/claims.json`、`reports/GAP_ANALYSIS.md`。

## 自动学习记录（evolve.py 追加；勿手工删除）
<!-- claim:KZO-C29:VERIFIED --> - KZO-C29（VERIFIED，ec-dlog-lean README·lean/ec-dlog-lean，观察 2026-12-20T10:21:11Z）：bc 常数为存在性量词（非显式常数）。原文：
<!-- claim:KZO-C30:VERIFIED --> - KZO-C30（VERIFIED，ec-dlog-lean README·lean/ec-dlog-lean，观察 2026-12-20T10:21:11Z）：√12 与空间界属另行主张。原文：
<!-- claim:KZO-C31:VERIFIED --> - KZO-C31（VERIFIED，dlog verification README·lean/dlog，观察 2026-12-20T10:21:11Z）：位复杂度与峰值空间界由论文推出、未在 Lean 中形式化。原文：
