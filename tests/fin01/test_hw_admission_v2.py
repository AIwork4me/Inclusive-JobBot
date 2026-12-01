"""C01 backend-aware physical admission contract (v2) tests.

Includes the C00-V12 closure: a substituted model digest that is not bound
to registered_models must be rejected, and a simulated receipt can never
authorize a physical PASS.
"""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))

from fin01.hw_admission_v2 import validate_hw_admission_v2 as validate  # noqa: E402

SHA_A = "3f1c9a4e7b2d5086" * 4
SHA_B = "c7e2b91d4a6f0352" * 4
OTHER = "e" * 63 + "f"


def receipt(kind="ORT_SESSION_PROVIDERS", **over):
    base = {"kind": kind, "simulated": False, "run_id": "RUN-1", "attempt_id": "ATT-1",
            "backend": "WINML_AMDGPU_EP", "value": "AMDGPUExecutionProvider first"}
    base.update(over)
    return base


def parity(**over):
    base = {"reference_backend": "REFERENCE_CPU", "tolerance_preregistered": True,
            "tolerance": "max_abs_err <= 1e-4", "max_abs_err": 1e-6,
            "within_tolerance": True, "task_output_match": True}
    base.update(over)
    return base


def learned_component(**over):
    base = {
        "component_id": "mineru.onnx.layout",
        "engine": "MinerU",
        "backend": "WINML_AMDGPU_EP",
        "is_learned_model": True,
        "model_artifact_sha256": SHA_A,
        "input_digest": SHA_B,
        "output_digest": SHA_B,
        "output_schema_valid": True,
        "verdict": "PASS",
        "receipts": [receipt()],
        "numeric_parity": parity(),
    }
    base.update(over)
    return base


def doc(**over):
    base = {
        "schema_version": 2,
        "contract_id": "FIN011_HW_ADMISSION_V2",
        "spec_version": "FIN-001 v0.4.0",
        "source_sha": "862ef23",
        "run": {"run_id": "RUN-1", "attempt_id": "ATT-1",
                "started_utc": "2026-12-01T00:00:00Z", "finished_utc": "2026-12-01T00:01:00Z",
                "process_isolation": "dedicated child process"},
        "host": {
            "os_build": "26300", "amd_driver_version": "32.0.99999.9999",
            "machine_owner_authorization": "GRANTED",
            "driver_compliance": {"required_adrenalin_release": "RN-RAD-WIN-26-11-2",
                                  "installed_driver_version": "32.0.99999.9999",
                                  "matches_official_requirement": True},
            "inventory_ref": "evidence/FIN001/FIN011/B00_WINML_ROCM_PREFLIGHT.json",
        },
        "device": {"backend": "WINML_AMDGPU_EP", "marketing_name": "AMD Radeon RX 7900 XTX",
                   "gfx_target": "gfx1100", "dxgi_luid": "00000000-00011baf",
                   "pci_ids": "VEN_1002&DEV_744C", "vram_bytes": 25753026560},
        "runtime": {"packages": [{"name": "onnxruntime", "version": "1.32.0"}],
                    "loaded_libraries": [{"name": "onnxruntime.dll", "path_kind": "APP_LOCAL"},
                                          {"name": "AmdGpuEp.dll", "path_kind": "WINDOWS_ML_MSIX"}],
                    "provider_receipt": {"kind": "ORT_SESSION_PROVIDERS",
                                         "value": ["AMDGPUExecutionProvider", "CPUExecutionProvider"]}},
        "registered_models": [{"name": "PP-DocLayoutV2 onnx", "sha256": SHA_A,
                               "source_url": "https://huggingface.co/opendatalab/MinerU-4_models_onnx",
                               "license": "Apache-2.0 (repo)"}],
        "components": [learned_component()],
        "controls": [{"control_id": "NC-01", "description": "simulated CPU substitution",
                      "simulated": True, "expected": "rejected",
                      "observed": "rejected", "verdict": "PASS"}],
        "disallowed_routes": [
            {"route": "VULKAN_LEARNED", "policy": "not the declared profile"},
            {"route": "DIRECTML_LEARNED", "policy": "not the declared profile"},
            {"route": "REMOTE_INFERENCE", "policy": "local-only execution"},
            {"route": "CPU_LEARNED_SUBSTITUTE", "policy": "CPU never proves GPU admission"},
        ],
        "authorization": {"machine_owner": "GRANTED", "gpu_ownership": "SINGLE_WRITER",
                          "data_use_record": None},
        "verdicts": {"winml_amdgpu_ep_small_models": "PASS", "rocm102_hip_vlm": "NOT_RUN",
                     "native_parsing": "NOT_RUN",
                     "combined": "FIN01_HW_MINERU_AMDGPU_EP_COMPONENT_PASS"},
        "evidence_integrity": {"bound_to_run_id": True, "remote_inference_used": False,
                               "synthetic_telemetry": False, "stale_cache_used": False},
    }
    base.update(over)
    return base


