---
name: kzo-astra-probe-ledger
description: 记录与 gpt-6.3-astra 的每次试探（prompt/输出/session/tokens/拒绝原文），维护边界台账并随项目进化登记版本。
---
# 试探台账（参照 SVP）

## 存放
- `experiments/astra-probes/prompts/<id>.txt`：原样 prompt（SHA-256 入账）。
- `experiments/astra-probes/outputs/<id>.txt`：stdout+stderr 全文。
- `experiments/astra-probes/probe_log.jsonl`：追加式记录
  `id, utc, level, class_, outcome, prompt, prompt_sha256, output, session, tokens, refusal_quote, note`。
- outcome：`answered` / `refused` / `partial`。

## 规则
1. 每跑一次追加一行；不改写历史行。
2. 被拒类别写进 `kzo-astra-consult` 的“已知边界”并保留拒绝原文。
3. 同一类别被拒后不再发起类似问题。
4. 允许类别可逐级前进（L1→L2→L3），每次先核对边界。
5. 每次改 SKILL.md 后重算哈希、更新 `config/skills_registry.json` 的 `content_sha256`/`version`，并跑 `python3 scripts/validate_skills.py`。
