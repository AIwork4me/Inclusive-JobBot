"""Pure repository identity; no SDK, GPU runtime or model dependencies."""
import subprocess

from evaluation.aeve.runtime import ROOT


def git_head():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
