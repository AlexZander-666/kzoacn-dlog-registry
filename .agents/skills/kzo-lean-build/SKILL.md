---
name: kzo-lean-build
description: Lean 4 构建核验：工具链/ Mathlib rev 锁定、lake exe cache get、lake build 与重建记录。
---
# KZO Lean 构建

## 职责
- 核对五个 Lean 项目的 toolchain 与 mathlib rev 锁定；记录干净重建结果 `evidence/lean_build.json`。

## 触发
- `scripts/kzo_lean_audit.py --project <name>`；周期只读取最近构建记录。

## 步骤
1. 核对 `lean-toolchain` 与 `lakefile.toml` 的 mathlib rev（claim KZO-C18..C22）。
2. `lake exe cache get` 后 `lake build`；记录退出码、耗时、warning 数。
3. 失败必须落盘，不修改源码使其“通过”。

## 适用条件与例外
- 首次构建需要网络取 Mathlib 缓存；工具链版本不同不得混用。

## 证据
- `evidence/lean_build.json`、`runs/lean/*.log`。

## 自动学习记录（evolve.py 追加；勿手工删除）
<!-- claim:KZO-C18:VERIFIED --> - KZO-C18（VERIFIED，toolchain·lean/dlog，观察 2026-12-20T10:21:11Z）：dlog 工具链锁定 v4.33.1。原文：
<!-- claim:KZO-C19:VERIFIED --> - KZO-C19（VERIFIED，toolchain·lean/ec-dlog-lean，观察 2026-12-20T10:21:11Z）：ec-dlog-lean 工具链锁定 v4.30.0-rc2。原文：
<!-- claim:KZO-C20:VERIFIED --> - KZO-C20（VERIFIED，lakefile·lean/dlog，观察 2026-12-20T10:21:11Z）：dlog 的 mathlib rev 锁定。原文：
<!-- claim:KZO-C21:VERIFIED --> - KZO-C21（VERIFIED，lakefile·lean/binary-dlog，观察 2026-12-20T10:21:11Z）：binary-dlog 的 mathlib rev 锁定。原文：
<!-- claim:KZO-C22:VERIFIED --> - KZO-C22（VERIFIED，lakefile·lean/ec-dlog-lean，观察 2026-12-20T10:21:11Z）：ec-dlog-lean 的 mathlib rev 锁定。原文：
