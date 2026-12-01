"""FIN01.1 C01 backend-aware physical admission contract (v2).

The v1 contract (validate_hw_evidence) predates the v0.4.0 spec: it knows one
GPU backend (ROCm_HIP) and one device. The v2 contract binds every admission
claim to a backend identity, run-bound receipts, registered model manifests,
preregistered numeric tolerances and authorization records, and derives every
summary verdict from component records.

Backends (spec v0.4.0 section 1.2):
  WINML_AMDGPU_EP  - Windows ML 2.x AMDGPU Execution Provider (ONNX)
  ROCM102_HIP      - local ROCm 10.2 / HIP engine (llama.cpp HIP or approved)
  NATIVE_CPU       - deterministic native parsing/pre/post-processing
  REFERENCE_CPU    - independent same-input reference execution

A test double (simulated receipt) can never authorize a physical PASS.
"""

from __future__ import annotations

import re
from typing import Any

from .invariants import Finding, _err, ERROR

ALLOWED_BACKENDS: tuple[str, ...] = ("WINML_AMDGPU_EP", "ROCM102_HIP", "NATIVE_CPU", "REFERENCE_CPU")

#: Summary verdict keys of the v2 contract, mapped to the backend a PASS
#: verdict must be derived from.
VERDICT_BACKEND_FAMILIES: dict[str, tuple[str, ...]] = {
    "winml_amdgpu_ep_small_models": ("WINML_AMDGPU_EP",),
    "rocm102_hip_vlm": ("ROCM102_HIP",),
    "native_parsing": ("NATIVE_CPU",),
}

#: Receipt kinds that can witness physical execution on the declared backend.
PHYSICAL_RECEIPT_KINDS: tuple[str, ...] = (
    "ORT_SESSION_PROVIDERS",        # session provider list shows the target EP first
    "ORT_EP_NODE_EXECUTION",        # per-node/partition execution accounting
    "PROFILER_KERNEL",              # profiler kernel witness on the device
    "ENGINE_LOG_OFFLOAD",           # engine log proving layer/tensor placement
    "HIP_MEMORY_RESIDENCY",         # tensor residency on the HIP device
    "DXGI_DEVICE_IDENTITY",         # exact adapter identity used by the session
)

_HEX64 = re.compile(r"[0-9a-f]{64}")


