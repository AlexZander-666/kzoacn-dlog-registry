# KZOACN-DLOG-REGISTRY — 报告

- 生成时间 (UTC): 2026-12-20T22:04:13Z
- 状态: DONE
- 源完整性: OK
- claims: 31/31 VERIFIED
- Lean 卫生扫描: clean=True totals={"sorry": 0, "admit": 0, "axiom_decls": 0, "native_decide": 0, "unsafe": 7, "implemented_by": 0}
- Lean 构建: ok_projects=['dlog', 'ec-dlog-lean', 'binary-dlog', 'ec-dlog-sqrt12']

## 问题

独立核验 kzoacn/math 的三项离散对数突破：克隆与源完整性、论文/README 声明的断言化核验、Lean 4 源码卫生与公理审计、以及 README 与 HEAD 合入内容的一致性问题。

## 方法

1. `git clone kzoacn/math` 并冻结 HEAD/tag/16 文件 SHA-256（`config/source_manifest.json`）。
2. 31 条 claim 去空白子串匹配（fail-closed），落盘 `evidence/claims.json`。
3. 去注释统计 `sorry`/`admit`/`axiom`/`native_decide`（`evidence/lean_scan.json`）。
4. `lake exe cache get` + `lake build` 干净重建，公理审计（`evidence/lean_build.json`）。

## 结果

| 记录 | 家族 | tag | 声明复杂度 | Lean 项目 | claims |
|---|---|---|---|---|---|
| R1 | Family 001 · General finite fields | dlog-v2.4 | L_q[1/2, 2√6] (≈ L_q[1/2, 4.899]) | lean/dlog | 7/7 |
| R2 | Family 002 · Binary fields | binary-dlog-v1.3 | Õ(n^14) time, Õ(n^9) space | lean/binary-dlog | 4/4 |
| R3 | Family 003 · Elliptic curves | ec-dlog-sqrt12-v1 / ec-dlog-lean-v1 | L_q[1/2, √12] (Theorem 1.2); Lean: ∃ c>0, L_q[1/2,c] | lean/ec-dlog-lean + lean/ec-dlog-sqrt12 | 16/16 |

## 局限

- Lean 构建/内核审计只覆盖 Lean 内核层面的类型与依赖；不代表对非形式化论文陈述语义的独立证明。
- claim 匹配是子串匹配，只能确认存在性陈述，不判断数学正确性。
- 未修改的 Mathlib 依赖按假定处理。

## 首个缺口

- 见 `reports/GAP_ANALYSIS.md`；README 的 “√12 bound awaits full formal verification” 与 HEAD 合入 PR #7 `Sqrt12/Theorem12.lean` 之间的不一致是首个待核缺口。

## 自进化

- doc_changes=0; skills=kzo-autonomous-control 0.1.0; kzo-axiom-audit 0.1.1; kzo-gap-analysis 0.1.1; kzo-lean-build 0.1.1; kzo-lean-sorry-audit 0.1.1; kzo-original-result 0.1.0; kzo-result-records 0.1.1; kzo-self-improve 0.1.0; kzo-source-integrity 0.1.1; kzo-statement-scope 0.1.1; kzo-astra-consult 0.2.0; kzo-astra-probe-ledger 0.1.0
