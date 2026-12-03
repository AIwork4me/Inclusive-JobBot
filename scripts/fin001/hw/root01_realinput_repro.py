"""FIN01.2 W06 / ROOT-01 (Overnight order §10) — real-input PP-DocLayoutV2
AV reproduction under the AMDGPU EP.

Predecessor F04 bisected the layout graph with RANDOM feeds (never
reproduced the production 0xC0000005). Order W06/ROOT-01: use REAL input
tensors produced by the actual image preprocessing (RGB -> bicubic resize
800x800 -> float32 x 1/255, per mineru pp_doclayoutv2 + inference.yml).

Fresh subprocess per probe (native AV kills the process). Feeds come from
rendered SYNTHETIC pages (authorized; realistic document statistics, not
random noise).

Evidence: evidence/FIN001/FIN012_FULL/W06_ROOT/root01_realinput_repro.json
Run under .runtime/mineru/venv python.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[3]
MODEL = (REPO / ".runtime/mineru/home/models/MinerU-4_models_onnx/Layout/"
         "PP-DocLayoutV2/inference.onnx")
OUT = REPO / "evidence/FIN001/FIN012_FULL/W06_ROOT"
PAGES = [
    ".runtime/fin001/dev_docs/synthetic/w04/w04_invoice_01.pdf",
    ".runtime/fin001/dev_docs/synthetic/w02/w02_crosstab_08p.pdf",
    ".runtime/fin001/dev_docs/synthetic/w04/w04_bankflow_01.pdf",
    ".runtime/fin001/dev_docs/synthetic/w04/w04_contract_01.pdf",
]

PROBE = r'''
import json, sys, pathlib, subprocess as sp
import numpy as np
import onnxruntime as ort
model, npz_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
loc = sp.run(["powershell","-NoProfile","-Command",
  "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
  capture_output=True, text=True, timeout=60).stdout.strip()
ep = pathlib.Path(loc)/"ExecutionProvider"/"amdgpu-ep.dll"
ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))
devs=[d for d in ort.get_ep_devices() if d.ep_name=="AMDGPUExecutionProvider"]
res={"rc":None}
try:
    so=ort.SessionOptions(); so.log_severity_level=3
    so.add_provider_for_devices([devs[0]], {})
    s=ort.InferenceSession(model, so)
    feeds=np.load(npz_path)
    out=s.run(None, {i.name: feeds[i.name] for i in s.get_inputs()
                     if i.name in feeds})
    res["rc"]=0; res["output_shapes"]=[list(o.shape) for o in out[:2]]
except Exception as e:
    res["rc"]=None; res["error"]=repr(e)[:300]
json.dump(res, open(out_path,"w"))
'''

BUILD = r'''
import sys, pathlib
import numpy as np
from PIL import Image
import pypdfium2 as pdfium
repo = pathlib.Path(sys.argv[1]); npz = sys.argv[2]; pages = sys.argv[3:]
tensors = []
for spec in pages:
    pdf_path, idx = spec.rsplit("#", 1)
    pdf = pdfium.PdfDocument(str(repo / pdf_path))
    img = pdf[int(idx)].render(scale=1.5).to_pil().convert("RGB")
    img = img.resize((800, 800), Image.BICUBIC)
    arr = np.asarray(img, dtype=np.float32) * (1.0 / 255.0)
    tensors.append(arr.transpose(2, 0, 1)[None, ...])   # 1,3,800,800
np.savez(npz, image=np.concatenate(tensors, 0))
print("built", len(tensors), "real-input tensors")
'''


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    venv_py = REPO / ".runtime/mineru/venv/Scripts/python.exe"
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        npz = td / "real_inputs.npz"
        r = subprocess.run([str(venv_py), "-c", BUILD, str(REPO), str(npz)]
                           + [f"{p}#0" for p in PAGES],
                           capture_output=True, text=True, timeout=300)
        print(r.stdout.strip() or r.stderr[-200:])
        if not npz.exists():
            print("input build failed"); return 1
        recs = []
        for i in range(len(PAGES)):
            one = td / f"one_{i}.npz"
            import numpy as np  # build per-page npz
            data = np.load(npz)
            np.savez(one, image=data["image"][i:i + 1])
            out_j = td / f"probe_{i}.json"
            pr = subprocess.run(
                [str(venv_py), "-c", PROBE, str(MODEL), str(one), str(out_j)],
                capture_output=True, timeout=600)
            rec = {"page": PAGES[i], "returncode": pr.returncode,
                   "av": pr.returncode == -1073741819}
            if out_j.exists():
                rec.update(json.loads(out_j.read_text()))
            recs.append(rec)
            print(f"probe {i}: rc={pr.returncode} av={rec['av']} "
                  f"{rec.get('error', rec.get('output_shapes', ''))[:120]}",
                  flush=True)
        # also a batch-of-4 probe (dynamic batch axis)
        out_j = td / "probe_batch.json"
        pr = subprocess.run(
            [str(venv_py), "-c", PROBE, str(MODEL), str(npz), str(out_j)],
            capture_output=True, timeout=600)
        rec = {"page": "BATCH_OF_4", "returncode": pr.returncode,
               "av": pr.returncode == -1073741819}
        if out_j.exists():
            rec.update(json.loads(out_j.read_text()))
        recs.append(rec)
        print(f"probe batch4: rc={pr.returncode} av={rec['av']}", flush=True)

    result = {
        "schema_version": 1,
        "artifact_id": "FIN012_W06_ROOT01_REALINPUT_REPRO",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "preprocessing": "EXACT production path: RGB -> bicubic 800x800 -> "
                         "float32 x 1/255 (pp_doclayoutv2 + inference.yml "
                         "norm_type none, std 1.0)",
        "inputs": PAGES, "probes": recs,
        "verdict": "REPRODUCED" if any(r["av"] for r in recs)
        else "NOT_REPRODUCED_ON_REAL_SYNTHETIC_INPUTS",
        "note": "real production documents remain unauthorized; synthetic "
                "pages carry realistic document statistics (dense text, "
                "tables, banners) unlike F04's random noise feeds",
    }
    (OUT / "root01_realinput_repro.json").write_text(json.dumps(
        result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("verdict:", result["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
