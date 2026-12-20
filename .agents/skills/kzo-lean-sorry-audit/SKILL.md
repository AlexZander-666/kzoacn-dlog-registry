---
name: kzo-lean-sorry-audit
description: sorry/admit/custom axiom/native_decide 的源码卫生审计：去注释后按 Lean 词元计数。
---
# KZO sorry 卫生审计

## 职责
- 对 `repo/kzoacn-math/lean/**/*.lean` 去注释后统计 `sorry`、`admit`、`axiom`、`native_decide`、`unsafe`、`implemented_by` 代码出现次数。

## 触发
- 每周期 `scripts/kzo_scan.py`，写 `evidence/lean_scan.json`。

## 步骤
1. `kzo_common.strip_lean_comments` 去 `--` 与嵌套 `/- -/` 注释。
2. 按词元计数；注释中提及 `sorry` 不算代码 sorry，但要单列说明。
3. 任何代码 `sorry` 立即把状态降为 PARTIAL 并记 incident。

## 适用条件与例外
- 扫描器只做词元计数，不是 Lean 解析器；最终以 Lean 内核审计（Audit.lean / leanchecker）为准。

## 证据
- `evidence/lean_scan.json`。

## 自动学习记录（evolve.py 追加；勿手工删除）
<!-- claim:KZO-C23:VERIFIED --> - KZO-C23（VERIFIED，THEOREM12_README·lean/ec-dlog-sqrt12，观察 2026-12-20T10:21:11Z）：Theorem 1.2 声称零 sorry。原文：
<!-- claim:KZO-C24:VERIFIED --> - KZO-C24（VERIFIED，THEOREM12_README·lean/ec-dlog-sqrt12，观察 2026-12-20T10:21:11Z）：Theorem 1.2 卫生审计称 sorry 出现 0 次。原文：
