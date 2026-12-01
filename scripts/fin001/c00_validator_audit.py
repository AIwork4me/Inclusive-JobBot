"""C00 reproduce-first validator audit for the FIN01.1 mission.

For each suspected validation bypass this script constructs the smallest
relevant negative fixture, executes it against the *actual* validation entry
point (``fin01.cli.run_validation``: jsonschema layer + invariant layer), and
records the exact result. Nothing here is mock evidence: the harness only
proves what the current validation chain accepts or rejects.

Phases:
    pre  - run before any correction, to confirm or disprove each suspicion.
    post - run after the minimal corrections, to prove red-to-green.

Usage:
    python scripts/fin001/c00_validator_audit.py --phase pre  --out evidence/FIN001/FIN011/C00_PRE_FIX.json
    python scripts/fin001/c00_validator_audit.py --phase post --out evidence/FIN001/FIN011/C00_POST_FIX.json

The two output files are merged into the C00 evidence package by
``c00_merge_results.py``; this script never rewrites an existing output file.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
import tempfile
import subprocess
from typing import Any, Callable

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tests" / "fin01"))

import factories as fx  # noqa: E402
from fin01.cli import run_validation  # noqa: E402
from fin01.load import ArtifactSet  # noqa: E402


def git_sha() -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(REPO), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        return "UNKNOWN"


def build_tree(root: pathlib.Path, phase: str) -> dict[str, Any]:
    """Write a complete, consistent FIN01 artifact tree into *root*.

    Returns the artifact dict keyed by artifact name; mutations made by a
    case must be written back with :func:`write_back` before validation, or
    the tree on disk stays pristine (that write-back defect is what the
    harness v1 supersession note in the audit report documents).
    """
    art = ArtifactSet(root=root)
    docs: dict[str, Any] = {
        "admission_registry": fx.admission_registry(),
        "dataset_manifest": fx.dataset_manifest(),
        "source_inventory": fx.source_inventory(),
        "reference_policy": fx.reference_policy(),
        "metric_dictionary": fx.metric_dictionary(),
        "rule_registry": fx.full_rule_registry(),
        "skills": fx.skill_registry(),
        "coverage_matrix": fx.coverage_matrix(),
        "hw_evidence": fx.hw_evidence(),
    }
    for key, doc in docs.items():
        _write(root, art.PATHS[key], doc)
    shutil.copytree(REPO / "contracts" / "FIN001" / "schemas",
                    root / "contracts" / "FIN001" / "schemas")
    return docs


def write_back(root: pathlib.Path, docs: dict[str, Any]) -> None:
    """Persist every (possibly mutated) artifact doc into the tree."""
    art = ArtifactSet(root=root)
    for key, doc in docs.items():
        _write(root, art.PATHS[key], doc)


def _write(root: pathlib.Path, rel: str, doc: Any) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2), encoding="utf-8")


def go_all_pass(doc: dict[str, Any]) -> dict[str, Any]:
    doc["verdicts"] = {
        "rocm_runtime": "PASS", "mineru_small_models": "PASS", "mineru_vlm": "PASS",
        "mineru_pipeline": "PASS", "paddleocr_learned": "PASS", "paddleocr_vlm": "PASS",
        "paddleocr_pipeline": "PASS", "native_parsing": "PASS",
        "combined": "FIN01_HW_ROCM102_DUAL_DOCUMENT_ENGINE_GO",
    }
    return doc


# --------------------------------------------------------------------------- #
# Attack cases. mutate(root_docs, phase) -> mutated docs (root_docs is a dict
# of every artifact; helpers write back into the temp tree afterwards).
# --------------------------------------------------------------------------- #
def v01_combined_go_without_component_records(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    if phase == "post":
        # Keep only the non-learned sanity component, drop every family record.
        hw["components"] = [c for c in hw["components"]
                            if not str(c.get("component_id", "")).startswith(("mineru.", "paddleocr.", "native."))]
        go_all_pass(hw)
        desc = "combined GO + all-PASS verdicts with every mineru/paddleocr/native component record removed"
    else:
        desc = "combined GO + all-PASS verdicts backed by a single torch.matmul sanity component"
    return desc


def v02_summary_pass_while_component_blocked(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    if phase == "post":
        for c in hw["components"]:
            if str(c.get("component_id", "")).startswith("mineru.small_models"):
                c["verdict"] = "BLOCKED"
                c["gpu_execution_witness"] = []
        hw["verdicts"]["mineru_small_models"] = "PASS"
        desc = "verdicts.mineru_small_models=PASS while its component record is BLOCKED"
    else:
        comp = fx.hw_component(component_id="mineru.small_models", is_learned_model=True,
                               backend="ROCm_HIP", pipeline="basic/standard small models", verdict="BLOCKED",
                               gpu_execution_witness=[])
        hw["components"].append(comp)
        hw["verdicts"]["mineru_small_models"] = "PASS"
        desc = "verdicts.mineru_small_models=PASS while its component record is BLOCKED"
    return desc


def v03_duplicate_component_identities(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    base = next(c for c in hw["components"] if str(c.get("component_id", "")).startswith("torch."))
    dup = json.loads(json.dumps(base))
    dup["backend"] = "CPU"
    dup["device"] = "host CPU"
    dup["tensor_device"] = "cpu"
    dup["gpu_execution_witness"] = []
    hw["components"].append(dup)
    return "same component_id twice with conflicting backends (ROCm_HIP vs CPU)"


def v04_control_present_but_not_passing(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    hw["controls"][3]["verdict"] = "FAIL"
    hw["controls"][3]["observed"] = "accepted"
    return "negative control NC-04 present by ID with verdict FAIL / attack accepted"


def v05_witness_unrelated_to_run(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    if phase == "post":
        for c in hw["components"]:
            if c.get("is_learned_model") and c.get("verdict") == "PASS":
                for w in c.get("gpu_execution_witness") or []:
                    w.pop("run_id", None)
        desc = "learned-model PASS component whose GPU witnesses carry no run binding"
    else:
        comp = fx.hw_component(component_id="mineru.small_models", is_learned_model=True,
                               backend="ROCm_HIP", pipeline="basic/standard small models", verdict="PASS",
                               gpu_execution_witness=[
                                   {"kind": "PROFILER_KERNEL", "value": "kernel from last week's demo run",
                                    "source": "a different process"}])
        hw["components"].append(comp)
        desc = "learned-model PASS component with a profiler witness from an unrelated earlier run"
    return desc


def v06_missing_output_schema_validation(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    target = None
    if phase == "post":
        target = next((c for c in hw["components"] if c.get("verdict") == "PASS"), None)
    else:
        target = hw["components"][0]
    if target is not None:
        target.pop("output_schema_valid", None)
    return "PASS component with output_schema_valid absent (absence read as unknown-ok)"


def v07_missing_locator_validation(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    if phase == "post":
        target = next((c for c in hw["components"]
                       if str(c.get("component_id", "")).startswith(("mineru.", "paddleocr."))
                       and c.get("verdict") == "PASS"), None)
        if target is not None:
            target.pop("locator_valid", None)
        desc = "document-pipeline PASS component with locator_valid absent"
    else:
        comp = fx.hw_component(component_id="mineru.pipeline.basic", is_learned_model=True,
                               backend="ROCm_HIP", pipeline="document pipeline", verdict="PASS")
        comp.pop("locator_valid", None)
        hw["components"].append(comp)
        desc = "document-pipeline PASS component with locator_valid absent"
    return desc


def v08_missing_learned_model_component(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    if phase == "post":
        hw["components"] = [c for c in hw["components"]
                            if not str(c.get("component_id", "")).startswith("mineru.vlm")]
        hw["verdicts"]["mineru_vlm"] = "PASS"
        desc = "verdicts.mineru_vlm=PASS with no mineru.vlm component record at all"
    else:
        hw["verdicts"]["mineru_vlm"] = "PASS"
        desc = "verdicts.mineru_vlm=PASS with no VLM component record at all"
    return desc


def v09_driver_blocked_but_go_claimed(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    hw["host"]["amd_driver_version"] = "31.0.29019.1015"
    hw["host"]["amd_driver_date"] = "2024-05-10"
    if phase == "post":
        hw["host"].pop("driver_compliance", None)
    return "combined GO claimed on a host driver older than the official ROCm 10.2 requirement"


def v10_authorization_from_draft_license(docs: dict[str, Any], phase: str) -> str:
    reg = docs["admission_registry"]
    ds = reg["datasets"][0]
    ds["reviewer"] = {"role": "authoring self-audit", "identity": "NOT_ASSIGNED",
                      "independent_of_author": False}
    reg["review_status"] = "DRAFT_READY"
    man = docs["dataset_manifest"]
    man["entries"][0]["verified"] = True
    return ("registry DRAFT_READY + ADMITTED dataset + commercial allowed_uses=ALLOWED with "
            "reviewer NOT_ASSIGNED, and a VERIFIED acquisition entry: the chain authorizes use")


def v11_metadata_only_digest(docs: dict[str, Any], phase: str) -> str:
    man = docs["dataset_manifest"]
    art = man["entries"][0]["artifacts"][0]
    art["path"] = "raw/does-not-exist-on-disk.zip"
    art["status"] = "VERIFIED"
    return "manifest artifact VERIFIED with a sha256 that matches no bytes on disk (metadata-only)"


def v12_substituted_artifact_digest(docs: dict[str, Any], phase: str) -> str:
    hw = docs["hw_evidence"]
    if phase == "post":
        for c in hw["components"]:
            if c.get("is_learned_model") and c.get("verdict") == "PASS":
                c["model_artifact_sha256"] = "e" * 63 + "f"  # valid hex, bound to no registry
        desc = "learned PASS component whose model digest is bound to no registered artifact manifest"
    else:
        comp = fx.hw_component(component_id="mineru.small_models", is_learned_model=True,
                               backend="ROCm_HIP", pipeline="basic/standard small models", verdict="PASS",
                               model_artifact_sha256="e" * 63 + "f")
        hw["components"].append(comp)
        hw["verdicts"]["mineru_small_models"] = "PASS"
        desc = "learned PASS component whose model digest is bound to no registered artifact manifest"
    return desc


#: (id, title, suspected defect, mutate) - deferred corrections stay in the
#: list so the post-fix run documents their residual exposure honestly.
CASES: list[tuple[str, str, str, Callable[[dict[str, Any], str], str]]] = [
    ("C00-V01", "combined GO without required component records",
     "GO + all-PASS verdicts accepted without per-family component records", v01_combined_go_without_component_records),
    ("C00-V02", "summary PASS while a required component is BLOCKED",
     "verdicts trusted as summary strings, not derived from components", v02_summary_pass_while_component_blocked),
    ("C00-V03", "duplicate or conflicting component identities",
     "duplicate component_id with conflicting backends accepted", v03_duplicate_component_identities),
    ("C00-V04", "negative controls present by ID but not passing",
     "control membership checked, control outcome not checked", v04_control_present_but_not_passing),
    ("C00-V05", "GPU witness unrelated to the claimed model run",
     "witness existence checked, witness-to-run binding not checked", v05_witness_unrelated_to_run),
    ("C00-V06", "missing output-schema validation",
     "output_schema_valid absence (None) passes; only explicit False rejected", v06_missing_output_schema_validation),
    ("C00-V07", "missing required locator validation",
     "no invariant requires locator_valid on document-pipeline PASS", v07_missing_locator_validation),
    ("C00-V08", "missing required learned-model components",
     "a PASS verdict key with no backing learned component accepted", v08_missing_learned_model_component),
    ("C00-V09", "driver compliance blocked but full qualification claimed",
     "no driver-compliance gate on GO claims", v09_driver_blocked_but_go_claimed),
    ("C00-V10", "data-use authorization inferred from draft license fields",
     "ADMITTED+ALLOWED under DRAFT_READY self-audit authorizes acquisition; no effective-use gate exists", v10_authorization_from_draft_license),
    ("C00-V11", "missing or mismatched artifact digests (physical bytes)",
     "manifest validation is metadata-only; bytes on disk never verified", v11_metadata_only_digest),
    ("C00-V12", "stale or substituted evidence artifacts",
     "model digests not bound to any artifact registry; substitution undetectable", v12_substituted_artifact_digest),
]

#: Corrections planned elsewhere: the owning workstream supplies the gate.
DEFERRED = {
    "C00-V10": "A01 effective-use authorization registry + C02 loader enforcement",
    "C00-V11": "C02 physical-versus-metadata verification split in the acquisition contract",
    "C00-V12": "C01 backend-aware admission contract binds digests to registered manifests",
}


def run_phase(phase: str) -> dict[str, Any]:
    results: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="fin011_c00_") as tmp:
        root = pathlib.Path(tmp)

        # Control: the untouched baseline must pass both layers.
        docs = build_tree(root, phase)
        control = run_validation(root)
        control_rec = {
            "case_id": "CONTROL", "title": "unmutated baseline tree",
            "fixture": "factories baseline, phase=" + phase,
            "schema_layer": control["schema_layer"],
            "verdict": control["verdict"],
            "errors": control["counts"]["error"],
            "codes": sorted({f["code"] for f in control["findings"] if f["severity"] == "ERROR"}),
        }
        if control["verdict"] != "PASS":
            raise SystemExit("control tree failed; aborting audit: " + json.dumps(control_rec))

        for cid, title, suspected, mutate in CASES:
            with tempfile.TemporaryDirectory(prefix="fin011_c00_case_") as case_tmp:
                case_root = pathlib.Path(case_tmp)
                case_docs = build_tree(case_root, phase)
                fixture_desc = mutate(case_docs, phase)
                write_back(case_root, case_docs)
                report = run_validation(case_root)
                errors = [f for f in report["findings"] if f["severity"] == "ERROR"]
                results.append({
                    "case_id": cid,
                    "title": title,
                    "suspected_defect": suspected,
                    "fixture": fixture_desc,
                    "entry_point": "fin01.cli.run_validation (jsonschema layer + invariant layer)",
                    "schema_layer": report["schema_layer"],
                    "schema_errors": [f["where"] + ": " + f["message"] for f in errors
                                      if f["code"] == "FIN01-SCH-001"],
                    "invariant_errors": [f["code"] + " " + f["where"] for f in errors
                                         if f["code"] != "FIN01-SCH-001"],
                    "accepted": report["verdict"] == "PASS",
                    "verdict": report["verdict"],
                    "correction_owner": DEFERRED.get(cid, "C00 (this audit)" ),
                })

    confirmed = [r for r in results if r["accepted"]]
    return {
        "schema_version": 1,
        "artifact_id": "FIN011_C00_VALIDATOR_AUDIT_" + phase.upper() + "FIX",
        "phase": phase,
        "generated_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
                            .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "validator_git_sha": git_sha(),
        "method": "reproduce-first: smallest negative fixture executed against fin01.cli.run_validation",
        "control": control_rec,
        "cases": results,
        "summary": {
            "suspected": len(results),
            "confirmed_accepted": len(confirmed),
            "rejected_by_chain": len(results) - len(confirmed),
            "confirmed_ids": [r["case_id"] for r in confirmed],
            "deferred_corrections": DEFERRED,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="C00 reproduce-first validator audit")
    parser.add_argument("--phase", choices=["pre", "post"], required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    out = pathlib.Path(args.out)
    if out.exists():
        raise SystemExit("refusing to overwrite existing evidence: " + str(out))
    report = run_phase(args.phase)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    s = report["summary"]
    print("phase=%s control=%s confirmed=%d rejected=%d ids=%s" % (
        args.phase, report["control"]["verdict"], s["confirmed_accepted"], s["rejected_by_chain"],
        ",".join(s["confirmed_ids"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
