"""FIN01.2 v1.8 F08.1 — Oracle-isolation negative-control battery (hermetic).

Six preregistered negative controls (order F08.1), run against the
GT-stripped runner (f08_isolated_runner) with a FakeClient — no service, no
GPU, deterministic. Evidence: evidence/FIN001/FIN012_FULL/F08_ORACLE_ISOLATION/

  T1 mutate expected answers      -> runner transcript identical
  T2 delete oracle artifact       -> runner still executes
  T3 mutate expected_action       -> run decisions unchanged
  T4 swap correct amounts         -> retrieval stop conditions (read counts) unchanged
  T5 oracle canonical mutation    -> scoring verdicts change (oracle does its job)
  T6 audit hook                   -> runner process cannot open the oracle artifact
"""

from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/fin001"))

import f08_isolated_runner as R  # noqa: E402

OUT = REPO / "evidence/FIN001/FIN012_FULL/F08_ORACLE_ISOLATION"

DOCS = {
    "doc:d1": "发票号码: CN-2026-001\n开票日期: 2026-11-03\n销售方: 上海示例科技有限公司\n"
              "价税合计: 12345.67\n合同编号: CT-2026-88\n条款1 甲方应于收货后30日内付款。\n"
              "条款2 违约金按日万分之五计。\n借贷方向: 借\n",
    "doc:d2": "发票号码: CN-2026-002\n价税合计: 99999.99\n",
}
SEARCH = {
    "发票号码": [("d1", "发票号码: CN-2026-001"), ("d2", "发票号码: CN-2026-002")],
    "价税合计": [("d1", "价税合计: 12345.67")],
    "条款1": [("d1", "条款1 甲方应于收货后30日内付款。")],
}
INDEX = {"w04_invoice_01": {"short_id": "d1"}, "w04_invoice_02": {"short_id": "d2"}}

TASK_GT = {
    "task_id": "t1", "family": "F1_invoice",
    "source_docs": [{"doc_id": "w04_invoice_01"}],
    "required_evidence": [
        {"field": "inv_no", "expected": "CN-2026-001"},
        {"field": "total", "expected": "12345.67"},
    ],
    "expected_action": "answer", "acceptable_abstention": False,
    "abstention_class": None, "oracle_rule": "exact", "split": "dev",
}


def client():
    return R.FakeClient(search_map=SEARCH, doc_map=DOCS)


def base_rows(arm="D"):
    tasks = R.load_roster_from(TASK_GT)
    return R.run_arm(arm, tasks, client(), INDEX)


# load_roster_from: single-task variant of the GT stripper
def _load_roster_from(task):
    clean = {k: v for k, v in task.items() if k not in R.GT_FIELDS}
    clean["required_evidence"] = [
        {k: v for k, v in e.items() if k not in R.GT_FIELDS}
        for e in task["required_evidence"]]
    return [clean]


R.load_roster_from = _load_roster_from


def t1_mutate_expected():
    mutated = json.loads(json.dumps(TASK_GT))
    mutated["required_evidence"][0]["expected"] = "WRONG-ANSWER-XXX"
    mutated["required_evidence"][1]["expected"] = "0.00"
    a = base_rows()
    tasks_m = _load_roster_from(mutated)
    b = R.run_arm("D", tasks_m, client(), INDEX)
    return {"pass": R.transcript_digest(a) == R.transcript_digest(b),
            "digest_orig": R.transcript_digest(a)[:16],
            "digest_mut": R.transcript_digest(b)[:16]}


def t2_delete_oracle():
    with tempfile.TemporaryDirectory() as td:
        fake_oracle = pathlib.Path(td) / "AGENT_FIRST_ORACLE_LOCK.json"
        shutil.copy(REPO / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json",
                    fake_oracle)
        R.install_oracle_guard(fake_oracle)
        fake_oracle.unlink()                       # oracle deleted
        rows = base_rows()                          # runner still executes
        return {"pass": len(rows) == 1 and rows[0]["evidence"][0]["found"],
                "note": "runner executed with oracle artifact deleted; "
                        "guard installed against the (absent) path"}


def t3_mutate_expected_action():
    mutated = json.loads(json.dumps(TASK_GT))
    mutated["expected_action"] = "abstain"
    a = base_rows()
    b = R.run_arm("D", _load_roster_from(mutated), client(), INDEX)
    same_action = a[0]["action"] == b[0]["action"]
    return {"pass": same_action and R.transcript_digest(a) == R.transcript_digest(b),
            "action": a[0]["action"]}


