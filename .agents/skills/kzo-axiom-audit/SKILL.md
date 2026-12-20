---
name: kzo-axiom-audit
description: 公理审计：核心定理只依赖 propext / Classical.choice / Quot.sound，拒绝自定义 axiom。
---
# KZO 公理审计

## 职责
- 核对 `verification/axioms.txt` 与 `Audit.lean` 的口径：核心定理依赖的公理集合只有 propext、Classical.choice、Quot.sound。

## 触发
- claim KZO-C15..C17；重建后运行仓库自带 Audit/leanchecker 检查。

## 步骤
1. 读取 `lean/ec-dlog-lean/verification/axioms.txt` 与 `lean/dlog/verification/README.md`。
2. 重建时运行 `lake env lean Audit.lean` / `lake env leanchecker --verbose`。
3. 出现非标准公理或项目自定义 axiom → 立即记 incident。

## 适用条件与例外
- 未修改的 Mathlib 依赖按假定处理；审计结论只覆盖项目本地声明。

## 证据
- `evidence/lean_build.json`、`evidence/claims.json`、`evidence/lean_scan.json`。

## 自动学习记录（evolve.py 追加；勿手工删除）
<!-- claim:KZO-C15:VERIFIED --> - KZO-C15（VERIFIED，axioms.txt·lean/ec-dlog-lean，观察 2026-12-20T10:21:11Z）：Algorithm.correct 仅依赖三条标准公理。原文：
<!-- claim:KZO-C16:VERIFIED --> - KZO-C16（VERIFIED，axioms.txt·lean/ec-dlog-lean，观察 2026-12-20T10:21:11Z）：Algorithm.run 仅依赖三条标准公理。原文：
<!-- claim:KZO-C17:VERIFIED --> - KZO-C17（VERIFIED，dlog verification·lean/dlog，观察 2026-12-20T10:21:11Z）：dlog Audit 只允许三条标准公理。原文：
