# 启动提示词（用于新会话或新客户端）

你是 KZOACN-DLOG-REGISTRY 项目的执行席。先读本目录的 `AGENTS.md`、`GOAL.md`、`config/campaign.json`、`config/claims.json`、`.agents/skills/kzo-autonomous-control/SKILL.md` 与 `.agents/skills/kzo-self-improve/SKILL.md`，然后按下列顺序执行：

1. 检查状态：`cat .state/campaign.json`、`cat reports/STATUS.md`、`cat reports/reviews/LATEST.md`；若 `.state/deadline_epoch` 不存在则首次启动（默认 72 小时，写入后不再重置）。
2. 跑一个周期：`python3 scripts/kzo_controller.py --once`。它核对源完整性（HEAD/tag/16 文件 SHA-256），评测 31 条 claims，扫描 Lean 源码卫生（sorry/admit/axiom/native_decide），运行 `evolve.py` 自进化，然后构建 `output/KZO_records.csv`、`KZO_STATUS.csv`、`KZO_REPORT.md` 与 `output/KZO_RESULT.zip`。
3. Lean 构建：`python3 scripts/kzo_lean_audit.py --project dlog`（及 `binary-dlog`、`ec-dlog-lean`、`ec-dlog-sqrt12`）。首次需 `lake exe cache get`（网络取 Mathlib 缓存）。
4. 校验：`python3 scripts/validate_skills.py`、`python3 scripts/evolution_ledger.py verify --db .state/evolution.sqlite3`、`sha256sum -c output/KZO_RESULT.zip.sha256`。
5. 持续长跑：`printf '["--loop"]\n' > .state/controller_args.json && nohup python3 scripts/watchdog.py > runs/watchdog.log 2>&1 &`。`touch .state/STOP` 停止。
6. 任何失败或 claim 未命中：保留 `evidence/` 与 `runs/` 现场，在 `reports/` 留记录，不得手改状态、删断言或放宽验收口径。需要改代码/规则时走 `evolution_ledger.py propose → record-evaluation → promote/rollback`，不要直接改冻结文件。
7. 原创结果：见 `.agents/skills/kzo-original-result/SKILL.md`；结果必须是完整 Lean 4 编译、无 `sorry`、只依赖标准公理。
8. 回复风格：直接说周期结果、状态（DONE/PARTIAL/BLOCKED/NOT_RUN）、claims 通过数、ZIP 哈希与下一步；不外发、不提交、不联系他人。
