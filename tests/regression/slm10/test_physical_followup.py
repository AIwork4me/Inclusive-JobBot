from collections import Counter
import os
from pathlib import Path
import subprocess
import sys

import pytest

from benchmarks.slm10.physical_followup import OUTPUT, ROOT, verified_payload, wire_observation
from benchmarks.slm10.historical_evidence import (historical_checkout, replay_historical,
    verify_live_evidence_bytes, verify_current_mechanical_witnesses, EVIDENCE)


@pytest.fixture(scope="module")
def archived_worktree():
    with historical_checkout() as work:
        yield work


def test_replay_and_original_dispositions(archived_worktree):
    summary, paired = replay_historical(archived_worktree, describe=True)
    assert paired["measured_pairs"] == 12
    assert paired["scoped_effect"]["one_sided_exact_sign_p"] == 0.75
    assert sum(run["attempts"] for run in summary["p0e"]) == 42
    assert sum((Counter(run["assessments"]) for run in summary["p0e"]), Counter()) == {
        "PASS": 8, "BLOCKED": 34,
    }
    assert sum((Counter(run["mechanical"]) for run in summary["extension"]), Counter()) == {
        "FAIL": 10, "BLOCKED": 5,
    }


def test_portable_payload_rejects_changed_digest(tmp_path: Path):
    path = tmp_path / "report.json"
    path.write_bytes(b"{}")
    with pytest.raises(ValueError, match="digest mismatch"):
        verified_payload(path, "0" * 64)


def test_used_completion_cannot_be_reused_between_trials():
    source = {"completion_id": "sample"}
    event = {"native_evidence": {"status": "PASS"}, "completion_id": "sample", "source_generation": source}
    with pytest.raises(ValueError, match="native completion"):
        wire_observation({"wire": [event]}, {"sample": source}, {"sample"})


def test_portable_replay_without_runtime_sdk(archived_worktree):
    replay_historical(archived_worktree)


def test_current_witnesses_and_stale_physical_gate():
    current = verify_current_mechanical_witnesses()
    assert current["physical_execution"] == "NOT_RUN"


def test_historical_byte_roster_rejects_tampered_or_extra_files(tmp_path):
    import hashlib
    folder = tmp_path / EVIDENCE[0]
    folder.mkdir(parents=True)
    file = folder / "test.json"
    file.write_bytes(b"fixture")
    cert = tmp_path / EVIDENCE[1]
    cert.parent.mkdir(parents=True)
    cert.write_bytes(b"certificate")
    def blob(raw):
        return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    expected = {file.relative_to(tmp_path).as_posix(): blob(b"fixture"),
                cert.relative_to(tmp_path).as_posix(): blob(b"certificate")}
    assert verify_live_evidence_bytes(tmp_path, expected=expected) == 2
    file.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="bytes/roster differ"):
        verify_live_evidence_bytes(tmp_path, expected=expected)
    file.write_bytes(b"fixture")
    (folder / "unexpected.json").write_bytes(b"extra")
    with pytest.raises(ValueError, match="bytes/roster differ"):
        verify_live_evidence_bytes(tmp_path, expected=expected)
