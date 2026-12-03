"""FIN01.2-FULL M02.3 component admission re-run (successor of FIN01.1 B03).

Re-executes the per-component AMDGPU EP admission battery under this mission's
frozen contracts (MODEL_LOCK hashes, one subprocess per component) and writes
to the FIN012_FULL namespace. Reuses the B03 machinery verbatim (import +
output redirect); the predecessor evidence/FIN001/FIN011/B03_*.json stays
immutable.
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

import b03_mineru_small_models_amdgpu as b03  # noqa: E402

OUT_DIR = REPO / "evidence" / "FIN001" / "FIN012_FULL"
OUT = OUT_DIR / "M02_COMPONENT_ADMISSION.json"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    b03.OUT = OUT  # parent-mode record + child tmpdir derive from this
    rc = b03.main([])
    doc = json.loads(OUT.read_text(encoding="utf-8"))
    doc["artifact_id"] = "FIN012_FULL_M02_COMPONENT_ADMISSION"
    doc["mission_gate"] = "M02.3 (re-admission under frozen contracts)"
    doc["predecessor"] = "evidence/FIN001/FIN011/B03_MINERU_SMALL_MODELS_AMDGPU_EP.json (immutable)"
    doc["model_lock"] = "MinerU-ROCm missions/FIN012/MODEL_LOCK.json (frozen 2026-12-03)"
    doc["git"] = {"head": subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(REPO),
        capture_output=True, text=True).stdout.strip()}
    doc["generated_utc"] = dt.datetime.now(dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print("WROTE", OUT.relative_to(REPO))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
