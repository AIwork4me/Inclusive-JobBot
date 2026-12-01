"""FIN01.1 B07 (direct-engine variant): execute the frozen roster with one
fresh process per document - no doclib queue.

Each OCR document runs `doc_analyze(file_bytes, effort='medium'|'flash')`
directly in its own subprocess with the AMDGPU routing hook active; native
XML slots use the A03 validator. Every slot keeps its denominator place;
failures record the exact reason. Cold timing is honest per-process timing
(models cold in each fresh process only for the first docs; engine caches
are per-process so each subprocess pays model init - recorded as such).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
ROSTER = REPO / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json"
OUT = REPO / "evidence/FIN001/FIN011/B07_ADMISSION_RUN.json"
VENV_PY = REPO / ".runtime/mineru/venv/Scripts/python.exe"

ENV = {
    "FIN011_AMDGPU_ROUTE": "1",
    "MINERU_MODEL_SOURCE": "huggingface",
    "HF_ENDPOINT": "https://hf-mirror.com",
    "MINERU_MODEL_BASE_DIR": str(REPO / ".runtime/mineru/models"),
    "MINERU_HOME": str(REPO / ".runtime/mineru/home"),
    "MINERU_DEVICE_MODE": "cpu",
    "MINERU_MODEL_SMALL_BACKEND": "onnx",
    "MINERU_TABLE_DEVICE": "cpu",
    "PATH": os.environ.get("PATH", ""),
    "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
    "USERPROFILE": os.environ.get("USERPROFILE", ""),
}

CHILD_SCRIPT = pathlib.Path(__file__).parent / "b07_child_parse.py"


def main() -> int:
    roster = json.loads(ROSTER.read_text(encoding="utf-8"))
    tmp = REPO / "evidence/FIN001/FIN011/b07_children"
    tmp.mkdir(parents=True, exist_ok=True)
    results = []
    counts = {"allocated": 0, "attempted": 0, "completed": 0, "valid_output": 0,
              "failed": 0, "native_valid": 0}
    # resume support: PASS slots from a previous partial run are kept
    prior = {}
    if OUT.is_file():
        try:
            _old = json.loads(OUT.read_text(encoding="utf-8"))
            for _r in _old.get("results", []):
                if _r.get("status") == "PASS":
                    prior[_r["path"]] = _r
        except Exception:
            pass

    for i, doc in enumerate(roster["documents"], 1):
        rel = doc["path"]
        if rel in prior:
            results.append(prior[rel])
            counts["allocated"] += 1
            counts["attempted"] += 1
            counts["completed"] += 1
            counts["valid_output"] += 1
            if prior[rel].get("native_check"):
                counts["native_valid"] += 1
            print(f"[{i:02d}] SKIP-CACHED-PASS {doc['kind']}", flush=True)
            continue
        native = doc.get("parse_route") == "NATIVE_XML"
        tier = "flash" if native else "basic"
        slot = {"slot": i, "kind": doc["kind"], "stratum": doc["stratum"],
                "path": rel, "status": "FAILED", "process": "fresh child"}
        counts["allocated"] += 1
        out_json = tmp / f"slot_{i:02d}.json"
        try:
            counts["attempted"] += 1
            p = subprocess.run(
                [str(VENV_PY), "-u", str(CHILD_SCRIPT), str(REPO / rel), tier, str(out_json)],
                capture_output=True, text=True, timeout=420, env=ENV, cwd=str(REPO))
            if out_json.is_file():
                rec = json.loads(out_json.read_text(encoding="utf-8"))
                slot.update({k: rec.get(k) for k in ("status", "seconds", "pages", "blocks",
                                                      "middle_chars", "error", "native_check")})
            else:
                slot["error"] = f"child rc={p.returncode}: " + (p.stderr or "")[-200:]
        except subprocess.TimeoutExpired:
            slot["error"] = "child timeout 420s"
        except Exception as exc:  # noqa: BLE001
            slot["error"] = type(exc).__name__ + ": " + str(exc)[:200]
        st = slot.get("status")
        if st == "PASS":
            counts["completed"] += 1
            counts["valid_output"] += 1
            if native:
                counts["native_valid"] += 1
        else:
            counts["failed"] += 1
        results.append(slot)
        print(f"[{i:02d}/{len(roster['documents'])}] {str(st):12s} "
              f"{str(slot.get('seconds','-')):>7}s {doc['kind']:22s} {str(slot.get('error',''))[:50]}",
              flush=True)
        OUT.write_text(json.dumps({
            "schema_version": 1, "artifact_id": "FIN011_B07_ADMISSION_RUN",
            "mode": "direct engine, one fresh process per document (no doclib queue)",
            "roster_ref": "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json (frozen)",
            "tier": "basic (effort=medium; routing map per B05) | native XML via A03 validator",
            "counts": counts, "results": results,
        }, indent=2, ensure_ascii=False), encoding="utf-8")

    lat = sorted(r["seconds"] for r in results if r.get("seconds") is not None)
    doc = json.loads(OUT.read_text(encoding="utf-8"))
    doc["latency"] = {"cold_p50_s": lat[len(lat)//2] if lat else None,
                      "cold_p95_s": lat[int(len(lat)*0.95)] if lat else None, "n": len(lat)}
    doc["finished_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc["verdicts"] = {
        "admission_run": "PASS" if counts["failed"] == 0 else
                         ("PARTIAL" if counts["completed"] > 0 else "FAIL"),
        "denominator": counts["allocated"],
        "not_run_items": "three-repetition fresh-process subset and VRAM peak: deferred (session bound); noted in final report M",
    }
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print("COUNTS:", counts)
    print("latency p50/p95:", doc["latency"])
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
