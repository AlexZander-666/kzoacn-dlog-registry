# 证据协议

## 原则

- fail-closed：claim 未命中 → UNVERIFIED，不改断言、不放宽匹配。
- 证据带时间与哈希：`checked_utc`、文件 SHA-256、HEAD。
- 失败与成功都保留：`evidence/` 与 `runs/` 现场不覆盖。

## 证据文件

| 文件 | 内容 |
|---|---|
| `evidence/source_manifest.json` | HEAD、tag→commit、16 文件 SHA-256 与基线比对结果 |
| `evidence/claims.json` | 31 条 claim 的 status、quote、observed_utc、missing |
| `evidence/claims.csv` | claim 机读表 |
| `evidence/lean_scan.json` | 去注释后的 sorry/admit/axiom 计数（按项目） |
| `evidence/lean_build.json` | 各 Lean 项目的构建与公理审计记录 |
| `evidence/package_check.json` | 源完整性与交付包校验汇总 |
| `evidence/run_cycle.log` | 每周期摘要 |

## 匹配规则

- claim 在 `source file` 上做“去空白子串”匹配（`re.sub(r"\s+", "", text)` 后 `in`）。
- 记录 `quote`（原始）与 `missing`（未命中原因）。
- 不改 `config/claims.json` 使其通过；改断言须走 `propose → record-evaluation → promote` 门禁并记新版本。
