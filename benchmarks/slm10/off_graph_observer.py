"""Observe the targeted Off residual at the scheduler graph boundary."""

import argparse
import json
from pathlib import Path
import subprocess

from . import runtime_closure as closure
from .off_residual import ORDER, ROSTER_FILE, capture
from .residual_scores import compare

ROOT = closure.ROOT
SCOPE = ROOT / "evidence/IJSLM/13/off-observer-roster.json"


def observe(client, folder, trace, schedule, prompts):
    prior = {}
    observations = []
    for cell, prompt_id in schedule:
        offset = trace.stat().st_size
        entry, = capture(client, [(cell, prompt_id)], prompts)
        with trace.open("rb") as stream:
            stream.seek(offset)
            raw = stream.read()
        graph = [json.loads(line) for line in raw.splitlines()]
        if not graph:
            raise ValueError(f"Observer produced no graph events: {cell}")
        initial, initial_graph = prior.setdefault(prompt_id, (entry["response"], graph))
        first = next(({"index": i, "initial": a, "current": b}
                      for i, (a, b) in enumerate(zip(initial_graph, graph)) if a != b), None)
        observations.append(entry | {
            "graph_sha256": closure.sha256(raw).hexdigest(),
            "graph_count": len(graph), "baseline_graph_count": len(initial_graph),
            "first_graph_difference": first, "score_sha256": closure.fingerprint(entry["response"]["logprobs"]),
            "response_comparison": compare(initial, entry["response"]),
        })
    return observations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=19313)
    args = parser.parse_args()
    head = closure.git_head()
    for path in (Path(__file__).resolve(), SCOPE, ROSTER_FILE, ORDER):
        frozen = subprocess.check_output(
            ["git", "show", f"{head}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
        )
        if path.read_bytes() != frozen:
            raise ValueError("Commit the exact Off observer scope first")
    spec, base = closure.read(SCOPE), closure.read(ROSTER_FILE)
    if spec["base_roster_sha256"] != closure.digest(ROSTER_FILE):
        raise ValueError("Off observer scope differs from the physical target")
    schedule = [(cell, base["passing_control" if "passing_control" in cell else
                            "preceding_input" if cell == "preceding_input" else "witness"])
                for cell in base["sequence"]]
    prompts = closure.repeat_roster()
    args.mode, args.shortconv_intervention, args.flash_off = "shortconv", "reference", True
    args.r1_engine = args.assets / ".scratch/ijslm-12-attention-trace-engine"
    args.r1_manifest = ROOT / "evidence/IJSLM/RUNTIME_CLOSURE/attention-observer-manifest.json"
    if closure.digest(args.r1_manifest) != spec["observer_manifest_sha256"]:
        raise ValueError("Off observer binary identity differs")
    closure.run(args, diagnostic={
        "weights": base["weights"], "capture": lambda c, f, t: observe(c, f, t, schedule, prompts),
        "proof_limit": base["telemetry_probe_limit_per_gpu_process"], "roster_sha256": closure.digest(SCOPE),
        "capture_runner_sha256": closure.digest(Path(__file__)), "mission_order_sha256": closure.digest(ORDER),
    })


if __name__ == "__main__":
    main()
