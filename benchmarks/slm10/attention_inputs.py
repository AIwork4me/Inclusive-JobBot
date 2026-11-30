"""Capture the archived short and warm layer-2 attention graph inputs."""

import argparse
import json
from pathlib import Path
import subprocess

from . import runtime_closure as closure

ROOT = closure.ROOT
ORDER = ROOT / "docs/IJSLM_13_MISSION_ORDER.md"
ROSTER = ROOT / "evidence/IJSLM/13/attention-input-roster.json"
PATCH = ROOT / "patches/lfm3-ha-1.1/llama-b12359-capture-attention-inputs.patch"


def capture(client, folder, trace):
    observations = []
    index = trace.with_name(trace.name + ".inputs.jsonl")
    raw = trace.with_name(trace.name + ".inputs.bin")
    for mode, (cached, prompts) in closure.cache.PROMPTS.items():
        status, _, _ = client.post("/slots/0?action=erase", {})
        if status != 200:
            raise ValueError("Attention probe requires a fresh slot")
        for position in range(2):
            before = index.stat().st_size if index.exists() else 0
            graph_offset = trace.stat().st_size
            response = closure.cache.sample(client, prompts[0], cached)
            if response["http_status"] != 200:
                raise ValueError("Attention witness completion failed")
            with trace.open("rb") as stream:
                stream.seek(graph_offset)
                rows = [json.loads(line) for line in stream if line.strip()]
            with index.open("rb") as stream:
                stream.seek(before)
                events = [json.loads(line) for line in stream if line.strip()]
            with raw.open("rb") as payload:
                for event in events:
                    for source in event["sources"]:
                        if source is None:
                            continue
                        payload.seek(source["capture_offset"])
                        data = payload.read(source["byte_count"])
                        if len(data) != source["byte_count"]:
                            raise ValueError("Truncated attention tensor capture")
                        source["sha256"] = closure.sha256(data).hexdigest()
            target = [row for row in rows if row["tensor"] == "node_104"
                      and row["operation"] == "FLASH_ATTN_EXT" and row["shape"][2] in (13, 333)]
            if len(target) != len(events):
                raise ValueError("Attention output and source receipts do not bind one to one")
            # Warm cache repeats may reuse the full prefix. An absent prefill is explicit.
            observations.append({"mode": mode, "repeat_index": position, "response": response,
                                 "graph_output": target, "graph_inputs": events})
    return observations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--r1-engine", type=Path, required=True)
    parser.add_argument("--r1-manifest", type=Path, required=True)
    parser.add_argument("--port", type=int, default=19313)
    args = parser.parse_args()
    head = closure.git_head()
    for path in (Path(__file__).resolve(), ORDER, ROSTER, PATCH):
        committed = subprocess.check_output(
            ["git", "show", f"{head}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
        )
        if path.read_bytes() != committed:
            raise ValueError("Commit the input observer, runner, roster and order first")
    spec = closure.read(ROSTER)
    prompts_hash = closure.fingerprint(closure.cache.PROMPTS)
    if spec["prompts_sha256"] != prompts_hash or spec["attention"] != "auto":
        raise ValueError("Frozen attention witness differs")
    args.mode = "shortconv"
    args.shortconv_intervention = "reference"
    args.flash_off = False
    closure.run(args, diagnostic={
        "weights": ["Original"], "capture": capture, "proof_limit": spec["telemetry_probe_limit"],
        "roster_sha256": closure.digest(ROSTER), "capture_runner_sha256": closure.digest(Path(__file__)),
        "mission_order_sha256": closure.digest(ORDER), "attention_input_patch": closure.digest(PATCH),
    })


if __name__ == "__main__":
    main()
