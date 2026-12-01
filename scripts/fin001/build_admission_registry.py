"""Build the FIN01 admission artefacts from the committed discovery research.

Inputs (both committed, so this is reproducible without network access):
  research/FIN001/data_discovery/DATASET_DISCOVERY.json   (20 evidence-backed records)
  datasets/FIN001/manifests/DATASET_MANIFEST.json          (what was really acquired)

Outputs: admission registry, licence matrix (JSON + CSV), quarantine manifest.

Admission rule, in order:
  1. licence not verified at source            -> QUARANTINED (unknown permission is not approval)
  2. licence verified but commercially limited -> QUARANTINED
  3. commercially permitted and digest pinned  -> ADMITTED
  4. commercially permitted but not pinned     -> RESTRICTED (internal evaluation only)
"""
from __future__ import annotations
import argparse, csv, json, re, sys
from collections import Counter
from pathlib import Path

USES = ["internal_research_evaluation", "commercial_oriented_evaluation", "sft", "rl_harness_adapter",
        "harness2_optimization", "public_product_demonstration", "derivative_model_distribution",
        "raw_dataset_redistribution"]
PERSONAL = {"scid", "fatura", "cord", "sroie", "xfund", "funsd", "omnidocbench", "docvqa", "cdla"}
LICENSE_ENUM = {"CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-NC-4.0", "CC-BY-NC-SA-4.0", "MIT", "Apache-2.0",
                "BSD-3-Clause", "GPL-3.0", "AGPL-3.0", "CDLA-Permissive-2.0", "CUSTOM", "UNKNOWN", "NOASSERTION"}


