# 自进化证据账本：事件、哈希链、门禁与回滚

`scripts/evolution_ledger.py` 用 SQLite 记录只追加事件并校验引用文件的内容哈希。它不会自行调用模型、运行实验或修改文件；控制器/`evolve.py` 负责实际运行并产出证据。

## 1. 已实现的保证

- 每个事件有唯一 `event_id`、`entity_id`（`i-` incident、`p-` proposal、`e-` evaluation、`r-` release、`d-` doc_change）、UTC 时间与 payload。
- 事件表仅追加；每条事件以 `prev_hash` 连接前一条，`verify` 重算整条链。
- `doc_change`：目标在允许列表内且不在冻结集；候选必须非空、与目标不同、且以目标全文为前缀（append-only）；至少一个证据文件；`validation.json` 的 `pass` 必须为 true；记录 target 前哈希与候选哈希。账本不执行文件写入，写回由 `evolve.py` 完成后核对哈希。
- `propose`：父版本必须等于当前 active release；记录变更文件（路径+字节哈希+大小）与 `changes_sha256`；至少一个证据或已存在 incident。
- `record-evaluation`：报告必须绑定 `proposal_id` 与 `changes_sha256`，报告文件本身入链。
- `promote`：重新核对证据哈希；correctness pass、review pass 且 `independent=true` 且 reviewer ≠ proposal author、benchmark `comparable=true`、baseline/candidate context 全等、context_files 哈希匹配、重复次数 ≥ `--min-repetitions`、方向合法、数值有限；要么 gain ≥ `--min-gain`（且无修复证据时 gain>0），要么 `failure_fix` 证据齐全（reproduced_before/passed_after、incident 存在）且回退 ≤ `--max-regression`；拒绝时追加 `promotion_rejected` 并返回码 3。
- `promote` 成功创建新 release 并切换 active；`rollback` 只能回到当前 release 的祖先；历史与失败证据不删除。
- 同一时刻只有一个 active release；SQLite 串行化写入。

## 2. 工作目录

```text
.state/evolution.sqlite3
artifacts/baseline/manifest.json
experiments/<exp>/change.patch
experiments/<exp>/skills/<skill>/SKILL.md
experiments/<exp>/validation.json
experiments/<exp>/context.json
```

证据路径相对项目根解析（evaluation 内相对路径相对报告目录解析）；文件完成后视为不可变证据，重跑写新目录/新事件，不覆盖旧文件。

## 3. CLI

```bash
# 初始化（首次；已有账本会拒绝）
python3 scripts/evolution_ledger.py init --db .state/evolution.sqlite3 \
  --baseline-manifest artifacts/baseline/manifest.json --release-id baseline --actor controller

# 记录错误/缺口（至少一个证据文件）
python3 scripts/evolution_ledger.py record-incident --db .state/evolution.sqlite3 \
  --kind gap --summary 'unverified claims: KZO-C06' --actor verifier --evidence evidence/claims.csv

# 提案（父=active release；--change 可多个；--evidence 或 --incident 至少一个）
python3 scripts/evolution_ledger.py propose --db .state/evolution.sqlite3 \
  --parent baseline --author solver-agent --summary '...' \
  --change experiments/cand-001/change.patch --evidence experiments/cand-001/baseline.json

# 评估（report 为 JSON，结构见第 4 节）
python3 scripts/evolution_ledger.py record-evaluation --db .state/evolution.sqlite3 \
  --proposal p-REPLACE --report experiments/cand-001/evaluation.json

# 晋升（通过门禁才切换 active；否则返回 3 并列 reasons）
python3 scripts/evolution_ledger.py promote --db .state/evolution.sqlite3 \
  --proposal p-REPLACE --evaluation e-REPLACE --actor controller --reason '...' \
  --min-gain 0.01 --max-regression 0.02 --min-repetitions 3

# 回滚（目标必须是 active 的祖先）
python3 scripts/evolution_ledger.py rollback --db .state/evolution.sqlite3 \
  --to baseline --actor controller --reason '...'

# 文档型变更（evolve.py 使用；仅允许追加、校验通过、证据齐全）
python3 scripts/evolution_ledger.py doc-change --db .state/evolution.sqlite3 \
  --target .agents/skills/kzo-portal-identity/SKILL.md \
  --candidate experiments/exp-x/skills/kzo-portal-identity/SKILL.md \
  --actor evolve.py --reason 'cycle 1 claim lessons: KZO-C01,...' \
  --evidence evidence/claims.json --evidence evidence/package_check.json \
  --validation experiments/exp-x/validation.json

# 查询/校验
python3 scripts/evolution_ledger.py status --db .state/evolution.sqlite3
python3 scripts/evolution_ledger.py verify --db .state/evolution.sqlite3
```

## 4. evaluation.json 接口

```json
{
  "proposal_id": "p-REPLACE",
  "changes_sha256": "REPLACE",
  "correctness": {"status": "not_run", "evidence": []},
  "review": {"status": "not_run", "reviewer": "", "independent": false, "evidence": []},
  "benchmark": {
    "comparable": false,
    "baseline_release": "baseline",
    "direction": "higher",
    "baseline_value": null,
    "candidate_value": null,
    "baseline_context": {
      "environment_sha256": "REPLACE", "workload_sha256": "REPLACE",
      "protocol_sha256": "REPLACE", "metric": "claims_verified_ratio",
      "unit": "ratio", "repetitions": 3
    },
    "candidate_context": {},
    "context_files": {
      "environment_sha256": "../../artifacts/context/environment.json",
      "workload_sha256": "../../artifacts/context/workload.json",
      "protocol_sha256": "../../artifacts/context/protocol.json"
    },
    "evidence": []
  }
}
```

- 方向 `higher`：`g=(candidate-baseline)/baseline`；`lower`：`g=(baseline-candidate)/baseline`。
- `baseline_context` 与 `candidate_context` 必须全等（含额外字段）；`context_files` 指向实际文件且 SHA-256 与 context 字段一致。
- 可选 `failure_fix`：`{"status":"demonstrated","reproduced_before":true,"passed_after":true,"incident_ids":["i-..."],"evidence":["..."]}`；仅此路径允许负收益但须 ≤ `--max-regression`。
- 本项目的 doc_change 路径不经过 benchmark 门禁（纯文档追加）；行为变更才用本接口。

## 5. 限制

账本校验的是声明与文件哈希，不会重算任意格式的日志统计；独立 reviewer 的“独立”是记录字段与角色约束，不是安全边界。实际实验与人工/独立审阅仍由控制器与复核流程承担。

## 6. 独立 oracle 与门禁演练

- `scripts/independent_oracle.py`：用 `html.parser` 收集文本、去空白后重算 `config/claims.json` 的 12 条断言（与 `w3_verify.py` 的 regex 去标签路径不同），结果写 `experiments/gate-*/independent_oracle.json`，作为独立 reviewer 证据。
- `scripts/gate_demo.py [--with-rollback]`：构造 `artifacts/context/{environment,workload,protocol}.json`、复现修复前 10/12 与修复后 12/12、跑 oracle、写 `evaluation.json`（含 failure_fix 绑定 incident `i-9b7650c028`），调用 `propose → record-evaluation → promote`，可选 `rollback → re-promote`。结果存 `experiments/gate-*/gate_result.json` 与 `reports/gate_last.json`。
- 已实测：promote accepted、rollback accepted、re-promote accepted；`evolution_ledger.py verify` 链完整。
