"""Check that masked K and V interventions cover all elements of their target rows."""

from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]


def test_prepare_pairs_zeros_each_masked_element_without_changing_active_or_other_role(tmp_path):
    raw = bytearray()

    def tensor(shape, strides, values, dtype="f16"):
        encoded = struct.pack("<" + ("e" if dtype == "f16" else "f") * len(values), *values)
        result = {"dtype": dtype, "shape": shape, "byte_strides": strides, "view_offset": 0,
                  "capture_offset": len(raw), "byte_count": len(encoded), "sha256": sha256(encoded).hexdigest()}
        raw.extend(encoded)
        return result

    def capture(value):
        q = tensor([2, 1, 1, 1], [4, 8, 8, 8], [1, 2], "f32")
        k = tensor([2, 2, 1, 1], [2, 4, 8, 8], [1, 2, value, value + 1])
        v = tensor([2, 2, 1, 1], [2, 4, 8, 8], [3, 4, value + 2, value + 3])
        mask = tensor([2, 1, 1, 1], [2, 4, 4, 4], [0, float("-inf")])
        return {"read_boundary": "scheduler-post-sync", "operator_parameter_words": [0] * 16,
                "sources": [q, k, v, mask, None]}

    records = [capture(value) for value in (5, 9, 13, 17)]
    report = {"arms": {"Original": {"observed": [{"graph_inputs": [record]} for record in records]}}}
    report_path, raw_path, output = tmp_path / "report.json", tmp_path / "inputs.bin", tmp_path / "output"
    report_path.write_text(json.dumps(report), encoding="utf-8")
    raw_path.write_bytes(raw)
    subprocess.run([sys.executable, str(ROOT / "portability/w7900/ijslm13/prepare_pairs.py"),
                    str(report_path), str(raw_path), str(output)], check=True)
    for variant, roles in (("k", (1,)), ("v", (2,)), ("kv", (1, 2))):
        expected = raw[:]
        for record in records:
            for role in roles:
                begin = record["sources"][role]["capture_offset"] + 4
                expected[begin:begin + 4] = b"\0" * 4
        assert (output / f"masked-{variant}-zeroed.bin").read_bytes() == expected
    result = json.loads((output / "mask-analysis.json").read_bytes())
    for mode in result["modes"].values():
        assert mode["diffs"]["k"]["changed_rows"] == [1]
        assert mode["diffs"]["v"]["changed_rows"] == [1]
