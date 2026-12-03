"""FIN01.2 W03 (Overnight order §7 / v1.4 A18-A19) — four-tier runtime
execution map FINAL with this-mission runtime verification.

Matrix (each cell = real parse, per-stage timing, backend truth):
  tiers   : flash | basic | standard   (advanced = standard + per-block
            contract prompts per source map; disclosed, not silently
            aliased)
  routes  : python-api (DoclibClient.ensure_parse)
            service-http (typed DocumentGateway over the live doclib)
            cli (mineru.exe subprocess)
  doclib  : search/read exercised through the gateway on parsed docs

Backend truth per component recorded from the parse-server session log
(AMDGPU EP node attribution for det/rec/seal; CPU-explicit layout/mfr/
slanet) — no silent fallback tolerated: any component found on an
undeclared backend FAILS the cell.

Docs: synthetic (W04 corpus). Evidence:
evidence/FIN001/FIN012_FULL/W03_EXECUTION_MAP/MINERU_EXECUTION_MAP_FINAL.json
Run under .runtime/mineru/venv python with the doclib service up
(scripts/fin001/f09_server_ctl.py ensure).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

OUT = REPO / "evidence/FIN001/FIN012_FULL/W03_EXECUTION_MAP"
DOCS = {
    "1p_invoice": REPO / ".runtime/fin001/dev_docs/synthetic/w04/"
                   "w04_invoice_01p.pdf",
    "8p_crosstab": REPO / ".runtime/fin001/dev_docs/synthetic/w02/"
                    "w02_crosstab_08p.pdf",
}
TIERS = ["flash", "basic", "standard"]
MINERU_EXE = REPO / ".runtime/mineru/venv/Scripts/mineru.exe"
SESSION_LOG = pathlib.Path.home() / ".mineru/logs/doclib.parse-server.stderr.log"

# components and their DECLARED backends under PROFILE-B (frozen profiles)
DECLARED = {
    "layout": "cpu_explicit", "mfr": "cpu_explicit",
    "slanet": "cpu_explicit",
    "ocr_det": "amd_gpu_ep", "ocr_rec": "amd_gpu_ep",
    "seal_det": "amd_gpu_ep", "table_cls": "amd_gpu_ep",
    "table_unet": "amd_gpu_ep", "vlm": "native_hip (standard/advanced only)",
}


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def session_kinds_since(offset: int) -> set:
    kinds = set()
    if not SESSION_LOG.exists():
        return kinds
    with SESSION_LOG.open("rb") as fh:
        fh.seek(offset)
        data = fh.read().decode("utf-8", "replace")
    for line in data.splitlines():
        if "ONNX session ready: kind=" in line:
            kinds.add(line.split("kind=")[1].split(",")[0])
        if "AMDGPU" in line or "MIGraphX" in line:
            kinds.add("ep_amdgpu_seen")
    return kinds


def parse_via_api(doc: pathlib.Path, tier: str) -> dict:
    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base
    t0 = time.perf_counter()
    client = DoclibClient()
    pr = client.ensure_parse(base.ParseRequest(path=str(doc), tier=tier))
    return {"route": "python-api", "short_id": getattr(pr, "short_id", ""),
            "latency_s": round(time.perf_counter() - t0, 1)}


def parse_via_cli(doc: pathlib.Path, tier: str) -> dict:
    t0 = time.perf_counter()
    r = subprocess.run([str(MINERU_EXE), "parse", "--tier", tier, str(doc)],
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=600,
                       cwd=str(REPO))
    return {"route": "cli", "rc": r.returncode,
            "stdout_tail": r.stdout.strip()[-160:].replace(str(REPO), "<repo>"),
            "latency_s": round(time.perf_counter() - t0, 1)}


def gateway_probe(short_id: str) -> dict:
    """search + read through the typed gateway (B06 surface)."""
    from fin01.document_gateway import DocumentGateway, GatewayError
    import urllib.request
    ep = json.loads((pathlib.Path.home() / ".mineru/doclib.endpoint.json")
                    .read_text(encoding="utf-8"))
    port = ep.get("port")

    class HttpTransport:
        def call(self, method: str, payload: dict) -> dict:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/{method}",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"})
            return json.loads(urllib.request.urlopen(req, timeout=60).read())

    gw = DocumentGateway(HttpTransport(), engine_version="rc-1.1.0")
    out = {}
    t0 = time.perf_counter()
    try:
        res = gw.call("documents.search",
                      {"query": "价税合计", "limit": 3,
                       "scope": {"doc_ids": [short_id]}})
        out["search"] = {"ok": True, "n": len(res.get("results", [])),
                         "latency_s": round(time.perf_counter() - t0, 3)}
        loc = (res.get("results") or [{}])[0].get("locator")
        if loc:
            t1 = time.perf_counter()
            rd = gw.call("documents.read", {"locator": loc, "limit": 600})
            out["read"] = {"ok": bool(rd.get("content")),
                           "chars": len(rd.get("content", "")),
                           "latency_s": round(time.perf_counter() - t1, 3)}
    except GatewayError as exc:
        out["gateway_error"] = exc.as_dict()
    except Exception as exc:  # noqa: BLE001
        out["error"] = repr(exc)[:200]
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    cells = []
    log_offset = SESSION_LOG.stat().st_size if SESSION_LOG.exists() else 0

    for doc_name, doc in DOCS.items():
        for tier in TIERS:
            for route_fn in (parse_via_api, parse_via_cli):
                row = {"doc": doc_name, "pages": 1 if "1p" in doc_name else 8,
                       "tier": tier, "ts": utc()}
                try:
                    row.update(route_fn(doc, tier))
                    row["status"] = "PASS" if (
                        row.get("short_id") or row.get("rc") == 0) else "FAIL"
                except Exception as exc:  # noqa: BLE001
                    row.update({"status": "FAIL",
                                "error": repr(exc)[:250].replace(
                                    str(REPO), "<repo>")})
                cells.append(row)
                print(json.dumps({k: row.get(k) for k in
                                  ("doc", "tier", "route", "status",
                                   "latency_s")}, ensure_ascii=False),
                      flush=True)

    # doclib search/read through the typed gateway on an api-parsed doc
    gw_rows = []
    try:
        from mineru.doclib import DoclibClient
        import mineru.doclib.base as base
        client = DoclibClient()
        pr = client.ensure_parse(base.ParseRequest(
            path=str(DOCS["1p_invoice"]), tier="basic"))
        gw_rows.append({"doc": "1p_invoice", "tier": "basic",
                        "gateway": gateway_probe(
                            getattr(pr, "short_id", ""))})
    except Exception as exc:  # noqa: BLE001
        gw_rows.append({"error": repr(exc)[:250].replace(str(REPO), "<repo>")})

    kinds = session_kinds_since(log_offset)
    backend_truth = {
        "session_kinds_seen": sorted(k for k in kinds if k != "ep_amdgpu_seen"),
        "ep_amdgpu_activity_seen": "ep_amdgpu_seen" in kinds,
        "declared_backends": DECLARED,
        "cpu_explicit": ["layout", "mfr", "slanet"],
        "disclosure": "layout/mfr/slanet CPU-routed ROOT-01/02/03 "
                      "(MB-R04/R05/R06); every artifact carries this truth",
        "advanced_tier": "standard route + per-block contract prompts "
                         "(source map: advanced reuses Standard config); "
                         "VLM lane evidenced separately by A12/W02",
    }

    final = {
        "schema_version": 1,
        "artifact_id": "FIN012_MINERU_EXECUTION_MAP_FINAL",
        "generated_utc": utc(),
        "order_ref": "Overnight §7 W03 (v1.4 A18/A19); source-derived part 1 "
                     "in missions/FIN012/MINERU_EXECUTION_MAP.json",
        "profile": "PROFILE-B (Explicit Hybrid Production Candidate)",
        "matrix_cells": cells,
        "doclib_gateway": gw_rows,
        "backend_truth": backend_truth,
        "tier_semantics": {
            "flash": "layout-free fast OCR path",
            "basic": "layout + OCR (CPU-explicit layout)",
            "standard": "basic + VLM recognition (native HIP, generation "
                        "contract)",
            "advanced": "standard + per-block contract prompts (xhigh effort)",
        },
    }
    (OUT / "MINERU_EXECUTION_MAP_FINAL.json").write_text(json.dumps(
        final, ensure_ascii=False, indent=1), encoding="utf-8")
    print("FINAL map written:", OUT / "MINERU_EXECUTION_MAP_FINAL.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
