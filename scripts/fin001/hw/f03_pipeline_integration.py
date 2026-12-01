"""FIN01.2 F03.3: pipeline-level integration check for the det-on-EP route.

Runs ONE synthetic document through the real MinerU direct engine in a fresh
process with the FIN01.2 hook active (FIN012_AMDGPU_ROUTE=1), capturing:

* the hook route log (every component's provider, incl. ocr_det/seal_det on
  AMDGPU EP + cache_dir),
* per-stage timing (parse wall time),
* the det shape distribution actually seen (FIN012_DET_SHAPE_LOG),
* structured output sanity (pages/blocks),
* comparison against the same document parsed with the route DISABLED
  (MinerU defaults = CPU det) for output-structure parity.

Two fresh subprocesses (GPU route on / off); no in-process mixing.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[3]
VENV_PY = REPO / ".runtime/mineru/venv/Scripts/python.exe"
CHILD = REPO / "scripts/fin001/f02_child_parse.py"
CACHE = REPO / ".runtime/fin001/f03_migx_cache"

BASE_ENV = {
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


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_child(doc: pathlib.Path, tier: str, run_id: str, attempt: str,
              out: pathlib.Path, route: bool, shape_log: pathlib.Path | None,
              timeout: int = 900) -> dict:
    env = dict(BASE_ENV)
    env.pop("FIN011_AMDGPU_ROUTE", None)
    if route:
        env["FIN012_AMDGPU_ROUTE"] = "1"
        env["FIN012_MIGX_CACHE_DIR"] = str(CACHE)
        if shape_log:
            env["FIN012_DET_SHAPE_LOG"] = str(shape_log)
    proc = subprocess.run(
        [str(VENV_PY), "-u", str(CHILD), str(doc), tier, str(out), run_id, attempt],
        capture_output=True, text=True, timeout=timeout, env=env, cwd=str(REPO))
    rec = {"returncode": proc.returncode, "stdout": proc.stdout[-4000:]}
    if out.is_file():
        try:
            rec["child"] = json.loads(out.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            rec["child_parse_error"] = True
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True, help="path to a synthetic document")
    ap.add_argument("--tier", default="basic")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    doc = pathlib.Path(args.doc)
    if not doc.exists():
        raise SystemExit(f"document missing: {doc}")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="fin012_f033_"))
    off_json = tmp / "off.json"
    on_json = tmp / "on.json"
    slog = tmp / "shapes.log"

    print("[1/2] route OFF (MinerU defaults: CPU det) ...", flush=True)
    off = run_child(doc, args.tier, "F033-OFF", "a001", off_json, False, None)
    print("     rc", off["returncode"],
          "status", (off.get("child") or {}).get("status"),
          "pages", (off.get("child") or {}).get("pages"),
          f"{(off.get('child') or {}).get('seconds')}s", flush=True)

    print("[2/2] route ON (FIN012 hook: det on AMDGPU EP + cache_dir) ...", flush=True)
    on = run_child(doc, args.tier, "F033-ON", "a001", on_json, True, slog)
    print("     rc", on["returncode"],
          "status", (on.get("child") or {}).get("status"),
          "pages", (on.get("child") or {}).get("pages"),
          f"{(on.get('child') or {}).get('seconds')}s", flush=True)

    shapes = []
    if slog.exists():
        for line in slog.read_text(encoding="utf-8").splitlines():
            parts = line.split(",")
            if len(parts) == 4:
                shapes.append([int(x) for x in parts])

    rec = {
        "schema_version": 1,
        "artifact_id": "FIN012_F03_PIPELINE_INTEGRATION",
        "generated_utc": utc_now(),
        "document": str(doc.relative_to(REPO)) if str(doc).startswith(str(REPO))
        else "<external>",
        "tier": args.tier,
        "route_off": {"rc": off["returncode"],
                      "child": {k: (off.get("child") or {}).get(k)
                                for k in ("status", "pages", "blocks",
                                          "middle_chars", "seconds", "error")}},
        "route_on": {"rc": on["returncode"],
                     "stdout_route_lines": [l for l in on["stdout"].splitlines()
                                            if "fin012-amdgpu" in l],
                     "child": {k: (on.get("child") or {}).get(k)
                               for k in ("status", "pages", "blocks",
                                         "middle_chars", "seconds", "error")}},
        "det_shapes_seen": shapes,
        "det_shape_distinct": len({(s[2], s[3]) for s in shapes}),
        "parity": {
            "same_page_count": ((off.get("child") or {}).get("pages")
                                == (on.get("child") or {}).get("pages")),
            "same_status": ((off.get("child") or {}).get("status")
                            == (on.get("child") or {}).get("status")),
        },
    }
    out = pathlib.Path(args.out) if args.out else (
        REPO / "evidence/FIN001/FIN012/F03_PIPELINE_INTEGRATION.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print("routes:", rec["route_on"]["stdout_route_lines"])
    print("shapes:", rec["det_shape_distinct"], "distinct")
    print("parity:", rec["parity"])
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
