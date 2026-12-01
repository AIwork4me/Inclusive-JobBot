"""FIN01.1 C02 data-loading enforcement.

Two gates that the C00 audit found missing are enforced here:

1. Physical verification: manifest digests are recomputed from the bytes on
   disk before any artifact is trusted (C00-V11 - the old chain validated
   metadata only).
2. Effective-use authorization: loaders obtain dataset paths only through
   the A01 gate (C00-V10 - ADMITTED+ALLOWED never authorized execution by
   itself).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .authorization import Decision, evaluate_use

CHUNK = 1 << 20


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class ArtifactVerification:
    dataset_id: str
    path: str
    declared_sha256: str | None
    computed_sha256: str | None
    status: str  # MATCH | MISMATCH | MISSING
    bytes: int | None

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def verify_manifest_bytes(manifest: dict[str, Any], root: Path) -> dict[str, Any]:
    """Recompute every artifact digest from disk. Metadata alone proves nothing."""
    results: list[ArtifactVerification] = []
    for entry in manifest.get("entries", []):
        for art in entry.get("artifacts", []):
            rel = art.get("path")
            declared = art.get("sha256")
            if not rel or not declared:
                results.append(ArtifactVerification(
                    entry["dataset_id"], str(rel), declared, None, "METADATA_ONLY", None))
                continue
            p = Path(root) / rel
            if not p.is_file():
                results.append(ArtifactVerification(entry["dataset_id"], rel, declared, None,
                                                    "MISSING", None))
                continue
            computed = sha256_file(p)
            size = p.stat().st_size
            status = "MATCH" if computed == declared else "MISMATCH"
            if status == "MATCH" and art.get("bytes") not in (None, size):
                status = "MISMATCH"  # digest equal but size disagrees is impossible; be strict
            results.append(ArtifactVerification(entry["dataset_id"], rel, declared, computed,
                                                status, size))
    counts: dict[str, int] = {}
    for r in results:
        counts[r.status] = counts.get(r.status, 0) + 1
    return {
        "verified": all(r.status == "MATCH" for r in results) and bool(results),
        "counts": counts,
        "artifacts": [r.as_dict() for r in results],
    }


@dataclass(frozen=True)
class AuthorizedDataset:
    dataset_id: str
    purpose: str
    paths: tuple[Path, ...]
    decision: Decision


def authorized_dataset_paths(auth_registry: dict[str, Any],
                             admission_registry: dict[str, Any],
                             manifest: dict[str, Any],
                             dataset_id: str,
                             purpose: str,
                             root: Path) -> AuthorizedDataset | Decision:
    """The loader entry point: paths are returned only for an authorized,
    physically verified artifact set. A denial is returned as a Decision."""
    paths: list[Path] = []
    digests: list[str] = []
    for entry in manifest.get("entries", []):
        if entry.get("dataset_id") != dataset_id:
            continue
        for art in entry.get("artifacts", []):
            if art.get("status") != "VERIFIED" or not art.get("sha256") or not art.get("path"):
                continue
            p = Path(root) / art["path"]
            if not p.is_file():
                return Decision(False, (f"verified artifact missing on disk: {art['path']}",))
            if sha256_file(p) != art["sha256"]:
                return Decision(False, (f"artifact bytes no longer match the manifest digest: {art['path']}",))
            paths.append(p)
            digests.append(art["sha256"])
    if not paths:
        return Decision(False, (f"no physically present verified artifacts for {dataset_id!r}",))
    # every artifact of the dataset must be authorized for the purpose
    for digest in digests:
        decision = evaluate_use(auth_registry, admission_registry, dataset_id, purpose, digest)
        if not decision.allowed:
            return decision
    return AuthorizedDataset(dataset_id, purpose, tuple(paths), Decision(True, ()))


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