def errors(findings):
    return [f for f in findings if f.severity == "ERROR"]


def codes(findings):
    return [f.code for f in findings]


class HWAdmissionV2Tests(unittest.TestCase):
    def test_baseline_is_clean(self):
        self.assertEqual(errors(validate(doc())), [])

    def test_c00_v12_substituted_model_digest_rejected(self):
        d = doc()
        d["components"][0]["model_artifact_sha256"] = OTHER
        self.assertIn("FIN01-H2-007", codes(errors(validate(d))))

    def test_simulated_receipt_never_authorizes_physical_pass(self):
        d = doc()
        d["components"][0]["receipts"] = [receipt(simulated=True)]
        got = codes(errors(validate(d)))
        self.assertIn("FIN01-H2-008", got)

    def test_receipt_from_other_run_rejected(self):
        d = doc()
        d["components"][0]["receipts"] = [receipt(run_id="RUN-OTHER")]
        self.assertIn("FIN01-H2-008", codes(errors(validate(d))))

    def test_receipt_backend_contradiction_rejected(self):
        d = doc()
        d["components"][0]["receipts"] = [receipt(backend="ROCM102_HIP")]
        self.assertIn("FIN01-H2-008", codes(errors(validate(d))))

    def test_missing_parity_rejected(self):
        d = doc()
        d["components"][0]["numeric_parity"] = {}
        got = codes(errors(validate(d)))
        self.assertIn("FIN01-H2-009", got)

    def test_non_preregistered_tolerance_rejected(self):
        d = doc()
        d["components"][0]["numeric_parity"] = parity(tolerance_preregistered=False)
        self.assertIn("FIN01-H2-009", codes(errors(validate(d))))

    def test_summary_pass_requires_backend_family_components(self):
        d = doc()
        d["verdicts"]["rocm102_hip_vlm"] = "PASS"
        self.assertIn("FIN01-H2-011", codes(errors(validate(d))))

    def test_wrong_backend_rejected(self):
        d = doc()
        d["device"]["backend"] = "CUDA"
        self.assertIn("FIN01-H2-002", codes(errors(validate(d))))

    def test_gpu_backend_requires_device_identity(self):
        d = doc()
        d["device"]["dxgi_luid"] = ""
        self.assertIn("FIN01-H2-002", codes(errors(validate(d))))

    def test_disallowed_routes_must_be_declared(self):
        d = doc()
        d["disallowed_routes"] = d["disallowed_routes"][:2]
        self.assertIn("FIN01-H2-003", codes(errors(validate(d))))

    def test_control_must_be_simulated_and_pass(self):
        d = doc()
        d["controls"][0]["simulated"] = False
        self.assertIn("FIN01-H2-012", codes(errors(validate(d))))

    def test_go_requires_single_writer_and_driver_compliance(self):
        d = doc()
        d["verdicts"]["combined"] = "FIN01_1_PUBLIC_DATA_MINERU_AGENT_FIRST_FOUNDATION_GO"
        d["authorization"]["gpu_ownership"] = "SHARED"
        d["host"]["driver_compliance"]["matches_official_requirement"] = False
        got = codes(errors(validate(d)))
        self.assertIn("FIN01-H2-013", got)
        self.assertIn("FIN01-H2-014", got)

    def test_duplicate_components_rejected(self):
        d = doc()
        d["components"].append(learned_component())
        self.assertIn("FIN01-H2-005", codes(errors(validate(d))))

    def test_historical_v1_contract_untouched(self):
        """v1 evidence keeps validating under the v1 validator; v2 is additive."""
        from fin01.invariants import validate_hw_evidence
        import json
        v1 = json.loads((pathlib.Path(__file__).resolve().parents[2] /
                         "evidence/FIN001/FIN01/HW/HW08_ADMISSION_VERDICT.json").read_text(encoding="utf-8"))
        self.assertEqual([f for f in validate_hw_evidence(v1) if f.severity == "ERROR"], [])


if __name__ == "__main__":
    unittest.main()
