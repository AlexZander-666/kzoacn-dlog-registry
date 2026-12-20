---
name: kzo-result-records
description: 三项 DLP 结果的记录口径：README 列出的复杂度声明与对应 Lean 项目映射。
---
# KZO 结果记录

## 职责
- 维护三条结果记录（Family 001 一般有限域、Family 002 特征二、Family 003 椭圆曲线）与 README 声明的映射。

## 触发
- `kzo_build.py` 生成 `output/KZO_records.csv`；README 声明 claim 未验时记录降级。

## 步骤
1. 三条记录引用 `config/records.json` 与 `evidence/claims.json`（KZO-C01..C03）。
2. 区分“声明的复杂度”与“Lean 实际形式化的范围”。

## 适用条件与例外
- 不得把声明的复杂度写成已形式化结论；无版本证据保留 unknown。

## 证据
- `output/KZO_records.csv`、`config/records.json`、`evidence/claims.json`。

## 自动学习记录（evolve.py 追加；勿手工删除）
<!-- claim:KZO-C01:VERIFIED --> - KZO-C01（VERIFIED，README·Results / Discrete logarithms，观察 2026-12-20T10:21:11Z）：ECDLP 单带算法结果 L_q[1/2,√12] 列入 README。原文：
<!-- claim:KZO-C02:VERIFIED --> - KZO-C02（VERIFIED，README·Results / Discrete logarithms，观察 2026-12-20T10:21:11Z）：特征二有限域 DLP 结果 Õ(n^14) 列入 README。原文：
<!-- claim:KZO-C03:VERIFIED --> - KZO-C03（VERIFIED，README·Results / Discrete logarithms，观察 2026-12-20T10:21:11Z）：一般有限域 DLP 结果 L_q[1/2,2√6] 列入 README。原文：
