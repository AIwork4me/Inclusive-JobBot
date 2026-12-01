"""Build the FIN01.1 successor evidence index and corpus manifest.

Successors of FIN01_RELEASE_MANIFEST.json / FIN01_EVIDENCE_INDEX.md /
CORPUS_MANIFEST.json, referencing (never mutating) the historical FIN01
artifacts.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
EV = REPO / "evidence" / "FIN001" / "FIN011"


def sha(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def main() -> int:
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    artifacts = {
        "C00": ["C00_VALIDATOR_AUDIT.json", "C00_PRE_FIX.json", "C00_POST_FIX.json"],
        "B00": ["B00_WINML_ROCM_PREFLIGHT.json"],
        "B02": ["B02_MINERU_EXECUTION_MAP.json"],
        "B01": ["B01_AMDGPU_EP_CANARY.json"],
        "B03": ["B03_MINERU_SMALL_MODELS_AMDGPU_EP.json"],
        "B04": ["B04_VLM_ROCM_HIP_ATTEMPT.json", "B04_VLM_MODEL_MANIFEST.json"],
    }
    index = []
    for ws, names in artifacts.items():
        for n in names:
            p = EV / n
            if p.is_file():
                index.append({"workstream": ws, "artifact": str(p.relative_to(REPO)).replace("\\", "/"),
                              "sha256": sha(p), "bytes": p.stat().st_size})
            else:
                index.append({"workstream": ws, "artifact": "evidence/FIN001/FIN011/" + n,
                              "status": "NOT_YET_PRODUCED"})

    committed = [
        "datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY_V2.json",
        "datasets/FIN001/manifests/DATASET_MANIFEST_V2.json",
        "contracts/FIN001/authorization/DATA_USE_AUTHORIZATION_REGISTRY.json",
        "knowledge/FIN001/vouchers/OFFICIAL_VOUCHER_SCHEMA_INVENTORY.json",
        "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json",
        "contracts/FIN001/schemas/hw_admission_v2.schema.json",
    ]
    for rel in committed:
        p = REPO / rel
        if p.is_file():
            index.append({"workstream": "A00/A01/A02/A03/A04/C01", "artifact": rel,
                          "sha256": sha(p), "bytes": p.stat().st_size})

    roster = json.loads((REPO / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json").read_text(encoding="utf-8"))
    corpus = {
        "schema_version": 2,
        "artifact_id": "FIN011_CORPUS_MANIFEST_V2",
        "predecessor": {"artifact_id": "CORPUS_MANIFEST (FIN01)", "relationship": "successor; predecessor preserved unchanged"},
        "generated_utc": now,
        "strata": roster["strata_counts"],
        "coverage_flags": roster["coverage_flags"],
        "documents_ref": "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json (frozen, per-document sha256)",
        "notes": ("three strata never pooled: S1 public real dataset artifacts, S2 official "
                  "MoF XBRL reference instances (native XML route), S3 synthetic CN documents "
                  "with fictitious identities and visible SYNTHETIC markings"),
    }
    (REPO / "datasets/FIN001/corpus/CORPUS_MANIFEST_V2.json").write_text(
        json.dumps(corpus, indent=2, ensure_ascii=False), encoding="utf-8")

    doc = {
        "schema_version": 1,
        "artifact_id": "FIN011_EVIDENCE_INDEX",
        "predecessor": {"artifact_id": "FIN01_RELEASE_MANIFEST.json / FIN01_EVIDENCE_INDEX.md",
                        "relationship": "successor; all FIN01 historical evidence preserved unchanged"},
        "generated_utc": now,
        "specification": "FIN-001 v0.4.0 (commit 0463d88e, merged via PR #36)",
        "running_verdicts": {
            "C00": "PASS - 12/12 reproduced, 9 repaired red-to-green, 3 deferred then closed (A01/C01/C02)",
            "A00": "license facts corrected with primary-source quotes; registry V2 DRAFT_READY",
            "A01": "gate PASS (fail-closed); all effective-use decisions PENDING_REVIEW",
            "A02": "15/15 artifacts PHYSICAL_BYTES_VERIFIED (2,871,822,678 bytes)",
            "A03": "9 XBRL standard packages + guide verified; validator shipped",
            "A04": "60-doc roster FROZEN (plus 6 native-XML reference items)",
            "B00": "WinML AMDGPU EP eligibility PASS; ROCm 10.2 official driver lane BLOCKED (B-010)",
            "B01": "AMDGPU EP canary PASS on gfx1100 (node-attributed execution, CPU parity)",
            "B02": "MinerU 4.2.3 execution map delivered",
            "B03": "PARTIAL - 5/8 small-model components PASS on AMDGPU EP; layout/mfr/slanet BLOCKED on EP-side MIGraphX causes",
            "B04": "BLOCKED - no C++ toolchain (B-005); Vulkan substitute disallowed; reuse recipe pinned",
            "C01": "backend-aware admission contract v2 shipped with validator+tests",
            "C02": "loader enforcement shipped (physical verification + authorization gate)",
        },
        "artifacts": index,
    }
    (EV / "FIN011_EVIDENCE_INDEX.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print("index entries:", len(index))
    print("corpus strata:", corpus["strata"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
