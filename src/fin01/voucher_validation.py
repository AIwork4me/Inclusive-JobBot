"""FIN01.1 A03: CPU-only validation of MoF electronic-voucher XBRL instances.

Small, dependency-free checks for the 电子凭证会计数据标准 (财会〔2025〕9号)
sample structure:

* XML parsed with DTDs and external entities forbidden (XXE-safe);
* root must be an XBRL instance (xbrli:xbrl) and declare a MoF taxonomy
  namespace (http://xbrl.mof.gov.cn/taxonomy/...);
* context entities must carry a scheme/identifier (document identity);
* numeric facts with decimals attributes must satisfy their declared scale
  (amount precision) when the value string carries more digits than
  declared;
* duplicate fact elements for the same concept+context are rejected.

This validator never claims invoice authenticity: schema validity proves
structure, not truth.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET

XBRLI_NS = "http://www.xbrl.org/2003/instance"
MOF_TAXONOMY_RE = re.compile(r"^http://xbrl\.mof\.gov\.cn/taxonomy/")


class VoucherValidationError(ValueError):
    pass


@dataclass
class VoucherCheckResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    facts: int = 0
    contexts: int = 0
    mof_namespaces: list[str] = field(default_factory=list)
    amount_facts: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"ok": self.ok, "errors": self.errors, "fact_count": self.facts,
                "context_count": self.contexts, "mof_namespaces": self.mof_namespaces,
                "amount_facts": self.amount_facts}


def _read_text_longpath_safe(source: Path) -> str:
    """Read UTF-8 text, falling back to the Windows extended-length (\\\\?\\)
    prefix when the path exceeds MAX_PATH (official package extraction trees
    contain deep Chinese directory names)."""
    try:
        return Path(source).read_text(encoding="utf-8")
    except OSError:
        s = str(Path(source).resolve())
        if sys.platform == "win32" and not s.startswith("\\\\?\\"):
            s = "\\\\?\\" + s
        return open(s, encoding="utf-8").read()


def _safe_parse(source: Path) -> ET.Element:
    """Parse XML with DTDs and external entities refused."""
    parser = ET.XMLParser()
    text = _read_text_longpath_safe(Path(source))
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise VoucherValidationError("DTD/ENTITY declarations are not accepted in voucher instances")
    try:
        return ET.fromstring(text, parser=parser)
    except ET.ParseError as exc:
        raise VoucherValidationError(f"malformed XML: {exc}") from exc


def check_instance(source: Path) -> VoucherCheckResult:
    root = _safe_parse(source)
    res = VoucherCheckResult(ok=True)

    if not root.tag.startswith("{" + XBRLI_NS + "}"):
        res.errors.append(f"root {root.tag} is not an XBRL instance element")
    mof: list[str] = []
    try:
        mof = sorted({uri for _, (_prefix, uri) in ET.iterparse(str(source), events=["start-ns"])
                      if MOF_TAXONOMY_RE.match(uri)})
    except OSError:
        # deep path: re-parse the long-path text for namespaces
        text = _read_text_longpath_safe(Path(source))
        import io
        mof = sorted({uri for _, (_prefix, uri) in ET.iterparse(io.StringIO(text),
                                                                 events=["start-ns"])
                      if MOF_TAXONOMY_RE.match(uri)})
    # ET already parsed; collect namespaces from the raw root attribs fallback
    if not mof:
        for k, v in root.attrib.items():
            if k.startswith("xmlns:") and MOF_TAXONOMY_RE.match(v):
                mof.append(v)
        mof.sort()
    if not mof:
        res.errors.append("no http://xbrl.mof.gov.cn/taxonomy/ namespace declared")
    res.mof_namespaces = mof

    seen_facts: set[tuple[str, str]] = set()
    for ctx in root.findall(f"{{{XBRLI_NS}}}context"):
        res.contexts += 1
        ident = ctx.find(f".//{{{XBRLI_NS}}}identifier")
        if ident is None or not (ident.text or "").strip():
            res.errors.append(f"context {ctx.get('id')!r} has no entity identifier")

    for child in root:
        tag = child.tag
        if not tag.startswith("{"):
            continue
        ns, local = tag[1:].split("}", 1)
        if ns in (XBRLI_NS, "http://www.xbrl.org/2003/linkbase",
                  "http://www.w3.org/2001/XMLSchema-instance"):
            continue
        ctx_ref = child.get("contextRef")
        decimals = child.get("decimals")
        text = (child.text or "").strip()
        key = (tag, ctx_ref or "")
        if key in seen_facts and local not in ("context", "unit"):
            res.errors.append(f"duplicate fact {local} for contextRef {ctx_ref!r}")
        seen_facts.add(key)
        res.facts += 1
        if decimals is not None and text:
            try:
                value = Decimal(text)
            except InvalidOperation:
                continue
            res.amount_facts.append({"concept": local, "value": text, "decimals": decimals})
            try:
                dec_int = int(decimals)
            except ValueError:
                res.errors.append(f"fact {local}: non-integer decimals={decimals!r}")
                continue
            if dec_int >= 0:
                fraction = -value.as_tuple().exponent if isinstance(value.as_tuple().exponent, int) else 0
                if fraction > dec_int:
                    res.errors.append(
                        f"fact {local}: value {text} carries {fraction} fractional digits, "
                        f"more than declared decimals={decimals}")
    res.ok = not res.errors
    return res
