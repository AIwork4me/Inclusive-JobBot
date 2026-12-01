"""Separate immutable historical physical evidence from living execution code.

The pinned publication snapshot is a reference for historical replay only.
It does not issue qualification or authorize a new dispatch. Current Extension
qualification still uses the living source hashes and rejects stale certificates.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from contextlib import contextmanager

from evaluation.aeve.runtime import ROOT, canonical

PUBLICATION = "0597fb9d593f3db3e9885086091844580ca20d56"
# First SDK-free replay fix, before execution source drift. Original evidence remains bound to PUBLICATION.
REPLAY = "3424efad2305e8ba73b2591b6f5f008341b93866"
EVIDENCE = (
    "evidence/IJSLM/physical-followup",
    "evidence/IJSLM/sdk-extension/qualification.json",
)
BLOCK_SDK = """
import sys
from importlib.abc import MetaPathFinder
class NoRuntimeSdk(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "google" or fullname.startswith("google."):
            raise ModuleNotFoundError(fullname)
sys.meta_path.insert(0, NoRuntimeSdk())
"""


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def archived_blobs():
    entries = git("ls-tree", "-r", "-z", PUBLICATION, "--", *EVIDENCE)
    records = {}
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        mode, kind, object_id = meta.decode("ascii").split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("unexpected historical git object")
        records[name.decode("utf-8")] = object_id
    if not records or EVIDENCE[1] not in records:
        raise ValueError("missing archived evidence inventory")
    return records


def verify_live_evidence_bytes(root=ROOT, *, expected=None):
    """Check every original file byte and roster, including untracked extras."""
    expected = archived_blobs() if expected is None else expected
    root = Path(root)
    observed = {}
    for rel in EVIDENCE:
        path = root / rel
        if path.is_symlink() or not path.exists():
            raise ValueError("historical evidence missing or symlinked: " + rel)
        paths = [path] if path.is_file() else list(path.rglob("*"))
        for file in paths:
            if file.is_symlink():
                raise ValueError("historical evidence contains symlink")
            if file.is_file():
                raw = file.read_bytes()
                blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
                observed[file.relative_to(root).as_posix()] = blob
    if observed != expected:
        differing = sorted(k for k in observed.keys() | expected.keys()
                           if observed.get(k) != expected.get(k))
        raise ValueError("historical evidence bytes/roster differ: " + ", ".join(differing[:10]))
    return len(expected)


@contextmanager
def historical_checkout():
    verify_live_evidence_bytes()
    with tempfile.TemporaryDirectory(prefix="ijslm-history-") as tmp:
        work = Path(tmp) / "snapshot"
        git("worktree", "add", "--detach", str(work), REPLAY)
        try:
            actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=work, text=True).strip()
            if actual != REPLAY:
                raise ValueError("historical checkout identity differs")
            verify_live_evidence_bytes(work)
            yield work
        finally:
            # Remove only this disposable, isolated checkout, never a user worktree.
            git("worktree", "remove", "--force", str(work))


def replay_historical(work, *, describe=False):
    """Execute the actual pinned archived verifier with no runtime SDK import."""
    env = dict(os.environ, PYTHONPATH=str(work / "src"))
    subprocess.run([sys.executable, "-c", BLOCK_SDK +
        "\nimport runpy\nrunpy.run_module('benchmarks.slm10.sdk_extension_execution', run_name='__main__')",
        "qualify", "--output", EVIDENCE[1], "--check"], cwd=work, env=env, check=True, timeout=180)
    if describe:
        result = subprocess.check_output([sys.executable, "-c", BLOCK_SDK +
            "\nfrom benchmarks.slm10.physical_followup import OUTPUT, describe\nimport json\nprint(json.dumps(describe(OUTPUT)))"],
            cwd=work, env=env, timeout=180)
        return json.loads(result)
    subprocess.run([sys.executable, "-c", BLOCK_SDK +
        "\nimport runpy\nrunpy.run_module('benchmarks.slm10.physical_followup', run_name='__main__')"],
        cwd=work, env=env, check=True, timeout=180)


def verify_current_mechanical_witnesses():
    """Recompute living CPU witnesses; do not overwrite or reissue a certificate."""
    from . import sdk_extension_execution as execution
    old_path = ROOT / EVIDENCE[1]
    historical = json.loads(old_path.read_bytes())
    current = execution.qualification()
    if current["status"] != "PASS" or current["physical_execution"] != "NOT_RUN":
        raise ValueError("current mechanical witnesses failed")
    # All semantic/roster data must still replay, not merely the PASS flag.
    if ({k: v for k, v in current.items() if k != "execution_sources"} !=
            {k: v for k, v in historical.items() if k != "execution_sources"}):
        raise ValueError("current mechanical witnesses differ from historical qualification")
    if current["execution_sources"] != historical["execution_sources"]:
        try:
            execution._require_qualification(old_path)
        except ValueError:
            print("PASS: stale historical qualification refused by current physical gate")
        else:
            raise ValueError("stale historical qualification was accepted")
    else:
        execution._require_qualification(old_path)
    return current


def main():
    with historical_checkout() as work:
        replay_historical(work)
    verify_current_mechanical_witnesses()
    print("PASS: archived byte roster and pinned replay; current CPU witnesses verified; no new qualification issued")


if __name__ == "__main__":
    main()
