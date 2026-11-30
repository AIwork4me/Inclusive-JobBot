"""Replay only the frozen failed Off prompt groups with adjacent controls."""

import argparse
import json
from pathlib import Path
import subprocess

from . import runtime_closure as closure
from .off_residual import ORDER, capture
from .residual_scores import compare

ROOT = closure.ROOT
ROSTER = ROOT / "evidence/IJSLM/13/off-failure-panel-roster.json"


def observe(client, folder, prompts, spec):
    arm = spec["weights"][folder.name]
    observations = []
    for group in arm:
        prompt, preceding = group["witness"], group["historical_preceding"]
        cells = [("erase_preceding_input", preceding), ("erase_initial", prompt)]
        cells.extend((f"reuse{index}", prompt) for index in range(1, 5))
        result = capture(client, cells, prompts)
        base = result[1]["response"]
        observations.append({
            "witness": prompt, "historical_preceding": preceding,
            "captures": result,
            "repeats": [{"cell": row["cell"], "score_sha256": closure.fingerprint(row["response"]["logprobs"]),
                         "comparison": compare(base, row["response"])} for row in result[2:]],
        })
    control = spec["passing_control"]
    end = capture(client, [("erase_passing_control", control), ("reuse_passing_control", control)], prompts)
    return {"groups": observations, "passing_control": end, "passing_control_comparison":
            compare(end[0]["response"], end[1]["response"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--runtime", choices=("r0", "r1-strict"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=19313)
    args = parser.parse_args()
    head = closure.git_head()
    for path in (Path(__file__).resolve(), ROSTER, ORDER, Path(__file__).with_name("off_residual.py")):
        committed = subprocess.check_output(
            ["git", "show", f"{head}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
        )
        if path.read_bytes() != committed:
            raise ValueError("Freeze the exact Off failure panel and runner before dispatch")
    spec = closure.read(ROSTER)
    prompts = closure.repeat_roster()
    historical_digest = closure.fingerprint([list(prompts.items()), closure.ha.SEED, 5])
    if spec["historical_dataset_sha256"] != historical_digest:
        raise ValueError("Historical prompt identity differs")
    if sum(len(groups) for groups in spec["weights"].values()) != 12:
        raise ValueError("Off failure group count differs")
    args.mode, args.shortconv_intervention, args.flash_off = "repeat-panel", "reference", True
    args.r1_engine = args.r1_manifest = None
    if args.runtime == "r1-strict":
        args.r1_engine = args.assets / ".scratch/ijslm-12-routing-strict-engine"
        args.r1_manifest = ROOT / "evidence/IJSLM/RUNTIME_CLOSURE/r1-strict-manifest.json"
    closure.run(args, diagnostic={
        "weights": list(spec["weights"]), "capture": lambda c, f, _t: observe(c, f, prompts, spec),
        "proof_limit": spec["telemetry_probe_limit_per_process"], "roster_sha256": closure.digest(ROSTER),
        "capture_runner_sha256": closure.digest(Path(__file__)), "mission_order_sha256": closure.digest(ORDER),
    })


if __name__ == "__main__":
    main()
