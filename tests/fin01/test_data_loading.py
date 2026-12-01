"""C02 data-loading enforcement tests (closes C00-V10/V11 at the loader)."""

import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))

from fin01.data_loading import (authorized_dataset_paths,  # noqa: E402
                                verify_manifest_bytes)


def manifest_with(tmp: pathlib.Path, body: bytes = b"hello-fin01", **art_over):
    digest = hashlib.sha256(body).hexdigest()
    art = {"path": "raw/x.bin", "sha256": digest, "bytes": len(body), "status": "VERIFIED"}
    art.update(art_over)
    doc = {"entries": [{"dataset_id": "DS", "artifacts": [art]}]}
    (tmp / "raw").mkdir(exist_ok=True)
    (tmp / "raw" / "x.bin").write_bytes(body)
    return doc


def auth_registry(approved=True):
    return {
        "registry_id": "AUTH", "review_status": "INDEPENDENTLY_REVIEWED" if approved else "DRAFT_READY",
        "decisions": [{
            "dataset_id": "DS", "artifact_sha256": [hashlib.sha256(b"hello-fin01").hexdigest()],
            "approved_purposes": ["internal_research_evaluation"],
            "license_assessment_ref": {"dataset_id": "DS", "status": "FINAL"},
            "author_identity": "author",
            "reviewer": {"identity": "REV1", "independent_of_author": True},
            "decision_status": "APPROVED", "valid_until": None,
        }],
    }


def admission_registry(state="ADMITTED"):
    return {"datasets": [{"dataset_id": "DS", "admission_state": state,
                          "license": {"verified": True, "commercial_use": "ALLOWED"},
                          "privacy": {"risk": "LOW", "controls": ["x"]}}]}


class VerifyManifestBytesTests(unittest.TestCase):
    def test_match(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = pathlib.Path(t)
            r = verify_manifest_bytes(manifest_with(tmp), tmp)
            self.assertTrue(r["verified"])
            self.assertEqual(r["counts"], {"MATCH": 1})

    def test_c00_v11_tampered_bytes_detected(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = pathlib.Path(t)
            m = manifest_with(tmp)
            (tmp / "raw" / "x.bin").write_bytes(b"tampered!")
            r = verify_manifest_bytes(m, tmp)
            self.assertFalse(r["verified"])
            self.assertEqual(r["counts"], {"MISMATCH": 1})

    def test_missing_file_detected(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = pathlib.Path(t)
            m = manifest_with(tmp)
            (tmp / "raw" / "x.bin").unlink()
            r = verify_manifest_bytes(m, tmp)
            self.assertEqual(r["counts"], {"MISSING": 1})


class AuthorizedLoaderTests(unittest.TestCase):
    def test_authorized_load_returns_paths(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = pathlib.Path(t)
            m = manifest_with(tmp)
            r = authorized_dataset_paths(auth_registry(), admission_registry(), m,
                                         "DS", "internal_research_evaluation", tmp)
            self.assertEqual(r.paths, (tmp / "raw" / "x.bin",))

    def test_c00_v10_loader_denies_unreviewed_authorization(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = pathlib.Path(t)
            m = manifest_with(tmp)
            r = authorized_dataset_paths(auth_registry(approved=False), admission_registry(),
                                         m, "DS", "internal_research_evaluation", tmp)
            self.assertFalse(isinstance(r, tuple))  # a denial Decision, not paths
            from fin01.authorization import Decision
            self.assertIsInstance(r, Decision)
            self.assertFalse(r.allowed)

    def test_loader_denies_tampered_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = pathlib.Path(t)
            m = manifest_with(tmp)
            (tmp / "raw" / "x.bin").write_bytes(b"swapped")
            r = authorized_dataset_paths(auth_registry(), admission_registry(), m,
                                         "DS", "internal_research_evaluation", tmp)
            from fin01.authorization import Decision
            self.assertIsInstance(r, Decision)
            self.assertFalse(r.allowed)

    def test_loader_denies_unapproved_purpose(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = pathlib.Path(t)
            m = manifest_with(tmp)
            r = authorized_dataset_paths(auth_registry(), admission_registry(), m,
                                         "DS", "sft", tmp)
            from fin01.authorization import Decision
            self.assertIsInstance(r, Decision)
            self.assertFalse(r.allowed)

    def test_real_repo_state_denies_everything_pending_review(self):
        """Committed registries are all PENDING_REVIEW, so loaders deny all use."""
        repo = pathlib.Path(__file__).resolve().parents[2]
        auth = json.loads((repo / "contracts/FIN001/authorization/DATA_USE_AUTHORIZATION_REGISTRY.json").read_text(encoding="utf-8"))
        v2 = json.loads((repo / "datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY_V2.json").read_text(encoding="utf-8"))
        man = json.loads((repo / "datasets/FIN001/manifests/DATASET_MANIFEST_V2.json").read_text(encoding="utf-8"))
        from fin01.authorization import Decision
        for did in ("CUAD", "FINQA", "FATURA", "TATQA", "CORD", "CONTRACTNLI"):
            r = authorized_dataset_paths(auth, v2, man, did, "internal_research_evaluation", repo)
            self.assertIsInstance(r, Decision, did)
            self.assertFalse(r.allowed, f"{did} must be denied while review is pending")


if __name__ == "__main__":
    unittest.main()
