"""Capture the PRE-FIX (red) behavior of the FIN01.1 validator on the exact
historical slot-23 instance, for the F01 red-to-green record. Run before the
validator correction lands."""
import json, pathlib, sys, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from fin01.voucher_validation import check_instance

REPO = pathlib.Path(__file__).resolve().parents[2]
roster = json.loads((REPO / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json").read_text(encoding="utf-8"))
p = REPO / roster["documents"][22]["path"]
lp = "\\\\?\\" + str(p.resolve())
r = check_instance(pathlib.Path(lp))
out = {
    "schema_version": 1,
    "artifact_id": "FIN012_F01_REDTOGREEN_PREFIX",
    "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "subject": str(p.name),
    "validator_state": "FIN01.1 voucher_validation.py as of 0d605174 (pre-correction)",
    "result": r.as_dict(),
}
dst = REPO / "evidence/FIN001/FIN012/F01_REDTOGREEN_PREFIX.json"
dst.write_text(json.dumps(out, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
print("ok:", r.ok, "| errors:", r.errors[:3], "| facts:", r.facts)
