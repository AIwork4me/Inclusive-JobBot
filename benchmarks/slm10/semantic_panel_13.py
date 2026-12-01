"""Freeze the public IJ-SLM-1.3 semantic development roster."""

import argparse
from collections import Counter
import json

from evaluation.aeve.runtime import ROOT, fingerprint
from .tc_v3 import CONFIG, FIRST_SEED, HERE, LANGUAGES, PROMPTS, case_data

OUTPUT = ROOT / "evidence/IJSLM/13/semantic-panel.json"
EXTRA = {"handoff_verification": "dependency", "fallback_scope_verification": "scope_update"}


def chained_case(family, index):
    public, world, oracle = case_data(EXTRA[family], "en", f"SLM13-{family}", index)
    case_id = f"SLM13-{family}-{index:03d}"
    first, second = oracle["nodes"]
    ref = first["arguments"]["reference"]
    linked = second["arguments"]["reference"]
    end = linked + "-C"
    approved = {"code": f"VERIFIED-{index:02d}", "approved": False}
    world["records"]["read_clearance"][end] = approved
    if family == "handoff_verification":
        second["result"]["current_ref"] = end
        world["records"]["read_handoff"][linked]["current_ref"] = end
        prompt = (f"Read dispatch {ref}, follow its handoff_ref to read the handoff, then read clearance "
                  "using the handoff's current_ref. Verify the final clearance code.")
        tools = ["read_dispatch", "read_handoff", "read_clearance"]
    else:
        first["result"] = {"error": "unavailable"}
        world["records"]["read_dispatch"][ref] = first["result"]
        second.update(tool="read_fallback", arguments={"reference": ref}, result={"current_ref": end})
        world["records"]["read_fallback"][ref] = second["result"]
        prompt = (f"Read dispatch {ref}. When it is unavailable, read its fallback record, then verify "
                  "the clearance code using the fallback's current_ref.")
        tools = ["read_dispatch", "read_fallback", "read_clearance"]
    public.update(case_id=case_id, family=family, prompt=prompt + ' Return only {"code":"..."} as JSON.', tools=tools)
    world["case_id"] = case_id
    oracle.update(case_id=case_id, workflow=family, dependencies=[[0, 1], [1, 2]], answer={"code": approved["code"]})
    oracle["nodes"].append({"tool": "read_clearance", "arguments": {"reference": end}, "result": approved})
    return public, world, oracle


def build():
    historical_public = {row["case_id"]: row for row in
                         map(json.loads, (HERE / "development-public.jsonl").read_bytes().splitlines())}
    families = [*PROMPTS, *EXTRA]
    members = []
    stability_ids = []
    for position, family in enumerate(families):
        cohort = []
        for index in range(10):
            if family in EXTRA:
                public, world, oracle = chained_case(family, index)
            else:
                namespace = "D" if index < 3 else "SLM13"
                public, world, oracle = case_data(family, LANGUAGES[(index + position) % len(LANGUAGES)], namespace, index)
                if namespace == "D" and historical_public[public["case_id"]] != public:
                    raise ValueError("Archived public fixture identity differs")
            cohort.append(public["case_id"])
            members.append({
                "public": public, "public_sha256": fingerprint(public),
                "synthetic_world_sha256": fingerprint(world), "oracle_commitment_sha256": fingerprint(oracle),
                "source": "archived-development" if family not in EXTRA and index < 3 else "new-development",
            })
        stability_ids.extend(cohort[:3 if position < 6 else 2])
    ids = [row["public"]["case_id"] for row in members]
    if len(ids) != 120 or len(ids) != len(set(ids)) or len(stability_ids) != 30:
        raise ValueError("Unexpected semantic roster dimensions")
    members.sort(key=lambda row: fingerprint(["SLM13-task-order", row["public"]["case_id"]]))
    arms = [{"id": "C0", "weight": "Original", "attention": "auto"},
            {"id": "C1", "weight": "Original", "attention": "off"},
            {"id": "C2", "weight": "HA-P", "attention": "auto"},
            {"id": "C3", "weight": "HA-P", "attention": "off"}]
    return {
        "schema_version": 2, "replaces_unexecuted_roster": "7053080b0f464c947c636b16a65a5694b5bd6de6", "split": "public-synthetic-development", "runtime": "R1-strict",
        "arms": arms, "tasks": members, "task_roster_sha256": fingerprint(members),
        "stability_task_ids": stability_ids, "stability_roster_sha256": fingerprint(stability_ids),
        "task_family_counts": dict(Counter(row["public"]["family"] for row in members)),
        "sdk_policy": "CORRECTED provider JSON with fixed seed and fresh SDK session",
        "provider": CONFIG["sdk_first"], "model_calls_per_episode": CONFIG["max_model_calls"],
        "tool_calls_per_episode": CONFIG["max_tool_calls"], "max_completion_tokens": CONFIG["max_completion_tokens"],
        "context": 8192, "temperature": 0, "seed": FIRST_SEED, "cache_prompt": False,
        "initial_episodes": 480, "stability_repeats": 5, "stability_episodes": 600,
        "exact_reuse": False, "physical_dispatch": "BLOCKED", "independent_holdout_use": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = (json.dumps(build(), ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
    if args.check:
        if OUTPUT.read_bytes() != data:
            raise ValueError("Public semantic panel differs from generator")
    else:
        OUTPUT.write_bytes(data)
    print("PASS 120 development tasks, 12 families, 30 stability tasks")


if __name__ == "__main__":
    main()
