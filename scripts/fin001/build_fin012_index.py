"""Build evidence/FIN001/FIN012/FIN012_EVIDENCE_INDEX.json: successor index
with recomputed SHA256/bytes for every FIN012 artifact (the FIN011 lesson:
index hashes must match the FINAL artifact states)."""
import datetime as dt
import hashlib
import json
import os
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
D = REPO / "evidence/FIN001/FIN012"

def sha(p):
    h = hashlib.sha256()
    s = str(p.resolve())
    if os.name == "nt" and not s.startswith("\\\\?\\"):
        s = "\\\\?\\" + s
    with open(s, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

entries = []
for p in sorted(D.iterdir()):
    if p.is_file():
        entries.append({"artifact": f"evidence/FIN001/FIN012/{p.name}",
                        "sha256": sha(p), "bytes": p.stat().st_size})

doc = {
    "schema_version": 1,
    "artifact_id": "FIN012_EVIDENCE_INDEX",
    "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "predecessor": "evidence/FIN001/FIN011/FIN011_EVIDENCE_INDEX.json (hashes recorded at index time; B01/B03 were amended after - cause recorded in WAVE0_HISTORICAL_AUDIT.json)",
    "branch": "mission/fin01-2-mineru-four-tier-closure",
    "specification": "FIN-001 v0.4.0",
    "note": "hashes recomputed from final artifact states at index build time",
    "artifacts": entries,
}
out = D / "FIN012_EVIDENCE_INDEX.json"
out.write_text(json.dumps(doc, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
print(f"indexed {len(entries)} artifacts")
for e in entries:
    print(" ", e["artifact"].split("/")[-1], e["sha256"][:12], e["bytes"])