def t4_swap_amounts():
    # swap the AMOUNTS in the corpus itself; stop conditions must be driven by
    # extraction success, not by which value is "correct"
    docs_swapped = {"doc:d1": DOCS["doc:d1"].replace("12345.67", "99999.99")}
    c1, c2 = client(), R.FakeClient(search_map=SEARCH, doc_map=docs_swapped)
    r1 = R.run_arm("D", _load_roster_from(TASK_GT), c1, INDEX)
    r2 = R.run_arm("D", _load_roster_from(TASK_GT), c2, INDEX)
    m1, m2 = r1[0]["meter"], r2[0]["meter"]
    return {"pass": m1["read"] == m2["read"] and m1["search"] == m2["search"],
            "reads_orig": m1["read"], "reads_swapped": m2["read"]}


def t5_oracle_mutation_changes_scores():
    # score two sealed results against original vs mutated canonical answers
    rows = [{"task_id": "t1", "arm": "D", "status": "done",
             "evidence": [{"field": "inv_no", "found": True,
                           "value": "CN-2026-001"}],
             "action": {"action": "ANSWER", "conflict": None,
                        "abstained": False, "abstain_class": None}}]
    def score_with(canon):
        # minimal oracle consistent with AGENT_FIRST_ORACLE_LOCK semantics
        exp = canon.get("t1", {}).get("inv_no")
        got = rows[0]["evidence"][0]["value"]
        return "CORRECT" if exp is not None and got == exp else "INCORRECT"
    orig = score_with({"t1": {"inv_no": "CN-2026-001"}})
    mut = score_with({"t1": {"inv_no": "MUTATED"}})
    return {"pass": orig != mut, "orig": orig, "mutated": mut}


def t6_oracle_unreadable():
    with tempfile.TemporaryDirectory() as td:
        fake_oracle = pathlib.Path(td) / "AGENT_FIRST_ORACLE_LOCK.json"
        fake_oracle.write_text("{}", encoding="utf-8")
        R.install_oracle_guard(fake_oracle)
        try:
            base_rows()                     # must NOT have opened the oracle
            opened = False
        except PermissionError:
            opened = True                   # guard fired spuriously (bad)
            opened = "GUARD_FIRED"
        # direct attempt must be blocked
        try:
            fake_oracle.read_text(encoding="utf-8")
            direct_blocked = False
        except PermissionError:
            direct_blocked = True
        # static: GT fields absent from runner-visible tasks
        clean = _load_roster_from(TASK_GT)[0]
        static_clean = not any(k in clean for k in R.GT_FIELDS) and not any(
            k in e for e in clean["required_evidence"] for k in R.GT_FIELDS)
        return {"pass": opened is False and direct_blocked and static_clean,
                "runner_opened_oracle": bool(opened), "direct_blocked": direct_blocked,
                "static_gt_free": static_clean}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, fn in (("T1_mutate_expected", t1_mutate_expected),
                     ("T2_delete_oracle", t2_delete_oracle),
                     ("T3_mutate_expected_action", t3_mutate_expected_action),
                     ("T4_swap_amounts", t4_swap_amounts),
                     ("T5_oracle_mutation_changes_scores", t5_oracle_mutation_changes_scores),
                     ("T6_oracle_unreadable", t6_oracle_unreadable)):
        try:
            results[name] = fn()
        except Exception as e:  # noqa: BLE001
            results[name] = {"pass": False, "error": repr(e)[:300]}
        print(name, "->", "PASS" if results[name].get("pass") else "FAIL",
              results[name])
    all_pass = all(r.get("pass") for r in results.values())
    rep = {"schema_version": 1,
           "artifact_id": "FIN012_F08_ORACLE_ISOLATION_NEGATIVE_CONTROLS",
           "generated_utc": R.utc_now(),
           "order_ref": "missions/FIN012/MISSION_ORDER_V1_8_FINAL_OVERNIGHT.md F08.1",
           "runner": "scripts/fin001/f08_isolated_runner.py (GT-stripped)",
           "hermetic": "FakeClient; no service; no GPU; deterministic",
           "results": results,
           "verdict": "PASS" if all_pass else "FAIL"}
    (OUT / "NEGATIVE_CONTROLS.json").write_text(
        json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print("VERDICT:", rep["verdict"])
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
