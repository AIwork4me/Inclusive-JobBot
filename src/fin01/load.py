"""Artifact discovery and JSON loading for FIN01 governance checks."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class NotFound(FileNotFoundError):
    """An artifact required by a FIN01 contract is absent."""


def load_json(path: Path) -> Any:
    """Load UTF-8 JSON, raising :class:`NotFound` when the file is absent."""
    p = Path(path)
    if not p.is_file():
        raise NotFound(str(p))
    with p.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@dataclass
class ArtifactSet:
    """Canonical locations of the FIN01 artifacts inside a repository root."""

    root: Path
    loaded: dict[str, Any] = field(default_factory=dict)
    missing: dict[str, str] = field(default_factory=dict)

    PATHS: dict[str, str] = field(
        default_factory=lambda: {
            "admission_registry": "datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY.json",
            "dataset_manifest": "datasets/FIN001/manifests/DATASET_MANIFEST.json",
            "quarantine_manifest": "datasets/FIN001/manifests/QUARANTINE_MANIFEST.json",
            "license_matrix": "datasets/FIN001/manifests/DATASET_LICENSE_MATRIX.json",
            "source_inventory": "knowledge/FIN001/sources/FIN01_SOURCE_INVENTORY.json",
            "ontology": "knowledge/FIN001/ontology/FINANCE_ONTOLOGY.json",
            "metric_dictionary": "knowledge/FIN001/ontology/FINANCE_METRIC_DICTIONARY.json",
            "reference_policy": "knowledge/FIN001/policy/FINANCE_REFERENCE_POLICY_PACK.json",
            "rule_registry": "knowledge/FIN001/rules/FINANCE_RULE_REGISTRY.json",
            "sop_registry": "knowledge/FIN001/sop/FINANCE_SOP_REGISTRY.json",
            "knowhow_registry": "knowledge/FIN001/knowhow/FINANCE_KNOWHOW_REGISTRY.json",
            "knowledge_provenance": "knowledge/FIN001/KNOWLEDGE_PROVENANCE_MANIFEST.json",
            "skills": "contracts/FIN001/skill_specifications/FIN01_SKILL_SPECIFICATIONS.json",
            "coverage_matrix": "contracts/FIN001/benchmark_coverage/BENCHMARK_COVERAGE_MATRIX.json",
            "capability_taxonomy": "contracts/FIN001/benchmark_coverage/CAPABILITY_TAXONOMY.json",
            "factorial": "contracts/FIN001/benchmark_coverage/EXPERIMENT_PREREGISTRATION_BLUEPRINT.json",
            "hw_evidence": "evidence/FIN001/FIN01/HW/HW08_ADMISSION_VERDICT.json",
            "hw_runtime_run": "evidence/FIN001/FIN01/HW/HW01_ROCM102_RUNTIME.json",
            "hw_release": "evidence/FIN001/FIN01/HW/HW00_RELEASE_PROVENANCE.json",
        }
    )

    def get(self, key: str) -> Any:
        """Return a loaded artifact, loading it on first use."""
        if key in self.loaded:
            return self.loaded[key]
        rel = self.PATHS[key]
        path = self.root / rel
        try:
            value = load_json(path)
        except NotFound:
            self.missing[key] = rel
            raise
        self.loaded[key] = value
        return value

    def get_or_none(self, key: str) -> Any:
        try:
            return self.get(key)
        except NotFound:
            return None
