"""Separate whole-model cooperative-matrix controls from repair qualification."""

import argparse
from pathlib import Path
import subprocess

from . import runtime_closure as closure
from .off_residual import ORDER, ROSTER_FILE, capture

ROOT = closure.ROOT
SPEC = ROOT / "evidence/IJSLM/13/coopmat-runtime-roster.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cell", choices=("auto-baseline", "auto-scalar", "off-scalar"), required=True)
    parser.add_argument("--port", type=int, default=19313)
    args = parser.parse_args()
    head = closure.git_head()
    for path in (Path(__file__).resolve(), SPEC, ORDER, ROSTER_FILE):
        frozen = subprocess.check_output(
            ["git", "show", f"{head}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
        )
        if path.read_bytes() != frozen:
            raise ValueError("Commit the exact cooperative-matrix trial roster before launch")
    spec, base = closure.read(SPEC), closure.read(ROSTER_FILE)
    if (spec["off_roster_sha256"] != closure.digest(ROSTER_FILE)
            or spec["short_warm_prompts_sha256"] != closure.fingerprint(closure.cache.PROMPTS)):
        raise ValueError("Control does not match the frozen witness")
    args.mode = "shortconv"
    args.shortconv_intervention = "reference" if args.cell == "auto-baseline" else "no-vulkan-coopmat"
    args.flash_off = args.cell == "off-scalar"
    args.r1_engine = args.assets / ".scratch/ijslm-12-routing-strict-engine"
    args.r1_manifest = ROOT / "evidence/IJSLM/RUNTIME_CLOSURE/r1-strict-manifest.json"
    if spec["strict_manifest_sha256"] != closure.digest(args.r1_manifest):
        raise ValueError("Uninstrumented strict binary manifest differs")
    if args.flash_off:
        prompts = closure.repeat_roster()
        schedule = [(cell, base["passing_control"] if "passing_control" in cell else
                            "preceding_input" if cell == "preceding_input" else "witness")
                    for cell in base["sequence"]]
        observe = lambda client, _folder, _trace: capture(client, schedule, prompts)
    else:
        observe = lambda client, folder, _trace: closure.shortconv(client, folder, None)
    closure.run(args, diagnostic={
        "weights": spec["cells"][args.cell]["weights"], "capture": observe,
        "proof_limit": spec["telemetry_probe_limit_per_process"], "roster_sha256": closure.digest(SPEC),
        "capture_runner_sha256": closure.digest(Path(__file__)), "mission_order_sha256": closure.digest(ORDER),
    })


if __name__ == "__main__":
    main()
