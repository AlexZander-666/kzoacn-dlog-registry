# Lean 构建、公理审计与 sorry 卫生方案

## 五个 Lean 项目的工具链与依赖

| 项目 | lean-toolchain | mathlib rev |
|---|---|---|
| `lean/dlog` | `v4.33.1` | `0df444a360eaa60ab8c11dca51a86af692955474` |
| `lean/binary-dlog/formal` | `v4.33.1` | `0df444a360eaa60ab8c11dca51a86af692955474` |
| `lean/ec-dlog-lean/certified` | `v4.30.0-rc2` | `5450b53e5ddc75d46418fabb605edbf36bd0beb6` |
| `lean/ec-dlog-sqrt12` | `v4.30.0-rc2` | 复用 ec-dlog-lean packages |
| `lean/ec-dlog` | `v4.30.0-rc2` | — |

## 步骤

1. 工具链/rev 锁定检查（claim KZO-C18..C22）。
2. 卫生扫描（`scripts/kzo_scan.py`）：去注释后统计 `sorry`/`admit`/`axiom`/`native_decide`/`unsafe`/`implemented_by`。
3. 干净重建（`scripts/kzo_lean_audit.py`）：
   - `lake exe cache get`（首次需网络）；
   - `lake build`（dlog）；
   - `lake build BinaryPT.Solve`（binary-dlog）；
   - `python3 -BS certified/check.py "$PACKAGES" --jobs 2`（ec-dlog-lean）；
   - `python3 -IBS lean/ec-dlog-sqrt12/check_rate.py "$PACKAGES" --audit-all`（ec-dlog-sqrt12）。
4. 公理审计：仓库自带 `Audit.lean` / `leanchecker`；核心定理依赖只允许 `propext`、`Classical.choice`、`Quot.sound`。

## 记录

- `evidence/lean_build.json`：项目、命令、退出码、耗时、warning、公理集合摘要。
- `runs/lean/<project>.log`：原始构建日志。

## 边界

- `leanchecker`/Audit 只证明 Lean 内核层面的依赖与类型检查；不独立核验非形式化问题陈述的语义对应。
- 未修改的 Mathlib 依赖按假定处理。
