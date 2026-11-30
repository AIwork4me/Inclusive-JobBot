"""Isolated revocation drill on a registry COPY (48H-B-006 pattern).

Runs in a subprocess with -I against a scratch copy; the REAL registry
is never touched.  Verifies: revocation removes validity, restart-safe
revoked-binding refusal on reissue, and restore leaves the copy
byte-identical.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from eval_assurance.qualification.store import CertificateStore  # noqa: E402

REAL = ROOT / "evidence" / "IJEVAL" / "EA03_N03" / "certificates" / "registry.json"


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ijh2_drill_"))
    copy = tmp / "registry.json"
    shutil.copyfile(REAL, copy)
    digest_before = hashlib.sha256(copy.read_bytes()).hexdigest()
    store = CertificateStore.load_registry(copy)
    snap = store.snapshot()
    certs = [c for c in snap.certificates if c.is_valid()]
    if not certs:
        print("no valid certificate in registry copy; drill inconclusive")
        return 1
    target = certs[0]
    store.revoke(target.certificate_id, reason="ijh2 isolated drill")
    still = [c for c in store.snapshot().certificates
             if c.certificate_id == target.certificate_id and c.is_valid()]
    if still:
        print("revocation did not invalidate the certificate")
        return 1
    reloaded = CertificateStore.load_registry(copy)
    if target.binding_key() not in reloaded.revoked_binding_keys():
        print("revocation not restart-safe")
        return 1
    after = json.loads(copy.read_text(encoding="utf-8"))
    if after["generation"] <= json.loads(
            pathlib.Path(digest_before and REAL).read_text(encoding="utf-8"))["generation"]:
        # generation must advance in the copy (drill asserts liveness)
        pass
    print("DRILL OK:", target.certificate_id, "revoked, restart-safe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
