"""Verify the public IJ-SLM-1.3 evidence seal without dispatching inference."""

from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evidence/IJSLM/13"


def read(name):
    return json.loads((EVIDENCE / name).read_bytes())


def verify():
    manifest = read("manifest.json")
    actual = {p.name for p in EVIDENCE.iterdir() if p.is_file() and p.name != "manifest.json"}
    if actual != set(manifest["files"]):
        raise ValueError("Mission evidence roster differs")
    for name, expected in manifest["files"].items():
        if sha256((EVIDENCE / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Mission evidence digest differs: {name}")
    atlas = read("atlas-summary.json")
    if (atlas["historical_pairs"] != 1920 or len(atlas["off_failure_match"]) != 48
            or atlas["r0_off_only_failures"] or atlas["r1_strict_off_only_failures"]
            or any(not p["initial_score_digest_match"] or not p["repeat_score_digest_match"]
                   for p in atlas["off_failure_match"])):
        raise ValueError("Off atlas no longer reconciles")
    captures = read("off-target-results.json")
    if len(captures["archive_array_backfill"]) != 16:
        raise ValueError("Recovered historical array coverage differs")
    expanded = read("off-expanded-results.json")
    weights = {"Original": "Original", "HA-O": "OpenCode", "HA-P": "Pi", "HA-H": "Hermes"}
    expected = {(profile, row["weight"], row["case_id"], row["repeat_index"])
                for row in atlas["off_failure_match"] for profile in ("r0-off", "r1-strict-off")}
    observed = {(row["profile"], weights.get(row["weight"], row["weight"]), row["case_id"], row["repeat_index"])
                for row in expanded["archive_array_backfill"]}
    if (len(expanded["archive_array_backfill"]) != 96 or observed != expected
            or any(row["analysis"]["max_abs_logprob_delta"] <= atlas["numerical_tolerance"]
                   or row["analysis"]["token_equivalence"] != "PASS"
                   or row["analysis"]["top1_crossing_positions"] for row in expanded["archive_array_backfill"])):
        raise ValueError("Full Off historical failure recovery differs")
    physical_input = read("attention-input-results.json")
    replay = read("operator-replay-results.json")
    separated = read("operator-kv-role-results.json")["comparisons"]["Vulkan0"]
    non_fused = read("operator-non-fused-results.json")["comparisons"]
    for mode in ("short", "warm"):
        vk, cpu = (replay["comparisons"][backend] for backend in ("Vulkan0", "CPU"))
        if (vk["captured"][mode] <= 0 or vk["masked-kv-zeroed"][mode] != 0
                or vk["captured-restored"][mode] != vk["captured"][mode]
                or any(result[mode] != 0 for result in cpu.values())
                or separated["masked-k-zeroed"][mode] != vk["captured"][mode]
                or separated["masked-v-zeroed"][mode] != 0
                or any(result[mode] != 0 for backend in non_fused.values() for result in backend.values())):
            raise ValueError("Masked-KV operator contrast differs")
    if (not all(row["reused_process_bitwise"] for result in replay["backends"].values() for row in result.values())
            or replay["executable_sha256"] != physical_input["operator_executable_sha256"]
            or replay["module_sha256"] != physical_input["operator_runtime_modules_sha256"]):
        raise ValueError("Isolated output or module identity differs")
    for key, row in replay["backends"]["Vulkan0"].items():
        if key.startswith("captured-") and not row["isolated_output_matches_graph_fnv64"]:
            raise ValueError("Isolated replay no longer matches the physical graph fingerprint")
    candidate = read("coopmat-candidate-results.json")
    stages = candidate["stages"]
    full = stages["full"]
    if (set(stages) != {"targeted", "backend", "routing", "full"}
            or any(stage["status"] != "PASS" for stage in stages.values())
            or stages["routing"]["summary"]["routing"] != {"PASS": 46}
            or set(full["summary"]) != set(weights)
            or any(arm["numeric"] != {"PASS": 120} or arm["token"] != {"PASS": 120}
                   or arm["max_abs_logprob_delta"] != 0 for arm in full["summary"].values())
            or full["report"]["runtime_env"] != {"GGML_VK_DISABLE_COOPMAT": "1"}
            or full["report"]["flash_attention"] != "off"):
        raise ValueError("Scalar candidate's registered full regression differs")
    semantic = read("semantic-panel.json")
    if (len(semantic["tasks"]) != 120 or len(semantic["task_family_counts"]) != 12
            or len(semantic["stability_task_ids"]) != 30 or semantic["independent_holdout_use"] != 0):
        raise ValueError("Semantic roster differs")
    state = json.loads((ROOT / "MISSION_STATE_IJSLM_13.json").read_bytes())
    if state["independent_selection"] != "NO_QUALIFIED_CONFIGURATION" or state["core_trial_attribution"] != 0:
        raise ValueError("Independent and core-trial dispositions differ")
    return len(actual)


if __name__ == "__main__":
    print(f"PASS {verify()} sealed mission evidence files")
