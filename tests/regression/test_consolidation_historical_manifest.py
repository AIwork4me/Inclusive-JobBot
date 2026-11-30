"""C03: historical hashes remain immutable; live artifacts still fail closed."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.tools import verify_ij06_evidence as verifier


class HistoricalManifestTest(unittest.TestCase):
    def test_living_ignore_uses_pinned_blob_not_current_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "reports").mkdir()
            (root / ".gitignore").write_bytes(b"later ignore rules\n")
            (root / "sealed.txt").write_bytes(b"sealed\n")
            original = b"original ignore rules\n"
            def sha(data):
                return hashlib.sha256(data).hexdigest()
            manifest = root / "reports/IJ06_ARTIFACT_MANIFEST.json"
            manifest.write_text(json.dumps({"files": {
                ".gitignore": sha(original),
                "sealed.txt": sha(b"sealed\n"),
            }}), encoding="utf-8")
            with patch.object(verifier.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout=original)) as git:
                self.assertEqual(verifier.validate_ij06_artifacts(root), 2)
                self.assertEqual(git.call_args.args[0],
                                 ["git", "show", f"{verifier.IJ06_ARCHIVE}:.gitignore"])
            with patch.object(verifier.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout=b"wrong")):
                with self.assertRaisesRegex(ValueError, "archived IJ-0.6 digest mismatch"):
                    verifier.validate_ij06_artifacts(root)
            with patch.object(verifier.subprocess, "run", side_effect=subprocess.CalledProcessError(1, ["git"])):
                with self.assertRaises(subprocess.CalledProcessError):
                    verifier.validate_ij06_artifacts(root)
            (root / "sealed.txt").write_bytes(b"tampered")
            with patch.object(verifier.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout=original)):
                with self.assertRaisesRegex(ValueError, "evidence digest mismatch sealed.txt"):
                    verifier.validate_ij06_artifacts(root)
