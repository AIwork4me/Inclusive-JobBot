"""Compare full ranked native score captures at the frozen operating point."""

import math
from statistics import median

from .ha11_cache import same_numerics

TOLERANCE = 1e-5


def compare(left, right):
    positions = []
    prefix_equal = left["prefix"] == right["prefix"]
    same_generated_prefix = prefix_equal
    for position, (initial, repeated, sampled_a, sampled_b) in enumerate(
        zip(left["logprobs"], right["logprobs"], left["tokens"], right["tokens"], strict=True), 1
    ):
        initial_rank = {token: rank for rank, (token, _) in enumerate(initial, 1)}
        repeat_rank = {token: rank for rank, (token, _) in enumerate(repeated, 1)}
        a, b = dict(initial), dict(repeated)
        shared = sorted(a.keys() & b.keys())
        deltas = [abs(a[key] - b[key]) for key in shared]
        ranks = [{"token": token, "initial_rank": initial_rank.get(token), "repeat_rank": repeat_rank.get(token)}
                 for token in sorted(a.keys() | b.keys()) if initial_rank.get(token) != repeat_rank.get(token)]
        positions.append({
            "position": position, "matched_generated_prefix": same_generated_prefix,
            "initial_sampled_token": sampled_a, "repeat_sampled_token": sampled_b,
            "initial_top1": initial[0][0], "repeat_top1": repeated[0][0],
            "initial_top1_top2_margin": initial[0][1] - initial[1][1],
            "repeat_top1_top2_margin": repeated[0][1] - repeated[1][1],
            "rank_changes": ranks, "shared_token_count": len(shared),
            "max_abs_logprob_delta": max(deltas, default=None),
            "median_abs_logprob_delta": median(deltas) if deltas else None,
            "rms_logprob_delta": math.sqrt(sum(x*x for x in deltas) / len(deltas)) if deltas else None,
            "zero_deltas": deltas.count(0.0), "over_tolerance_count": sum(x > TOLERANCE for x in deltas),
        })
        same_generated_prefix = same_generated_prefix and sampled_a == sampled_b
    return {
        "numerical_equivalence": "PASS" if same_numerics(left, right) else "FAIL",
        "token_equivalence": "PASS" if left["tokens"] == right["tokens"] else "FAIL",
        "prefix_equal": prefix_equal, "positions": positions,
        "max_abs_logprob_delta": max(
            (p["max_abs_logprob_delta"] for p in positions if p["max_abs_logprob_delta"] is not None), default=None
        ),
        "top1_crossing_positions": [p["position"] for p in positions if p["initial_top1"] != p["repeat_top1"]],
        "application_decision_boundary": "NOT_RUN",
    }
