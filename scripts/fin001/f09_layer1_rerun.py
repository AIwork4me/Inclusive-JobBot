"""FIN01.2 v1.8 F09L1 — Layer-1 re-execution with the ORACLE-ISOLATED runner.

Runs arms over the parsed W04 corpus using f08_isolated_runner (GT-stripped,
label-driven extraction) against the LIVE doclib service, plus arm E
(structured evidence-first + adaptive routing = D's scoped search with
adaptive query widening). Results are sealed BEFORE any scoring; the oracle
scores from AGENT_FIRST_ORACLE_LOCK.json afterwards (separate process).

Usage:
  f09_layer1_rerun.py --arms A B C D E [--limit 40]
  f09_layer1_rerun.py --score
Evidence: evidence/FIN001/FIN012_FULL/F09_LAYER1_ISOLATED/
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/fin001"))

import f08_isolated_runner as R  # noqa: E402

ROSTER_P = REPO / "datasets/FIN001/fin012/AGENT_FIRST_300_TASK_ROSTER.jsonl"
ORACLE_P = REPO / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json"
PARSE_INDEX_P = REPO / "evidence/FIN001/FIN012_FULL/F09_LAYER1_ISOLATED/PARSE_INDEX_FROM_DB.json"
OUT_DIR_DEFAULT = REPO / "evidence/FIN001/FIN012_FULL/F09_LAYER1_ISOLATED"
RESULTS_P = OUT_DIR_DEFAULT / "AGENT_FIRST_ABCD_E_RESULTS.jsonl"


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def arm_e(client, task, index, tok):
    """E: structured evidence-first + adaptive routing.

    Deterministic escalation ladder (no SLM): scoped search -> if zero hits,
    adapt query (drop the numeric qualifier / try the doc-id key) -> bounded
    locator read -> full-document recovery only when the ladder exhausts.
    Records which route satisfied each field."""
    m = R.Meter(tok)
    task_docs = {d["doc_id"]: index[d["doc_id"]]["short_id"]
                 for d in task["source_docs"]}
    shortset = set(task_docs.values())
    collected, routes = {}, {}

    def scoped(q, limit):
        m.search += 1
        m.tool_calls += 1
        hits = client.search(q, limit=limit)
        out = []
        for h in (getattr(hits, "results", None) or []):
            hd = None
            for attr in ("short_id", "doc_id", "source", "path"):
                v = getattr(h, attr, None) or (h.get(attr) if isinstance(h, dict) else None)
                if v:
                    hd = str(v)
                    break
            if hd is None or hd in shortset:
                out.append(h)
        return out

    def read_extract(sid, field, max_reads=4):
        acc, after, reads = "", None, 0
        while reads < max_reads:
            m.read += 1
            m.tool_calls += 1
            rc = client.read_content(f"doc:{sid}", limit=2000, after=after)
            reads += 1
            acc += str(getattr(rc, "content", "") or "")
            if R.extract_field(field, acc) is not None:
                return acc
            nr = getattr(rc, "next_request", None)
            after = getattr(nr, "after", None) if nr else None
            if not after:
                break
        return acc

    for e in task["required_evidence"]:
        f = e["field"]
        q = R.query_for(f)
        got, route = None, None
        for limit, rname in ((3, "search_top3"), (8, "search_widen"), (20, "search_deep")):
            for h in scoped(q, limit):
                sid = getattr(h, "short_id", "") or ""
                if not sid:
                    continue
                txt = read_extract(sid, f)
                m.add(txt)
                v = R.extract_field(f, txt)
                if v is not None:
                    got, route = v, rname
                    break
            if got is not None:
                break
        if got is None:
            # adaptive: strip to the bare field id (e.g. BF01-0100 -> row key)
            alt = q.split()[0]
            if alt != q:
                for h in scoped(alt, 8):
                    sid = getattr(h, "short_id", "") or ""
                    if not sid:
                        continue
                    txt = read_extract(sid, f)
                    m.add(txt)
                    v = R.extract_field(f, txt)
                    if v is not None:
                        got, route = v, "adaptive_alt_query"
                        break
        if got is None:
            for doc_id, sid in task_docs.items():
                m.recover += 1
                m.tool_calls += 1
                full = client.get_doc_content(sid, tier="basic", limit=1_000_000)
                txt = str(getattr(full, "content", "") or "")
                m.add(txt)
                v = R.extract_field(f, txt)
                if v is not None:
                    got, route = v, "full_document_recovery"
                    break
        collected[f] = {"value": got, "found": got is not None}
        routes[f] = route

    conflict = None
    if task.get("family") in ("F5_reconcile", "F6_adversarial"):
        vals = [c["value"] for c in collected.values() if c["value"]]
        if len(vals) >= 2:
            decs = [R.to_dec(v) for v in vals]
            if all(d is not None for d in decs):
                conflict = not all(d == decs[0] for d in decs[1:])
            else:
                conflict = len(set(R.norm(v) for v in vals)) > 1
    if all(c["value"] is not None for c in collected.values()):
        action, abst = "ANSWER", None
    elif not any(c["value"] is not None for c in collected.values()):
        action, abst = "ABSTAIN", "NO_EVIDENCE_EXTRACTED"
    else:
        action, abst = "ABSTAIN", "PARTIAL_EVIDENCE"

    ev = [{"field": f, "found": c["found"], "value": c["value"]}
          for f, c in collected.items()]
    return {"evidence": ev, "meter": m,
            "action": {"action": action, "conflict": conflict,
                       "abstained": abst is not None, "abstain_class": abst},
            "routes": routes}


R.ARMS["E"] = arm_e


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", nargs="*", default=list("ABCDE"))
    ap.add_argument("--limit", type=int, default=0, help="cap tasks (0=all parsed)")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--out-dir", default=None,
                    help="alternate evidence dir (AS03 re-runs MUST NOT "
                         "overwrite the sealed F09 artifacts)")
    args = ap.parse_args()
    global OUT_DIR, RESULTS_P
    if args.out_dir:
        OUT_DIR = pathlib.Path(args.out_dir)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        RESULTS_P = OUT_DIR / "AGENT_FIRST_ABCD_E_RESULTS.jsonl"
    else:
        OUT_DIR = OUT_DIR_DEFAULT
        RESULTS_P = OUT_DIR / "AGENT_FIRST_ABCD_E_RESULTS.jsonl"
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.score:
        # oracle scores AFTER sealing (separate concern; reads canonical answers)
        rows = [json.loads(x) for x in RESULTS_P.read_text(encoding="utf-8").splitlines() if x.strip()]
        oracle = json.loads(ORACLE_P.read_text(encoding="utf-8"))
        canon = {c["task_id"]: c for c in oracle["canonical_answers"]}
        out = []
        for r in rows:
            if r.get("status") != "done" or "evidence" not in r:
                out.append(r)
                continue
            t = canon.get(r["task_id"], {})
            correct = None
            got_vals = {e["field"]: e.get("value") for e in r["evidence"]}
            exp_vals = t.get("answers", {})
            if exp_vals:
                pairs = [(f, v) for f, v in exp_vals.items() if v is not None]
                if pairs:
                    correct = all(
                        got_vals.get(f) is not None and R.norm(got_vals.get(f)) == R.norm(v)
                        for f, v in pairs)
            out.append({**r, "oracle_correct": correct})
        (OUT_DIR / "SCORED.jsonl").write_text(
            "\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n", encoding="utf-8")
        # arm-level summary
        summary = {}
        for arm in "ABCDE":
            rs = [x for x in out if x.get("arm") == arm and x.get("oracle_correct") is not None]
            if not rs:
                continue
            summary[arm] = {
                "n": len(rs),
                "correct_rate": round(sum(1 for x in rs if x["oracle_correct"]) / len(rs), 4),
                "mean_input_tokens": round(sum(x["meter"]["input_tokens"] for x in rs) / len(rs), 1),
                "mean_tool_calls": round(sum(x["meter"]["tool_calls"] for x in rs) / len(rs), 2),
                "mean_reads": round(sum(x["meter"]["read"] for x in rs) / len(rs), 2),
            }
        (OUT_DIR / "LAYER1_SCORE.json").write_text(
            json.dumps({"generated_utc": utc(), "arms": summary,
                        "note": "GT-stripped runner; oracle applied post-seal (F08 isolation)"},
                       indent=1, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(summary, indent=1))
        return 0

    # ---- execution ----
    R.install_oracle_guard(ORACLE_P)
    index_raw = json.loads(PARSE_INDEX_P.read_text(encoding="utf-8"))
    index_raw = index_raw.get("index", index_raw)   # DB-built files nest under "index"
    index = {k: v for k, v in index_raw.items()
             if isinstance(v, dict) and v.get("short_id")}
    tasks_all = R.load_roster(ROSTER_P)
    tasks = [t for t in tasks_all
             if all(d["doc_id"] in index for d in t["source_docs"])]
    if args.limit:
        tasks = tasks[:args.limit]
    print(f"parsed-doc-complete tasks: {len(tasks)}/{len(tasks_all)}", flush=True)

    import os
    os.environ.setdefault("MINERU_HOME", str(REPO / ".runtime/mineru/home"))
    from mineru.doclib import DoclibClient
    client = DoclibClient()
    tok = R.Tok()
    done_keys = set()
    if RESULTS_P.exists():
        done_keys = {(json.loads(x)["task_id"], json.loads(x)["arm"])
                     for x in RESULTS_P.read_text(encoding="utf-8").splitlines() if x.strip()}
    with RESULTS_P.open("a", encoding="utf-8") as out:
        for arm in args.arms:
            fn = R.ARMS[arm]
            for t in tasks:
                if (t["task_id"], arm) in done_keys:
                    continue
                try:
                    r = fn(client, t, index, tok)
                    rec = {"task_id": t["task_id"], "arm": arm,
                           "status": "done",
                           "evidence": r["evidence"], "action": r["action"],
                           "meter": {"input_tokens": r["meter"].input_tokens,
                                     "search": r["meter"].search,
                                     "read": r["meter"].read,
                                     "recover": r["meter"].recover,
                                     "tool_calls": r["meter"].tool_calls},
                           "generated_utc": utc()}
                except Exception as ex:  # noqa: BLE001
                    rec = {"task_id": t["task_id"], "arm": arm, "status": "error",
                           "error": repr(ex)[:200]}
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                out.flush()
    print("done; score with --score")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
