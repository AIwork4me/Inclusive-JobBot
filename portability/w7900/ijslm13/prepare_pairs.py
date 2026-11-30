"""Audit active versus fully masked cache rows and prepare a zero-padding intervention."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import struct

from export_layout import TYPES

ROLES = ("q", "k", "v", "mask", "sink")


def descriptor(row):
    lines = ["IJSLM13-ATTENTION-1", " ".join(map(str, row["operator_parameter_words"]))]
    for source in row["sources"]:
        values = [-1] if source is None else [
            TYPES[source["dtype"]], *source["shape"], *source["byte_strides"],
            source["view_offset"], source["capture_offset"], source["byte_count"],
        ]
        lines.append(" ".join(map(str, values)))
    return "\n".join(lines) + "\n"


def offsets(source, row):
    width, _, heads, batches = source["shape"]
    item, by_row, by_head, by_batch = source["byte_strides"]
    base = source["capture_offset"] + row * by_row
    return (base + batch * by_batch + head * by_head + col * item
            for batch in range(batches) for head in range(heads) for col in range(width))


def inspect_pair(initial, repeat, payload, controlled):
    a, b = initial["sources"], repeat["sources"]
    if (initial["operator_parameter_words"] != repeat["operator_parameter_words"]
            or len(a) != 5 or len(b) != 5):
        raise ValueError("Mismatched operator identity")
    for lhs, rhs in zip(a, b, strict=True):
        if lhs is None and rhs is None:
            continue
        if lhs is None or rhs is None or any(lhs[k] != rhs[k] for k in ("shape", "dtype", "byte_strides", "view_offset")):
            raise ValueError("Mismatched tensor layout")
    mask = a[3]
    keys, queries, heads, batches = mask["shape"]
    if mask["dtype"] != "f16" or (heads, batches) != (1, 1):
        raise ValueError("Expected the registered F16 mask layout")
    mask_strides = mask["byte_strides"]
    mask_locations = [[query * mask_strides[1] + key * mask_strides[0] for query in range(queries)]
                      for key in range(keys)]
    fully_masked = set()
    for key, locations in enumerate(mask_locations):
        values = [struct.unpack_from("<e", payload, mask["capture_offset"] + p)[0] for p in locations]
        if any(not (math.isfinite(number) or number == -math.inf) for number in values):
            raise ValueError("Nonfinite mask value other than negative infinity")
        if all(value == -math.inf for value in values):
            fully_masked.add(key)
    details = {"active_mask_rows": keys - len(fully_masked), "fully_masked_rows": len(fully_masked),
               "diffs": {}, "input_span_digests": {}}
    for role, lhs, rhs in zip(ROLES, a, b, strict=True):
        if lhs is None:
            continue
        details["input_span_digests"][role] = [
            sha256(payload[t["capture_offset"]:t["capture_offset"] + t["byte_count"]]).hexdigest()
            for t in (lhs, rhs)
        ]
        if role not in ("k", "v"):
            continue
        if lhs["dtype"] != "f16" or lhs["shape"][1] != keys:
            raise ValueError("Expected F16 K/V aligned to the mask")
        changed, nonfinite = Counter(), Counter()
        differing_rows = []
        for key in range(keys):
            bucket = "fully_masked" if key in fully_masked else "active"
            row_changed = False
            for aa, bb in zip(offsets(lhs, key), offsets(rhs, key), strict=True):
                left, right = payload[aa:aa + 2], payload[bb:bb + 2]
                if left != right:
                    changed[bucket] += 1
                    row_changed = True
                for name, value in (("initial", left), ("repeat", right)):
                    if not math.isfinite(struct.unpack("<e", value)[0]):
                        nonfinite[f"{name}_{bucket}"] += 1
                if key in fully_masked:
                    for variant_key in ("kv", role):
                        variant = controlled[variant_key]
                        variant[aa:aa + 2] = variant[bb:bb + 2] = b"\0\0"
            if row_changed:
                differing_rows.append(key)
        details["diffs"][role] = {"changed_elements": dict(changed), "changed_rows": differing_rows,
                                  "nonfinite_elements": dict(nonfinite)}
    return details


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    cli.add_argument("payload", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    report = json.loads(args.report.read_bytes())
    observed = report["arms"]["Original"]["observed"]
    rows = [row for capture in observed for row in capture["graph_inputs"]]
    payload = args.payload.read_bytes()
    if len(rows) != 4 or any(r["read_boundary"] != "scheduler-post-sync" for r in rows):
        raise ValueError("Expected all four frozen observation cells")
    for row in rows:
        for source in row["sources"]:
            if source is None:
                continue
            first, count = source["capture_offset"], source["byte_count"]
            span = payload[first:first + count]
            if len(span) != count or sha256(span).hexdigest() != source["sha256"]:
                raise ValueError("Captured span differs from the physical receipt")
    controlled = {role: bytearray(payload) for role in ("kv", "k", "v")}
    details = {mode: inspect_pair(rows[index], rows[index + 1], payload, controlled)
               for mode, index in (("short", 0), ("warm", 2))}
    args.output.mkdir(parents=True, exist_ok=False)
    for label, row in zip(("short-initial", "short-repeat", "warm-initial", "warm-repeat"), rows, strict=True):
        (args.output / f"{label}.txt").write_text(descriptor(row), encoding="ascii", newline="\n")
    digests = {}
    for role, variant in controlled.items():
        (args.output / f"masked-{role}-zeroed.bin").write_bytes(variant)
        digests[role] = sha256(variant).hexdigest()
    summary = {"schema_version": 2, "captured_payload_sha256": sha256(payload).hexdigest(),
               "zeroed_payload_sha256": digests["kv"], "role_payload_sha256": digests, "modes": details}
    (args.output / "mask-analysis.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                                                   encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
