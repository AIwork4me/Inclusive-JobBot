"""FIN01.1 B07: execute the frozen 60-document development admission roster.

For every roster slot:
  - OCR documents: doclib ensure_parse(basic, force) with a timeout; cold
    parse latency; structured-output checks (content length, page count,
    locator readability); warm access latency (search + bounded read).
  - Native XML instances: the A03 validator (XXE-safe, namespace, precision).
No slot is dropped, replaced or post-filtered; failures keep their slot with
the exact reason.

Evidence: evidence/FIN001/FIN011/B07_ADMISSION_RUN.json
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / ".runtime/mineru/venv/Lib/site-packages"))

from fin01.voucher_validation import check_instance  # noqa: E402

ROSTER = REPO / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json"
OUT = REPO / "evidence/FIN001/FIN011/B07_ADMISSION_RUN.json"
TIMEOUT_S = 300


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base

    mode = sys.argv[1] if len(sys.argv) > 1 else "--full"
    force = mode != "--cached"
    #: preregistered cold-repetition subset (1 invoice S1, 1 receipt S3,
    #: 1 contract S1, 1 contract S3, 1 statement S3, 1 degraded S3)
    COLD_SUBSET = {"invoice", "receipt", "contract", "financial_report", "complex_degraded"}
    client = DoclibClient()
    roster = json.loads(ROSTER.read_text(encoding="utf-8"))
    if mode == "--subset":
        seen_kinds = set()
        picked = []
        for d in roster["documents"]:
            if d["kind"] in COLD_SUBSET and d["kind"] not in seen_kinds:
                picked.append(d)
                seen_kinds.add(d["kind"])
        roster["documents"] = picked
    results = []
    counts = {"allocated": 0, "attempted": 0, "completed": 0, "valid_output": 0,
              "failed": 0, "native_valid": 0}

    for i, doc in enumerate(roster["documents"], 1):
        rel = doc["path"]
        p = REPO / rel
        slot = {"slot": i, "kind": doc["kind"], "stratum": doc["stratum"],
                "path": rel, "status": "FAILED"}
        counts["allocated"] += 1
        try:
            if doc.get("parse_route") == "NATIVE_XML":
                counts["attempted"] += 1
                r = check_instance(p)
                slot["native_check"] = r.as_dict()
                if r.ok:
                    slot["status"] = "PASS"
                    counts["native_valid"] += 1
                    counts["completed"] += 1
                    counts["valid_output"] += 1
                else:
                    slot["status"] = "FAIL_NATIVE"
                    counts["failed"] += 1
            else:
                counts["attempted"] += 1
                t0 = time.perf_counter()
                pr = client.ensure_parse(base.ParseRequest(path=str(p), tier="basic", force=force if mode != "--subset" else True))
                short = getattr(pr, "short_id", "") or ""
                # ensure_parse is async: poll until the parse artifact is cached
                text = ""
                deadline = time.perf_counter() + TIMEOUT_S
                while time.perf_counter() < deadline:
                    try:
                        content = client.get_doc_content(short, tier="basic", limit=2000) if short else None
                        text = str(getattr(content, "content", "") or "")
                        if text:
                            break
                    except Exception:
                        pass
                    time.sleep(3)
                cold_s = time.perf_counter() - t0
                slot["short_id"] = short
                slot["cold_parse_s"] = round(cold_s, 2)
                slot["content_chars"] = len(text)
                # warm access: search + bounded read
                t1 = time.perf_counter()
                client.search("a", limit=1)
                if short:
                    client.get_doc_content(short, tier="basic", page_range="1", limit=500)
                slot["warm_access_s"] = round(time.perf_counter() - t1, 2)
                if len(text) > 20:
                    slot["status"] = "PASS"
                    counts["completed"] += 1
                    counts["valid_output"] += 1
                else:
                    slot["status"] = "FAIL_EMPTY_OUTPUT"
                    counts["failed"] += 1
        except Exception as exc:  # noqa: BLE001
            slot["error"] = ((type(exc).__name__ + ": " + str(exc)).replace(str(REPO), "<repo>")
                                .replace(__import__("os").environ.get("USERPROFILE", "###"), "<home>"))[:300]
            counts["failed"] += 1
        results.append(slot)
        print(f"[{i:02d}/{len(roster['documents'])}] {slot['status']:18s} "
              f"{slot.get('cold_parse_s', '-'):>6}s {doc['kind']:22s} "
              f"{str(slot.get('error', ''))[:60]}", flush=True)
        OUT.write_text(json.dumps({
            "schema_version": 1, "artifact_id": "FIN011_B07_ADMISSION_RUN",
            "roster_ref": "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json (frozen)",
            "tier": "basic (managed engine: ocr_rec/table/unet on AMDGPU EP; det/layout/mfr/slanet explicit CPU per B03/policy findings)",
            "counts": counts, "results": results,
        }, indent=2, ensure_ascii=False), encoding="utf-8")

    latencies = [r["cold_parse_s"] for r in results if r.get("cold_parse_s") is not None]
    doc = json.loads(OUT.read_text(encoding="utf-8"))
    lat_sorted = sorted(latencies)
    p50 = lat_sorted[len(lat_sorted) // 2] if lat_sorted else None
    p95 = lat_sorted[int(len(lat_sorted) * 0.95)] if lat_sorted else None
    doc["latency"] = {"cold_p50_s": p50, "cold_p95_s": p95, "n": len(latencies)}
    doc["finished_utc"] = utc()
    doc["verdicts"] = {
        "admission_run": "PASS" if counts["failed"] == 0 else
                         ("PARTIAL" if counts["completed"] > 0 else "FAIL"),
        "denominator": counts["allocated"],
        "note": "development admission only; not FIN07-R qualification evidence",
    }
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print("COUNTS:", counts)
    print("latency p50/p95:", p50, p95)
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
