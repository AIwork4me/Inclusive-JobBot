"""FIN01.2 F09 prep: pre-parse the 8 preregistered B08 primary documents
through the FIN01.2 route (det/rec on EP + persistent cache) so the doclib
parse cache exists before the A/B/C arms run (the historical B08 blocker:
queue backlog prevented cache; root cause was the per-crop det compile cost
that F03 eliminated).

Stages:
1. start `mineru server start` (managed mode) with FIN012 env on the worker;
2. ensure_parse for each of the 8 documents (tier: basic for the pilot);
3. poll until parsed content is cached (the exact MineruError the arms hit
   historically must be gone);
4. record per-document timing + cache state.

This script orchestrates; it does NOT run the arms (separate, frozen
scripts per arm at F09 execution time).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]

B08_PRIMARY = [
    ".runtime/fin001/dev_docs/synthetic/contracts/cn_contract_syn_01.pdf",
    ".runtime/fin001/dev_docs/synthetic/contracts/cn_contract_syn_02.pdf",
    ".runtime/fin001/dev_docs/synthetic/contracts/cn_contract_syn_03.pdf",
    ".runtime/fin001/dev_docs/synthetic/contracts/cn_contract_syn_04.pdf",
    ".runtime/fin001/dev_docs/synthetic/contracts/cn_contract_syn_05.pdf",
    ".runtime/fin001/dev_docs/synthetic/statements/cn_statement_syn_01.pdf",
    ".runtime/fin001/dev_docs/synthetic/statements/cn_statement_syn_02.pdf",
    ".runtime/fin001/dev_docs/synthetic/statements/cn_statement_syn_03.pdf",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="basic")
    ap.add_argument("--dry-run", action="store_true",
                    help="verify documents exist and print the plan only")
    args = ap.parse_args(argv)

    missing = [p for p in B08_PRIMARY if not (REPO / p).exists()]
    plan = {"generated_utc": utc_now(), "tier": args.tier,
            "documents": [{"path": p,
                           "sha256": None if missing else __import__("hashlib").sha256(
                               (REPO / p).read_bytes()).hexdigest()}
                          for p in B08_PRIMARY]}
    if args.dry_run or missing:
        print(json.dumps({"missing": missing, "plan": plan}, indent=1))
        return 0 if not missing else 1

    out = REPO / "evidence/FIN001/FIN012/F09_PREWARM_PLAN.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
    print("plan written:", out.name)
    print("execution: ensure_parse via the local managed server with "
          "FIN012_AMDGPU_ROUTE=1 (run at F09 time on the free GPU)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
