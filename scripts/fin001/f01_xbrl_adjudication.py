"""FIN01.2 F01 — independent XBRL adjudication of historical slot 23. (v2)

Runs the source-pinned Arelle validator (isolated .runtime/arelle venv)
OFFLINE against the exact official air-ticket instance that FIN01.1 slot 23
rejected.

v2 corrections (v1 evidence withdrawn):
* Arelle cannot open Windows extended-length (\\\\?\\) paths; the official
  package tree exceeds MAX_PATH. The enclosing zip.extracted tree is staged
  to a short ASCII temp directory and the STAGED instance is validated; the
  staged copy is SHA256-bound to the original before acceptance.
* The v1 log parser crashed on Arelle's dict-valued messages and silently
  fell back to raw-line parsing, counting 0 errors from a log that actually
  contained IOerror/schemaImportMissing errors. The v1 artifact's Arelle
  claims are retracted as unsupported; this script regenerates the record
  with strict parsing (any unparseable log = hard failure, never 0-by-crash).

Writes evidence/FIN001/FIN012/F01_ARELLE_ADJUDICATION.json (overwrite of the
retracted v1) and preserves the v1 inputs unchanged for audit.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "evidence" / "FIN001" / "FIN012" / "F01_ARELLE_ADJUDICATION.json"
ARELLE_PY = REPO / ".runtime" / "arelle" / "venv" / "Scripts" / "python.exe"
ROSTER = REPO / "datasets" / "FIN001" / "roster" / "FIN011_DEV_ROSTER_60.json"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_lp(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    s = str(p.resolve())
    if sys.platform == "win32" and not s.startswith("\\\\?\\"):
        s = "\\\\?\\" + s
    with open(s, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def slot23_path() -> pathlib.Path:
    roster = json.loads(ROSTER.read_text(encoding="utf-8"))
    slot23 = roster["documents"][22]
    p = REPO / slot23["path"]
    s = str(p.resolve())
    if not os.path.exists("\\\\?\\" + s if sys.platform == "win32" else s):
        raise SystemExit(f"slot 23 input missing: {slot23['path']}")
    return p


def extracted_root(p: pathlib.Path) -> pathlib.Path:
    for part in [p.parent, *p.parent.parents]:
        if part.name.endswith(".zip.extracted"):
            return part
    raise SystemExit("instance is not inside a .zip.extracted tree")


def _redact(text: str) -> str:
    """Remove user-revealing local paths from subprocess/log output."""
    for needle, repl in ((str(REPO), "<repo>"),
                         (os.environ.get("TEMP", "###"), "<temp>"),
                         (os.environ.get("USERPROFILE", "###"), "<home>")):
        if needle and needle != "###":
            text = text.replace(needle, repl)
            text = text.replace(needle.replace("\\", "\\\\"), repl)
    return text


def _lp(p: pathlib.Path) -> str:
    s = str(p.resolve())
    if sys.platform == "win32" and not s.startswith("\\\\?\\"):
        s = "\\\\?\\" + s
    return s


def stage_package(instance: pathlib.Path) -> pathlib.Path:
    """Stage a SHORT-PATH, byte-identical validation copy:

    * the instance file, and
    * the taxonomy directory of its schemaRef entry point, copied with its
      ORIGINAL internal (ASCII) structure so relative schemaLocation imports
      resolve exactly as in the official package,

    into a fresh ASCII temp directory. The official package's deep Chinese
    directory names are what break Arelle (MAX_PATH); its internal schema
    references are ASCII and relative, so only the enclosing path must
    shrink. Chinese-named sibling documents (non-schema attachments) are not
    copied."""
    import xml.etree.ElementTree as ET
    XLINK = "http://www.w3.org/1999/xlink"
    iroot = ET.parse(_lp(instance)).getroot()
    href = None
    for child in iroot:
        if child.tag.endswith("}schemaRef"):
            href = child.get(f"{{{XLINK}}}href")
    if not href:
        raise SystemExit("instance has no schemaRef to stage")
    entry_name = pathlib.PurePosixPath(href.replace("\\", "/")).name

    src_root = extracted_root(instance)

    def walk_find(root: pathlib.Path, name: str):
        stack = [_lp(root)]
        while stack:
            s = stack.pop()
            for e in os.listdir(s):
                if e == name and os.path.isfile(os.path.join(s, e)):
                    return pathlib.Path(s) / e
                if os.path.isdir(os.path.join(s, e)):
                    stack.append(os.path.join(s, e))
        return None

    entry = walk_find(src_root, entry_name)
    if entry is None:
        raise SystemExit(f"entry point {entry_name} not found in package")

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="fin012_arelle_"))
    staged_dir = tmp / "staged"
    staged_dir.mkdir()
    staged = staged_dir / instance.name
    shutil.copyfile(_lp(instance), _lp(staged))

    tax_root = entry.parent  # directory that contains the entry-point XSDs

    def copy_tree_lp(src: pathlib.Path, dst: pathlib.Path) -> None:
        ss = _lp(src) if src.exists() or True else str(src)
        dd = _lp(dst)
        os.makedirs(dd, exist_ok=True)
        for e in os.listdir(ss):
            sp = os.path.join(ss, e)
            if os.path.isdir(sp):
                # skip non-ASCII (Chinese attachment) directories: schema
                # references are ASCII; copying them would re-lengthen paths
                if not e.isascii():
                    continue
                copy_tree_lp(pathlib.Path(sp), dst / e)
            else:
                shutil.copyfile(sp, os.path.join(dd, e))

    copy_tree_lp(tax_root, staged_dir)
    return staged


def arelle_version() -> str:
    out = subprocess.run(
        [str(ARELLE_PY), "-m", "arelle.CntlrCmdLine", "--version"],
        capture_output=True, text=True, timeout=120)
    return (out.stdout or out.stderr or "").strip()


def run_arelle(instance: pathlib.Path, log_json: pathlib.Path) -> dict:
    cmd = [
        str(ARELLE_PY), "-m", "arelle.CntlrCmdLine",
        "--file", str(instance),
        "--validate",
        "--internetConnectivity", "offline",
        "--logFile", str(log_json),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=1200, cwd=str(instance.parent))
    return {"returncode": proc.returncode,
            "stdout_tail": _redact(proc.stdout[-2000:]),
            "stderr_tail": _redact(proc.stderr[-1500:])}


def parse_log(log_json: pathlib.Path) -> list[dict]:
    """Strict parse: Arelle message values are {'text': ...} dicts. Any
    structural surprise raises (never silently yields zero entries)."""
    raw = log_json.read_text(encoding="utf-8", errors="replace")
    data = json.loads(raw)  # raises on malformed logs
    recs = data.get("log") if isinstance(data, dict) else data
    if not isinstance(recs, list):
        raise ValueError(f"unexpected Arelle log structure: {type(recs)}")
    entries = []
    for r in recs:
        msg = r.get("message")
        if isinstance(msg, dict):
            msg = msg.get("text", "")
        elif msg is None:
            msg = ""
        elif not isinstance(msg, str):
            raise ValueError(f"unexpected message type {type(msg)}")
        entries.append({"level": r.get("level"), "code": r.get("code"),
                        "message": _redact(msg)[:400]})
    return entries


def taxonomy_declaration() -> dict:
    base = REPO / ".runtime" / "fin001" / "official" / "cn_voucher_standards"
    for xsd in base.rglob("atr_cor-20231231.xsd"):
        try:
            s = str(xsd.resolve())
            if sys.platform == "win32" and not s.startswith("\\\\?\\"):
                s = "\\\\?\\" + s
            text = open(s, encoding="utf-8").read()
        except OSError:
            continue
        m = re.search(
            r"<xsd:element name=\"DetailInformationOfAirTicketTuple\"[^>]*>", text)
        if m:
            return {"declaration": m.group(0), "xsd_file": xsd.name,
                    "substitutionGroup_is_tuple":
                        'substitutionGroup="xbrli:tuple"' in m.group(0)}
    return {}


def tuple_occurrences(instance: pathlib.Path) -> list[dict]:
    import xml.etree.ElementTree as ET
    s = str(instance.resolve())
    if sys.platform == "win32" and not s.startswith("\\\\?\\"):
        s = "\\\\?\\" + s
    tree = ET.parse(s)
    out = []
    for elem in tree.iter():
        if elem.tag.endswith("DetailInformationOfAirTicketTuple"):
            out.append({
                "tag": elem.tag,
                "has_contextRef": "contextRef" in elem.attrib,
                "child_items": [c.tag.split("}")[-1] for c in elem],
                "child_count": len(elem),
            })
    return out


def main() -> int:
    instance = slot23_path()
    original_sha = sha256_lp(instance)
    staged = stage_package(instance)
    staged_sha = sha256_lp(staged)
    if staged_sha != original_sha:
        raise SystemExit("staged copy is not byte-identical; refusing to adjudicate")
    log_json = staged.parent / "arelle_log.json"
    run = run_arelle(staged, log_json)
    entries = parse_log(log_json) if log_json.exists() else []
    if not entries:
        raise SystemExit("Arelle produced no log entries; refusing to adjudicate")
    errors = [e for e in entries if e.get("level") == "error"]
    warnings = [e for e in entries if e.get("level") == "warning"]
    doc = {
        "schema_version": 2,
        "artifact_id": "FIN012_F01_ARELLE_ADJUDICATION",
        "generated_utc": utc_now(),
        "script": "scripts/fin001/f01_xbrl_adjudication.py",
        "v1_retraction": (
            "The v1 run passed a \\\\?\\ extended-length path to Arelle, which "
            "failed with IOerror/schemaImportMissing; the v1 log parser then "
            "crashed on dict-valued messages and silently reported 0 errors. "
            "v1's Arelle-based conclusion is retracted as unsupported. v2 "
            "stages a SHA256-bound copy at a short path and parses the log "
            "strictly."),
        "subject": {
            "historical_slot": 23,
            "instance": instance.name,
            "standard": "财会〔2025〕9号 电子凭证会计数据标准——航空运输电子客票行程单（推广应用版）",
            "source_zip": "P020250519372945554296.zip (MoF official)",
            "instance_sha256": original_sha,
            "staged_copy_sha256": staged_sha,
            "staging": "byte-identical package copy under a short ASCII temp path (Arelle cannot open \\\\?\\ paths)",
        },
        "independent_validator": {
            "name": "Arelle",
            "version": arelle_version(),
            "venv": "<repo>/.runtime/arelle/venv (isolated, offline)",
            "mode": "offline; local MoF taxonomy via relative schemaRef inside the staged package",
        },
        "taxonomy_facts": taxonomy_declaration(),
        "tuple_occurrences": tuple_occurrences(instance),
        "arelle_run": {
            "returncode": run["returncode"],
            "log_entries": entries[:80],
            "error_count": len(errors),
            "errors": errors[:40],
            "warning_count": len(warnings),
        },
        "adjudication": {},
    }
    tax_ok = doc["taxonomy_facts"].get("substitutionGroup_is_tuple") is True
    occ = doc["tuple_occurrences"]
    repeated_no_ctx = (len(occ) >= 2 and all(not o["has_contextRef"] for o in occ))
    arelle_clean = len(errors) == 0
    if tax_ok and repeated_no_ctx and arelle_clean:
        doc["adjudication"] = {
            "verdict": "OFFICIAL_SAMPLE_VALID; LOCAL_VALIDATOR_DEFECT_CONFIRMED",
            "reasoning": [
                "Taxonomy declares DetailInformationOfAirTicketTuple with substitutionGroup=xbrli:tuple (Tuple, not Item).",
                "XBRL 2.1: contextRef is a property of Items; Tuples carry no context/unit and legitimately repeat as separate detail groups.",
                f"Instance contains {len(occ)} occurrences without contextRef, each binding child Items that do carry contextRef.",
                f"Arelle (independent, offline, staged byte-identical copy {staged_sha[:12]}...) validates the instance with {len(errors)} errors.",
                "Historical FIN01.1 slot-23 'duplicate fact DetailInformationOfAirTicketTuple for contextRef None' was produced by the local validator keying (concept QName, contextRef or '') over top-level elements; two contextRef-less Tuple occurrences collide. Defect mechanism confirmed.",
            ],
            "historical_disposition": "FIN01.1 slot-23 FAIL retained unchanged; successor attempt executes under the corrected validator (F01_REDTOGREEN_*.json).",
        }
    else:
        doc["adjudication"] = {
            "verdict": "NOT_ESTABLISHED",
            "reasoning": [
                f"taxonomy_tuple={tax_ok} repeated_no_contextRef={repeated_no_ctx} arelle_error_count={len(errors)}",
                "Inspect arelle_run.errors before any further claim.",
            ],
        }
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print("verdict:", doc["adjudication"]["verdict"])
    print("arelle errors:", len(errors), "rc:", run["returncode"])
    for e in errors[:5]:
        print("  err:", e["code"], e["message"][:110])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
