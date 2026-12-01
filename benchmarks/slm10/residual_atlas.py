"""Reconcile the archived IJ-SLM repeat comparisons without inference."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from .runtime_closure import fingerprint, ha, repeat_roster

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "evidence/IJSLM/RUNTIME_CLOSURE"
OUTPUT = ROOT / "evidence/IJSLM/13"
PROFILES = {
    "r0": ("R0", "auto"),
    "r0-off": ("R0", "off"),
    "r1-strict": ("R1-strict", "auto"),
    "r1-strict-off": ("R1-strict", "off"),
}
WEIGHTS = {"Original": "Original", "HA-O": "OpenCode", "HA-P": "Pi", "HA-H": "Hermes"}
OFF_FAILURES = {"Original": 4, "OpenCode": 20, "Pi": 12, "Hermes": 12}


def comparison(profile, weight, baseline, repeat, index, prompt):
    initial = baseline["initial"]
    case_id = baseline["case_id"]
    base_scores = initial["logprobs"]
    base_score_sha = fingerprint(base_scores)
    repeat_score_sha = repeat["score_sha256"]
    same_scores = base_score_sha == repeat_score_sha
    changed = [position for position, (a, b) in enumerate(
        zip(initial["tokens"], repeat["tokens"], strict=True), 1) if a != b]
    numeric = repeat["numerical_equivalence"]
    tokens = repeat["exact_token_equivalence"]
    if (numeric not in {"PASS", "FAIL"} or tokens != ("FAIL" if changed else "PASS")
            or changed and numeric == "PASS"):
        raise ValueError(f"Inconsistent archive verdict for {profile}/{weight}/{case_id}/{index}")
    positions = [
        {"position": position, "initial_top1_token": scores[0][0],
         "initial_top2_token": scores[1][0], "initial_top1_top2_margin": scores[0][1] - scores[1][1],
         "repeat_top1_top2_margin": scores[0][1] - scores[1][1] if same_scores else None,
         "top_k_rank_changes": [] if same_scores else None,
         "max_abs_logprob_delta": 0.0 if same_scores else None}
        for position, scores in enumerate(base_scores, 1)
    ]
    return {
        "profile": profile, "weight": weight, "case_id": case_id, "repeat_index": index,
        "prompt_sha256": sha256(prompt.encode()).hexdigest(),
        "initial_prefix_sha256": fingerprint(initial["prefix"]),
        "initial_score_sha256": base_score_sha, "repeat_score_sha256": repeat_score_sha,
        "score_arrays_identical": same_scores, "numerical_equivalence": numeric,
        "exact_token_equivalence": tokens, "sampled_token_change_positions": changed,
        "initial_tokens": initial["tokens"], "repeat_tokens": repeat["tokens"],
        "positions": positions, "max_abs_logprob_delta": 0.0 if same_scores else None,
        "absolute_error_distribution": {"zero": sum(map(len, base_scores))} if same_scores else None,
        "top1_decision_boundary_crossed": False if same_scores else None,
        "application_decision_boundary": "NOT_RUN", "semantic_comparison": "NOT_RUN",
    }


def build():
    source = json.loads((ARCHIVE / "manifest.json").read_bytes())
    roster = repeat_roster()
    dataset = fingerprint([list(roster.items()), ha.SEED, 5])
    rows = []
    runs = {}
    by_profile = {}
    for profile, identity in PROFILES.items():
        filename = profile + "-repeat-panel.json"
        raw = (ARCHIVE / filename).read_bytes()
        if sha256(raw).hexdigest() != source["files"][filename]:
            raise ValueError(f"Source digest mismatch for {filename}")
        panel = json.loads(raw)
        if ((panel["runtime"], panel["flash_attention"]) != identity
                or panel["dataset_sha256"] != dataset or set(panel["arms"]) != set(WEIGHTS)):
            raise ValueError(f"Unexpected panel identity for {filename}")
        runs[profile] = {key: panel[key] for key in
                         ("run_id", "git_sha", "runner_sha256", "order_sha256", "engine", "base",
                          "host", "runtime", "flash_attention", "dataset_sha256")}
        runs[profile]["source_sha256"] = source["files"][filename]
        runs[profile]["weights"] = {}
        by_profile[profile] = {}
        for arm_id, weight in WEIGHTS.items():
            arm = panel["arms"][arm_id]
            observed = arm["observed"]
            if ([row["case_id"] for row in observed] != list(roster)
                    or arm["physical_gpu"] != "PASS"
                    or arm["loaded_runtime_module_sha256"] != panel["engine"]["binary_sha256"]):
                raise ValueError(f"Unexpected physical roster for {profile}/{weight}")
            runs[profile]["weights"][weight] = {
                "adapter_sha256": arm["adapter_sha256"], "launch": arm["launch"], "flags": arm["flags"],
            }
            pairs = []
            for baseline in observed:
                if len(baseline["repeats"]) != 4:
                    raise ValueError("Unexpected repeat count")
                for idx, repeat in enumerate(baseline["repeats"], 1):
                    pairs.append(comparison(profile, weight, baseline, repeat, idx, roster[baseline["case_id"]]))
            rows.extend(pairs)
            by_profile[profile][weight] = {
                field: dict(Counter(p[field] for p in pairs))
                for field in ("numerical_equivalence", "exact_token_equivalence")
            }
            if identity[1] == "off" and by_profile[profile][weight]["numerical_equivalence"]["FAIL"] != OFF_FAILURES[weight]:
                raise ValueError(f"Historical failure totals differ for {profile}/{weight}")

    off = {}
    for profile in ("r0-off", "r1-strict-off"):
        off[profile] = {(r["weight"], r["case_id"], r["repeat_index"]): r for r in rows
                        if r["profile"] == profile and r["numerical_equivalence"] == "FAIL"}
    r0, r1 = off.values()
    matched = []
    for key in sorted(r0.keys() & r1.keys()):
        lhs, rhs = r0[key], r1[key]
        matched.append({
            "weight": key[0], "case_id": key[1], "repeat_index": key[2],
            "initial_score_digest_match": lhs["initial_score_sha256"] == rhs["initial_score_sha256"],
            "repeat_score_digest_match": lhs["repeat_score_sha256"] == rhs["repeat_score_sha256"],
        })
    summary = {
        "schema_version": 1, "numerical_tolerance": 1e-5, "historical_completion_requests": len(rows) * 5 // 4,
        "historical_pairs": len(rows), "new_physical_requests": 0, "profiles": by_profile,
        "runs": runs, "off_failure_match": matched,
        "r0_off_only_failures": sorted(r0.keys() - r1.keys()),
        "r1_strict_off_only_failures": sorted(r1.keys() - r0.keys()),
        "off_failed_repeat_score_arrays_retained": 0,
        "off_failed_pairs_with_absolute_delta_recoverable": sum(
            r["max_abs_logprob_delta"] is not None for r in [*r0.values(), *r1.values()]),
        "physically_scoped_host": json.loads((ARCHIVE / "host-admission.json").read_bytes()),
    }
    return summary, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify published bytes without writing")
    args = parser.parse_args()
    summary, rows = build()
    artifacts = {
        "atlas-summary.json": json.dumps(summary, indent=2, sort_keys=True) + "\n",
        "atlas-pairs.jsonl": "".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows),
    }
    if not args.check:
        OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, contents in artifacts.items():
        path = OUTPUT / name
        data = contents.encode()
        if args.check:
            if path.read_bytes() != data:
                raise ValueError(f"Atlas replay differs for {name}")
        else:
            path.write_bytes(data)
    print(f"PASS {summary['historical_pairs']} archived pairs, {len(summary['off_failure_match'])} matched Off failures")


if __name__ == "__main__":
    main()
