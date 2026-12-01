"""One-shot additive schema patch for the FIN01.1 A00 rights_v2 structure.

Adds an optional `rights_v2` object to each dataset entry plus the
`license_evidence` definition it references. Strictly additive: existing
registry documents remain valid.
"""

from __future__ import annotations

import json
import pathlib

P = pathlib.Path(__file__).resolve().parents[2] / "contracts" / "FIN001" / "schemas" / "dataset_admission_registry.schema.json"

LICENSE_EVIDENCE = {
    "type": "object",
    "additionalProperties": False,
    "required": ["code", "evidence_url", "quote"],
    "properties": {
        "code": {"type": "string", "minLength": 1},
        "evidence_url": {"type": "string", "pattern": "^https?://"},
        "quote": {"type": "string", "minLength": 1},
        "confidence": {"type": "string", "enum": ["HIGH", "MED", "LOW"]},
        "note": {"type": "string"},
    },
}

RIGHTS_V2 = {
    "type": "object",
    "additionalProperties": False,
    "required": ["code_license", "dataset_license", "underlying_document_rights",
                 "commercial_use", "redistribution", "derivative_model_terms",
                 "verification", "corrections"],
    "properties": {
        "code_license": {"$ref": "#/$defs/license_evidence"},
        "annotation_license": {"$ref": "#/$defs/license_evidence"},
        "dataset_license": {"$ref": "#/$defs/license_evidence"},
        "underlying_document_rights": {"$ref": "#/$defs/license_evidence"},
        "derivative_model_terms": {
            "type": "string",
            "enum": ["PERMITTED_BY_DATASET_LICENSE", "NON_COMMERCIAL_ONLY",
                     "RESEARCH_SCOPE_ONLY", "PROPRIETARY_FULL_SET", "NOT_ADDRESSED"],
        },
        "commercial_use": {"type": "string", "enum": ["ALLOWED", "RESTRICTED", "PROHIBITED", "UNKNOWN"]},
        "redistribution": {
            "type": "string",
            "enum": ["ALLOWED_WITH_ATTRIBUTION", "NON_COMMERCIAL_ONLY",
                     "RESEARCH_SCOPE_ONLY", "PROHIBITED", "UNKNOWN"],
        },
        "required_attribution": {"type": "string"},
        "source_revision": {"type": "string"},
        "verification": {
            "type": "object",
            "additionalProperties": False,
            "required": ["status", "method"],
            "properties": {
                "status": {"type": "string", "enum": ["PRIMARY_SOURCE_VERIFIED", "PARTIAL", "UNVERIFIED"]},
                "method": {"type": "string"},
                "checked_utc": {"type": "string"},
            },
        },
        "corrections": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["field", "was", "now", "reason", "evidence_url"],
                "properties": {
                    "field": {"type": "string"},
                    "was": {"type": "string"},
                    "now": {"type": "string"},
                    "reason": {"type": "string"},
                    "evidence_url": {"type": "string"},
                },
            },
        },
    },
}


def main() -> int:
    s = json.loads(P.read_text(encoding="utf-8"))
    if "rights_v2" in s["properties"]["datasets"]["items"]["properties"]:
        print("already patched")
        return 0
    s.setdefault("$defs", {})["license_evidence"] = LICENSE_EVIDENCE
    s["properties"]["datasets"]["items"]["properties"]["rights_v2"] = RIGHTS_V2
    P.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("patched", P)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
