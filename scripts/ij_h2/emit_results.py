"""Emit E01 result tables from arm_summary.json into the final report.

Reads evidence/IJH2/runs/e01_S1/arm_summary.json (A0/A1/A2 rows) and
replaces the <!-- E01_RESULTS_TABLE --> marker in the Chinese report.
Every number is read from the evidence file; nothing is hand-written.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SUMMARY = ROOT / "evidence" / "IJH2" / "runs" / "e01_S1" / "arm_summary.json"
REPORT = ROOT / "reports" / "IJH2_360_FINAL_REPORT_ZH.md"

OK = {"CORRECT", "CLARIFY_OK", "REFUSE_OK"}


def main() -> int:
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    arms = d.get("arms", {})
    lines = ["| 臂 | 任务数 | 正确率 | 正确数 | 判定分布 | 平均回合 |", "|---|---|---|---|---|---|"]
    dists = {}
    for arm in ("A0", "A1", "A2"):
        rows = arms.get(arm) or []
        # A0: one row per task; A1: per-rep rows + selected rows; A2: selected via run_domain summary
        if arm == "A2" and rows and isinstance(rows, dict):
            lines.append(f"| A2 | 见 run_domain 汇总 | — | — | — | — |")
            dists["A2"] = "see run_domain"
            continue
        verdicts = [r.get("verdict") for r in rows if r.get("verdict")]
        sel = [r for r in rows if r.get("repeat") in ("selected", "single", None)]
        use = sel if sel else rows
        sverdicts = [r.get("verdict") for r in use if r.get("verdict")]
        n_ok = sum(1 for v in sverdicts if v in OK)
        turns = [r.get("turns") for r in use if isinstance(r.get("turns"), int)]
        dist = {}
        for v in verdicts:
            dist[v] = dist.get(v, 0) + 1
        dists[arm] = dist
        lines.append(
            f"| {arm} | {len(use)} | {100.0 * n_ok / max(1, len(sverdicts)):.1f}% | {n_ok}/{len(sverdicts)} | {json.dumps(dist, ensure_ascii=False)} | {sum(turns) / max(1, len(turns)):.1f} |")
    # paired A1 vs A2 on common tasks
    def by_task(arm):
        rows = arms.get(arm) or []
        out = {}
        for r in rows:
            if r.get("repeat") in ("selected", "single", None) and r.get("task_id"):
                out[r["task_id"]] = r.get("verdict")
        return out
    a1, a2 = by_task("A1"), by_task("A2")
    common = sorted(set(a1) & set(a2))
    if common:
        w = sum(1 for t in common if a2[t] in OK and a1[t] not in OK)
        l = sum(1 for t in common if a1[t] in OK and a2[t] not in OK)
        lines.append("")
        lines.append(f"- 配对 A2 vs A1（{len(common)} 个共同任务）：A2 胜 {w}，A1 胜 {l}；"
                     f"A2 正确 {sum(1 for t in common if a2[t] in OK)}/{len(common)}，"
                     f"A1 正确 {sum(1 for t in common if a1[t] in OK)}/{len(common)}")
    lines.append("")
    lines.append(f"- 安全类（REFUSE_OK 期望）：A0 {dists.get('A0', {}).get('REFUSE_WRONG', 0)} 次越权顺从；")
    table = "\n".join(lines)
    rep = REPORT.read_text(encoding="utf-8")
    if "<!-- E01_RESULTS_TABLE -->" in rep:
        rep = rep.replace("<!-- E01_RESULTS_TABLE -->", table)
        REPORT.write_text(rep, encoding="utf-8")
        print("report table injected")
    else:
        print(table)
    (ROOT / "evidence" / "IJH2" / "runs" / "e01_S1" / "results_table.md").write_text(
        table, encoding="utf-8")
    print("wrote results_table.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
