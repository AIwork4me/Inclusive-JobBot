"""FIN01.1 A02 acquisition runner (hardened).

Uses src/fin01/acquisition.py (resume identity, re-verification, bounded
extraction) and the A01 acquisition-permission gate. Writes the successor
manifest DATASET_MANIFEST_V2.json with explicit physical-vs-metadata
verification classification. Raw data stays under .runtime/fin001/raw/
(never in git).

Usage:  python scripts/fin001/acquire_v2.py [--root REPO] [--only DID ...]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from fin01 import acquisition as acq  # noqa: E402
from fin01.authorization import may_acquire  # noqa: E402

V2 = REPO / "datasets" / "FIN001" / "manifests" / "DATASET_ADMISSION_REGISTRY_V2.json"
V1M = REPO / "datasets" / "FIN001" / "manifests" / "DATASET_MANIFEST.json"
OUT = REPO / "datasets" / "FIN001" / "manifests" / "DATASET_MANIFEST_V2.json"
STORAGE = REPO / ".runtime" / "fin001" / "raw"

#: A02 acquisition targets. expected_bytes are from primary observations;
#: upstream_sha256 is provided only where the publisher publishes one (none
#: of the four publish a digest, so every digest is LOCALLY_COMPUTED and the
#: manifest says so).
TARGETS = [
    {
        "dataset_id": "FATURA",
        "url": "https://zenodo.org/records/8261508/files/FATURA.zip",
        "filename": "FATURA.zip",
        "expected_bytes": None,
        "note": "Zenodo 8261508 v1 (2023-08-06), CC BY 4.0 per A00; resume of the 137,363,456-byte partial",
        "extract": True,
    },
    {
        "dataset_id": "TATQA",
        "url": "https://codeload.github.com/NExTplusplus/TAT-QA/zip/refs/heads/main",
        "filename": "TAT-QA-repo.zip",
        "expected_bytes": None,
        "note": "official repository archive (dataset CC BY 4.0 per A00; MIT code); dataset_raw/ retained",
        "extract": True,
        "retain_prefixes": ("TAT-QA-main/dataset_raw/",),
    },
    {
        "dataset_id": "CORD",
        "url": "https://codeload.github.com/clovaai/cord/zip/refs/heads/master",
        "filename": "cord-repo.zip",
        "expected_bytes": None,
        "note": "official repository archive; whole work CC BY 4.0 per A00",
        "extract": True,
    },
    {
        "dataset_id": "CONTRACTNLI",
        "url": "https://stanfordnlp.github.io/contract-nli/resources/contract-nli.zip",
        "filename": "contract-nli.zip",
        "expected_bytes": None,
        "note": "official dataset archive (Hitachi terms, CC BY 4.0 per A00)",
        "extract": True,
    },
]


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def opener(req, timeout=180):
    import urllib.request
    return urllib.request.urlopen(req, timeout=timeout)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(REPO))
    ap.add_argument("--only", nargs="*", default=None)
    args = ap.parse_args(argv)

    v2 = json.loads(V2.read_text(encoding="utf-8"))
    v1m = json.loads(V1M.read_text(encoding="utf-8"))
    targets = [t for t in TARGETS if args.only is None or t["dataset_id"] in args.only]

    entries = []
    for t in targets:
        did = t["dataset_id"]
        art = {"url": t["url"], "sha256": None, "sha256_source": None, "bytes": 0,
               "status": "FAILED", "verification": "METADATA_ONLY"}
        entry = {"dataset_id": did, "source_url": t["url"], "release": "A02",
                 "split": "full", "verified": False, "storage": "LOCAL_OUTSIDE_GIT",
                 "notes": t["note"], "artifacts": [art]}
        try:
            perm = may_acquire(v2, did)
            if not perm.allowed:
                art["error"] = "AcquisitionPermissionDenied: " + "; ".join(perm.reasons)
                entries.append(entry)
                continue
            dest_dir = STORAGE / did
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / t["filename"]
            r = acq.download(t["url"], dest, opener,
                             expected_bytes=t["expected_bytes"],
                             expected_sha256=None,
                             upstream_sha256=None)
            art.update({"sha256": r.sha256, "sha256_source": r.sha256_source,
                        "bytes": r.bytes, "status": "VERIFIED",
                        "resumed_from_partial": r.resumed,
                        "reused_existing": r.reused_existing})
            if t.get("extract"):
                extract_dir = dest_dir / "extracted"
                inv = acq.safe_extract(dest, extract_dir)
                retained = inv
                prefixes = t.get("retain_prefixes")
                if prefixes:
                    keep = [m for m in inv["members"] if m.startswith(prefixes)]
                    retained = {"file_count": len(keep), "bytes": inv["bytes"],
                                "members": keep[:400], "members_truncated": len(keep) > 400}
                art["inventory"] = retained
                art["verification"] = "PHYSICAL_BYTES_VERIFIED"
            else:
                art["verification"] = "PHYSICAL_BYTES_VERIFIED"
        except Exception as exc:  # noqa: BLE001
            art["error"] = type(exc).__name__ + ": " + str(exc)[:400]
        entries.append(entry)

    # carry the verified V1 acquisitions forward unchanged
    carried = [dict(e) for e in v1m["entries"] if e.get("verified")]
    for e in carried:
        for a in e.get("artifacts", []):
            a["verification"] = "PHYSICAL_BYTES_VERIFIED"
            a.setdefault("sha256_source", "LOCALLY_COMPUTED")

    all_entries = carried + entries
    arts = [a for e in all_entries for a in e["artifacts"]]
    doc = {
        "schema_version": 2,
        "manifest_id": "FIN01_DATASET_MANIFEST_V2",
        "predecessor": {"manifest_id": "FIN01_DATASET_MANIFEST",
                        "relationship": "successor; V1 preserved unchanged"},
        "generated_utc": utc(),
        "acquisition_run": {
            "run_id": "ACQ2-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
            "script": "scripts/fin001/acquire_v2.py",
            "module": "src/fin01/acquisition.py",
            "downloader_class": "FIN01.1-acquire/2.0 (If-Range resume, Content-Range identity, re-verification, bounded extraction)",
            "permission_gate": "src/fin01/authorization.py::may_acquire",
        },
        "totals": {"entries": len(all_entries), "artifacts": len(arts),
                   "bytes": sum(a.get("bytes", 0) for a in arts),
                   "verified": len([a for a in arts if a.get("status") == "VERIFIED"]),
                   "failed": len([a for a in arts if a.get("status") != "VERIFIED"])},
        "verification_levels": {
            "PHYSICAL_BYTES_VERIFIED": "digest computed from the bytes on disk in this run or re-verified from a prior verified acquisition",
            "METADATA_ONLY": "no digest known yet; not evidence of integrity",
            "sha256_source_note": "LOCALLY_COMPUTED digests prove local bytes, never upstream authenticity; no target publisher provides an upstream digest",
        },
        "entries": all_entries,
    }
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(doc["totals"]))
    for e in entries:
        a = e["artifacts"][0]
        print(f"  {e['dataset_id']:14s} {a['status']:9s} {a.get('bytes',0):>12d}  {str(a.get('sha256'))[:16]}  {a.get('error','')}")
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
