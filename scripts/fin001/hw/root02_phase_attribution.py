"""FIN01.2 W06 / ROOT-02 (Overnight order §10) — phase attribution for the
post-Route-B 'invalid vector subscript' failure.

Route B (0-copy Reshape wrappers on the mfr Loop carried inputs) cleared
the loop standard-layout gate; the transformed model then fails with a
distinct MSVC STL error 'invalid vector subscript' (checked-iterator
out-of-range inside a native component). Tonight's bounded question:
WHICH PHASE does it occur in — EP graph compilation (InferenceSession
construction) or first inference run — and does it also appear on the
m1/m4 minimal repros with the same wrapper transform?

Probes (fresh subprocess each; GPU EP):
  1. mfr original            — expect silent CPU fallback (control)
  2. mfr Route-B transformed — expect the vector-subscript failure
  3. m1/m4 minimal repros transformed similarly (if the wrapper generator
     supports them) — bisects model size out of the picture

Evidence: evidence/FIN001/FIN012_FULL/W06_ROOT/root02_phase_attribution.json
Run under .runtime/mineru/venv python.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
MUR = REPO.parent / "MinerU-ROCm" / "missions/FIN012/evidence/m02"
MFR_SRC = (REPO / ".runtime/mineru/models/MinerU-4_models_onnx/"
           "MFR/pp_formulanet_plus_m/PP-FormulaNet_plus-M.onnx")
MODELS = {
    "mfr_original": MFR_SRC,
    # the committed loopstd artifact IS the Route-B transformed model
    # (generator: wraps 15 carried inputs with 0-copy Reshape, saves DST)
    "mfr_routeB_transformed": MUR / "pp_formulanet_plus_m_loopstd.onnx",
}
OUT = REPO / "evidence/FIN001/FIN012_FULL/W06_ROOT"

PROBE = r'''
import json, sys, pathlib, subprocess as sp, traceback
import numpy as np
import onnxruntime as ort
model, out_path = sys.argv[1], sys.argv[2]
res = {"phase": None, "error": None, "providers": None, "n_events": 0}
try:
    loc = sp.run(["powershell","-NoProfile","-Command",
      "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
      capture_output=True, text=True, timeout=60).stdout.strip()
    ep = pathlib.Path(loc)/"ExecutionProvider"/"amdgpu-ep.dll"
    ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))
    devs=[d for d in ort.get_ep_devices() if d.ep_name=="AMDGPUExecutionProvider"]
    so=ort.SessionOptions(); so.log_severity_level=3
    so.add_provider_for_devices([devs[0]], {})
    res["phase"] = "session_create"
    s=ort.InferenceSession(str(model), so)
    res["phase"] = "first_run"
    rng=np.random.default_rng(20261203)
    feeds={i.name: rng.standard_normal(
        [d if isinstance(d,int) else 1 for d in i.shape]).astype(np.float32)
        for i in s.get_inputs()}
    s.run(None, feeds)
    res["phase"] = "completed"
    # node attribution
    try:
        so2=ort.SessionOptions(); so2.enable_profiling=True
        so2.add_provider_for_devices([devs[0]], {})
        s2=ort.InferenceSession(str(model), so2)
        s2.run(None, feeds)
        prof = s2.end_profiling()
        n=0; on_ep=0
        for line in open(prof, encoding="utf-8", errors="replace"):
            if '"Node"' in line:
                n+=1
                if '"amdgpu"' in line.lower() or '"AMDGPU"' in line:
                    on_ep+=1
        res["n_events"]=n; res["on_amdgpu"]=on_ep
    except Exception as e2:
        res["profile_error"]=repr(e2)[:200]
except Exception as e:
    res["error"] = "".join(traceback.format_exception_only(type(e), e))[:400]
json.dump(res, open(out_path,"w"))
'''


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    venv_py = REPO / ".runtime/mineru/venv/Scripts/python.exe"
    import tempfile
    results = []
    candidates = [(n, p) for n, p in MODELS.items() if p.exists()]
    for n, p in MODELS.items():
        if not p.exists():
            results.append({"model": n, "status": "ARTIFACT_MISSING",
                            "path": p.name})
    for name, model in candidates:
        with tempfile.TemporaryDirectory() as td:
            out_j = pathlib.Path(td) / "probe.json"
            pr = subprocess.run(
                [str(venv_py), "-c", PROBE, str(model), str(out_j)],
                capture_output=True, timeout=900)
            rec = {"model": name, "returncode": pr.returncode}
            if out_j.exists():
                rec.update(json.loads(out_j.read_text()))
            else:
                rec["stderr_tail"] = pr.stderr.decode("utf-8",
                                                      "replace")[-300:]
            results.append(rec)
            print(name, "rc=", pr.returncode, "->",
                  rec.get("phase"), rec.get("error", "")[:100], flush=True)

    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_W06_ROOT02_PHASE_ATTRIBUTION",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "question": "does 'invalid vector subscript' occur at EP compile "
                    "(session_create) or run (first_run)?",
        "probes": results,
    }
    hits = [r for r in results if r.get("error") and
            "vector subscript" in r.get("error", "")]
    doc["verdict"] = ("ATTRIBUTED_TO_" +
                      (hits[0]["phase"].upper() if hits else "NOT_REPRODUCED"))
    (OUT / "root02_phase_attribution.json").write_text(json.dumps(
        doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("verdict:", doc["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
