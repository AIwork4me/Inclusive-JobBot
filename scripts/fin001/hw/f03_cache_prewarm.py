"""FIN01.2 F03: one-time MIGraphX cache pre-warm for the det bucket
vocabulary.

With the FIN01.2 hook's /128 round-up snap, ocr_det inputs live on a bounded
ladder (multiples of 128, min 128, max-side cap 4000; in practice the 960
max-limit concentrates shapes near 960). This script compiles the practical
vocabulary once so later pipeline runs are always warm (~0.4 s first hit per
process, 2-9 ms steady-state).

Practical set: for max-side-limited det (limit 960), the post-limit dims are
<= 960, snapped up to /128: H, W in {128..960 step 128}; both orientations
are covered because (H,W) pairs are enumerated exhaustively within the cap.
Also warms a few >960 shapes for the seal min-limit route (736 min side).

Deterministic random inputs; writes timings to evidence.
"""

from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import pathlib
import subprocess
import sys
import time

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[3]
MODELS = {
    "ocr_det": REPO / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx",
    "seal_det": REPO / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/seal_PP-OCRv4_det_infer.onnx",
}
CACHE = REPO / ".runtime" / "fin001" / "f03_migx_cache"
OUT_DIR = REPO / "evidence" / "FIN001" / "FIN012"
LADDER = [128 * k for k in range(1, 9)]  # 128..1024


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="ocr_det,seal_det")
    ap.add_argument("--max-shapes", type=int, default=64,
                    help="cap on distinct shapes per model (0 = all ladder pairs)")
    args = ap.parse_args()

    import onnxruntime as ort
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ep = pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll"
    ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))

    import onnx
    from onnx import helper as h, TensorProto as tp, numpy_helper as nh
    g = h.make_graph([h.make_node("Add", ["x", "b"], ["y"])], "p",
                     [h.make_tensor_value_info("x", tp.FLOAT, [4])],
                     [h.make_tensor_value_info("y", tp.FLOAT, [4])],
                     [nh.from_array(np.ones(4, np.float32), "b")])
    m = h.make_model(g, opset_imports=[h.make_opsetid("", 17)])
    m.ir_version = 9
    tmp = pathlib.Path(__import__("tempfile").gettempdir()) / "f03w_probe.onnx"
    onnx.save(m, str(tmp))
    dev = None
    for d in [d for d in ort.get_ep_devices() if d.ep_name == "AMDGPUExecutionProvider"]:
        try:
            so = ort.SessionOptions()
            so.add_provider_for_devices([d], {})
            s = ort.InferenceSession(str(tmp), so)
            s.run(None, {"x": np.ones(4, np.float32)})
            dev = d
            break
        except Exception:
            continue
    if dev is None:
        raise SystemExit("no executable AMDGPU device")

    CACHE.mkdir(parents=True, exist_ok=True)
    shapes = [(h, w) for h, w in itertools.product(LADDER, LADDER)
              if h * w <= 1024 * 1024]          # skip absurd slabs
    shapes.sort(key=lambda s: s[0] * s[1])
    if args.max_shapes:
        shapes = shapes[:args.max_shapes]

    rng = np.random.default_rng(2026)
    report = {"generated_utc": utc_now(), "cache": str(CACHE),
              "shapes": [list(s) for s in shapes], "models": {}}
    for name in args.models.split(","):
        model = MODELS[name]
        so = ort.SessionOptions()
        so.log_severity_level = 3
        so.add_provider_for_devices([dev], {"cache_dir": str(CACHE)})
        sess = ort.InferenceSession(str(model), so)
        iname = sess.get_inputs()[0].name
        rows = []
        t_start = time.perf_counter()
        for (hh, ww) in shapes:
            x = (rng.standard_normal((1, 3, hh, ww)) * 0.1 + 0.45).astype(np.float32)
            t0 = time.perf_counter()
            sess.run(None, {iname: x})
            rows.append(round(time.perf_counter() - t0, 3))
        report["models"][name] = {
            "model": model.name,
            "total_s": round(time.perf_counter() - t_start, 1),
            "per_shape_first_s": rows,
        }
        print(f"{name}: {len(shapes)} shapes in {report['models'][name]['total_s']}s "
              f"(max {max(rows)}s, median {sorted(rows)[len(rows)//2]}s)", flush=True)

    out = OUT_DIR / "F03_CACHE_PREWARM.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
