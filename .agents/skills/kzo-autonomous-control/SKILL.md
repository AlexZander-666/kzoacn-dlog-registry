---
name: kzo-autonomous-control
description: 控制器周期、单写锁、截止时间、周期记录与状态词的执行规程（KZOACN-DLOG-REGISTRY）。
---
# KZO 自主控制

## 职责
- 唯一控制器 `scripts/kzo_controller.py` 按周期执行 verify → scan → evolve → build → report。
- `.state/controller.lock` 单写锁；`.state/deadline_epoch` 首次启动写入，重启不重置。
- 状态词只用 DONE / PARTIAL / BLOCKED / NOT_RUN；`evidence_basis` 区分在线核验、静态复核、实际执行。

## 触发
- 运行 `python3 scripts/kzo_controller.py --once` 或 watchdog 长跑。

## 步骤
1. 读 `config/campaign.json`、`.state/campaign.json`、`reports/STATUS.md`、`reports/reviews/LATEST.md`。
2. 跑一个周期；失败保留 `runs/errors.log` 与证据，不手改状态。
3. 校验账本：`python3 scripts/evolution_ledger.py verify`。

## 适用条件与例外
- 自动流程不得放宽断言、状态词或验收口径；冻结集禁止 doc-change。

## 证据
- `runs/cycles.jsonl`、`.state/campaign.json`、`reports/STATUS.md`。
