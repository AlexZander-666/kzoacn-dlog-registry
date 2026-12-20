---
name: kzo-source-integrity
description: 克隆源 kzoacn/math 的完整性核验：HEAD、tag、关键文件 SHA-256 基线比对。
---
# KZO 源完整性

## 职责
- 核对 `repo/kzoacn-math` 的 HEAD、四个 release tag、16 个关键文件 SHA-256 与 `config/source_manifest.json` 基线一致。

## 触发
- 每周期 `scripts/kzo_verify.py` 的 manifest 检查；克隆/更新后必查。

## 步骤
1. `git -C repo/kzoacn-math rev-parse HEAD` 与 `campaign.repo.head` 比对。
2. 核对 tag→commit 映射（`dlog-v2.4`、`binary-dlog-v1.3`、`ec-dlog-sqrt12-v1`、`ec-dlog-lean-v1`）。
3. 逐文件 sha256 与 `config/source_manifest.json` 比对，结果写 `evidence/source_manifest.json`。

## 适用条件与例外
- 上游若更新，必须重新冻结基线并记事件，不能静默接受漂移。

## 证据
- `evidence/source_manifest.json`、`config/source_manifest.json`。

## 自动学习记录（evolve.py 追加；勿手工删除）
<!-- claim:KZO-C25:VERIFIED --> - KZO-C25（VERIFIED，history·history.md，观察 2026-12-20T10:21:11Z）：历史记录含 ECDLP L[1/2] v1。原文：
<!-- claim:KZO-C26:VERIFIED --> - KZO-C26（VERIFIED，history·history.md，观察 2026-12-20T10:21:11Z）：历史记录含 binary fields v1.3。原文：
<!-- claim:KZO-C27:VERIFIED --> - KZO-C27（VERIFIED，history·history.md，观察 2026-12-20T10:21:11Z）：历史记录含 dlog v2.4。原文：
<!-- claim:KZO-C28:VERIFIED --> - KZO-C28（VERIFIED，history·history.md，观察 2026-12-20T10:21:11Z）：历史记录含 ec-dlog-lean v1。原文：
