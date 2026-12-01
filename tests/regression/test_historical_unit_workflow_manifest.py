"""IJ06 historical workflow bytes are checked at the original commit."""
import hashlib
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import pytest

from scripts.tools import verify_ij06_evidence as verifier


def test_unit_workflow_is_living_but_evidence_is_not(tmp_path):
    root = tmp_path
    (root / "reports").mkdir()
    (root / ".github/workflows").mkdir(parents=True)
    workflow = ".github/workflows/unit-tests.yml"
    original = b"original workflow\n"
    live = b"new checkout depth\n"
    (root / workflow).write_bytes(live)
    (root / "sealed.txt").write_bytes(b"sealed\n")
    sha = lambda data: hashlib.sha256(data).hexdigest()
    (root / "reports/IJ06_ARTIFACT_MANIFEST.json").write_text(json.dumps({"files":{
        workflow:sha(original), "sealed.txt":sha(b"sealed\n")}}),encoding="utf-8")
    with patch.object(verifier.subprocess,"run",return_value=subprocess.CompletedProcess([],0,stdout=original)) as git:
        assert verifier.validate_ij06_artifacts(root)==2
        assert git.call_args.args[0]==["git","show",f"{verifier.IJ06_ARCHIVE}:{workflow}"]
    with patch.object(verifier.subprocess,"run",return_value=subprocess.CompletedProcess([],0,stdout=b"wrong")):
        with pytest.raises(ValueError,match="archived IJ-0.6 digest mismatch"):
            verifier.validate_ij06_artifacts(root)
    with patch.object(verifier.subprocess,"run",side_effect=subprocess.CalledProcessError(1,["git"])):
        with pytest.raises(subprocess.CalledProcessError):
            verifier.validate_ij06_artifacts(root)
    (root / "sealed.txt").write_bytes(b"tampered")
    with patch.object(verifier.subprocess,"run",return_value=subprocess.CompletedProcess([],0,stdout=original)):
        with pytest.raises(ValueError,match="evidence digest mismatch sealed.txt"):
            verifier.validate_ij06_artifacts(root)
