"""Command line entry point for FIN01 governance validation.

Usage:
    python -m fin01.cli validate [--root REPO] [--json] [--allow-missing]

Exit codes:
    0  every loaded artifact passed both the schema layer and the invariant layer
    1  at least one ERROR finding
    2  artifacts are missing and --allow-missing was not given

The schema layer is optional: when jsonschema is not installed the invariant
layer still runs, and the CLI reports the schema layer as NOT_RUN rather than
silently claiming it passed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import invariants as inv
from .load import ArtifactSet, NotFound

SCHEMA_DIR = Path("contracts") / "FIN001" / "schemas"

#: artifact key -> schema file stem
SCHEMA_MAP: dict[str, str] = {
    "admission_registry": "dataset_admission_registry",
    "dataset_manifest": "dataset_manifest",
    "source_inventory": "finance_knowledge_source",
    "rule_registry": "finance_rule_registry",
    "skills": "skill_specifications",
    "coverage_matrix": "benchmark_coverage_matrix",
    "hw_evidence": "hw_admission_evidence",
}


def _try_jsonschema() -> Any:
    try:
        import jsonschema  # type: ignore
    except Exception:
        return None
    return jsonschema


def schema_findings(root: Path, artifacts: ArtifactSet, keys: list[str]) -> tuple[list[inv.Finding], str]:
    jsonschema = _try_jsonschema()
    if jsonschema is None:
        return [], "NOT_RUN: jsonschema is not installed"
    findings: list[inv.Finding] = []
    for key in keys:
        stem = SCHEMA_MAP.get(key)
        if not stem:
            continue
        schema_path = root / SCHEMA_DIR / (stem + ".schema.json")
        if not schema_path.is_file():
            findings.append(inv.Finding("FIN01-SCH-000", inv.ERROR, str(schema_path), "schema file missing"))
            continue
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        doc = artifacts.loaded.get(key)
        validator = jsonschema.Draft202012Validator(schema)
        for err in sorted(validator.iter_errors(doc), key=lambda e: [str(p) for p in e.absolute_path]):
            loc = "/".join(str(p) for p in err.absolute_path) or "<root>"
            findings.append(inv.Finding("FIN01-SCH-001", inv.ERROR, key + ":" + loc, err.message))
    return findings, "RUN"


def run_validation(root: Path, allow_missing: bool = False) -> dict[str, Any]:
    artifacts = ArtifactSet(root=root)
    # hw_evidence is produced by the hardware lane and is validated when present,
    # but its absence must not fail the research-foundation lane.
    keys = [k for k in SCHEMA_MAP if k != "hw_evidence"] + ["reference_policy", "metric_dictionary"]
    missing: dict[str, str] = {}
    for key in keys:
        try:
            artifacts.get(key)
        except NotFound:
            missing[key] = artifacts.PATHS[key]

    findings: list[inv.Finding] = []
    if missing and not allow_missing:
        for key, rel in missing.items():
            findings.append(inv.Finding("FIN01-MISS-001", inv.ERROR, rel, "required artifact " + key + " is missing"))
        return {
            "verdict": "FAIL",
            "missing": missing,
            "findings": [f.as_dict() for f in findings],
            "schema_layer": "NOT_RUN",
            "counts": {"error": len(findings), "warning": 0},
            "artifacts_loaded": sorted(artifacts.loaded),
            "root": str(root),
        }

    if not artifacts.loaded:
        return {
            "verdict": "NOT_RUN",
            "root": str(root),
            "artifacts_loaded": [],
            "missing": missing,
            "schema_layer": "NOT_RUN",
            "counts": {"error": 0, "warning": 0},
            "findings": [],
            "note": "no artifacts were loaded; an empty tree is never a PASS",
        }

    def g(key: str) -> Any:
        return artifacts.loaded.get(key)

    # The hardware lane is a separate delivery, so its record is validated when
    # present rather than required by the research-foundation lane.
    try:
        artifacts.get("hw_evidence")
    except NotFound:
        pass

    schema_layer = "NOT_RUN: no artifacts loaded"
    if artifacts.loaded:
        sch, schema_layer = schema_findings(root, artifacts, list(artifacts.loaded))
        findings.extend(sch)

    findings.extend(inv.validate_admission_registry(g("admission_registry") or {"datasets": []}))
    findings.extend(inv.validate_dataset_manifest(g("dataset_manifest") or {"entries": []}, g("admission_registry")))
    findings.extend(inv.validate_knowledge_sources(g("source_inventory") or {"sources": []}, g("reference_policy")))
    findings.extend(inv.validate_reference_policy(g("reference_policy") or {}, g("source_inventory")))
    findings.extend(inv.validate_rule_registry(g("rule_registry") or {"rules": []}, g("source_inventory"), g("metric_dictionary")))
    findings.extend(inv.validate_skill_specifications(g("skills") or {"skills": []}))
    findings.extend(inv.validate_coverage_matrix(g("coverage_matrix") or {"rows": []}, g("rule_registry"), g("metric_dictionary")))
    if g("hw_evidence"):
        findings.extend(inv.validate_hw_evidence(g("hw_evidence")))

    errors = [f for f in findings if f.severity == inv.ERROR]
    return {
        "verdict": "FAIL" if errors else "PASS",
        "root": str(root),
        "artifacts_loaded": sorted(artifacts.loaded),
        "missing": missing,
        "schema_layer": schema_layer,
        "counts": {"error": len(errors), "warning": len([f for f in findings if f.severity == inv.WARNING])},
        "findings": [f.as_dict() for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fin01.cli", description="FIN01 governance validation")
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="validate FIN01 artifacts")
    v.add_argument("--root", default=".", help="repository root")
    v.add_argument("--json", action="store_true", help="emit the full report as JSON")
    v.add_argument("--allow-missing", action="store_true", help="do not fail on absent artifacts")

    vd = sub.add_parser("verify-data", help="physically verify manifest digests against bytes on disk")
    vd.add_argument("--root", default=".", help="repository root")
    vd.add_argument("--manifest", default="datasets/FIN001/manifests/DATASET_MANIFEST_V2.json")
    vd.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.command == "validate":
        report = run_validation(Path(args.root).resolve(), allow_missing=args.allow_missing)
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print("FIN01 validation: " + report["verdict"] + "  (schema layer: " + str(report["schema_layer"]) + ")")
            for key, rel in sorted(report.get("missing", {}).items()):
                print("  MISSING " + key + ": " + rel)
            for f in report["findings"]:
                print("  [" + f["severity"] + "] " + f["code"] + " " + f["where"] + ": " + f["message"])
            print("  errors=" + str(report["counts"]["error"]) + " warnings=" + str(report["counts"]["warning"]))
        return 0 if report["verdict"] == "PASS" else 1

    if args.command == "verify-data":
        from .data_loading import verify_manifest_bytes
        root = Path(args.root).resolve()
        manifest = json.loads((root / args.manifest).read_text(encoding="utf-8"))
        report = verify_manifest_bytes(manifest, root)
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print("FIN01 data verification: " + ("VERIFIED" if report["verified"] else "FAILED"))
            for c, n in sorted(report["counts"].items()):
                print("  " + c + ": " + str(n))
            for a in report["artifacts"]:
                if a["status"] != "MATCH":
                    print("  [" + a["status"] + "] " + a["dataset_id"] + " " + str(a["path"]))
        return 0 if report["verified"] else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
