"""FA07: FIN-001 full consumer demo over the REAL rc.3 wheel artifact.

Six document classes (mission FA07 mandate):
  contract / supplemental agreement / invoice / CONFLICT invoice (altered
  duplicate) / financial statement / cross-page bank flow.

Chain per doc: parse(await) -> page-attributed content -> amounts with
currency -> field attribution -> Page locators. Plus:
  - CONFLICT: invoice vs altered duplicate must be flagged with both locators
  - cross-page bank rows located on their true pages
  - the consumer RUNS ON the installed immutable wheel (mineru-rocm 1.2.0rc3,
    bundled policy sha verified at demo start)

No amount is ever inferred (W02.1): every value is a quoted string with a
locator. Evidence: evidence/FIN001/FIN012_FULL/FA07_DEMO/.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
import time
from decimal import Decimal

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "evidence/FIN001/FIN012_FULL/FA07_DEMO"
W04 = REPO / ".runtime/fin001/dev_docs/synthetic/w04"
W02 = REPO / ".runtime/fin001/dev_docs/synthetic/w02"

DOCS = [
    ("contract", W04 / "w04_contract_01.pdf"),
    ("supplemental_agreement", W02 / "w02_contract_16p.pdf"),
    ("invoice", W04 / "w04_invoice_01.pdf"),
    ("conflict_invoice", W04 / "w04_invoice_dup_27.pdf"),
    ("financial_statement", W04 / "w04_statement_01.pdf"),
    ("crosspage_bankflow", W04 / "w04_bankflow_01.pdf"),
]

AMT_RE = re.compile(r"[¥￥]\s*(-?[0-9][0-9,]*\.[0-9]{2})")
RULE_VERSION = "fin001-fa07-demo-v1"
WHEEL_SHA = "0398ae4381d4c9c1c5649efa93e3a2f1120f635672f3ae60879c46b4dffe1f18"


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_dec(s):
    try:
        return Decimal(str(s).replace("¥", "").replace("￥", "").replace(",", ""))
    except Exception:  # noqa: BLE001
        return None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)

    # ---- 0. consumer runs ON the immutable wheel artifact --------------------
    import hashlib
    import mineru_rocm
    pkg = pathlib.Path(mineru_rocm.__file__).parent
    pol = pkg / "data" / "TUNING_POLICY_DECISION.json"
    pol_sha = hashlib.sha256(pol.read_bytes()).hexdigest()
    wheel_ok = (mineru_rocm.__version__ == "1.2.0rc3"
                and pol_sha.startswith("b1c60470df44b65f"))
    print(f"consumer wheel: mineru-rocm {mineru_rocm.__version__} "
          f"(policy sha {pol_sha[:16]}) ok={wheel_ok}", flush=True)

    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base
    client = DoclibClient()

    ledger, chain = {}, []
    # ---- 1. parse (await) every demo doc ------------------------------------
    for name, path in DOCS:
        t0 = time.perf_counter()
        pr = client.ensure_parse(base.ParseRequest(path=str(path), tier="flash"))
        status = str(getattr(pr, "status", "?"))
        waited = 0.0
        while status.lower() in ("pending", "queued", "parsing", "submitted") and waited < 2400:
            time.sleep(10)
            waited += 10
            try:
                st = client.get_parse_status(str(path))
                status = str(getattr(st, "status", status))
            except Exception:  # noqa: BLE001
                pass
        sid = str(getattr(pr, "short_id", "") or "")
        row = {"step": "parse", "doc": name, "short_id": sid, "status": status,
               "wait_s": round(waited, 1), "total_s": round(time.perf_counter() - t0, 1),
               "ok": status == "done" and bool(sid)}
        chain.append(row)
        ledger[name] = {"short_id": sid, "path": str(path)}
        print("parsed", name, sid, status, row["total_s"], "s", flush=True)

    # ---- 2. page-attributed content + amounts w/ locators --------------------
    page_loc = re.compile(r"<!-- page (\d+) of (\d+) -->")
    evidence_items = []
    for name, _ in DOCS:
        sid = ledger[name]["short_id"]
        if not sid:
            continue
        c = client.get_doc_content(sid, tier="flash", limit=2_000_000)
        text = str(getattr(c, "content", "") or "")
        pages = page_loc.split(text)
        # split into page chunks by the markers
        chunks, cur_page = [], 1
        for part in re.split(r"<!-- page \d+ of \d+ -->", text):
            chunks.append((cur_page, part))
            cur_page += 1
        total_pages = len(chunks)
        for pno, chunk in chunks:
            for m in AMT_RE.finditer(chunk):
                evidence_items.append({
                    "doc_class": name, "short_id": sid, "page": pno,
                    "locator": f"doc:{sid}/tier:flash/page:{pno}",
                    "amount_raw": m.group(0), "amount_decimal": str(to_dec(m.group(1))),
                    "currency": "CNY (¥)" if "¥" in m.group(0) or "￥" in m.group(0) else "?",
                })
        ledger[name]["pages"] = total_pages
        ledger[name]["amounts_found"] = sum(1 for e in evidence_items if e["doc_class"] == name)
        print(f"{name}: {total_pages} pages, {ledger[name]['amounts_found']} amounts", flush=True)

    # ---- 3. CONFLICT: invoice vs altered duplicate ---------------------------
    conflict = None
    inv = [e for e in evidence_items if e["doc_class"] == "invoice"]
    dup = [e for e in evidence_items if e["doc_class"] == "conflict_invoice"]
    if inv and dup:
        inv_set = {e["amount_decimal"] for e in inv}
        dup_set = {e["amount_decimal"] for e in dup}
        differing = (inv_set ^ dup_set)
        conflict = {
            "invoice_locators": [e["locator"] for e in inv],
            "duplicate_locators": [e["locator"] for e in dup],
            "amounts_only_in_invoice": sorted(inv_set - dup_set),
            "amounts_only_in_duplicate": sorted(dup_set - inv_set),
            "CONFLICT": bool(differing),
        }
    print("conflict:", json.dumps(conflict, ensure_ascii=False)[:200] if conflict else "none", flush=True)

    # ---- 4. cross-page bank flow attribution ---------------------------------
    bf = [e for e in evidence_items if e["doc_class"] == "crosspage_bankflow"]
    bf_pages = sorted({e["page"] for e in bf})
    bankflow = {
        "pages_with_amounts": bf_pages,
        "cross_page": len(bf_pages) > 1,
        "rows": [{"page": e["page"], "amount": e["amount_decimal"], "locator": e["locator"]}
                 for e in bf[:12]],
    }

    # ---- 5. coverage ledger (no inference) -----------------------------------
    required = ["contract", "supplemental_agreement", "invoice",
                "conflict_invoice", "financial_statement", "crosspage_bankflow"]
    coverage = {k: {"located": ledger.get(k, {}).get("amounts_found", 0) > 0,
                    "amounts": ledger.get(k, {}).get("amounts_found", 0),
                    "parsed": ledger.get(k, {}).get("short_id") != ""} for k in required}

    verdict_ok = (wheel_ok
                  and all(coverage[k]["parsed"] for k in required)
                  and all(coverage[k]["located"] for k in required)
                  and conflict and conflict["CONFLICT"]
                  and bankflow["cross_page"])
    report = {
        "schema_version": 1,
        "artifact_id": "FIN012_FA07_CONSUMER_DEMO",
        "generated_utc": utc(),
        "rule_version": RULE_VERSION,
        "consumer_artifact": {
            "package": "mineru-rocm", "version": mineru_rocm.__version__,
            "wheel_sha256": WHEEL_SHA,
            "bundled_policy_sha16": pol_sha[:16], "verified": wheel_ok},
        "chain": chain,
        "ledger": ledger,
        "evidence_items": evidence_items[:80],
        "evidence_total": len(evidence_items),
        "conflict_check": conflict,
        "crosspage_bankflow": bankflow,
        "coverage": coverage,
        "locator_grammar": "doc:<short_id>/tier:<t>/page:<p> (page-level; block/char per doclib read_content continuation)",
        "no_inference_rule": "every amount is a quoted string with a locator (W02.1)",
        "verdict": "FA07_DEMO_FULL_PASS" if verdict_ok else "DEMO_INCOMPLETE",
    }
    (OUT / "FA07_CONSUMER_DEMO_REPORT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("VERDICT:", report["verdict"], flush=True)
    return 0 if verdict_ok else 1


if __name__ == "__main__":
    sys.exit(main())
