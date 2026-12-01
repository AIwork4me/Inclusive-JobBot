"""Collect FIN01-HW00 ROCm 10.2.0 release-provenance evidence.

The point of this script is not to assert that ROCm 10.2.0 exists. It records,
from primary AMD endpoints, exactly which artefacts are published for Windows /
gfx1100, what the official install command is, and which distribution channels
do NOT carry the release. A reviewer can re-run it and diff the result.

Writes: evidence/FIN001/FIN01/HW/HW00_RELEASE_PROVENANCE.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

INDEX = "https://stable.repo.amd.com/rocm/whl-next/"
DOCS_RELEASE_NOTES = "https://rocm.docs.amd.com/en/docs-10.2.0/about/release-notes.html"
DOCS_INSTALL = "https://rocm.docs.amd.com/en/latest/install/rocm.html"
DOCS_INSTALL_WIN = DOCS_INSTALL + "?senpai=radeon&w=compute&os=windows&i=pip&gfx=gfx1100&windows-ver=11&fam=all"
DOCS_PYTORCH_WIN = ("https://rocm.docs.amd.com/projects/ai-ecosystem/en/latest/frameworks/pytorch/"
                    "install.html?rocm-ver=10.2.0&w=compute&os=windows&i=pip&gfx=gfx1100&fam=all")
PROBES = [
    "https://repo.radeon.com/rocm/windows/",
    "https://repo.radeon.com/rocm/windows/rocm-rel-10.2.0/",
    "https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/",
    "https://download.pytorch.org/whl/rocm10.2/torch/",
    "https://download.pytorch.org/whl/rocm10.1/torch/",
    "https://rocm.nightlies.amd.com/v2/gfx110X-dgpu/",
]
PACKAGES = ["rocm", "rocm-sdk-core", "rocm-sdk-libraries", "rocm-sdk-device-gfx1100",
            "torch", "torchvision", "torchaudio"]


def fetch(url: str, timeout: int = 45) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "FIN01-HW-provenance/1.0"})
    rec: dict[str, Any] = {"url": url, "fetched_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            rec["status"] = resp.status
            rec["bytes"] = len(raw)
            rec["sha256"] = hashlib.sha256(raw).hexdigest()
            rec["text"] = raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        rec["status"] = exc.code
        rec["error"] = "HTTPError"
    except Exception as exc:  # noqa: BLE001 - recorded, not swallowed
        rec["status"] = None
        rec["error"] = type(exc).__name__ + ": " + str(exc)[:200]
    return rec


def strip_html(text: str) -> str:
    text = re.sub(r"(?is)<script.*?</script>", " ", text)
    text = re.sub(r"(?is)<style.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"[ \t\r\n]+", " ", html.unescape(text)).strip()


def first(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text)
    return m.group(1).strip() if m else None


def listing_versions(url: str, pattern: str) -> dict[str, Any]:
    rec = fetch(url)
    body = rec.pop("text", "") or ""
    names = re.findall(r'href="([^"]+)"', body)
    hits = sorted({n for n in names if re.search(pattern, n)})
    rec["matching_artifacts"] = hits
    rec["artifact_count"] = len(hits)
    return rec


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="FIN01-HW00 ROCm provenance collector")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    root = Path(args.repo_root).resolve()
    out = Path(args.out) if args.out else root / "evidence/FIN001/FIN01/HW/HW00_RELEASE_PROVENANCE.json"
    out.parent.mkdir(parents=True, exist_ok=True)

    rel = fetch(DOCS_RELEASE_NOTES)
    rel_text = strip_html(rel.pop("text", "") or "")
    inst = fetch(DOCS_INSTALL_WIN)
    inst_text = strip_html(inst.pop("text", "") or "")
    torch_doc = fetch(DOCS_PYTORCH_WIN)
    torch_text = strip_html(torch_doc.pop("text", "") or "")

    pip_cmds = sorted(set(re.findall(r"python -m pip install --index-url \S+ [^\n]{0,200}", inst_text)))
    torch_cmds = sorted(set(re.findall(r"python -m pip install --index-url \S+ [^\n]{0,220}", torch_text)))
    gfx1100_listed = "AMD Radeon RX 7900 XTX (gfx1100)" in inst_text
    adrenalin = sorted(set(re.findall(r"RN-RAD-WIN-[0-9-]+", inst_text)))

    packages: dict[str, Any] = {}
    for pkg in PACKAGES:
        packages[pkg] = listing_versions(INDEX + pkg + "/", r"10\.2\.0")

    probes = []
    for url in PROBES:
        rec = fetch(url)
        body = strip_html(rec.pop("text", "") or "")
        rec["contains_10_2_0"] = "10.2.0" in body
        rec["snippet"] = body[:400]
        probes.append(rec)

    doc = {
        "schema": "FIN01_HW00_RELEASE_PROVENANCE/v1",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "collector": "scripts/fin001/hw/fetch_rocm_provenance.py",
        "release": {
            "product": "ROCm Core SDK",
            "version": "10.2.0",
            "channel": "STABLE",
            "index_url": INDEX,
            "release_notes_url": DOCS_RELEASE_NOTES,
            "release_notes_status": rel.get("status"),
            "release_notes_title": first(r"(ROCm[^#]{0,60}10\.2\.0 release notes)", rel_text),
            "release_notes_date": first(r"(20[0-9]{2}-[0-9]{2}-[0-9]{2})", rel_text),
            "applies_to": ("Linux and Windows" if "Applies to Linux and Windows" in rel_text else "UNVERIFIED"),
            "is_nightly": False,
            "nightly_host_seen": "rocm.nightlies.amd.com",
        },
        "official_install_docs": {
            "url": DOCS_INSTALL_WIN,
            "status": inst.get("status"),
            "sha256": inst.get("sha256"),
            "pip_commands": pip_cmds,
            "gfx1100_listed_as_supported": gfx1100_listed,
            "windows_driver_requirement": ("AMD Software: Adrenalin Edition" if "Adrenalin" in inst_text else None),
            "adrenalin_release_notes": adrenalin,
            "warns_against_system32_dll_copy": ("Do not replace or copy the ROCm compiler and runtime DLLs to System32" in inst_text),
        },
        "official_pytorch_docs": {
            "url": DOCS_PYTORCH_WIN,
            "status": torch_doc.get("status"),
            "sha256": torch_doc.get("sha256"),
            "pip_commands": torch_cmds[:6],
        },
        "stable_index_packages": packages,
        "channel_probes": probes,
        "integrity_note": (
            "The AMD stable PEP 503 index publishes filenames but no per-file sha256 "
            "fragments. Provenance therefore binds to (a) the https-only stable index, "
            "(b) the exact wheel filenames recorded here, and (c) the installed "
            "dist-info RECORD digests captured by the HW01 runner."
        ),
    }
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print("WROTE " + str(out))
    print("release notes status=" + str(doc["release"]["release_notes_status"])
          + " date=" + str(doc["release"]["release_notes_date"])
          + " gfx1100_listed=" + str(gfx1100_listed))
    for pkg, rec in packages.items():
        print("  " + pkg + ": status=" + str(rec.get("status")) + " 10.2.0 artifacts=" + str(rec.get("artifact_count")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
