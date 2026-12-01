"""Sanitize user-revealing local paths in an evidence JSON file.

Replaces every observable form of the repository path (native, escaped-
double-backslash as stored inside JSON strings, forward-slash) with <repo>,
and the TEMP/USERPROFILE roots likewise. Idempotent; display-level redaction
only (recorded facts unchanged).

Usage: python scripts/tools/sanitize_evidence.py FILE [FILE ...]
"""
from __future__ import annotations

import json
import os
import pathlib
import sys


def sanitize_text(t: str, repo: str) -> str:
    forms = {repo, repo.replace("\\", "\\\\"), repo.replace("\\", "/")}
    for extra in (os.environ.get("TEMP", ""), os.environ.get("USERPROFILE", "")):
        if extra:
            forms |= {extra, extra.replace("\\", "\\\\"), extra.replace("\\", "/")}
    for frm in sorted((f for f in forms if f), key=len, reverse=True):
        t = t.replace(frm, "<repo>" if frm.lower().startswith(repo.lower()) else "<local>")
    return t


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    repo = str(pathlib.Path(__file__).resolve().parents[2])
    for name in argv[1:]:
        p = pathlib.Path(name)
        t = p.read_text(encoding="utf-8")
        t2 = sanitize_text(t, repo)
        if t2 != t:
            p.write_text(t2, encoding="utf-8")
            print("sanitized", name)
        else:
            print("clean", name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
