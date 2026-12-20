# 全自动运行与项目自进化协议

本章把“自动发现、提出改进、验证、投入运行、失败回滚”定义为可审计的工程流程。优化对象是本项目的脚本、配置、调度和项目技能（`.agents/skills/`、`AGENTS.md` 自动块、registry、CHANGELOG），不涉及任何模型权重。

## 1. 最危险的“自进化”失败模式

| 失效方式 | 为什么产生假进步 | 检查 |
|---|---|---|
| 源码变了却放宽匹配模式让它“通过” | 验收口径被悄悄改宽 | `config/claims.json` 冻结；`doc_change` 拒绝该路径；断言未命中保持 UNVERIFIED |
| 把声明复杂度写成已形式化 | 范围被夸大 | claims 只做子串匹配；`config/records.json` 区分声明与 Lean 范围 |
| 把 PARTIAL 写成 DONE | 状态词造假 | `kzo_build.build_status` 由 claim/扫描结果机械决定 |
| 自进化把技能改坏/删掉验收条 | 技能漂移 | 候选必须 `candidate.startswith(old)`（仅追加）+ frontmatter/结构校验 + `validate_skills` 树校验 |
| 无证据的“经验”写进技能 | 幻觉沉淀 | 学习记录只从 `evidence/claims.json` 的 claim 状态生成，带 claim 标记与时间；同状态同 id 幂等 |
| 自进化直接改可执行行为 | 未测变更进生产 | 行为改动必须走 `propose → record-evaluation → promote` |
| 账本被重写/删事件 | 审计链断裂 | 事件表只追加 + prev_hash 链；`verify` 校验；`rollback` 只改 active 指针 |
| 多控制器并发写 | 状态与输出互相覆盖 | `.state/controller.lock` 单写锁；`watchdog` 读 PID 存活再重启 |
| 超时/失败后重派同一任务 | 重复请求、假成功 | 每周期唯一 cycle 号写 `runs/cycles.jsonl`；失败保留现场，不覆盖旧证据 |

## 2. 状态机（每周期）

```text
INIT（首次：deadline、账本 baseline）
  → VERIFY（源完整性 HEAD/tag/16 文件 SHA-256 + claims 匹配，fail closed）
  → SCAN（去注释后 sorry/admit/axiom/native_decide 计数）
  → EVOLVE（技能追加 + doc_change + registry/CHANGELOG/AGENTS 自动块）
  → BUILD（records/status/report/原创结果说明）
  → PACKAGE（KZO_RESULT.zip + SHA-256）
  → REPORT（STATUS、review、cycles.jsonl、campaign.json）
  → SLEEP（到下一周期或 deadline；STOP 停止）
```

| 状态 | 自动动作 | 进入下一状态的条件 |
|---|---|---|
| `INIT_OR_RECOVER` | 读/写 `.state/deadline_epoch`（不重置）、读 campaign/cycles、取得 controller 锁 | 状态可读、无重复控制器 |
| `VERIFY` | 源完整性、claims 匹配 | `evidence/claims.json`、`evidence/source_manifest.json` 生成 |
| `SCAN` | 去注释后扫描 `sorry`/`admit`/`axiom`/`native_decide` | `evidence/lean_scan.json` 生成 |
| `EVOLVE` | 追加学习记录、校验候选、记 doc_change、更新 registry/CHANGELOG/AGENTS | `validate_skills` 通过；账本链完整 |
| `BUILD/PACKAGE` | 生成 CSV/报告/原创结果说明/ZIP+sha | 文件存在且哈希一致 |
| `REPORT` | 写 STATUS/review/state | 周期行已追加 |
| `DONE/PARTIAL/BLOCKED` | 由 claims、扫描与构建证据决定，写入 KZO_STATUS | 状态词与证据一致 |

## 3. 技能如何更新、失效与更正

- 技能文件：`.agents/skills/<name>/SKILL.md`，统一登记在 `config/skills_registry.json`（name、path、version、status、content_sha256、evidence、prior_content_sha256、prior_revisions、change_reason）。
- 自动更新（`evolve.py`）只做：在 `## 自动学习记录（evolve.py 追加；勿手工删除）` 下追加带 `<!-- claim:<id>:<status> -->` 标记的行；候选必须保留原文全部字节为前缀；经 `validate_skills` 校验与 `doc_change` 账本事件后才写回；版本号 patch+1，记录 prior hash。
- 行为级更新（脚本、配置、匹配规则）：不在 `doc_change` 允许列表内，必须走完整 `propose → record-evaluation → promote` 门禁；失败记录 `promotion_rejected`，可用 `rollback` 回到祖先 release。
- 失败记录：claim 未验 → `record-incident --kind gap`（按未验 id 集合去重）并写入技能学习记录；扫描/构建错误留在 `runs/errors.log`。
- 过时/失效：源文件变化会让原 VERIFIED 变成 UNVERIFIED，下一周期会自动追加 `UNVERIFIED` 学习行并让状态降为 PARTIAL，不删除旧记录。

## 4. 冻结与允许列表

- doc_change 允许：`.agents/skills/`、`AGENTS.md`、`docs/`、`skills_history/`、`reports/`。
- doc_change 冻结：`config/claims.json`、`config/records.json`、`config/campaign.json`、`config/source_manifest.json`、`scripts/`、`repo/`。
- 固定验收：`GOAL.md` 的 8 条最终成功标准、状态词表、`evidence_basis` 四类、ZIP 根目录布局、不外发、不提交。自动流程不能改这些。

## 5. 预算与恢复

- 默认总墙钟 72 小时（`config/campaign.json`）；`.state/deadline_epoch` 首次启动写入，进程/会话重启都不重置。
- 周期默认 1800 秒；`watchdog.py` 每 10 秒检查控制器 PID（/proc 状态，Z/X 视为死并回收），死亡则按 `.state/controller_args.json` 重启；`.state/STOP` 存在则退出。
- 控制器异常写入 `runs/errors.log`；`--once` 失败返回非零，`--loop` 继续下一周期。所有失败现场保留在 `evidence/` 与 `runs/`。
- 状态：`reports/STATUS.md`、`reports/reviews/LATEST.md`、`.state/campaign.json`、`runs/cycles.jsonl`、`reports/evolution_summary.md`。

## 6. 证据与哈希链的边界

共享文件系统上的哈希链和角色名不是安全隔离；它们提供可追溯性，不阻止有同等文件权限的进程重写整条记录。独立复核由 `periodic review` 与 `validate_skills` 完成，不能替代真实实验与人工审阅。
