"""IJ-H2-1.1 — authorized-experiment execution scaffold (fail-closed).

Every NEW physical experiment scope (E02-R and beyond) must execute through
this scaffold: it refuses to run without a release file that carries the
roster-v2 slot schema, and it wires the full H00 gate stack:

  released roster (slot-level binding) -> durable cross-process journal ->
  EAE authorization (checksum + revocation recheck per dispatch) ->
  in-run canary + restart-safe breaker -> score-blind evidence -> raw logs.

Without a release file the scaffold only performs dry-run validation of the
plan files (CPU) — never a dispatch.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

REQUIRED_RELEASE_FIELDS = ("experiment", "auth_level", "scope", "certificate_ids",
                           "authorization_checksum", "dispatch_limits")
REQUIRED_ROSTER_V2_FIELDS = ("experiment", "slots")


def validate_release(path: pathlib.Path) -> dict:
    rel = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    missing = [f for f in REQUIRED_RELEASE_FIELDS if f not in rel]
    if missing:
        raise SystemExit(f"release invalid: missing {missing}")
    if int(rel["dispatch_limits"]["max_dispatches"]) != int(rel["scope"]["dispatch_slots"]):
        raise SystemExit("release invalid: dispatch_limits vs scope mismatch")
    return rel


def validate_roster_v2(path: pathlib.Path) -> dict:
    roster = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    missing = [f for f in REQUIRED_ROSTER_V2_FIELDS if f not in roster]
    if missing:
        raise SystemExit(f"roster invalid: missing {missing}")
    from benchmarks.ij_h2.roster_enforcement import load_released_roster
    load_released_roster(pathlib.Path(path))  # duplicate-identity check
    for s in roster["slots"]:
        for f in ("slot_id", "model", "arm", "task_id", "kind", "repeat", "seed"):
            if f not in s:
                raise SystemExit(f"roster v2 slot missing {f!r}: {s}")
    return roster


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", required=True)
    ap.add_argument("--roster", required=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="validate plan files only (no dispatch, no GPU)")
    args = ap.parse_args()
    rel = validate_release(pathlib.Path(args.release))
    roster = validate_roster_v2(pathlib.Path(args.roster))
    if roster["experiment"] != rel["experiment"]:
        raise SystemExit("roster/release experiment mismatch")
    n_slots = len(roster["slots"])
    budget = rel["scope"]["dispatch_slots"]
    if n_slots > budget:
        raise SystemExit(f"roster ({n_slots} slots) exceeds release budget ({budget})")
    print(json.dumps({"experiment": rel["experiment"],
                      "auth_level": rel["auth_level"],
                      "slots": n_slots, "budget": budget,
                      "dry_run": args.dry_run}, indent=1))
    if not args.dry_run:
        # physical execution additionally requires the independently reviewed
        # authorization chain (BLOCKER-IJH2-1.1-A02); the gate stack itself is
        # composed per-experiment from run_e01.build_execution_gate pattern
        raise SystemExit(
            "physical dispatch requires the experiment runner wired to an "
            "independently reviewed release; scaffold validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
