"""Capture full native score arrays for the frozen Off-mode diagnostic roster."""

import argparse
import json
from pathlib import Path
import subprocess

from . import runtime_closure as closure

ROOT = closure.ROOT
ROSTER_FILE = ROOT / "evidence/IJSLM/13/off-target-roster.json"
ORDER = ROOT / "docs/IJSLM_13_MISSION_ORDER.md"


def schedule_for(spec):
    result = []
    for cell in spec["sequence"]:
        key = ("passing_control" if "passing_control" in cell else
               "preceding_input" if cell == "preceding_input" else "witness")
        result.append((cell, spec[key]))
    if len(result) != spec["dispatch_limit"]:
        raise ValueError("Frozen dispatch ceiling differs from exact roster")
    return result


def capture(client, roster, prompts):
    results = []
    for cell, prompt_id in roster:
        erase = None
        if cell.startswith("erase_"):
            status, _, body = client.post("/slots/0?action=erase", {})
            if status != 200:
                raise ValueError("Frozen Off diagnostic requires an explicit slot erase")
            erase = json.loads(body)
        response = closure.cache.sample(client, prompts[prompt_id], False)
        if response["http_status"] != 200:
            raise ValueError(f"Frozen Off diagnostic request failed at {cell}")
        results.append({"cell": cell, "case_id": prompt_id, "erase": erase, "response": response})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--runtime", choices=("r0", "r1-strict", "cpu"), required=True)
    parser.add_argument("--port", type=int, default=19313)
    args = parser.parse_args()
    head = closure.git_head()
    for path in (Path(__file__).resolve(), ORDER, ROSTER_FILE):
        committed = subprocess.check_output(
            ["git", "show", f"{head}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
        )
        if path.read_bytes() != committed:
            raise ValueError("Commit the exact diagnostic runner, roster and order first")
    spec = closure.read(ROSTER_FILE)
    historical = closure.repeat_roster()
    if (closure.fingerprint([list(historical.items()), closure.ha.SEED, 5]) != spec["historical_dataset_sha256"]
            or spec["seed"] != closure.ha.SEED or spec["n_predict"] != 4 or spec["top_k"] != 32
            or spec["temperature"] != -1.0 or spec["attention"] != "off" or spec["request_cache"]):
        raise ValueError("Frozen native request identity differs")
    roster = schedule_for(spec)
    args.mode = "cpu-shortconv" if args.runtime == "cpu" else "repeat-panel"
    args.shortconv_intervention = "reference"
    args.flash_off = True
    args.r1_engine = args.r1_manifest = None
    if args.runtime == "r1-strict":
        args.r1_engine = args.assets / ".scratch/ijslm-12-routing-strict-engine"
        args.r1_manifest = closure.ROOT / "evidence/IJSLM/RUNTIME_CLOSURE/r1-strict-manifest.json"
    closure.run(args, diagnostic={
        "weights": spec["weights"], "capture": lambda client, _folder, _trace: capture(client, roster, historical),
        "proof_limit": spec["telemetry_probe_limit_per_gpu_process"], "roster_sha256": closure.digest(ROSTER_FILE), "capture_runner_sha256": closure.digest(Path(__file__)),
        "mission_order_sha256": closure.digest(ORDER),
    })


if __name__ == "__main__":
    main()