def norm_id(raw: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", raw).strip("_").upper()
    return (s or "DS")[:63]


def license_code(text: str, verified: bool) -> str:
    t = (text or "").lower()
    if not verified:
        return "UNKNOWN"
    if "nc" in t and "sa" in t:
        return "CC-BY-NC-SA-4.0"
    if "nc" in t:
        return "CC-BY-NC-4.0"
    if "research purposes only" in t or "not for commercial" in t or "public information" in t:
        return "CUSTOM"
    if "apache" in t:
        return "Apache-2.0"
    if t.strip() == "mit" or t.startswith("mit"):
        return "MIT"
    if "cc by 4" in t or "cc-by-4" in t:
        return "CC-BY-4.0"
    return "NOASSERTION"


def uses_for(state: str, verified: bool) -> dict:
    if state == "ADMITTED":
        u = {k: "ALLOWED" for k in USES}
        u["public_product_demonstration"] = "RESTRICTED"
        u["raw_dataset_redistribution"] = "RESTRICTED"
        return u
    if state == "RESTRICTED":
        u = {k: "PROHIBITED" for k in USES}
        u["internal_research_evaluation"] = "ALLOWED"
        u["harness2_optimization"] = "RESTRICTED"
        return u
    u = {k: "PROHIBITED" for k in USES}
    u["internal_research_evaluation"] = "ALLOWED" if verified else "UNKNOWN"
    return u


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build FIN01 admission artefacts")
    ap.add_argument("--root", default=".")
    ap.add_argument("--discovery", default="research/FIN001/data_discovery/DATASET_DISCOVERY.json")
    ap.add_argument("--manifest", default="datasets/FIN001/manifests/DATASET_MANIFEST.json")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    recs = json.loads((root / args.discovery).read_text(encoding="utf-8"))["datasets"]
    man = json.loads((root / args.manifest).read_text(encoding="utf-8"))

    acquired: dict[str, list] = {}
    for e in man.get("entries", []):
        for a in e.get("artifacts", []):
            if a.get("status") != "VERIFIED":
                continue
            item = dict(a)
            item.setdefault("split", e.get("split", "full"))
            acquired.setdefault(e["dataset_id"], []).append(item)

    datasets, matrix, quarantine = [], [], []
    for rec in recs:
        did = norm_id(rec["id"])
        verified = bool(rec.get("license_verified"))
        lic_text = rec.get("license") or "UNKNOWN"
        code = license_code(lic_text, verified)
        commercial = (rec.get("commercial_use") or "UNKNOWN").upper()
        arts = acquired.get(did, [])

        if not verified or code in ("UNKNOWN", "NOASSERTION"):
            state = "QUARANTINED"; why = "licence not verified at source; unknown permission is not approval"
        elif commercial in ("RESTRICTED", "PROHIBITED"):
            state = "QUARANTINED"; why = "licence verified but restricts commercial use; quarantined from commercial evaluation, training and demonstration"
        elif commercial == "ALLOWED" and arts:
            state = "ADMITTED"; why = "licence verified, commercial use permitted, release pinned by sha256"
        else:
            state = "RESTRICTED"; why = "licence verified and commercially permitted, but no pinned artifact digest yet; internal evaluation only"

        evid = [u for u in (rec.get("primary_evidence_urls") or []) if u.startswith("https://")]
        lic_url = next((u for u in evid if "licen" in u.lower()), evid[0] if evid else rec["source_url"])
        personal = rec["id"].lower() in PERSONAL
        entry = {
            "dataset_id": did, "name": rec["name"],
            "maintainer": re.sub(r"https://(?:www\.)?([^/]+)/([^/]+).*", r"\1/\2", rec["source_url"]),
            "source_url": rec["source_url"], "primary_evidence_urls": evid or [rec["source_url"]],
            "license": {
                "code": code if code in LICENSE_ENUM else "CUSTOM",
                "name": lic_text[:180], "url": lic_url, "verified": verified,
                "covers_annotations": verified,
                "covers_underlying_documents": "public information" in lic_text.lower(),
                "commercial_use": commercial if commercial in ("ALLOWED", "RESTRICTED", "PROHIBITED", "UNKNOWN") else "UNKNOWN",
                "evidence_quote": (rec.get("notes") or "")[:400]},
            "allowed_uses": uses_for(state, verified), "admission_state": state,
            "artifacts": [{"url": a["url"], "sha256": a["sha256"], "bytes": a["bytes"],
                           "file_count": a.get("file_count", 0),
                           "split": a.get("split", "full"), "release": "pinned"} for a in arts],
            "splits": sorted({a.get("split", "full") for a in arts}) or ["full"],
            "privacy": {
                "contains_personal_data": personal,
                "contains_business_confidential": rec["id"].lower() in {"fatura", "cninfo"},
                "risk": "MEDIUM" if personal else "LOW",
                "controls": (["raw documents stay outside git; only derived annotations may be committed",
                             "no verbatim reproduction of personal fields in reports"] if personal else
                            ["public benchmark material, no personal data observed"]),
                "evidence": "see DATASET_DISCOVERY_REPORT.md section for " + rec["id"]},
            "contamination": {
                "risk": "HIGH" if rec["id"].lower() in {"finqa", "tat_qa", "financebench", "fineeval", "cfinbench", "finben", "cfbenchmark"} else "MEDIUM",
                "public_leaderboard_exposure": True,
                "notes": "public diagnostic set; never used to select a candidate on qualification data"},
            "reviewer": {"role": "FIN01 authoring self-audit; independent data reviewer NOT ASSIGNED",
                         "identity": "NOT_ASSIGNED", "independent_of_author": False},
            "decision_date": "2026-12-01",
            "rationale": why + " | evidence: " + "; ".join(evid[:2]),
            "open_questions": [(rec.get("notes") or "")[:200]] if rec.get("notes") else [],
        }
        datasets.append(entry)
        matrix.append({"dataset_id": did, "name": rec["name"], "license_code": entry["license"]["code"],
                       "license_verified": verified, "commercial_use": entry["license"]["commercial_use"],
                       "admission_state": state, "sft_allowed": entry["allowed_uses"]["sft"],
                       "redistribution": entry["allowed_uses"]["raw_dataset_redistribution"],
                       "privacy_risk": entry["privacy"]["risk"], "license_url": lic_url,
                       "pinned_artifacts": len(entry["artifacts"])})
        if state == "QUARANTINED":
            quarantine.append({"dataset_id": did, "reason": why,
                               "restricted_purposes": [k for k in USES if entry["allowed_uses"][k] == "PROHIBITED"],
                               "permitted_purposes": [k for k in USES if entry["allowed_uses"][k] == "ALLOWED"],
                               "release_condition": "written permission or a verified licence at source, plus a pinned artifact digest"})

    out = root / "datasets/FIN001/manifests"
    out.mkdir(parents=True, exist_ok=True)
    (out / "DATASET_ADMISSION_REGISTRY.json").write_text(json.dumps({
        "schema_version": 1, "registry_id": "FIN01_DATASET_ADMISSION_REGISTRY",
        "generated_utc": "2026-12-01T00:00:00Z", "review_status": "DRAFT_READY",
        "notes": "Admission states are data-governance classifications, not execution verdicts. No dataset is cleared for commercial use, training or redistribution without an independent data reviewer.",
        "datasets": datasets}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "DATASET_LICENSE_MATRIX.json").write_text(json.dumps({
        "schema_version": 1, "generated_utc": "2026-12-01T00:00:00Z", "rows": matrix},
        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "QUARANTINE_MANIFEST.json").write_text(json.dumps({
        "schema_version": 1, "manifest_id": "FIN01_QUARANTINE_MANIFEST",
        "generated_utc": "2026-12-01T00:00:00Z",
        "policy": "Quarantined material is excluded from commercial-oriented evaluation, SFT, RL/Harness Adapter training, derivative model distribution and product demonstration until an independent data reviewer records permission.",
        "quarantined": quarantine}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (out / "DATASET_LICENSE_MATRIX.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(matrix[0]))
        w.writeheader(); w.writerows(matrix)

    print("datasets:", len(datasets), dict(Counter(d["admission_state"] for d in datasets)))
    print("pinned artifacts:", sum(len(d["artifacts"]) for d in datasets))
    return 0


if __name__ == "__main__":
    sys.exit(main())
