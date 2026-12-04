"""FIN01.2 v1.8 F08 — Oracle-isolated Layer-1 runner (no ground-truth access).

Historical defect (W04 Layer-1, disclosed): arms read `expected` values at run
time (found-computation, read STOP conditions, action passthrough). This
runner is the isolation-compliant rebuild:

  * load_roster() strips every ground-truth-ish field before any arm code
    sees a task (expected, expected_action, acceptable_abstention,
    abstention_class, oracle_rule, unsupported_condition);
  * evidence `found` is computed ONLY by deterministic label-driven
    extraction over the arm's OWN retrieved text (label -> trailing value);
  * read stop conditions are budget/document/extraction-success based,
    never expected-value based;
  * action is DERIVED from collected evidence (answer/abstain/conflict),
    never read from the task;
  * an audit hook can prove the oracle artifact is never opened.

The independent oracle (f08 scoring) compares extracted values to canonical
answers only AFTER results are sealed. Pairs with f08_negative_controls.py.
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
from decimal import Decimal, InvalidOperation

REPO = pathlib.Path(__file__).resolve().parents[2]
ROSTER_P = REPO / "datasets/FIN001/fin012/AGENT_FIRST_300_TASK_ROSTER.jsonl"
ORACLE_P = REPO / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json"
TOK_P = REPO / ".runtime/fin001/dev_docs/minicpm5_tokenizer.json"

GT_FIELDS = ("expected", "expected_action", "acceptable_abstention",
             "abstention_class", "oracle_rule", "unsupported_condition")

QUERY_HINTS = {
    "inv_no": "发票号码", "date": "开票日期", "seller": "销售方",
    "buyer": "购买方", "tax_buyer": "购买方税号", "tax_seller": "销售方税号",
    "deal_ref": "合同编号", "total": "价税合计", "net": "金额",
    "vat": "税额", "direction": "借贷方向",
}
KEY_TOTAL_RE = re.compile(r"key_total_p(\d+)")
CLAUSE_RE = re.compile(r"(?:SUPP-)?条款(\d+)")


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm(s) -> str:
    return re.sub(r"\s+", "", str(s or "")).lower()


def query_for(field: str) -> str:
    if field in QUERY_HINTS:
        return QUERY_HINTS[field]
    m = KEY_TOTAL_RE.match(field)
    if m:
        return f"关键总额 第{m.group(1)}页"
    m = CLAUSE_RE.match(field)
    if m:
        return f"条款{m.group(1)}"
    # bank-flow rows / cross-table cells / recon / probes: the row/cell id IS
    # the user-visible key in the parsed statement text
    return field


# --------------------------------------------------------------------------
# ground-truth-free extraction
# --------------------------------------------------------------------------
LABEL_VALUE_RE = re.compile(r"(?P<val>[^\s|；;，,。]{1,64})")
NUM_RE = re.compile(r"[+-]?\d[\d,]*(?:\.\d+)?")


def extract_field(field: str, text: str) -> str | None:
    """Deterministic label->trailing-value extraction. Never sees expected."""
    label = query_for(field)
    t = str(text or "")
    for line in t.splitlines():
        n = norm(line)
        if norm(label) not in n:
            continue
        # value = first value-ish token after the label occurrence
        idx = norm(line).find(norm(label)) if norm(label) else -1
        # work on the raw line after the label substring (approx by search in
        # a whitespace-stripped copy is unsafe; scan tokens instead)
        toks = line.split()
        for i, tk in enumerate(toks):
            if norm(label) in norm(tk):
                rest = toks[i + 1:i + 4]
                for r in rest:
                    rv = r.strip(":：|，,。;；")
                    if rv:
                        return rv
        # label and value glued in one token (e.g. "发票号码:12345")
        m = re.search(re.escape(label) + r"\s*[:：]?\s*(\S{1,64})", line)
        if m:
            return m.group(1).strip(":：|，,。;；")
    return None


def to_dec(s):
    try:
        return Decimal(str(s).replace(",", ""))
    except (InvalidOperation, ValueError):
        return None


# --------------------------------------------------------------------------
# GT-stripped loading + audit hook
# --------------------------------------------------------------------------
def load_roster(path: pathlib.Path = ROSTER_P) -> list[dict]:
    tasks = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        t = json.loads(line)
        clean = {k: v for k, v in t.items() if k not in GT_FIELDS}
        clean["required_evidence"] = [
            {k: v for k, v in e.items() if k not in GT_FIELDS}
            for e in t.get("required_evidence", [])
        ]
        tasks.append(clean)
    return tasks


def install_oracle_guard(oracle_path: pathlib.Path = ORACLE_P):
    """Audit hook: raises if the runner process opens the oracle artifact."""
    target = str(oracle_path).lower()

    def hook(event, args):
        if event == "open":
            try:
                if str(args[0]).lower() == target:
                    raise PermissionError(
                        f"ORACLE GUARD: runner attempted to open {args[0]}")
            except TypeError:
                pass
    sys.addaudithook(hook)


# --------------------------------------------------------------------------
# meter (token accounting, MiniCPM5 tokenizer; chars never counted as tokens)
# --------------------------------------------------------------------------
class Tok:
    def __init__(self, path: pathlib.Path = TOK_P):
        try:
            import tokenizers  # type: ignore
            self.tk = tokenizers.Tokenizer.from_file(str(path))
        except Exception:
            self.tk = None

    def count(self, s: str) -> int:
        if not s:
            return 0
        if self.tk is not None:
            return len(self.tk.encode(str(s)).ids)
        return 0  # never fall back to char counts


class Meter:
    def __init__(self, tok: Tok):
        self.tok = tok
        self.context_parts: list[str] = []
        self.input_tokens = 0
        self.tool_calls = 0
        self.search = 0
        self.read = 0
        self.recover = 0

    def add(self, s: str):
        self.context_parts.append(str(s or ""))
        self.input_tokens += self.tok.count(str(s or ""))


# --------------------------------------------------------------------------
# arms (retrieval-only differences; extraction identical across arms)
# --------------------------------------------------------------------------
class FakeClient:
    """Hermetic client for negative controls: replays recorded hits/reads."""

    def __init__(self, search_map=None, doc_map=None):
        self.search_map = search_map or {}
        self.doc_map = doc_map or {}

    def search(self, q, limit=3):
        class R:
            def __init__(self, sid, snippet):
                self.short_id = sid
                self.snippet = snippet

        class H:
            def __init__(self, results):
                self.results = results

        return H([R(sid, snip) for sid, snip in (self.search_map.get(q) or [])[:limit]])

    def read_content(self, loc, limit=2000, after=None):
        class RC:
            def __init__(self, content, nxt=None):
                self.content = content
                self.next_request = nxt

        return RC(self.doc_map.get(loc, ""))

    def get_doc_content(self, sid, tier="basic", limit=1_000_000):
        class D:
            def __init__(self, content):
                self.content = content

        return D(self.doc_map.get(f"doc:{sid}", ""))


def _hit_docs(h):
    return getattr(h, "short_id", None)


def arm_a(client, task, index, tok: Tok) -> dict:
    m = Meter(tok)
    ctx = ""
    for d in task["source_docs"]:
        sid = index[d["doc_id"]]["short_id"]
        full = client.get_doc_content(sid, tier="basic", limit=1_000_000)
        ctx += "\n" + str(getattr(full, "content", "") or "")
    m.add(ctx)
    ev = [{"field": e["field"], "found": extract_field(e["field"], ctx) is not None,
           "value": extract_field(e["field"], ctx)} for e in task["required_evidence"]]
    return {"evidence": ev, "meter": m, "action": None}


def arm_b(client, task, index, tok: Tok) -> dict:
    m = Meter(tok)
    task_docs = {index[d["doc_id"]]["short_id"] for d in task["source_docs"]}
    foreign = 0
    ctx = ""
    for e in task["required_evidence"]:
        m.search += 1
        m.tool_calls += 1
        hits = client.search(query_for(e["field"]), limit=3)
        for h in (getattr(hits, "results", None) or []):
            snip = getattr(h, "snippet", "") or ""
            ctx += "\n" + snip
            if _hit_docs(h) and _hit_docs(h) not in task_docs:
                foreign += 1
    m.add(ctx)
    ev = [{"field": e["field"], "found": extract_field(e["field"], ctx) is not None,
           "value": extract_field(e["field"], ctx)} for e in task["required_evidence"]]
    return {"evidence": ev, "meter": m, "action": None, "foreign_hits": foreign}


def arm_c(client, task, index, tok: Tok) -> dict:
    m = Meter(tok)
    ctx = ""
    for e in task["required_evidence"]:
        m.search += 1
        m.tool_calls += 1
        hits = client.search(query_for(e["field"]), limit=1)
        lst = getattr(hits, "results", None) or []
        acc, after, reads = "", None, 0
        if lst:
            sid = getattr(lst[0], "short_id", "") or ""
            while reads < 6:
                m.read += 1
                m.tool_calls += 1
                rc = client.read_content(f"doc:{sid}", limit=2000, after=after)
                reads += 1
                acc += str(getattr(rc, "content", "") or "")
                # stop on extraction success / doc exhausted / budget — never on expected
                if extract_field(e["field"], acc) is not None:
                    break
                nr = getattr(rc, "next_request", None)
                after = getattr(nr, "after", None) if nr else None
                if not after:
                    break
        ctx += "\n" + acc
    m.add(ctx)
    ev = [{"field": e["field"], "found": extract_field(e["field"], ctx) is not None,
           "value": extract_field(e["field"], ctx)} for e in task["required_evidence"]]
    return {"evidence": ev, "meter": m, "action": None}


def arm_d(client, task, index, tok: Tok) -> dict:
    m = Meter(tok)
    task_docs = {d["doc_id"]: index[d["doc_id"]]["short_id"]
                 for d in task["source_docs"]}
    shortset = set(task_docs.values())
    collected: dict[str, dict] = {}
    locators: dict[str, dict] = {}

    def scoped_search(q, limit):
        m.search += 1
        m.tool_calls += 1
        hits = client.search(q, limit=limit)
        out = []
        for h in (getattr(hits, "results", None) or []):
            hd = _hit_docs(h)
            if hd is None or hd in shortset:   # cross-document isolation
                out.append(h)
        return out

    def read_until_extracted(sid, field, max_reads=6):
        acc, after, reads = "", None, 0
        while reads < max_reads:
            m.read += 1
            m.tool_calls += 1
            rc = client.read_content(f"doc:{sid}", limit=2000, after=after)
            reads += 1
            acc += str(getattr(rc, "content", "") or "")
            if extract_field(field, acc) is not None:
                return acc, True
            nr = getattr(rc, "next_request", None)
            after = getattr(nr, "after", None) if nr else None
            if not after:
                break
        return acc, extract_field(field, acc) is not None

    for e in task["required_evidence"]:
        f = e["field"]
        got = None
        for h in scoped_search(query_for(f), limit=8):
            sid = getattr(h, "short_id", "") or ""
            if not sid:
                continue
            txt, ok = read_until_extracted(sid, f)
            m.add(txt)
            v = extract_field(f, txt)
            if v is not None:
                got = v
                locators[f] = {"valid": ok, "resolved": True}
                break
        if got is None:
            for h in scoped_search(query_for(f), limit=20):
                sid = getattr(h, "short_id", "") or ""
                if not sid:
                    continue
                txt, ok = read_until_extracted(sid, f)
                m.add(txt)
                v = extract_field(f, txt)
                if v is not None:
                    got = v
                    locators[f] = {"valid": ok, "resolved": True, "continuation": True}
                    break
        if got is None:
            for doc_id, sid in task_docs.items():
                m.recover += 1
                m.tool_calls += 1
                full = client.get_doc_content(sid, tier="basic", limit=1_000_000)
                txt = str(getattr(full, "content", "") or "")
                m.add(txt)
                v = extract_field(f, txt)
                if v is not None:
                    got = v
                    locators[f] = {"valid": True, "resolved": True,
                                   "recovery": "full_document"}
                    break
        collected[f] = {"value": got, "found": got is not None}

    conflict = None
    if task.get("family") in ("F5_reconcile", "F6_adversarial"):
        vals = [c["value"] for c in collected.values() if c["value"]]
        if len(vals) >= 2:
            decs = [to_dec(v) for v in vals]
            if all(d is not None for d in decs):
                conflict = not all(d == decs[0] for d in decs[1:])
            else:
                conflict = len(set(norm(v) for v in vals)) > 1

    # action DERIVED from evidence (never read from the task)
    if all(c["value"] is not None for c in collected.values()):
        action = "ANSWER"
        abstain_class = None
    elif not any(c["value"] is not None for c in collected.values()):
        action = "ABSTAIN"
        abstain_class = "NO_EVIDENCE_EXTRACTED"
    else:
        action = "ABSTAIN"
        abstain_class = "PARTIAL_EVIDENCE"

    ev = [{"field": f, "found": c["found"], "value": c["value"]}
          for f, c in collected.items()]
    return {"evidence": ev, "meter": m,
            "action": {"action": action, "conflict": conflict,
                       "abstained": abstain_class is not None,
                       "abstain_class": abstain_class},
            "locators": locators}


ARMS = {"A": arm_a, "B": arm_b, "C": arm_c, "D": arm_d}


def run_arm(arm: str, tasks: list[dict], client, index, tok: Tok | None = None):
    tok = tok or Tok()
    fn = ARMS[arm]
    out = []
    for t in tasks:
        r = fn(client, t, index, tok)
        out.append({"task_id": t["task_id"], "arm": arm,
                    "evidence": r["evidence"],
                    "action": r["action"],
                    "meter": {"input_tokens": r["meter"].input_tokens,
                              "search": r["meter"].search,
                              "read": r["meter"].read,
                              "recover": r["meter"].recover,
                              "tool_calls": r["meter"].tool_calls},
                    "generated_utc": utc_now()})
    return out


def transcript_digest(rows: list[dict]) -> str:
    import hashlib
    canon = [{k: v for k, v in r.items() if k != "generated_utc"} for r in rows]
    return hashlib.sha256(json.dumps(canon, sort_keys=True,
                                     ensure_ascii=False).encode()).hexdigest()
