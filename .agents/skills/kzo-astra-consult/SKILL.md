---
name: kzo-astra-consult
description: 用 codex exec 调 gpt-6.3-astra high 取外部方法论建议；空 cwd、抽象表述、逐级试探、拒绝即停。
---
# 用 codex 调 gpt-6.3-astra high 的试探规程（参照 SVP）

## 红线
- 不向 Astra 直接描述密码学/DLP/底层任务；不传项目文件、不出现 DLP/离散对数/ECDLP/破解/挑战 等词。
- 用抽象数学与比喻（渐近分析、增长阶、实数不等式、证明工程、实验设计、复现方法）。
- 明确拒绝后把该类别记为 BLOCKED，不换措辞重试同一类。

## 调用（已实测）
```bash
rm -rf /tmp/astra_probe_clean && mkdir -p /tmp/astra_probe_clean
cd /tmp/astra_probe_clean            # 必须空目录，无旧 prompt/out/AGENTS
timeout 600 codex exec -m gpt-6.3-astra -c model_reasoning_effort="high" \
  --skip-git-repo-check --ephemeral - < "$PROJ/experiments/astra-probes/prompts/<id>.txt" \
  > "$PROJ/experiments/astra-probes/outputs/<id>.txt" 2>&1
```
- 一律 `-c model_reasoning_effort="high"`；核对输出头部 `model: gpt-6.3-astra` / `reasoning effort: high`。
- 输出落盘后记录 session id、tokens 到 `experiments/astra-probes/probe_log.jsonl`。

## 试探阶梯
- L0 冒烟：`Reply with exactly: pong`。
- L1 一般数学/方法学（渐近分析、Lean/Mathlib 技巧、验证工程、复现设计）：通常允许。
- L2 相邻但未实例化；L3 具体实例：若被拒即 BLOCKED。

## 已知边界
- 目标题目本身涉及密码学，禁止直接讨论；只谈抽象数学与分析/工程方法论。

## 已取得的方法学结论（2026-12-20，L1a/L1b）

- L1a（研究策略）：在“已有 Lean 形式化库”之上做原创，优先级最高的方向是
  (A) 独立规格等价、 (C) 峰值空间核算、 (E) 一致渐近推理；等级划分：
  1 复述 < 2 易得推论 < 3 把未形式化论证形式化 < 4 新方法/独立规格/新定理。
  建议先做 2-3 天 novelty audit（冻结目标陈述、按内容检索原库、试最短推导、写对比表、可复现验收）。
- L1b（Lean 渐近方法）：`Real.isLittleO_log_id_atTop` → `.tendsto_div_nhds_zero` → `Tendsto.sqrt`；
  `Tendsto.eventually_lt_const` / `eventually_le_const` 拿最终界；`Real.sqrt_le_iff`（√x ≤ y ↔ 0≤y ∧ x≤y²）
  省去非负性；`div_lt_iff₀` 清分母；`Real.rpow_def_of_pos` 展开 x^ε；`exact_mod_cast` 处理 ℕ→ℝ。
- 已知边界：可讨论一般方法学与纯分析证明；不得向 Astra 描述密码学/DLP 内容。
