---
name: kzo-self-improve
description: 自进化闭环：claim 证据→技能追加→validate_skills→账本 doc_change→应用→registry/CHANGELOG/AGENTS 自动块。
---
# KZO 自进化

## 职责
- 每周期由 `scripts/evolve.py --cycle N` 把已验/未验 claim 教训追加到负责技能。
- 候选必须 `candidate.startswith(old)`（仅追加）、frontmatter/结构校验通过，才记 `doc_change`。

## 触发
- 控制器每周期调用 `evolve.py`；行为级改动走 `propose → record-evaluation → promote/rollback`。

## 步骤
1. `evidence/claims.json` 的 claim 状态 → 学习行（带 `<!-- claim:<id>:<status> -->` 标记，幂等）。
2. 在隔离实验目录 `experiments/exp-*/skills/<skill>/SKILL.md` 生成候选 + `validation.json` + `change.patch`。
3. `validate_skills.check` 通过 → `evolution_ledger.py doc-change` → 写回技能 → 更新 `config/skills_registry.json`、`skills_history/CHANGELOG.md`、`AGENTS.md` 自动块。

## 适用条件与例外
- 只允许追加式文档变更；改变可执行行为必须走完整门禁。
- 成功与失败证据都写入技能；不得删除失败记录。

## 证据
- `experiments/`、`skills_history/CHANGELOG.md`、`.state/evolution.sqlite3`、`reports/evolution_summary.md`。
