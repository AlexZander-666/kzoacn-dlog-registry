
## INC-20261220-01: v4.30.0-rc2 toolchain 的 aarch64 发行包带了 x86-64 `leantar`

- 现象：`lake exe cache get` 报 `leantar: 1: Syntax error: "(" unexpected`，8294 个 .ltar 解压失败。
- 诊断：`file $TOOLCHAIN/bin/leantar` 为 x86-64 ELF，而本机 aarch64；lean/lake 本身是 aarch64。
- 处置：备份 `leantar` → `leantar.x86_64.bak`，用 v4.33.1 (aarch64) 的 `leantar 0.1.20` 替换后重试；`cache get` 成功。
- 状态：已恢复；影响证据 `runs/lean/ec-dlog-lean.log`（第一次失败记录保留）。
- 回滚：`cp leantar.x86_64.bak leantar`。
