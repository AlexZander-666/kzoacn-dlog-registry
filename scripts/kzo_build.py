#!/usr/bin/env python3
"""Build deliverables for KZOACN-DLOG-REGISTRY.

Outputs to output/:
  KZO_records.csv, KZO_STATUS.csv, KZO_REPORT.md, KZO_ORIGINAL_RESULT.md,
  KZO_RESULT.zip, KZO_RESULT.zip.sha256  (result files at ZIP root).
"""
from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path

from kzo_common import ROOT, load_json, save_json, sha256_file, utcnow

ZIP_ROOT_FILES = ["KZO_records.csv", "KZO_STATUS.csv", "KZO_REPORT.md", "KZO_ORIGINAL_RESULT.md"]


def _lean_build_summary(root: Path):
    p = root / "evidence/lean_build.json"
    if not p.exists():
        return {"present": False, "projects": {}, "ok_projects": []}
    d = load_json(p)
    projects = d.get("projects", {})
    ok_projects = [k for k, v in projects.items() if v.get("ok")]
    return {"present": True, "projects": projects, "ok_projects": ok_projects}


def build_records_csv(root: Path, claims_by_id: dict):
    rec = load_json(root / "config/records.json")["records"]
    rows = []
    for r in rec:
        cids = r.get("claim_ids", [])
        verified = sum(1 for c in cids if claims_by_id.get(c, {}).get("status") == "VERIFIED")
        rows.append(
            {
                "record_id": r["id"],
                "family": r["family"],
                "title": r["title"],
                "release_tag": r["release_tag"],
                "claimed_bound": r["claimed_bound"],
                "lean_project": r["lean_project"],
                "lean_scope": r["lean_scope"],
                "claims_verified": f"{verified}/{len(cids)}",
                "unknowns": " | ".join(r.get("unknowns", [])),
            }
        )
    out = root / "output/KZO_records.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


def compute_state(claims, scan, source_ok, lb) -> tuple[str, list[str]]:
    reasons = []
    if not source_ok:
        reasons.append("source_manifest_mismatch")
    if claims["verified"] != claims["total"]:
        reasons.append(f"claims_unverified:{claims['total'] - claims['verified']}")
    if not scan.get("clean"):
        reasons.append("lean_scan_not_clean")
    if not lb.get("ok_projects"):
        reasons.append("no_lean_build_evidence")
    if len(lb.get("ok_projects", [])) < 3:
        reasons.append(f"lean_build_ok_projects:{len(lb.get('ok_projects', []))}/3")
    core_ok = source_ok and claims["verified"] == claims["total"] and scan.get("clean")
    state = "DONE" if core_ok and len(lb.get("ok_projects", [])) >= 3 else ("PARTIAL" if core_ok or claims["verified"] else "BLOCKED")
    return state, reasons


def build_status_csv(root: Path, state: str, claims, scan, src, lb):
    out = root / "output/KZO_STATUS.csv"
    row = {
        "window": "KZO",
        "state": state,
        "evidence_basis": "静态复核(SHA-256/源码扫描)+实际执行(脚本/Lean 构建)",
        "claims_verified": claims["verified"],
        "claims_total": claims["total"],
        "lean_scan_clean": scan.get("clean"),
        "source_ok": src.get("ok"),
        "lean_build_ok_projects": ";".join(lb.get("ok_projects", [])),
        "updated_utc": utcnow(),
    }
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row.keys()))
        w.writeheader()
        w.writerow(row)
    return row


