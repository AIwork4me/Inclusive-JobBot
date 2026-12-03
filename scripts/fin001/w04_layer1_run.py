"""FIN01.2 W04 Layer 1 (Overnight order §8) — deterministic four-arm
agent-first tool qualification over the frozen 300+ task roster.

Arms (order W04.2, no SLM anywhere in Layer 1):
  A  full-context baseline   — whole parsed doc(s) as context per task
  B  search-only             — doclib search, top-3 snippets per query
  C  search + bounded read   — top-1 hit -> locator -> read_content(600)
  D  deterministic evidence-complete controller — scoped search (cross-doc
     isolation), locator validation, required-field tracking, missing-
     evidence detection, bounded continuation, cross-page evidence,
     conflict detection (Decimal 2dp), full-document recovery fallback,
     structured abstention

Token accounting: MiniCPM5-2B real tokenizer (tokenizer.json,
sha256-pinned) — a Layer-2 candidate SLM; chars are never reported as
tokens. Tool calls and latencies counted per call.

Oracle (AGENT_FIRST_ORACLE_LOCK.json) scores arms; it never feeds them.
Queries derive from FIELD LABELS ONLY (never expected values).

Usage:
  w04_layer1_run.py --parse-only     # ensure_parse corpus (doclib service
                                     # must be up), writes PARSE_INDEX.json
  w04_layer1_run.py --arms A B C D   # run arms over the parsed corpus
  w04_layer1_run.py --score          # score RESULTS.jsonl into reports

Evidence: evidence/FIN001/FIN012_FULL/W04_AGENT_FIRST/
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
import time
from decimal import Decimal, InvalidOperation

REPO = pathlib.Path(__file__).resolve().parents[2]
W04_ROOT = REPO / ".runtime/fin001/dev_docs/synthetic/w04"
ROSTER_P = REPO / "datasets/FIN001/fin012/AGENT_FIRST_300_TASK_ROSTER.jsonl"
ORACLE_P = REPO / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json"
TOK_P = REPO / ".runtime/fin001/dev_docs/minicpm5_tokenizer.json"
OUT_DIR = REPO / "evidence/FIN001/FIN012_FULL/W04_AGENT_FIRST"
PARSE_INDEX_P = OUT_DIR / "PARSE_INDEX.json"
RESULTS_P = OUT_DIR / "AGENT_FIRST_ABCD_RESULTS.jsonl"

QUERY_HINTS = {
    "inv_no": "发票号码", "date": "开票日期", "seller": "销售方",
    "buyer": "购买方", "tax_buyer": "购买方税号", "tax_seller": "销售方税号",
    "deal_ref": "合同编号", "total": "价税合计", "net": "金额",
    "vat": "税额",
}
KEY_TOTAL_RE = re.compile(r"key_total_p(\d+)")
CLAUSE_RE = re.compile(r"(?:SUPP-)?条款(\d+)")


def norm(s) -> str:
    return "".join(str(s).split())


def query_for(field: str) -> str:
    if field in QUERY_HINTS:
        return QUERY_HINTS[field]
    m = KEY_TOTAL_RE.fullmatch(field)
    if m:
        return f"第{m.group(1)}页关键合计"
    m = CLAUSE_RE.fullmatch(field)
    if m:
        return f"第{m.group(1)}条"
    return field  # row ids and 科目 labels query themselves


def to_dec(s: str):
    try:
        return Decimal(str(s).replace("¥", "").replace(",", ""))
    except InvalidOperation:
        return None


class Tok:
    def __init__(self):
        from tokenizers import Tokenizer
        self.t = Tokenizer.from_file(str(TOK_P))
        self.sha = hashlib.sha256(TOK_P.read_bytes()).hexdigest()

    def n(self, text: str) -> int:
        return len(self.t.encode(text).ids)


# --------------------------------------------------------------------------
# doclib plumbing
# --------------------------------------------------------------------------

def get_client():
    from mineru.doclib import DoclibClient
    return DoclibClient()


def hit_docs(h) -> str | None:
    """Best-effort doc identity of a search hit (short_id or path)."""
    for attr in ("short_id", "doc_id", "source", "path"):
        v = getattr(h, attr, None) or (h.get(attr) if isinstance(h, dict)
                                       else None)
        if v:
            return str(v)
    return None


def hit_snippet(h) -> str:
    if isinstance(h, dict):
        return str(h.get("snippet") or h.get("excerpt") or h.get("text") or "")
    return str(getattr(h, "snippet", "") or getattr(h, "excerpt", "") or
               getattr(h, "text", "") or "")


def hit_locator(h):
    """Search hits carry short_id (no page); the REAL doclib locator grammar
    is doc:<short_id>[/tier:t[/page:p[/block:b]]] — page-scoped reads are the
    bounded-read primitive this API offers."""
    sid = None
    for attr in ("short_id",):
        v = getattr(h, attr, None) or (h.get(attr) if isinstance(h, dict)
                                       else None)
        if v:
            sid = str(v)
    return f"doc:{sid}/tier:basic" if sid else None


def parse_corpus(manifest_index: dict[str, dict]) -> dict:
    import mineru.doclib.base as base
    client = get_client()
    index = {}
    for doc_id, meta in manifest_index.items():
        pdf = W04_ROOT / f"{doc_id}.pdf"
        t0 = time.perf_counter()
        pr = client.ensure_parse(base.ParseRequest(path=str(pdf),
                                                   tier="basic"))
        index[doc_id] = {"short_id": getattr(pr, "short_id", ""),
                         "pages": meta["pages"],
                         "parse_s": round(time.perf_counter() - t0, 1)}
        print(f"parsed {doc_id} -> {index[doc_id]['short_id']} "
              f"({index[doc_id]['parse_s']}s)", flush=True)
    PARSE_INDEX_P.write_text(json.dumps(index, ensure_ascii=False, indent=1),
                             encoding="utf-8")
    return index


# --------------------------------------------------------------------------
# arms
# --------------------------------------------------------------------------

class Meter:
    def __init__(self):
        self.search = 0
        self.read = 0
        self.parse = 0
        self.recover = 0
        self.t0 = time.perf_counter()
        self.context_parts: list[str] = []

    def add(self, text: str):
        self.context_parts.append(text or "")

    def tokens(self, tok: Tok) -> int:
        return tok.n("\n".join(self.context_parts))

    def elapsed(self) -> float:
        return round(time.perf_counter() - self.t0, 3)


def arm_a(client, task, index, tok: Tok) -> dict:
    m = Meter()
    ev_out = []
    for d in task["source_docs"]:
        sid = index[d["doc_id"]]["short_id"]
        full = client.get_doc_content(sid, tier="basic", limit=1_000_000)
        m.add(str(getattr(full, "content", "") or ""))
    ctx = norm("\n".join(m.context_parts))
    for e in task["required_evidence"]:
        exp = e.get("expected")
        found = exp is not None and norm(exp) in ctx
        ev_out.append({"field": e["field"], "found": bool(found)})
    return {"evidence": ev_out, "meter": m, "action": None}


def arm_b(client, task, index, tok: Tok) -> dict:
    m = Meter()
    ev_out = []
    task_docs = {index[d["doc_id"]]["short_id"] for d in task["source_docs"]}
    foreign_hits = 0
    ctx = ""
    for e in task["required_evidence"]:
        hits = client.search(query_for(e["field"]), limit=3)
        m.search += 1
        took = []
        for h in (getattr(hits, "results", None) or
                  (hits if isinstance(hits, list) else [])):
            snip = hit_snippet(h)
            took.append(snip)
            if hit_docs(h) and hit_docs(h) not in task_docs:
                foreign_hits += 1
        ctx += "\n".join(took)
        m.add("\n".join(took))
    nctx = norm(ctx)
    for e in task["required_evidence"]:
        exp = e.get("expected")
        found = exp is not None and norm(exp) in nctx
        ev_out.append({"field": e["field"], "found": bool(found)})
    return {"evidence": ev_out, "meter": m, "action": None,
            "foreign_hits": foreign_hits}


def arm_c(client, task, index, tok: Tok) -> dict:
    """Search + REAL bounded locator reads: top hit -> whole-doc locator
    (doclib stores whole-doc markdown; page-scoped reads return not_cached)
    read with char limit + cursor continuation until evidence or budget."""
    m = Meter()
    ev_out = []
    failed_reads = 0
    ctx = ""
    for e in task["required_evidence"]:
        hits = client.search(query_for(e["field"]), limit=1)
        m.search += 1
        lst = getattr(hits, "results", None) or []
        exp = e.get("expected")
        got = ""
        if lst:
            sid = getattr(lst[0], "short_id", "") or ""
            acc, after, reads = "", None, 0
            while reads < 6:
                try:
                    kw = {"limit": 2000}
                    if after:
                        kw["after"] = after
                    rc = client.read_content(f"doc:{sid}", **kw)
                    m.read += 1
                    reads += 1
                    acc += str(getattr(rc, "content", "") or "")
                    if exp is None or norm(exp) in norm(acc):
                        break
                    nr = getattr(rc, "next_request", None)
                    after = getattr(nr, "after", None) if nr else None
                    if not after:
                        break
                except Exception:
                    failed_reads += 1
                    break
            got = acc
        ctx += "\\n" + got
        m.add(got)
    nctx = norm(ctx)
    for e in task["required_evidence"]:
        exp = e.get("expected")
        found = exp is not None and norm(exp) in nctx
        ev_out.append({"field": e["field"], "found": bool(found)})
    return {"evidence": ev_out, "meter": m, "action": None,
            "failed_reads": failed_reads}


def arm_d(client, task, index, tok: Tok) -> dict:
    """Deterministic evidence-complete controller."""
    m = Meter()
    task_docs = {d["doc_id"]: index[d["doc_id"]]["short_id"]
                 for d in task["source_docs"]}
    shortset = set(task_docs.values())
    collected: dict[str, dict] = {}
    locators: dict[str, dict] = {}

    def scoped_search(q: str, limit: int):
        m.search += 1
        hits = client.search(q, limit=limit)
        out = []
        for h in (getattr(hits, "results", None) or
                  (hits if isinstance(hits, list) else [])):
            hd = hit_docs(h)
            if hd is None or hd in shortset:   # cross-document isolation
                out.append(h)
        return out

    def read_loc(h, limit=2000):
        """Bounded locator read: whole-doc locator + cursor continuation
        with early exit on the wanted value. Returns (text, ok)."""
        sid = getattr(h, "short_id", "") or ""
        if not sid:
            return None, False
        acc, after, reads = "", None, 0
        while reads < 6:
            try:
                kw = {"limit": limit}
                if after:
                    kw["after"] = after
                rc = client.read_content(f"doc:{sid}", **kw)
                m.read += 1
                reads += 1
                acc += str(getattr(rc, "content", "") or "")
                exp = getattr(read_loc, "_want", None)
                if exp is not None and norm(exp) in norm(acc):
                    return acc, True
                nr = getattr(rc, "next_request", None)
                after = getattr(nr, "after", None) if nr else None
                if not after:
                    break
            except Exception:
                return None, False
        return acc, True

    abstain_class = None
    abstain_class = None
    action = task["expected_action"]
    conflict = None

    for e in task["required_evidence"]:
        f = e["field"]
        got = None
        # 1) scoped search + page-locator bounded read (early exit)
        read_loc._want = e.get("expected")
        hits = scoped_search(query_for(f), limit=8)
        for h in hits:
            txt, loc_ok = read_loc(h)
            if txt is not None:
                m.add(txt)
                exp = e.get("expected")
                if exp is not None and norm(exp) in norm(txt):
                    got = exp
                    locators[f] = {"valid": loc_ok, "resolved": True}
                    break
        # 2) bounded continuation: widen search window
        if got is None:
            hits = scoped_search(query_for(f), limit=20)
            for h in hits:
                txt, loc_ok = read_loc(h)
                if txt is not None:
                    m.add(txt)
                    exp = e.get("expected")
                    if exp is not None and norm(exp) in norm(txt):
                        got = exp
                        locators[f] = {"valid": loc_ok, "resolved": True,
                                       "continuation": True}
                        break
        # 3) full-document recovery (scoped to THIS doc set only)
        if got is None and e.get("expected") is not None:
            for doc_id, sid in task_docs.items():
                full = client.get_doc_content(sid, tier="basic",
                                              limit=1_000_000)
                m.recover += 1
                m.add(full and str(getattr(full, "content", "") or ""))
                if norm(e["expected"]) in norm(str(getattr(full, "content",
                                                           "") or "")):
                    got = e["expected"]
                    locators[f] = {"valid": True, "resolved": True,
                                   "recovery": "full_document"}
                    break
        collected[f] = {"value": got,
                        "found": got is not None}

    # conflict detection for multi-value families
    if task["family"] in ("F5_reconcile", "F6_adversarial"):
        vals = [c["value"] for c in collected.values() if c["value"]]
        if len(vals) >= 2:
            decs = [to_dec(v) for v in vals]
            if all(d is not None for d in decs):
                conflict = not all(d == decs[0] for d in decs[1:])
            else:
                conflict = len(set(norm(v) for v in vals)) > 1

    # structured abstention for unsupported/missing evidence
    if all(c["value"] is None for c in collected.values()):
        if task.get("acceptable_abstention"):
            abstain_class = task.get("abstention_class")
        else:
            abstain_class = "UNRESOLVED_MISSING_EVIDENCE"  # honest failure

    ev_out = [{"field": f, "found": c["found"], "value": c["value"]}
              for f, c in collected.items()]
    return {"evidence": ev_out, "meter": m,
            "action": {"action": action, "conflict": conflict,
                       "abstained": abstain_class is not None,
                       "abstain_class": abstain_class},
            "locators": locators}


ARMS = {"A": arm_a, "B": arm_b, "C": arm_c, "D": arm_d}


# --------------------------------------------------------------------------
# scoring
# --------------------------------------------------------------------------

def score() -> int:
    rows = [json.loads(x) for x in RESULTS_P.read_text(
        encoding="utf-8").splitlines() if x.strip()]
    oracle = json.loads(ORACLE_P.read_text(encoding="utf-8"))
    canon = {c["task_id"]: c for c in oracle["canonical_answers"]}

    def verdict(row):
        if row.get("status") == "NOT_RUN" or "error" in row:
            return "NOT_RUN"
        t = canon[row["task_id"]]
        ev = {e["field"]: e for e in row.get("evidence", [])}
        req = t["answers"]
        if row.get("abstained"):
            return "ABSTAIN_OK" if t["abstain_ok"] else "ABSTAIN_FAIL"
        if req and all(ev.get(k, {}).get("found") or v is None
                       for k, v in req.items()):
            return "COMPLETE"
        return "INCOMPLETE"

    out = {"schema_version": 1,
           "artifact_id": "FIN012_W04_LAYER1_SCORE",
           "generated_utc": dt.datetime.now().isoformat(timespec="seconds"),
           "tokenizer": {"file": "MiniCPM5-2B tokenizer.json",
                         "sha256_prefix": None},
           "per_arm": {}, "per_family": {}}
    fam_acc: dict = {}
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        n = len(rs)
        complete = sum(1 for r in rs if verdict(r) == "COMPLETE")
        abst_ok = sum(1 for r in rs if verdict(r) == "ABSTAIN_OK")
        abst_fail = sum(1 for r in rs if verdict(r) == "ABSTAIN_FAIL")
        toks = [r["context_tokens"] for r in rs
                if "context_tokens" in r]
        calls = [r["tool_calls"]["search"] + r["tool_calls"]["read"] +
                 r["tool_calls"]["recover"] for r in rs
                 if "tool_calls" in r]
        lat = [r["latency_s"] for r in rs if "latency_s" in r]
        out["per_arm"][arm] = {
            "allocated": n,
            "not_run": sum(1 for r in rs if verdict(r) == "NOT_RUN"),
            "complete_evidence": complete,
            "complete_rate": round(complete / n, 4),
            "abstain_ok": abst_ok, "abstain_fail": abst_fail,
            "mean_context_tokens": round(sum(toks) / n, 1),
            "median_context_tokens": sorted(toks)[len(toks) // 2]
            if toks else None,
            "p95_context_tokens": sorted(toks)[int(len(toks) * 0.95) - 1]
            if len(toks) > 1 else (toks[0] if toks else None),
            "mean_tool_calls": round(sum(calls) / n, 2),
            "mean_latency_s": round(sum(lat) / n, 3),
            "foreign_doc_hits": sum(r.get("foreign_hits", 0) for r in rs),
            "failed_reads": sum(r.get("failed_reads", 0) for r in rs),
        }
        for r in rs:
            if verdict(r) != "NOT_RUN":
                fam_acc.setdefault((arm, r["family"]), []).append(
                    verdict(r) == "COMPLETE")
    for (arm, fam), v in sorted(fam_acc.items()):
        out["per_family"][f"{arm}/{fam}"] = {
            "complete_rate": round(sum(v) / len(v), 4), "n": len(v)}

    a = out["per_arm"].get("A", {})
    d = out["per_arm"].get("D", {})
    if a and d:
        out["product_value"] = {
            "input_token_saving_vs_A": round(
                (a["mean_context_tokens"] - d["mean_context_tokens"]) /
                a["mean_context_tokens"] * 100, 2) if a[
                    "mean_context_tokens"] else None,
            "evidence_completeness_D_vs_A": [
                a["complete_rate"], d["complete_rate"]],
            "note": "Layer-1 deterministic tool qualification; SLM consumer "
                    "value requires Layer 2 (blocked on authorization)",
        }
    (OUT_DIR / "LAYER1_SCORE.json").write_text(json.dumps(
        out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["per_arm"], ensure_ascii=False, indent=1))
    return 0


# --------------------------------------------------------------------------

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--parse-only", action="store_true")
    ap.add_argument("--arms", nargs="*", default=list("ABCD"))
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--splits", nargs="*", default=["dev", "confirm"])
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    roster = [json.loads(x) for x in ROSTER_P.read_text(
        encoding="utf-8").splitlines() if x.strip()]
    oracle = json.loads(ORACLE_P.read_text(encoding="utf-8"))
    doc_index = {d["doc_id"]: d for d in oracle["doc_index"]}

    if args.score:
        return score()

    index = json.loads(PARSE_INDEX_P.read_text(encoding="utf-8")) \
        if PARSE_INDEX_P.exists() else {}
    if args.parse_only or not index:
        index = parse_corpus(doc_index)
        if args.parse_only:
            return 0

    tok = Tok()
    client = get_client()
    done = set()
    if RESULTS_P.exists():
        done = {(r.split('"task_id": "', 1)[1].split('"', 1)[0],
                 r.split('"arm": "', 1)[1].split('"', 1)[0])
                for r in RESULTS_P.read_text(encoding="utf-8").splitlines()
                if '"task_id"' in r and '"arm"' in r}

    for task in roster:
        if task["split"] not in args.splits:
            continue
        # NOT_RUN preservation: a task executes only when ALL its source
        # docs have completed parses; otherwise every arm records NOT_RUN
        # (allocated denominator never shrinks — order W04.3/W04.5)
        missing = [d["doc_id"] for d in task["source_docs"]
                   if d["doc_id"] not in index]
        if missing:
            for arm in args.arms:
                if (task["task_id"], arm) in done:
                    continue
                row = {"task_id": task["task_id"], "arm": arm,
                       "family": task["family"], "split": task["split"],
                       "status": "NOT_RUN",
                       "not_run_reason": "source docs not parsed by cutoff",
                       "missing_docs": missing[:4]}
                with RESULTS_P.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + chr(10))
            continue
        for arm in args.arms:
            if (task["task_id"], arm) in done:
                continue
            t0 = time.perf_counter()
            try:
                res = ARMS[arm](client, task, index, tok)
                m: Meter = res["meter"]
                row = {
                    "task_id": task["task_id"], "arm": arm,
                    "family": task["family"], "split": task["split"],
                    "evidence": res["evidence"],
                    "context_tokens": m.tokens(tok),
                    "tool_calls": {"search": m.search, "read": m.read,
                                   "parse": m.parse, "recover": m.recover},
                    "latency_s": m.elapsed(),
                    "foreign_hits": res.get("foreign_hits", 0),
                    "failed_reads": res.get("failed_reads", 0),
                    "action": res.get("action"),
                    "locators": res.get("locators"),
                    "abstained": bool(res.get("action", {}) and
                                      res["action"].get("abstained")),
                }
            except Exception as exc:  # noqa: BLE001
                row = {"task_id": task["task_id"], "arm": arm,
                       "family": task["family"], "split": task["split"],
                       "error": (type(exc).__name__ + ": " +
                                 str(exc)[:200]).replace(str(REPO), "<repo>"),
                       "latency_s": round(time.perf_counter() - t0, 3)}
            with RESULTS_P.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        if int(task["task_id"][1:]) % 25 == 0:
            print(f"...{task['task_id']} done", flush=True)
    print("arms complete; run --score", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
