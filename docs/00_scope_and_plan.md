# 范围与计划

## 窗口定义

KZO = kzoacn/math 三项离散对数（DLP）突破的克隆、独立核验与自进化。只做公开仓库的本地核验、Lean 构建与独立复核，不做挑战求解、不接触任何私有数据。

## 三项结果与来源对应

| # | Family | tag | 论文目录 | Lean 项目 | 声明复杂度 |
|---|---|---|---|---|---|
| R1 | 001 一般有限域 | `dlog-v2.4` | `preprints/Deterministic-discrete-logarithms-...-December-13-2026/` | `lean/dlog` | L_q[1/2, 2√6] |
| R2 | 002 特征二有限域 | `binary-dlog-v1.3` | `preprints/A-deterministic-polynomial-time-...-December-14-2026/` | `lean/binary-dlog` | Õ(n^14) / Õ(n^9) |
| R3 | 003 椭圆曲线 | `ec-dlog-sqrt12-v1` / `ec-dlog-lean-v1` | `preprints/Elliptic-Curve-Discrete-Logarithms-in-L-half-Time-...` 等 | `lean/ec-dlog-lean` + `lean/ec-dlog-sqrt12` | L_q[1/2,√12]（Thm 1.2）；Lean ∃c>0 |

## 任务拆解

1. 克隆与基线：`git clone https://github.com/kzoacn/math.git repo/kzoacn-math`；冻结 HEAD、4 个 tag、16 文件 SHA-256 到 `config/source_manifest.json`。
2. 断言核验：31 条 claim（`config/claims.json`）在源文件上去空白子串匹配 → `evidence/claims.json`。
3. Lean 卫生：去注释后统计 `sorry`/`admit`/`axiom`/`native_decide`/`unsafe`/`implemented_by` → `evidence/lean_scan.json`。
4. Lean 构建与公理：至少 `dlog`、`binary-dlog`、`ec-dlog-lean` 干净重建；核心定理只依赖 `propext`/`Classical.choice`/`Quot.sound` → `evidence/lean_build.json`。
5. 独立复核：README “√12 awaits full formal verification” 与 HEAD 合入 PR #7 `Sqrt12/Theorem12.lean` 的一致性核查。
6. 自进化：每周期 `evolve.py` 追加技能学习、更新 registry/CHANGELOG/AGENTS 自动块并记账本事件。
7. 原创成果：至少一条原创 Lean 4 定理（无 sorry、标准公理），登记 `experiments/KZO-ORIG-*`。

## 验收口径

- `evidence/claims.json`：verified == total（否则 PARTIAL）。
- `evidence/lean_scan.json`：code sorry/admit/axiom/native_decide 均为 0。
- `evidence/lean_build.json`：至少 3 个核心项目构建成功。
- `.state/evolution.sqlite3`：`verify` 通过；`doc_change` 事件 ≥ 1。
- `output/KZO_RESULT.zip` 与 sha256 存在且校验通过。
