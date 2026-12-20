---
name: kzo-original-result
description: 我们自己的 Lean 4 成果（无 sorry）的目标、验收与记录：在 kzoacn 工作基础上或相近领域产出可核验定理。
---
# KZO 原创结果

## 职责
- 在复现与独立核验之上，产出至少一条原创、通过 Lean 4 形式化验证、无 `sorry` 的定理，并记录范围与证据。

## 触发
- 缺口分析找到可的形式化缺口，或独立复核发现可补强的命题。

## 步骤
1. 选定命题：明确量词、参数、模型与验收（Lean 定理名 + 无 sorry + 标准公理）。
2. 在独立 Lean 工程中形式化；`#print axioms` 与 `leanchecker` 复核。
3. 结果登记 `output/` 与 `experiments/KZO-ORIG-*`；报告写清与现有工作的差异。

## 适用条件与例外
- 禁止 `sorry`/`admit`/自定义 axiom/native_decide 跳过；不得把存在性常数夸成显式常数。

## 证据
- `experiments/KZO-ORIG-*/`、`output/KZO_ORIGINAL_RESULT.md`、Lean 构建与公理审计记录。
