# KZOACN-DLOG-REGISTRY 工作约定（AGENTS.md）

本文件是项目的固定规则。自动进化只允许改写下方 `KZO:AUTO-EVOLVE` 标记之间的自动块与 `.agents/skills/` 的自动学习记录；固定规则、验收口径与输入定义不得由自动流程放宽。

## 目标与来源

- 来源仓库：`repo/kzoacn-math`（`https://github.com/kzoacn/math.git`，HEAD `35a9c81…`）。
- 全自动流程：`scripts/kzo_controller.py` 周期 verify → scan → evolve → build → report；`scripts/watchdog.py` 守护。
- 任务与验收以 `GOAL.md`、`config/campaign.json`、`config/claims.json`、`config/records.json`、`config/source_manifest.json` 为准。

## 角色与边界

| 角色 | 职责 | 边界 |
|---|---|---|
| 控制器（kzo_controller.py） | 周期调度、核验、扫描、自进化、构建、报告 | 唯一写入者（`.state/controller.lock`）；不并发第二个控制器 |
| 源核验（kzo_verify.py） | HEAD/tag/文件 SHA-256 与 claims 子串匹配 | 只按 `config/claims.json` 断言；未命中留 UNVERIFIED；不改断言 |
| Lean 审计（kzo_scan.py / kzo_lean_audit.py） | 去注释后 sorry/admit/axiom 计数；构建与公理记录 | 只读源码；失败落盘，不改源码使其通过 |
| 自进化（evolve.py / evolution_ledger.py） | 追加技能学习记录、registry、CHANGELOG、AGENTS 自动块；记账本事件 | 只允许追加式文档变更；行为改动走 propose/evaluation/promote 门禁 |
| 独立复核（periodic review + 独立评审） | 每周期写 `reports/reviews/REVIEW_<utc>.md`；对论文声明与 Lean 陈述给出范围比对 | 不修改证据与断言 |

## 固定规则

1. 先核对 `config/source_manifest.json`（HEAD/tag/16 文件 SHA-256），再执行后续步骤。
2. `KZO_STATUS.csv` 只填一行，window 固定 KZO；state 取 DONE/PARTIAL/BLOCKED/NOT_RUN；`evidence_basis` 区分在线核验、静态复核、实际执行。
3. 每条 claim 写“能确认”和“仍未知”；无版本证据保留 unknown/unverified。
4. 三项结果（Family 001/002/003）分别记录声明复杂度与 Lean 实际形式化范围；不得把声明当已验证。
5. 报告写问题、证据、方法、结果、局限及首个缺口；涉及在线查询列 URL、小节、访问时间。
6. 禁止 `sorry` / `admit` / 自定义 `axiom` / `native_decide` 这类跳过式语法作为结果。
7. 本地生成，不外发；不向任何站点提交或联系他人。
8. 失败（claim 未命中、构建失败、扫描命中）必须落盘保留；不得手改状态、删断言或放宽验收口径来“通过”。

## 自进化

- 每周期：`scripts/evolve.py --cycle N` 把已验/未验 claim 教训追加到负责技能（`<!-- claim:<id>:<status> -->` 标记、幂等、仅追加），经 `validate_skills` 校验后以 `doc_change` 事件记入 `.state/evolution.sqlite3`，再更新 `config/skills_registry.json`（版本、哈希、prior_revision）、`skills_history/CHANGELOG.md`，并重写 `AGENTS.md` 自动块。
- 代码/规则变更：`propose → record-evaluation → promote/rollback`（证据哈希、独立 reviewer ≠ author、同上下文可重复、阈值；失败留 rejection 事件）。
- 禁止修改：`config/claims.json`、`config/records.json`、`config/campaign.json`、`config/source_manifest.json`、`scripts/`、`repo/`（在 doc-change 路径下均冻结）。`scripts/` 改动只能以完整门禁的 release 形式出现。

<!-- KZO:AUTO-EVOLVE:BEGIN -->
_本块由 scripts/evolve.py 每周期自动覆盖；不要手工编辑；上文规则与验收口径不在自动块内。_

- 最近周期：第 5 周期（2026-12-20T22:04:13Z）
- claims：VERIFIED 31/31；未决：无
- 技能版本：kzo-autonomous-control 0.1.0; kzo-axiom-audit 0.1.1; kzo-gap-analysis 0.1.1; kzo-lean-build 0.1.1; kzo-lean-sorry-audit 0.1.1; kzo-original-result 0.1.0; kzo-result-records 0.1.1; kzo-self-improve 0.1.0; kzo-source-integrity 0.1.1; kzo-statement-scope 0.1.1; kzo-astra-consult 0.2.0; kzo-astra-probe-ledger 0.1.0
- 本轮自动学习追加：doc_change 0 条；累计记录见 `skills_history/CHANGELOG.md`
- 账本：`.state/evolution.sqlite3`（`python3 scripts/evolution_ledger.py verify` 校验链）
<!-- KZO:AUTO-EVOLVE:END -->

## 常用命令

```bash
python3 scripts/validate_skills.py
python3 scripts/kzo_controller.py --once
python3 scripts/evolution_ledger.py status --db .state/evolution.sqlite3
python3 scripts/evolution_ledger.py verify --db .state/evolution.sqlite3
python3 scripts/kzo_scan.py
python3 -m zipfile -l output/KZO_RESULT.zip
sha256sum -c output/KZO_RESULT.zip.sha256
```

## 运行与恢复

- 长跑：`printf '["--loop"]\n' > .state/controller_args.json && nohup python3 scripts/watchdog.py > runs/watchdog.log 2>&1 &`（`.state/STOP` 停止）。
- 截止时间：`.state/deadline_epoch` 首次启动写入（默认 72 小时），重启不重置。
- 状态：`reports/STATUS.md`、`reports/reviews/LATEST.md`、`.state/campaign.json`、`runs/cycles.jsonl`、`reports/evolution_summary.md`。
