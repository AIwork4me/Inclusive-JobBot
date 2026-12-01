"""Arelle independent cross-check across ALL official native roster instances
(FIN01.2 F01 completeness record). Reuses the staging approach proven on
slot 23: short-path copy, original ASCII taxonomy structure, offline mode,
strict log parsing."""
import datetime
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f01_xbrl_adjudication as adj  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
REPO = adj.REPO
roster = json.loads((REPO / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json").read_text(encoding="utf-8"))
out = {"generated_utc": adj.utc_now(),
       "validator": "Arelle offline (staged short-path copies, strict log parse)",
       "results": []}
for i, doc in enumerate(roster["documents"], 1):
    if doc.get("parse_route") != "NATIVE_XML":
        continue
    p = REPO / doc["path"]
    orig_sha = adj.sha256_lp(p)
    staged = adj.stage_package(p)
    staged_sha = adj.sha256_lp(staged)
    if staged_sha != orig_sha:
        out["results"].append({"slot": i, "file": p.name, "error": "staged copy digest mismatch"})
        continue
    log = staged.parent / "arelle_log.json"
    run = adj.run_arelle(staged, log)
    entries = adj.parse_log(log) if log.exists() else []
    errors = [e for e in entries if e.get("level") == "error"]
    out["results"].append({"slot": i, "file": p.name, "rc": run["returncode"],
                           "sha256": orig_sha,
                           "arelle_error_count": len(errors),
                           "errors": [{"code": e["code"], "message": e["message"][:160]} for e in errors[:6]]})
    print(f"slot {i:02d} rc={run['returncode']} errors={len(errors)} {p.name[:40]}")
(REPO / "evidence/FIN001/FIN012/F01_ARELLE_ALL_NATIVE.json").write_text(
    json.dumps(out, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
print("wrote F01_ARELLE_ALL_NATIVE.json")
