"""FIN01.2 F03.2 experiment: does the AMDGPU EP provider-option `cache_dir`
enable a persistent MIGraphX compile cache that eliminates the per-shape
recompile cost across processes?

Background: the EP DLL parses provider options (ProviderOptionsParser) and
contains `cache_dir` and `mxr_cache` strings. FIN01.1 pinned ocr_det/seal_det
to CPU because per-shape MIGraphX recompiles cost 36-63 s per crop in the
managed engine. If a persistent kernel cache works, the first inference per
distinct shape in a WARM process should drop to near warm-inference latency.

Method (one component per process; probe-selected single device; mirrors the
FIN01.1 hook registration route):
  cold: cache dir emptied; per shape, time first run (compile+exec) and a
        second run (warm).
  warm: same cache dir after a cold run; fresh process; same shapes.
  none: provider options {} (FIN01.1 baseline behavior).
Also probes option VALIDATION: a bogus option must be rejected (proving the
option string actually reaches the EP parser, not silently ignored).

Writes a JSON record; prints a compact table. Deterministic inputs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[3]
MODELS = {
    "ocr_det": REPO / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx",
    "seal_det": REPO / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/seal_PP-OCRv4_det_infer.onnx",
}
DEFAULT_CACHE = REPO / ".runtime/fin001/f03_migx_cache"
OUT_DIR = REPO / "evidence" / "FIN001" / "FIN012"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def register_ep():
    import onnxruntime as ort
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ep = pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll"
    ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))
    amd = [d for d in ort.get_ep_devices() if d.ep_name == "AMDGPUExecutionProvider"]
    if not amd:
        raise RuntimeError("no AMDGPU EP devices")
    return ort, amd


def probe_device(ort, amd):
    """Keep the first device that executes a minimal Add model (FIN01.1:
    duplicated DXGI adapters can carry invalid HIP ordinals)."""
    import onnx
    from onnx import helper as h, TensorProto as tp, numpy_helper as nh
    g = h.make_graph([h.make_node("Add", ["x", "b"], ["y"])], "p",
                     [h.make_tensor_value_info("x", tp.FLOAT, [4])],
                     [h.make_tensor_value_info("y", tp.FLOAT, [4])],
                     [nh.from_array(np.ones(4, np.float32), "b")])
    m = h.make_model(g, opset_imports=[h.make_opsetid("", 17)])
    m.ir_version = 9
    tmp = pathlib.Path(os.environ.get("TEMP", ".")) / "f03_probe.onnx"
    onnx.save(m, str(tmp))
    for d in amd:
        try:
            so = ort.SessionOptions()
            so.add_provider_for_devices([d], {})
            s = ort.InferenceSession(str(tmp), so)
            s.run(None, {"x": np.ones(4, np.float32)})
            return d
        except Exception:
            continue
    raise RuntimeError("no executable AMDGPU device")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=sorted(MODELS), default="ocr_det")
    ap.add_argument("--phase", choices=["cold", "warm", "none", "validate"], default="cold")
    ap.add_argument("--cache-dir", default=str(DEFAULT_CACHE))
    ap.add_argument("--shapes", default="960x960,736x1280,512x640,224x2240,1920x1088,64x64")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    model = MODELS[args.model]
    if not model.exists():
        raise SystemExit(f"model missing: {model}")
    cache = pathlib.Path(args.cache_dir)

    ort, amd = register_ep()
    dev = probe_device(ort, amd)

    options: dict = {}
    phase = args.phase
    if phase == "cold":
        if cache.exists():
            shutil.rmtree(cache)
        cache.mkdir(parents=True, exist_ok=True)
        options = {"cache_dir": str(cache)}
    elif phase == "warm":
        if not cache.exists():
            raise SystemExit("warm phase requires an existing cache dir (run cold first)")
        options = {"cache_dir": str(cache)}
    elif phase == "validate":
        # bogus option must be REJECTED at session creation or first real
        # run, proving options reach the EP parser
        results = {"phase": "validate"}
        so = ort.SessionOptions()
        try:
            so.add_provider_for_devices([dev], {"bogus_option_xyz": "1"})
            s = ort.InferenceSession(str(model), so)
            x = np.zeros((1, 3, 64, 64), np.float32)
            s.run(None, {s.get_inputs()[0].name: x})
            results["bogus_option"] = "ACCEPTED (options NOT validated)"
        except Exception as exc:
            results["bogus_option"] = f"REJECTED: {str(exc)[:160]}"
        print(json.dumps(results, indent=1))
        out = pathlib.Path(args.out) if args.out else (
            OUT_DIR / f"F03_EPCACHE_VALIDATE_{args.model}.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(
            {"schema_version": 1, "generated_utc": utc_now(),
             "model": model.name, "phase": "validate", "results": results},
            indent=1) + "\n", encoding="utf-8")
        return 0

    shapes = []
    for tok in args.shapes.split(","):
        h, w = (int(x) for x in tok.lower().split("x"))
        shapes.append((h, w))

    so = ort.SessionOptions()
    so.log_severity_level = 3
    so.add_provider_for_devices([dev], options)
    t_sess0 = time.perf_counter()
    sess = ort.InferenceSession(str(model), so)
    t_sess = time.perf_counter() - t_sess0
    iname = sess.get_inputs()[0].name

    rows = []
    rng = np.random.default_rng(20261202)
    for (h, w) in shapes:
        x = rng.standard_normal((1, 3, h, w)).astype(np.float32) * 0.1 + 0.45
        t0 = time.perf_counter()
        y = sess.run(None, {iname: x})
        t_first = time.perf_counter() - t0
        t0 = time.perf_counter()
        y2 = sess.run(None, {iname: x})
        t_warm = time.perf_counter() - t0
        y0 = np.asarray(y[0])
        rows.append({
            "shape": [h, w], "t_first_s": round(t_first, 3),
            "t_warm_s": round(t_warm, 3),
            "out_shape": list(y0.shape),
            "out_finite": bool(np.isfinite(y0).all()),
            "repeatable": bool(np.array_equal(np.asarray(y[0]), np.asarray(y2[0]))),
        })
        print(f"{h:>5}x{w:<5} first={t_first:8.3f}s warm={t_warm:7.3f}s "
              f"out={list(y0.shape)} finite={rows[-1]['out_finite']}", flush=True)

    rec = {
        "schema_version": 1,
        "artifact_id": "FIN012_F03_EPCACHE_PROBE",
        "generated_utc": utc_now(),
        "model": model.name,
        "model_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
        "phase": phase,
        "provider_options": ({k: str(pathlib.Path(v).resolve()).replace(str(REPO), "<repo>")
                                for k, v in options.items()}) if options else "(none: FIN01.1 baseline)",
        "cache_dir_listing": sorted(p.name for p in cache.iterdir())[:12] if cache.exists() else [],
        "session_create_s": round(t_sess, 3),
        "providers": sess.get_providers(),
        "rows": rows,
        "sum_first_s": round(sum(r["t_first_s"] for r in rows), 3),
        "sum_warm_s": round(sum(r["t_warm_s"] for r in rows), 3),
    }
    out = pathlib.Path(args.out) if args.out else (
        OUT_DIR / f"F03_EPCACHE_{phase.upper()}_{args.model}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print("SUM first:", rec["sum_first_s"], "s | warm:", rec["sum_warm_s"], "s")
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
