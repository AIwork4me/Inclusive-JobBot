"""FIN01.1 A03: acquire official CN electronic-voucher standard packages.

Downloads the 9 Electronic Voucher Accounting Data Standard (Electronic
Voucher Accounting Data Standard, Promotion and Application Version, Finance
and Accounting [2025] No. 9) packages plus the application guide from the
MoF Accounting Regulation Department into .runtime (outside git), verifies
them, and writes the committed inventory with digests and rights assessment.

Raw artifacts stay out of git: the taxonomy .xsd files carry an in-file
"Copyright 2023 Ministry of Finance, China. All rights reserved." header, so
we record digests, provenance URLs and element counts instead of
republishing.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import zipfile

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from fin01 import acquisition as acq  # noqa: E402

BASE = "https://kjs.mof.gov.cn/zt/kuaijixinxihuajianshe/dzpzkjsjbzshsd/sjbz/202505/"
GUIDE_BASE = "https://kjs.mof.gov.cn/zt/kuaijixinxihuajianshe/dzpzkjsjbzshsd/czznhjswd/202505/"
STORE = REPO / ".runtime" / "fin001" / "official" / "cn_voucher_standards"
OUT = REPO / "knowledge" / "F0011" if False else REPO / "knowledge" / "FIN001" / "vouchers"

MAGIC = {"zip": b"PK\x03\x04", "pdf": b"%PDF"}

#: zip file -> voucher type (from the official page t20250519_3964020.htm)
PACKAGES = [
    ("P020250617561583232009.zip", "Fully digitalized electronic invoices (electronic invoices incl. VAT special/general)"),
    ("P020250519372945377513.zip", "Electronic invoices (railway electronic tickets)"),
    ("P020250519372945554296.zip", "Electronic invoices (air transport electronic travel itinerary)"),
    ("P020250519372945742266.zip", "Fiscal electronic bills"),
    ("P020250519372945919678.zip", "Electronic non-tax revenue general payment book"),
    ("P020250519372946094260.zip", "Bank electronic receipts"),
    ("P020250519372946251875.zip", "Bank electronic statements"),
    ("P020250519372946417875.zip", "VAT electronic invoices (electronic ordinary and special invoices)"),
    ("P020250519372946579443.zip", "Treasury centralized payment electronic vouchers"),
]

GUIDE = ("P020250626339530232051.pdf", "Electronic Voucher Accounting Data Standard Application Guide (PDF)")


def opener(req, timeout=180):
    import urllib.request
    return urllib.request.urlopen(req, timeout=timeout)


def redact(text: str) -> str:
    """Strip local identities from error strings before they reach evidence."""
    import os
    return (text.replace(str(REPO), "<repo>")
                .replace(os.environ.get("USERPROFILE", "###"), "<home>"))


def sha(p: pathlib.Path) -> str:
    return acq.sha256_file(p)


def main() -> int:
    STORE.mkdir(parents=True, exist_ok=True)
    inventory = []
    for fname, vtype in PACKAGES + [GUIDE]:
        base = GUIDE_BASE if fname == GUIDE[0] else BASE
        url = base + fname
        dest = STORE / fname
        magic = MAGIC["zip" if fname.endswith(".zip") else "pdf"]
        rec = {"voucher_type": vtype, "file": fname, "url": url, "status": "FAILED"}
        try:
            r = acq.download(url, dest, opener, expected_bytes=None)
            head = dest.read_bytes()[:4]
            if head != magic:
                raise acq.AcquisitionError(
                    f"content is not {magic!r} (got {head!r}); official site served an error page")
            rec.update({"status": "VERIFIED", "sha256": r.sha256,
                        "sha256_source": r.sha256_source, "bytes": r.bytes,
                        "reused_existing": r.reused_existing})
            if fname.endswith(".zip"):
                extract = STORE / (fname + ".extracted")
                if extract.exists():
                    import shutil
                    shutil.rmtree(extract)
                inv = acq.safe_extract(dest, extract)
                xsd = [m for m in inv["members"] if m.endswith(".xsd")]
                instances = [m for m in inv["members"] if m.endswith(".xml")]
                rec["contents"] = {"file_count": inv["file_count"], "xsd_count": len(xsd),
                                   "instance_count": len(instances),
                                   "xsd": xsd, "instances": instances}
        except Exception as exc:  # noqa: BLE001
            rec["error"] = redact(type(exc).__name__ + ": " + str(exc)[:400])
        inventory.append(rec)
        print(rec["status"], fname, rec.get("bytes", 0))

    doc = {
        "schema_version": 1,
        "artifact_id": "FIN011_OFFICIAL_VOUCHER_SCHEMA_INVENTORY",
        "specification": "FIN-001 v0.4.0, FIN01.1 A03",
        "generated_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "legal_basis": {
            "notice": "Notice on Promoting the Application of the Electronic Voucher Accounting Data Standard (Finance and Accounting [2025] No. 9, 9 issuing bodies, signed 2025-05-09)",
            "notice_urls": [
                "https://www.mof.gov.cn/jrttts/202505/t20250521_3964264.htm",
                "https://kjs.mof.gov.cn/gongzuotongzhi/202505/t20250519_3964023.htm",
            ],
            "package_page": "https://kjs.mof.gov.cn/zt/kuaijixinxihuajianshe/dzpzkjsjbzshsd/sjbz/202505/t20250519_3964020.htm",
            "taxonomy_namespace_root": "http://xbrl.mof.gov.cn/taxonomy/2023-12-31/",
        },
        "rights": {
            "notice_text": ("regulatory document; Copyright Law Art.5 excludes laws/regulations and "
                            "official documents of legislative/administrative character from copyright"),
            "taxonomy_files": ("in-file header: 'Copyright 2023 Ministry of Finance, China. All rights "
                               "reserved. No part of this publication may be translated, reprinted or "
                               "reproduced ... without prior permission in writing' - raw XSD/instance "
                               "files kept OUTSIDE git (digests and provenance recorded here); "
                               "parsing/conforming to them is the stated purpose of publication"),
            "site_attribution": "mof.gov.cn footer requires attribution for reprints",
        },
        "national_standards_series": {
            "series": "GB/T 44554 Electronic Voucher Accounting Requirements parts 1-9 + GB/T 46971-2026 bank electronic statement",
            "openstd_index": "https://openstd.samr.gov.cn (public preview/download of recommended standards; GB/T 25500 XBRL spec full text withheld due to ISO/IEC copyright)",
        },
        "packages": inventory,
        "storage": "LOCAL_OUTSIDE_GIT (.runtime/fin001/official/cn_voucher_standards)",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "OFFICIAL_VOUCHER_SCHEMA_INVENTORY.json").write_text(
        json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    n_ok = sum(1 for r in inventory if r["status"] == "VERIFIED")
    print(f"packages verified: {n_ok}/{len(inventory)}")
    print("WROTE", OUT / "OFFICIAL_VOUCHER_SCHEMA_INVENTORY.json")
    return 0 if n_ok == len(inventory) else 1


if __name__ == "__main__":
    sys.exit(main())