def write_report(root: Path, state: str, claims, scan, src, lb, rollout):
    recs = load_json(root / "config/records.json")["records"]
    lines = [
        "# KZOACN-DLOG-REGISTRY — 报告",
        "",
        f"- 生成时间 (UTC): {utcnow()}",
        f"- 状态: {state}",
        f"- 源完整性: {'OK' if src.get('ok') else 'MISMATCH: ' + ','.join(src.get('mismatches', []))}",
        f"- claims: {claims['verified']}/{claims['total']} VERIFIED",
        f"- Lean 卫生扫描: clean={scan.get('clean')} totals={json.dumps(scan.get('totals', {}), ensure_ascii=False)}",
        f"- Lean 构建: ok_projects={lb.get('ok_projects', [])}",
        "",
        "## 问题",
        "",
        "独立核验 kzoacn/math 的三项离散对数突破：克隆与源完整性、论文/README 声明的断言化核验、Lean 4 源码卫生与公理审计、以及 README 与 HEAD 合入内容的一致性问题。",
        "",
        "## 方法",
        "",
        "1. `git clone kzoacn/math` 并冻结 HEAD/tag/16 文件 SHA-256（`config/source_manifest.json`）。",
        "2. 31 条 claim 去空白子串匹配（fail-closed），落盘 `evidence/claims.json`。",
        "3. 去注释统计 `sorry`/`admit`/`axiom`/`native_decide`（`evidence/lean_scan.json`）。",
        "4. `lake exe cache get` + `lake build` 干净重建，公理审计（`evidence/lean_build.json`）。",
        "",
        "## 结果",
        "",
        "| 记录 | 家族 | tag | 声明复杂度 | Lean 项目 | claims |",
        "|---|---|---|---|---|---|",
    ]
    cbi = {c["claim_id"]: c for c in claims["claims"]}
    for r in recs:
        cids = r.get("claim_ids", [])
        v = sum(1 for c in cids if cbi.get(c, {}).get("status") == "VERIFIED")
        lines.append(f"| {r['id']} | {r['family']} | {r['release_tag']} | {r['claimed_bound']} | {r['lean_project']} | {v}/{len(cids)} |")
    lines += [
        "",
        "## 局限",
        "",
        "- Lean 构建/内核审计只覆盖 Lean 内核层面的类型与依赖；不代表对非形式化论文陈述语义的独立证明。",
        "- claim 匹配是子串匹配，只能确认存在性陈述，不判断数学正确性。",
        "- 未修改的 Mathlib 依赖按假定处理。",
        "",
        "## 首个缺口",
        "",
        "- 见 `reports/GAP_ANALYSIS.md`；README 的 “√12 bound awaits full formal verification” 与 HEAD 合入 PR #7 `Sqrt12/Theorem12.lean` 之间的不一致是首个待核缺口。",
        "",
        "## 自进化",
        "",
        f"- doc_changes={rollout.get('doc_changes') if rollout else None}; skills={rollout.get('skills_summary') if rollout else None}",
        "",
    ]
    (root / "output/KZO_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def write_original_result(root: Path):
    p = root / "experiments/KZO-ORIG-001/README.md"
    alt = root / "output/KZO_ORIGINAL_RESULT.md"
    if p.exists():
        alt.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        alt.write_text(
            "# KZO 原创结果\n\n尚未产出。目标：至少一条原创 Lean 4 定理，完整编译、无 sorry、只依赖标准公理。\n",
            encoding="utf-8",
        )


def build_all(root=ROOT, rollout=None):
    root = Path(root).resolve()
    (root / "output").mkdir(exist_ok=True)
    claims = load_json(root / "evidence/claims.json")
    scan = load_json(root / "evidence/lean_scan.json")
    src = load_json(root / "evidence/source_manifest.json")
    lb = _lean_build_summary(root)
    cbi = {c["claim_id"]: c for c in claims["claims"]}
    build_records_csv(root, cbi)
    state, reasons = compute_state(claims, scan, src.get("ok"), lb)
    status_row = build_status_csv(root, state, claims, scan, src, lb)
    write_report(root, state, claims, scan, src, lb, rollout)
    write_original_result(root)
    zip_path = root / "output/KZO_RESULT.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in ZIP_ROOT_FILES:
            zf.write(root / "output" / name, arcname=name)
    digest = sha256_file(zip_path)
    (root / "output/KZO_RESULT.zip.sha256").write_text(f"{digest}  output/KZO_RESULT.zip\n", encoding="utf-8")
    return {
        "state": state,
        "reasons": reasons,
        "status_row": status_row,
        "zip": {"path": "output/KZO_RESULT.zip", "sha256": digest},
    }


if __name__ == "__main__":
    import json as _json

    print(_json.dumps(build_all(), ensure_ascii=False, default=str)[:2000])
