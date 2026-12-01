"""POST-FIX (green) capture: corrected validator on the exact historical
slot-23 instance plus every official native-XML roster instance."""
import datetime, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from fin01.voucher_validation import check_instance

REPO = pathlib.Path(__file__).resolve().parents[2]
roster = json.loads((REPO / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json").read_text(encoding="utf-8"))
results = []
for i, doc in enumerate(roster["documents"], 1):
    if doc.get("parse_route") != "NATIVE_XML":
        continue
    p = REPO / doc["path"]
    lp = "\\\\?\\" + str(p.resolve())
    r = check_instance(pathlib.Path(lp))
    results.append({
        "slot": i, "file": p.name, "ok": r.ok, "errors": r.errors[:8],
        "facts": r.facts, "tuples": r.tuple_occurrences, "items": r.item_occurrences,
        "taxonomy_resolved": r.taxonomy_resolved,
        "taxonomy_files": r.taxonomy_files[:6],
        "limitations": r.limitations,
    })
    print(f"slot {i:02d} {p.name[:44]:44s} ok={r.ok} tuples={r.tuple_occurrences} "
          f"items={r.item_occurrences} tax={r.taxonomy_resolved} errs={r.errors[:2]}")
out = {
    "schema_version": 1,
    "artifact_id": "FIN012_F01_REDTOGREEN postfix",
    "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "validator_state": "FIN01.2 corrected voucher_validation.py (XBRL-aware)",
    "prefix_evidence": "evidence/FIN001/FIN012/F01_REDTOGREEN_PREFIX.json",
    "results": results,
}
(REPO / "evidence/FIN001/FIN012/F01_REDTOGREEN_POSTFIX.json").write_text(
    json.dumps(out, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
