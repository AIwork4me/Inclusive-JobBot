
import hashlib, json, pathlib, sys
import numpy as np, onnxruntime as ort
work = pathlib.Path(sys.argv[1])
model = str(work / "canary.onnx"); x = np.frombuffer((work / "input.npy").read_bytes(), np.float32).reshape(8, 64)
ort.register_execution_provider_library("AMDGPUExecutionProvider", (work / "ep_dll.txt").read_text(encoding="utf-8").strip())
so = ort.SessionOptions(); so.log_severity_level = 3
s = ort.InferenceSession(model, so, providers=["AMDGPUExecutionProvider", "CPUExecutionProvider"])
y = s.run(["Y"], {"X": x})[0]
print(json.dumps({"providers": s.get_providers(), "digest": hashlib.sha256(np.ascontiguousarray(y).tobytes()).hexdigest()[:16]}))
