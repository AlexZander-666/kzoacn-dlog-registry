# 独立核验记录（KZOACN-DLOG-REGISTRY）

生成：2026-12-20（cycle 3 之后）。原始证据见 `evidence/` 与 `runs/lean/`。

## 1. 源完整性

- `repo/kzoacn-math` HEAD = `35a9c813a692d6082cd4529753c92be8271028f2`（`config/source_manifest.json`）。
- 4 个 tag→commit 全部一致：`dlog-v2.4`、`binary-dlog-v1.3`、`ec-dlog-sqrt12-v1`、`ec-dlog-lean-v1`。
- 16 个关键文件 SHA-256 与基线一致（`evidence/source_manifest.json`：`ok=true`，无 mismatch）。

## 2. Claim 核验

- 31/31 claims VERIFIED（`evidence/claims.json`，去空白子串匹配，fail-closed）。

## 3. Lean 源码卫生（去注释后词元计数）

见 `evidence/lean_scan.json`（2058 个项目 `.lean` 文件，已排除 `.lake` 依赖源码）：

| 指标 | 值 |
|---|---:|
| sorry | 0 |
| admit | 0 |
| axiom 声明 | 0 |
| native_decide | 0 |
| implemented_by | 0 |
| unsafe | 7（均在 `logInfo` 字符串/注释里，非关键字） |

注释提及 `sorry` 的文件 68 个（`comment_only_sorry` 计数）——只作说明，不是代码 sorry。

## 4. 干净重建与公理审计（`evidence/lean_build.json`）

| 项目 | 步骤 | 结果 | 用时 |
|---|---|---|---:|
| `lean/dlog` | cache get → `lake build`（8980 jobs, exit 0）→ `lakе env lean -DwarningAsError=true Audit.lean` | **ok** | 34.4 s（增量；首次 build 约 25 min） |
| `lean/binary-dlog/formal` | cache get → `lake build BinaryPT.Solve`（1527.9 s）→ `lake env bash ../checks/check.sh` | **ok** | 1718.8 s |
| `lean/ec-dlog-lean/certified` | `lake update` → cache get → `check.py certified/.lake/packages --jobs 4` | **ok** | 1765.0 s |
| `lean/ec-dlog-sqrt12`（PR#7 Theorem 1.2） | 85 个 `Sqrt12.*` 模块重建（`-DwarningAsError=true`）→ `Sqrt12.Audit` → `leanchecker --verbose Sqrt12.Theorem12` | **ok** | 10265 s + 21 s |

### 审计关键输出

- dlog `Audit.lean`：exit 0；所有 DLog 声明依赖 ⊆ {propext, Classical.choice, Quot.sound}
  （日志 `runs/lean/dlog.log`，例如 `'DLog.SmallField.solve_correct' depends on axioms: [propext, Classical.choice, Quot.sound]`）。
- binary-dlog `checks/check.sh`：exit 0；
  `Axioms [Quot.sound, Classical.choice, propext], unsafe 0, partial 0`；
  `Public statement checks passed.`（`runs/lean/binary-dlog.log`）。
- ec-dlog-lean `check.py`：exit 0（508-module 主入口 + 公理审计）。
- ec-dlog-sqrt12（PR#7）：85/85 模块编译通过；`Sqrt12.Audit` 显示
  `Sqrt12.Theorem12.theorem_1_2_order_and_search / theorem_1_2_search / theorem_1_2_all_fields`
  只依赖 `[propext, Classical.choice, Quot.sound]`；`leanchecker --verbose Sqrt12.Theorem12`
  本地重放 exit 0。`--fresh` 全量内核重放在 4h 超时内未完成（宿主负载高）。

## 5. 故障与处置

- INC-20261220-01：Lean v4.30.0-rc2 的 aarch64 发行包中 `leantar` 是 x86-64 二进制，
  导致 `lake exe cache get` 解压失败（8294 个 .ltar）。用 v4.33.1 的 aarch64 `leantar 0.1.20`
  替换后成功；原文件备份为 `leantar.x86_64.bak`。详见 `reports/incidents.md`。

## 6. 局限

- 以上只核验 Lean 内核层面的类型检查/依赖与公理集合；不证明非形式化论文陈述的语义正确性。
- `check.py` 与 `Audit.lean` 依赖未修改的 Mathlib 公理为假定。
- 我们自己的原创结果见 `output/KZO_ORIGINAL_RESULT.md`。
