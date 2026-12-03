
import json, pathlib, sys
import numpy as np, onnxruntime as ort
work = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
model = str(work / "canary.onnx"); x = np.frombuffer((work / "input.npy").read_bytes(), np.float32).reshape(8, 64)
res = {"sessions": []}
try:
    ort.register_execution_provider_library("AMDGPUExecutionProvider", (work / "ep_dll.txt").read_text(encoding="utf-8").strip())
    for i in range(4):
        so = ort.SessionOptions(); so.log_severity_level = 3
        s = ort.InferenceSession(model, so, providers=["AMDGPUExecutionProvider", "CPUExecutionProvider"])
        y = s.run(["Y"], {"X": x})[0]
        res["sessions"].append({"i": i, "providers": s.get_providers(), "ok": bool(np.isfinite(y).all())})
        out.write_text(json.dumps(res))
    res["status"] = "COMPLETED_4_SESSIONS"
except Exception as exc:
    res["status"] = "EXCEPTION " + type(exc).__name__ + ": " + str(exc)[:300]
out.write_text(json.dumps(res))
