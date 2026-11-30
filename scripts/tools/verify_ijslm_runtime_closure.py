"""Replay portable IJ-SLM-1.2 evidence without starting an inference process."""

import json
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evidence/IJSLM/RUNTIME_CLOSURE"
UPSTREAM = "b1b770d90d94cad9e9ea5b993bdbc383a522fb28"


def load(name):
    return json.loads((EVIDENCE / name).read_bytes())


def verify():
    manifest = load("manifest.json")
    for name, expected in manifest["files"].items():
        if Path(name).name != name or sha256((EVIDENCE / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Evidence digest differs for {name}")
    for name in manifest["routing"]:
        r = load(name)
        arm = r["arms"]["HA-O"]
        if arm["physical_gpu"] != "PASS":
            raise ValueError("Routing report lacks Radeon proof")
        for row in arm["observed"]["controls"].values():
            for field in ("request", "response"):
                key = field + "_utf8"
                if key in row and sha256(row[key].encode()).hexdigest() != row[field + "_sha256"]:
                    raise ValueError("Raw routing body bytes differ")
    strict = load("r1-strict-routes.json")["arms"]["HA-O"]["observed"]["controls"]
    if len(strict) != 46 or any(row["status"] != "PASS" for row in strict.values()):
        raise ValueError("Strict routing control roster or outcomes differ")
    witnesses = set()
    for record in manifest["physical_proof"]:
        identity = (record["file"], record["arm"])
        if identity in witnesses:
            raise ValueError("Duplicate Radeon witness")
        witnesses.add(identity)
        r = load(record["file"])
        arm = r["arms"][record["arm"]]
        launch = arm["launch"]
        if (arm["physical_gpu"] != "PASS" or not launch["owns_port"]
                or launch["backend"] != "vulkan" or launch["layers_offloaded"] != 25
                or UPSTREAM not in launch["engine_build"]
                or r["host"]["driver"] != "32.0.22018.5"
                or arm["loaded_runtime_module_sha256"] != r["engine"]["binary_sha256"]):
            raise ValueError("Launch or loaded engine identity differs")
        pid_prefix = f'pid_{launch["pid"]}_'
        activity, memory = record["activity"], record["memory"]
        if (not activity["instance"].startswith(pid_prefix) or not memory["instance"].startswith(pid_prefix)
                or activity["kind"] != "gpu_engine" or activity["engtype"] not in ("3D", "Compute")
                or not 0 < activity["utilization"] <= 100
                or memory["kind"] != "gpu_process_memory" or memory["committed_bytes"] <= 0
                or record["counters_sha256"] != arm["telemetry"]["counters_sha256"]):
            raise ValueError("Process GPU activity or memory witness differs")
    for name, count in manifest["launch_counts"].items():
        file = name + ".json"
        run = load(file)
        if len(run["arms"]) != count:
            raise ValueError("Physical launch coverage differs")
        for arm, receipt in run["arms"].items():
            if receipt.get("backend") == "CPU":
                if receipt["physical_gpu"] != "NOT_RUN" or receipt["layers_offloaded"] != 0:
                    raise ValueError("CPU reference has invalid physical attribution")
            elif (file, arm) not in witnesses:
                raise ValueError("Missing Radeon process witness")
    configurations = ("r0", "r0-off", "r1-strict", "r1-strict-off")
    agent_hashes, numeric_hashes = set(), set()
    for name in configurations:
        trial = load(name + "-agent-pilot.json")
        if (len(trial["arms"]) != 4 or any(len(arm["observed"]) != 9 for arm in trial["arms"].values())
                or trial["core_trial_attribution"] != 0):
            raise ValueError("Matched development pilot roster differs")
        agent_hashes.add(trial["dataset_sha256"])
        panel = load(name + "-repeat-panel.json")
        numeric_hashes.add(panel["dataset_sha256"])
        if (len(panel["arms"]) != 4
                or any(len(arm["observed"]) != 30 or any(len(row["repeats"]) != 4 for row in arm["observed"])
                       for arm in panel["arms"].values())):
            raise ValueError("Matched numerical panel roster differs")
    if len(agent_hashes) != 1 or len(numeric_hashes) != 1:
        raise ValueError("Matched rosters use different dataset identities")
    for name in ("attention-trace-auto", "attention-trace-off", "attention-trace-restore"):
        run = load(name + ".json")
        off = name.endswith("-off")
        by_mode = run["arms"]["Original"]["observed"].values()
        if len(by_mode) != 2 or any(row["contrasts"]["repeat"]["byte_identical_layers"] != (13 if off else 2)
                                    for row in by_mode):
            raise ValueError("Attention restoration witness differs")
    state = json.loads((ROOT / "MISSION_STATE_IJSLM_RUNTIME_CLOSURE.json").read_bytes())
    if state["independent_selection"] != "NO_QUALIFIED_CONFIGURATION" or state["core_trial_attribution"] != 0:
        raise ValueError("Runtime research must not grant independent selection or count core trials")
    return len(manifest["files"]), len(manifest["physical_proof"])


if __name__ == "__main__":
    files, arms = verify()
    print(f"PASS {files} evidence files and {arms} Radeon process witnesses")