def validate_hw_admission_v2(doc: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    if doc.get("contract_id") != "FIN011_HW_ADMISSION_V2":
        findings.append(_err("FIN01-H2-000", "contract_id",
                             "not a FIN011_HW_ADMISSION_V2 document"))
    if not doc.get("spec_version", "").startswith("FIN-001 v0.4"):
        findings.append(_err("FIN01-H2-000", "spec_version",
                             f"spec binding {doc.get('spec_version')!r} is not FIN-001 v0.4.x"))
    run = doc.get("run") or {}
    run_id = run.get("run_id")
    attempt_id = run.get("attempt_id")
    if not run_id or not attempt_id:
        findings.append(_err("FIN01-H2-001", "run",
                             "admission evidence must bind to a run_id and attempt_id"))

    device = doc.get("device") or {}
    backend = device.get("backend")
    if backend not in ALLOWED_BACKENDS:
        findings.append(_err("FIN01-H2-002", "device.backend",
                             f"backend {backend!r} not in {ALLOWED_BACKENDS}"))
    if backend in ("WINML_AMDGPU_EP", "ROCM102_HIP"):
        for field in ("dxgi_luid", "gfx_target", "marketing_name", "vram_bytes"):
            if not device.get(field):
                findings.append(_err("FIN01-H2-002", f"device.{field}",
                                     f"GPU backend {backend} requires exact device identity"))
        if device.get("gfx_target") != "gfx1100":
            findings.append(_err("FIN01-H2-002", "device.gfx_target",
                                 f"gfx target {device.get('gfx_target')!r} is not gfx1100"))

    # Disallowed routes must be declared explicitly, never silently absent.
    routes = {r.get("route") for r in (doc.get("disallowed_routes") or [])}
    for required in ("VULKAN_LEARNED", "DIRECTML_LEARNED", "REMOTE_INFERENCE", "CPU_LEARNED_SUBSTITUTE"):
        if required not in routes:
            findings.append(_err("FIN01-H2-003", "disallowed_routes",
                                 f"route {required} must be explicitly declared disallowed"))

    registered: dict[str, dict[str, Any]] = {}
    for m in (doc.get("registered_models") or []):
        digest = m.get("sha256")
        if digest in registered:
            findings.append(_err("FIN01-H2-004", "registered_models",
                                 f"duplicate registered model digest {digest}"))
        if digest:
            registered[digest] = m

    auth = doc.get("authorization") or {}
    combined = (doc.get("verdicts") or {}).get("combined", "")
    claims_go = combined.endswith("_GO")

    seen_ids: dict[str, int] = {}
    backend_components: dict[str, list[tuple[str, str | None]]] = {b: [] for b in ALLOWED_BACKENDS}
    any_physical_pass = False
    for idx, comp in enumerate(doc.get("components") or []):
        where = f"components[{idx}]"
        cid = comp.get("component_id")
        if cid in seen_ids:
            findings.append(_err("FIN01-H2-005", where,
                                 f"duplicate component_id {cid!r}"))
        elif cid:
            seen_ids[cid] = idx
        cbackend = comp.get("backend")
        if cbackend not in ALLOWED_BACKENDS:
            findings.append(_err("FIN01-H2-006", where,
                                 f"{cid}: backend {cbackend!r} not allowed"))
        if cid and cbackend in backend_components:
            backend_components[cbackend].append((str(cid), comp.get("verdict")))

        verdict = comp.get("verdict")
        learned = bool(comp.get("is_learned_model"))
        if verdict == "PASS" and learned:
            any_physical_pass = True
            # digest binding to a registered manifest closes the C00-V12 gap
            digest = comp.get("model_artifact_sha256")
            if not isinstance(digest, str) or not _HEX64.fullmatch(digest):
                findings.append(_err("FIN01-H2-007", where,
                                     f"{cid}: learned PASS without a 64-hex model digest"))
            elif digest not in registered:
                findings.append(_err("FIN01-H2-007", where,
                                     f"{cid}: model digest {digest[:16]}… is not registered in "
                                     "registered_models; substituted artifacts are inadmissible"))
            for label in ("input_digest", "output_digest"):
                v = comp.get(label)
                if not isinstance(v, str) or not _HEX64.fullmatch(v):
                    findings.append(_err("FIN01-H2-007", where,
                                         f"{cid}: {label} must be a 64-hex digest"))

            receipts = comp.get("receipts") or []
            physical = [r for r in receipts
                        if r.get("kind") in PHYSICAL_RECEIPT_KINDS and r.get("simulated") is False]
            if not receipts:
                findings.append(_err("FIN01-H2-008", where,
                                     f"{cid}: learned PASS without execution receipts"))
            else:
                if not physical:
                    findings.append(_err("FIN01-H2-008", where,
                                         f"{cid}: no physical (non-simulated) receipt; "
                                         "a test double never authorizes physical PASS"))
                for r in receipts:
                    if r.get("run_id") != run_id or r.get("attempt_id") != attempt_id:
                        findings.append(_err("FIN01-H2-008", where,
                                             f"{cid}: receipt {r.get('kind')!r} not bound to "
                                             f"run {run_id!r}/attempt {attempt_id!r}"))
                    if r.get("backend") not in (None, cbackend):
                        findings.append(_err("FIN01-H2-008", where,
                                             f"{cid}: receipt backend {r.get('backend')!r} "
                                             f"contradicts component backend {cbackend!r}"))

            parity = comp.get("numeric_parity") or {}
            if parity.get("reference_backend") != "REFERENCE_CPU":
                findings.append(_err("FIN01-H2-009", where,
                                     f"{cid}: learned PASS requires an independent REFERENCE_CPU "
                                     "same-input comparison"))
            if parity.get("tolerance_preregistered") is not True:
                findings.append(_err("FIN01-H2-009", where,
                                     f"{cid}: numeric tolerance was not preregistered"))
            if parity.get("within_tolerance") is not True:
                findings.append(_err("FIN01-H2-009", where,
                                     f"{cid}: outputs not within the preregistered tolerance"))
            if parity.get("task_output_match") is not True:
                findings.append(_err("FIN01-H2-009", where,
                                     f"{cid}: decoded task outputs do not match the reference"))
        if verdict == "PASS" and comp.get("output_schema_valid") is not True:
            findings.append(_err("FIN01-H2-010", where,
                                 f"{cid}: PASS requires output_schema_valid=True"))

    # summary verdicts derive from component records, by backend family
    verdicts = doc.get("verdicts") or {}
    for key, backends in VERDICT_BACKEND_FAMILIES.items():
        if verdicts.get(key) != "PASS":
            continue
        fam = [(cid, v) for b in backends for cid, v in backend_components[b]]
        if not fam:
            findings.append(_err("FIN01-H2-011", f"verdicts.{key}",
                                 "PASS claimed with no component records on the required backend"))
        elif any(v in ("BLOCKED", "FAIL") for _c, v in fam):
            findings.append(_err("FIN01-H2-011", f"verdicts.{key}",
                                 f"PASS claimed while family components are BLOCKED/FAIL: "
                                 f"{[(c, v) for c, v in fam if v in ('BLOCKED', 'FAIL')]}"))
        elif not any(v == "PASS" for _c, v in fam):
            findings.append(_err("FIN01-H2-011", f"verdicts.{key}",
                                 f"PASS claimed but no family component passed: {fam}"))

    for idx, ctl in enumerate(doc.get("controls") or []):
        if ctl.get("verdict") != "PASS" or ctl.get("simulated") is not True:
            findings.append(_err("FIN01-H2-012", f"controls[{idx}]",
                                 f"negative control {ctl.get('control_id')!r} must be simulated "
                                 "(a control) and PASS"))

    if any_physical_pass or claims_go:
        if auth.get("machine_owner") != "GRANTED":
            findings.append(_err("FIN01-H2-013", "authorization.machine_owner",
                                 "physical PASS without recorded machine-owner authorization"))
        if claims_go and not auth.get("gpu_ownership") == "SINGLE_WRITER":
            findings.append(_err("FIN01-H2-013", "authorization.gpu_ownership",
                                 "combined GO requires single-writer GPU ownership recorded"))
        if claims_go:
            dc = (doc.get("host") or {}).get("driver_compliance") or {}
            if dc.get("matches_official_requirement") is not True:
                findings.append(_err("FIN01-H2-013", "host.driver_compliance",
                                     "combined GO requires declared official driver compliance"))

    if claims_go and any(f.severity == ERROR for f in findings):
        findings.append(_err("FIN01-H2-014", "verdicts.combined",
                             "combined GO claimed while component-level evidence has errors"))
    return findings
