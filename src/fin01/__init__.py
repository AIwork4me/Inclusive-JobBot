"""FIN01 research-foundation governance validators.

This package contains no mission verdict of its own. It encodes the mechanical
invariants that the FIN01 contracts must satisfy so that a human reviewer only
has to judge judgement, not re-check structure.

Every function returns a list of :class:`Finding` objects. Callers decide what a
non-empty error list means; nothing here silently repairs an artifact.
"""

from .invariants import (
    Finding,
    validate_admission_registry,
    validate_dataset_manifest,
    validate_knowledge_sources,
    validate_rule_registry,
    validate_skill_specifications,
    validate_coverage_matrix,
    validate_hw_evidence,
    validate_reference_policy,
)
from .load import ArtifactSet, load_json, NotFound

__all__ = [
    "Finding",
    "ArtifactSet",
    "load_json",
    "NotFound",
    "validate_admission_registry",
    "validate_dataset_manifest",
    "validate_knowledge_sources",
    "validate_rule_registry",
    "validate_skill_specifications",
    "validate_coverage_matrix",
    "validate_hw_evidence",
    "validate_reference_policy",
]
