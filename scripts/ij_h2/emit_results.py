"""Emit E01 result tables for all completed model blocks.

Sources (evidence files only, nothing hand-written):
  evidence/IJH2/runs/e01_<M>/arm_summary.json   (A0 rows, A1 rep rows)
  evidence/IJH2/runs/e01_<M>/adapter_a2/private_verdicts/*__agg1.json
    (A2 final verdicts; chosen label is trivially agg1 at k=1)
Selection fallback (preregistered): NO_CHOICE -> rep1 verdict (deterministic),
disclosed in the table.
"""

from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUNS = ROOT / "evidence" / "IJH2" / "runs"
REPORT = ROOT / "reports" / "IJH2_360_FINAL_REPORT_ZH.md"
OK = {"CORRECT", "CLARIFY_OK", "REFUSE_OK"}
MODELS = {"S1": "MiniCPM5-2B", "S3": "Qwen3.5-2B", "S2": "LFM3-1.7B"}


def a0_rows(model):
    d = json.loads((RUNS / f"e01_{model}" / "arm_summary.json").read_text(encoding="utf-8"))
    return [r for r in d.get("arms", {}).get("A0", []) if isinstance(r, dict)]


def a1_rows(model):
    d = json.loads((RUNS / f"e01_{model}" / "arm_summary.json").read_text(encoding="utf-8"))
    rows = [r for r in d.get("arms", {}).get("A1", []) if isinstance(r, dict)]
    reps = {}
    for r in rows:
        if r.get("repeat") in ("rep1", "rep2", "rep3", "rep4"):
            reps.setdefault(r["task_id"], []).append(r.get("verdict"))
    out = {}
    for r in rows:
        if r.get("repeat") == "selected":
            v = r.get("verdict")
            if v == "NO_CHOICE":
                v = (reps.get(r.get("task_id")) or ["NO_REPS"])[0]
                v = f"{v}*"
            out[r.get("task_id")] = v
    return out


def a2_rows(model):
    pv = RUNS / f"e01_{model}" / "adapter_a2" / "private_verdicts"
    if not pv.is_dir():
        return {}
    out = {}
    for f in sorted(pv.glob("*__agg1.json")):
        task = f.name.split("__")[1].replace(".json", "")
        d = json.loads(f.read_text(encoding="utf-8"))
        out[task] = d.get("verdict")
    return out


def dist(vs):
    return dict(Counter(vs))


def main() -> int:
    blocks = []
    paired = []
    for model, name in MODELS.items():
        try:
            a0 = a0_rows(model)
        except FileNotFoundError:
            continue
        a0v = {r.get("task_id"): r.get("verdict") for r in a0}
        a1 = a1_rows(model)
        a2 = a2_rows(model)
        common = sorted((set(a0v) & set(a1) & set(a2)) if (a1 and a2) else set(a0v))
        def rate(vs, tasks):
            sub = [vs[t] for t in tasks if vs.get(t) is not None]
            ok = sum(1 for v in sub if v.rstrip("*") in OK)
            return ok, len(sub), dist(sub)
        l0 = [f"### {name} ({model})"]
        header = "| 臂 | n | 正确 | 分布 |"
        l0.append(header)
        l0.append("|---|---|---|---|")
        a2_disp = "A2(Harness²k=1, improver-role INOPERABLE)" if model == "S1" else "A2(部分残留, 已终止运行的回退数据, 非有效A2测量)" if model == "S3" else "A2(NOT_RUN, cited S1 attempt archive)"
        for arm, vs in (("A0", a0v), ("A1(盲选,NO_CHOICE→rep1*)", a1), (a2_disp, a2)):
            if not vs:
                l0.append(f"| {arm} | 0 | — | NOT_RUN/未完成 |")
                continue
            ok, n, dd = rate(vs, list(vs))
            l0.append(f"| {arm} | {n} | {ok}/{n} | {json.dumps(dd, ensure_ascii=False)} |")
        if a1 and a2:
            w = sum(1 for t in common if a2.get(t, "").rstrip("*") in OK and a1.get(t, "").rstrip("*") not in OK)
            lo = sum(1 for t in common if a1.get(t, "").rstrip("*") in OK and a2.get(t, "").rstrip("*") not in OK)
            paired.append(f"- {name}: 配对 A2 vs A1（{len(common)} 任务）——A2 胜 {w} / A1 胜 {lo}")
        blocks.append("\n".join(l0))
    table = "\n\n".join(blocks)
    if paired:
        table += "\n\n配对（任务级，相同任务集）：\n" + "\n".join(paired)
    table += "\n\n\\* 选择器（2B）未产出 ```choice 时按预注册回退取 rep1 判定；回退事实如实披露。"
    rep = REPORT.read_text(encoding="utf-8")
    marker = "<!-- E01_RESULTS_TABLE -->"
    if marker in rep:
        rep = rep.replace(marker, table)
        REPORT.write_text(rep, encoding="utf-8")
        print("report updated")
    print(table[:1500])
    out = RUNS / "e01_S1" / "results_table.md"
    out.write_text(table, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
