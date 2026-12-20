# KZO-ORIG-001 — 原创 Lean 4 结论：L[1/2,c] 复杂率 ⇒ 次多项式（渐近胜过 Pollard rho）

## 命题

`lean/ec-dlog-lean/certified/ECSolve/Specification.lean` 定义了复杂率谓词
`ECSolve.Specification.rate`（本文件逐字复制为 `KzoOriginal.rate`，因为我们的编译使用
`lean/dlog` 的 Mathlib 版本 v4.33.1）：

```lean
def rate (t : ℕ → ℕ) (c : ℝ) : Prop :=
  Tendsto (fun q => log (t q) / √(log q * log (log q))) atTop (nhds c) ∧
  ∀ ε > 0, ∀ᶠ q in atTop, (t q : ℝ) ≤ exp ((c + ε) * √(log q * log (log q)))
```

我们证明（`KzoOriginal.lean`，本目录）：

1. `KzoOriginal.tendsto_log_div_id : Tendsto (fun x : ℝ => log x / x) atTop (nhds 0)`
2. `KzoOriginal.tendsto_loglog_div_log : Tendsto (fun q : ℕ => log (log q) / log q) atTop (nhds 0)`
3. `KzoOriginal.rate_subpolynomial`：
   任意 `c > 0`、`rate t c` ⇒ 对任意 `ε > 0`，最终 `t q ≤ q ^ ε`。
4. `KzoOriginal.rate_lt_half`：`c > 0`、`rate t c` ⇒ 最终 `t q ≤ q ^ (1/2)`
   （即 L[1/2,c] 在渐近上严格快于 Pollard rho 的 `q^{1/2}` 基准）。
5. `KzoOriginal.sqrt12_lt_two_sqrt6 : √12 < 2√6`（椭圆曲线常数小于一般有限域常数）。

## 证明思路（`rate_subpolynomial`）

取 `ε > 0`，由 `rate` 的第二条取 `ε/2` 得最终上界
`t q ≤ exp((c+ε/2)·√(log q · log log q))`。令 `K = ε/(c+ε/2) > 0`。
因为 `log log q / log q → 0`（由 `log x / x → 0` 与 `log q → ∞` 复合），
最终 `log log q ≤ K²·log q`，于是 `√(log q·log log q) ≤ K·log q`，
`(c+ε/2)·√(…) ≤ ε·log q`，从而 `t q ≤ exp(ε·log q) = q^ε`。∎

## 核验

```bash
bash experiments/KZO-ORIG-001/check.sh        # 重新编译（无错误即通过）
```

公理审计（`#print axioms`，见 `axioms_check.txt`）：

```
'KzoOriginal.tendsto_log_div_id'    depends on axioms: [propext, Classical.choice, Quot.sound]
'KzoOriginal.tendsto_loglog_div_log' depends on axioms: [propext, Classical.choice, Quot.sound]
'KzoOriginal.rate_subpolynomial'    depends on axioms: [propext, Classical.choice, Quot.sound]
'KzoOriginal.rate_lt_half'          depends on axioms: [propext, Classical.choice, Quot.sound]
'KzoOriginal.sqrt12_lt_two_sqrt6'   depends on axioms: [propext, Classical.choice, Quot.sound]
```

无 `sorry`、`admit`、自定义 `axiom`、`native_decide`。

## 与现有工作的关系（新颖性）

- kzoacn/math 的 Lean 结果给出（针对固定实例族的）正确性与速率上界，但它们没有把
  `L[1/2,c]` 的“次指数”含义（对每个 `ε>0` 最终 `≤ q^ε`）形式化出来，也没有形式化
  与 `q^{1/2}`（Pollard rho 基准）的比较。
- 本结论是一条新的、可复用的分析性推论：任何满足 `rate t c`（`c>0`）的单带机都
  自动渐近地优于任何多项式幂（特别地优于 `q^{1/2}`）。
- 局限：这是复杂性类层面的推论，不改进任何常数，也不声称任何密码学参数下的实用
  安全性；没有形式化 `SearchAt` 陈述本身（那是仓库的定理）。

## 依赖与复现

- 工具链：Lean 4.33.1（`lean/dlog/lean-toolchain`），Mathlib rev
  `0df444a360eaa60ab8c11dca51a86af692955474`（`lean/dlog/lakefile.toml`）。
- 编译环境：`lean/dlog` 已完成 `lake exe cache get && lake build`。
- 原始记录：`axioms_check.txt`、`../evidence/original_result.json`。
