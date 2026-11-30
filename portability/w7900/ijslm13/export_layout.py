"""Export one local attention receipt to a ggml replay layout."""

import argparse
import json
from pathlib import Path

TYPES = {"f32": 0, "f16": 1, "bf16": 30}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("row", type=int, help="Zero-based capture row")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = args.index.read_bytes().splitlines()
    if not 0 <= args.row < len(rows):
        raise ValueError("Requested capture row is outside the actual receipt")
    row = json.loads(rows[args.row])
    if row["read_boundary"] != "scheduler-post-sync" or len(row["sources"]) != 5:
        raise ValueError("Unsupported attention receipt")
    lines = ["IJSLM13-ATTENTION-1", " ".join(map(str, row["operator_parameter_words"]))]
    for source in row["sources"]:
        values = [-1] if source is None else [TYPES[source["dtype"]], *source["shape"], *source["byte_strides"],
                                             source["view_offset"], source["capture_offset"], source["byte_count"]]
        lines.append(" ".join(map(str, values)))
    with args.output.open("x", encoding="ascii", newline="\n") as output:
        output.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
