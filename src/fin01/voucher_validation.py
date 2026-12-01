"""FIN01.2 F01: XBRL 2.1-aware validation of MoF electronic-voucher instances.

Successor of the FIN01.1 A03 validator. Corrections shipped in FIN01.2 after
the slot-23 adjudication (evidence/FIN001/FIN012/F01_ARELLE_ADJUDICATION.json
- the official air-ticket sample is valid; Arelle reports 0 errors):

* Concept typing from the local taxonomy: the instance's schemaRef chain is
  resolved locally (relative references only; remote-only references are
  rejected so taxonomy resolution stays local, authorized and reproducible)
  and element declarations supply substitutionGroup (item vs tuple) and type.
* Duplicate detection is XBRL-aware: repeated Tuples are legitimate detail
  groups (they carry no contextRef); duplicate *Items* with the same
  concept+context+unit are inconsistent duplicates only when their values
  differ (XBRL 2.1 consistency). A blanket acceptance of repeated elements is
  NOT implemented - undeclared or misused concepts remain errors.
* Item structure: Items must carry a resolvable contextRef and must not
  contain child elements; numeric items must carry a resolvable unitRef;
  non-finite numerics (NaN/INF text) are rejected.
* Tuple structure: Tuples must NOT carry contextRef/unitRef/decimals; their
  children must be declared (or structurally recognizable) facts.
* decimals semantics: "INF" is a legal exact-precision declaration; negative
  decimals are validated on the integer tail (rounded-to scale).
* Root identity is exact ({xbrli}xbrl), not any xbrli-namespace element.
* Nested facts are enumerated (Tuple children), not only root children.
* Contexts: id required and unique, entity identifier required, period
  required (instant or start/end).
* Units: unit elements are enumerated; every unitRef must resolve.
* Source locators: every fact records an element-path locator; resolve_locator
  re-resolves a locator against the instance (mismatch detection).

The validator never claims invoice authenticity: structure is not truth.
XXE safety: DTDs and external entities are refused before parsing.

Taxonomy fallback: when no local taxonomy resolves, concept typing falls back
to structural classification (contextRef present => Item; element children
present => Tuple) and the result records taxonomy_resolved=false; duplicate
semantics then only apply to structural Items.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Optional
from xml.etree import ElementTree as ET

XBRLI_NS = "http://www.xbrl.org/2003/instance"
XBRLI_LINKBASE_NS = "http://www.xbrl.org/2003/linkbase"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
XSD_NS = "http://www.w3.org/2001/XMLSchema"
XLINK_NS = "http://www.w3.org/1999/xlink"
MOF_TAXONOMY_RE = re.compile(r"^http://xbrl\.mof\.gov\.cn/taxonomy/")

# xbrli built-in numeric item types (XBRL 2.1 section 5/11): facts of these
# types (or user types derived from them by restriction in the local taxonomy
# chain - approximated by suffix match) must carry a unitRef.
NUMERIC_ITEM_TYPES = {
    "monetaryItemType", "sharesItemType", "pureItemType", "decimalItemType",
    "integerItemType", "nonPositiveIntegerItemType", "nonNegativeIntegerItemType",
    "positiveIntegerItemType", "negativeIntegerItemType", "longItemType",
    "intItemType", "shortItemType", "byteItemType", "unsignedLongItemType",
    "unsignedIntItemType", "unsignedShortItemType", "unsignedByteItemType",
    "floatItemType", "doubleItemType",
}

NON_FINITE = {"nan", "inf", "+inf", "-inf", "infinity", "+infinity", "-infinity"}

_CONTAINER_NS = {XBRLI_NS, XBRLI_LINKBASE_NS, XSI_NS, XLINK_NS}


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
    # FIN01.2 additions -----------------------------------------------------
    tuple_occurrences: int = 0
    item_occurrences: int = 0
    consistent_duplicate_items: int = 0
    taxonomy_resolved: bool = False
    taxonomy_files: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    fact_locators: dict[str, str] = field(default_factory=dict)  # locator -> text

    def as_dict(self) -> dict:
        return {"ok": self.ok, "errors": self.errors, "fact_count": self.facts,
                "context_count": self.contexts, "mof_namespaces": self.mof_namespaces,
                "amount_facts": self.amount_facts,
                "tuple_occurrences": self.tuple_occurrences,
                "item_occurrences": self.item_occurrences,
                "consistent_duplicate_items": self.consistent_duplicate_items,
                "taxonomy_resolved": self.taxonomy_resolved,
                "taxonomy_files": self.taxonomy_files,
                "limitations": self.limitations}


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


# --------------------------------------------------------------------------- #
# Local taxonomy resolution: schemaRef chain -> element declarations
# --------------------------------------------------------------------------- #

@dataclass
class _ConceptDecl:
    substitution_group: str  # "item" | "tuple" | ""
    type_name: str = ""      # QName-ish localname of the declared type


def _resolve_local_xsd(start: Path, seen: Optional[set] = None) -> tuple[set, bool]:
    """Collect locally resolvable XSD files starting from a schema path,
    following xs:import/xs:include schemaLocation references that resolve to
    local files. Returns (files, fully_local)."""
    files: set = set()
    queued = [start]
    seen = seen if seen is not None else set()
    fully_local = True
    while queued:
        p = queued.pop()
        key = str(p.resolve()).lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            text = _read_text_longpath_safe(p)
        except OSError:
            continue
        files.add(p)
        for m in re.finditer(r'schemaLocation="([^"]+)"', text):
            loc = m.group(1)
            if re.match(r"^[a-z][a-z0-9+.-]*://", loc):
                fully_local = False  # remote reference: not followed, noted
                continue
            child = (p.parent / loc).resolve()
            if child.suffix.lower() == ".xsd" and _exists_lp(child):
                queued.append(child)
    return files, fully_local


def _exists_lp(p: Path) -> bool:
    try:
        return p.exists()
    except OSError:
        return Path("\\\\?\\" + str(p.resolve())).exists()


def _parse_declarations(xsd_files: set) -> dict[tuple[str, str], _ConceptDecl]:
    """Element declarations keyed by (namespace, localname)."""
    decls: dict[tuple[str, str], _ConceptDecl] = {}
    for p in xsd_files:
        try:
            text = _read_text_longpath_safe(p)
        except OSError:
            continue
        try:
            root = ET.fromstring(text)
        except ET.ParseError:
            continue
        tns = root.get("targetNamespace", "")
        for el in root.iter(f"{{{XSD_NS}}}element"):
            name = el.get("name")
            if not name or not tns:
                continue
            sg = el.get("substitutionGroup", "")
            kind = "tuple" if sg.endswith(":tuple") else ("item" if sg.endswith(":item") else "")
            tname = el.get("type", "")
            tlocal = tname.split(":")[-1] if tname else ""
            decls[(tns, name)] = _ConceptDecl(kind, tlocal)
    return decls


def _find_in_extracted_package(instance: Path, basename: str) -> Optional[Path]:
    """Official MoF zip packages place entry-point XSDs in a taxonomy
    directory while instances live in a deep 附件3 directory; the schemaRef
    basename is searched within the enclosing *.zip.extracted tree (exact
    basename match, deterministic os.walk order)."""
    cur = Path(instance).resolve().parent
    root = None
    for part in [cur, *cur.parents]:
        if part.name.endswith(".zip.extracted"):
            root = part
            break
    if root is None:
        return None
    for dirpath, _dirs, files in os.walk(root):
        if basename in files:
            return Path(dirpath) / basename
    return None


def _load_local_taxonomy(instance: Path, root: ET.Element,
                         res: "VoucherCheckResult") -> dict[tuple[str, str], _ConceptDecl]:
    """Resolve the instance schemaRef locally and load declarations."""
    schema_ref = None
    for child in root:
        if child.tag == f"{{{XBRLI_LINKBASE_NS}}}schemaRef":
            href = child.get(f"{{{XLINK_NS}}}href")
            if href:
                schema_ref = href
    if schema_ref is None:
        res.limitations.append("no schemaRef element; structural concept typing only")
        return {}
    if re.match(r"^[a-z][a-z0-9+.-]*://", schema_ref):
        res.errors.append(
            f"schemaRef {schema_ref} is remote; taxonomy resolution must stay local")
        return {}
    xsd = (Path(instance).parent / schema_ref).resolve()
    if not _exists_lp(xsd):
        found = _find_in_extracted_package(Path(instance),
                                           Path(schema_ref).name)
        if found is None:
            res.limitations.append(
                f"schemaRef {schema_ref} does not resolve locally; structural concept typing only")
            return {}
        xsd = found.resolve()
        res.limitations.append(
            f"schemaRef {schema_ref} resolved by package-local search to {xsd.name}")
    files, fully_local = _resolve_local_xsd(xsd)
    if not fully_local:
        res.limitations.append(
            "taxonomy chain contains remote schemaLocation references (not followed)")
    decls = _parse_declarations(files)
    res.taxonomy_resolved = bool(decls)
    res.taxonomy_files = sorted(f.name for f in files)
    return decls


# --------------------------------------------------------------------------- #
# Core checks
# --------------------------------------------------------------------------- #

def _is_numeric(decl: Optional[_ConceptDecl], elem: ET.Element) -> bool:
    """Numeric iff the taxonomy type is a built-in numeric item type, or the
    element itself asserts numeric properties (unitRef/decimals) - per XBRL 2.1
    only numeric items may carry those attributes."""
    if decl is not None and decl.type_name in NUMERIC_ITEM_TYPES:
        return True
    return elem.get("decimals") is not None or elem.get("unitRef") is not None


def _classify(tag: str, decls: dict, elem: ET.Element) -> tuple[str, Optional[_ConceptDecl]]:
    """Return ('item'|'tuple'|'unknown', decl). Taxonomy declaration wins."""
    ns, local = (tag[1:].split("}", 1) + [""])[:2] if tag.startswith("{") else ("", tag)
    decl = decls.get((ns, local))
    if decl is not None and decl.substitution_group in ("item", "tuple"):
        return decl.substitution_group, decl
    has_ctx = elem.get("contextRef") is not None
    has_elem_children = any(c.tag.startswith("{") and
                            c.tag.split("}")[0].strip("{") not in _CONTAINER_NS
                            for c in elem)
    if has_ctx:
        return "item", decl
    if has_elem_children:
        return "tuple", decl
    return "unknown", decl


def _check_decimals(local: str, text: str, decimals: str, res: VoucherCheckResult) -> None:
    d = decimals.strip()
    if d.upper() == "INF":
        return  # XBRL 2.1: exact precision declaration, always satisfiable
    try:
        d_int = int(d)
    except ValueError:
        res.errors.append(f"fact {local}: non-integer decimals={decimals!r}")
        return
    try:
        value = Decimal(text)
    except InvalidOperation:
        res.errors.append(f"fact {local}: numeric-typed value {text!r} is not a decimal")
        return
    if not value.is_finite():
        res.errors.append(f"fact {local}: non-finite numeric value {text!r}")
        return
    if d_int >= 0:
        fraction = -value.as_tuple().exponent
        if isinstance(fraction, int) and fraction > d_int:
            res.errors.append(
                f"fact {local}: value {text} carries {fraction} fractional digits, "
                f"more than declared decimals={decimals}")
    else:
        # negative decimals: value must be rounded to a multiple of 10^-d_int
        scale = 10 ** (-d_int)
        if value % scale != 0:
            res.errors.append(
                f"fact {local}: value {text} is not rounded to the declared "
                f"decimals={decimals} (multiple of {scale})")


def check_instance(source: Path) -> VoucherCheckResult:
    root = _safe_parse(source)
    res = VoucherCheckResult(ok=True)

    # --- root identity: exactly {xbrli}xbrl -------------------------------
    if root.tag != f"{{{XBRLI_NS}}}xbrl":
        res.errors.append(f"root {root.tag} is not an XBRL instance element")

    # --- MoF taxonomy namespace presence -----------------------------------
    mof: list[str] = []
    try:
        mof = sorted({uri for _, (_prefix, uri) in ET.iterparse(str(source), events=["start-ns"])
                      if MOF_TAXONOMY_RE.match(uri)})
    except OSError:
        text = _read_text_longpath_safe(Path(source))
        import io
        mof = sorted({uri for _, (_prefix, uri) in ET.iterparse(io.StringIO(text),
                                                                events=["start-ns"])
                      if MOF_TAXONOMY_RE.match(uri)})
    if not mof:
        for k, v in root.attrib.items():
            if k.startswith("xmlns:") and MOF_TAXONOMY_RE.match(v):
                mof.append(v)
        mof.sort()
    if not mof:
        res.errors.append("no http://xbrl.mof.gov.cn/taxonomy/ namespace declared")
    res.mof_namespaces = mof

    # --- local taxonomy concept declarations -------------------------------
    decls = _load_local_taxonomy(Path(source), root, res)

    # --- contexts -----------------------------------------------------------
    ctx_ids: set[str] = set()
    for ctx in root.iter(f"{{{XBRLI_NS}}}context"):
        res.contexts += 1
        cid = ctx.get("id")
        if not cid:
            res.errors.append("context without id attribute")
        elif cid in ctx_ids:
            res.errors.append(f"duplicate context id {cid!r}")
        else:
            ctx_ids.add(cid)
        ident = ctx.find(f".//{{{XBRLI_NS}}}identifier")
        if ident is None or not (ident.text or "").strip():
            res.errors.append(f"context {cid!r} has no entity identifier")
        period = ctx.find(f".//{{{XBRLI_NS}}}period")
        if period is None or (period.find(f"{{{XBRLI_NS}}}instant") is None
                              and period.find(f"{{{XBRLI_NS}}}startDate") is None):
            res.errors.append(f"context {cid!r} has no usable period")

    # --- units ---------------------------------------------------------------
    unit_ids: set[str] = set()
    for unit in root.iter(f"{{{XBRLI_NS}}}unit"):
        uid = unit.get("id")
        if uid:
            if uid in unit_ids:
                res.errors.append(f"duplicate unit id {uid!r}")
            unit_ids.add(uid)
        else:
            res.errors.append("unit without id attribute")

    # --- facts (recursive; nested Tuple children included) -------------------
    # Duplicate Item consistency per XBRL 2.1: facts are duplicates only when
    # their parents are P-equals - i.e. both are the instance root, or both are
    # Tuple occurrences with equal content. Facts inside DIFFERENT Tuple
    # occurrences are never duplicates of each other.
    item_seen: dict[tuple, str] = {}
    locator_seq: dict[str, int] = {}
    ROOT_SCOPE = ("root",)

    def locator_for(elem: ET.Element) -> str:
        local = elem.tag.split("}")[-1]
        locator_seq[local] = locator_seq.get(local, 0) + 1
        return f"{local}[{locator_seq[local]}]"

    def fact_sig(elem: ET.Element) -> tuple:
        return (elem.tag, elem.get("contextRef") or "", elem.get("unitRef") or "",
                (elem.text or "").strip())

    def tuple_sig(elem: ET.Element) -> tuple:
        kids = []
        for c in elem:
            if not isinstance(c.tag, str) or not c.tag.startswith("{"):
                continue
            if c.tag[1:].split("}", 1)[0] in _CONTAINER_NS:
                continue
            ckind, _d = _classify(c.tag, decls, c)
            if ckind == "tuple":
                kids.append(tuple_sig(c))
            else:
                kids.append(fact_sig(c))
        return (elem.tag, tuple(sorted(kids, key=repr)))

    def walk(elem: ET.Element, scope: tuple) -> None:
        for child in elem:
            tag = child.tag
            if not isinstance(tag, str) or not tag.startswith("{"):
                continue
            ns = tag[1:].split("}", 1)[0]
            if ns in _CONTAINER_NS:
                continue
            local = tag.split("}")[-1]
            kind, decl = _classify(tag, decls, child)
            if decls and (ns, local) not in decls:
                res.errors.append(
                    f"undeclared concept {local} (namespace {ns}); instance "
                    "facts must be globally declared in the taxonomy")
            ctx_ref = child.get("contextRef")
            unit_ref = child.get("unitRef")
            decimals = child.get("decimals")
            text = (child.text or "").strip()
            loc = locator_for(child)

            if kind == "tuple":
                res.tuple_occurrences += 1
                res.facts += 1
                if ctx_ref is not None:
                    res.errors.append(
                        f"tuple {local} carries contextRef {ctx_ref!r}; "
                        "contextRef is an Item property (XBRL 2.1 4.2.1/4.3)")
                if unit_ref is not None or decimals is not None:
                    res.errors.append(
                        f"tuple {local} carries unitRef/decimals; not a Tuple property")
                # Tuple children must be recognizable facts
                for c in child:
                    if not isinstance(c.tag, str) or not c.tag.startswith("{"):
                        continue
                    cns = c.tag[1:].split("}", 1)[0]
                    clocal = c.tag.split("}")[-1]
                    if cns in _CONTAINER_NS:
                        continue
                    ckind, _cdecl = _classify(c.tag, decls, c)
                    if ckind == "unknown" and decls:
                        res.errors.append(
                            f"tuple {local} contains undeclared concept {clocal}")
                res.fact_locators[loc] = text
                walk(child, tuple_sig(child))
                continue

            # kind == "item" or "unknown": treat as a fact-like Item
            res.item_occurrences += 1
            res.facts += 1
            res.fact_locators[loc] = text
            if ctx_ref is None:
                res.errors.append(
                    f"fact {local} has no contextRef (Items must reference a context)")
            elif ctx_ref not in ctx_ids:
                res.errors.append(
                    f"fact {local} references unknown context {ctx_ref!r}")
            if unit_ref is not None and unit_ref not in unit_ids:
                res.errors.append(
                    f"fact {local} references unknown unit {unit_ref!r}")
            if any(isinstance(c.tag, str) and c.tag.startswith("{") and
                   c.tag[1:].split("}", 1)[0] not in _CONTAINER_NS for c in child):
                res.errors.append(
                    f"fact {local} contains child elements; Items are simple content")
            numeric = _is_numeric(decl, child)
            if numeric:
                if unit_ref is None:
                    res.errors.append(
                        f"numeric fact {local} has no unitRef")
                if decimals is not None and text:
                    if text.lower() in NON_FINITE:
                        res.errors.append(
                            f"fact {local}: non-finite numeric value {text!r}")
                    else:
                        _check_decimals(local, text, decimals, res)
                    try:
                        Decimal(text)
                        res.amount_facts.append(
                            {"concept": local, "value": text,
                             "decimals": decimals, "locator": loc})
                    except InvalidOperation:
                        pass
            # duplicate Item consistency, scoped to P-equals parents (XBRL 2.1)
            dkey = (tag, ctx_ref or "", unit_ref or "", scope)
            if dkey in item_seen:
                if item_seen[dkey] != text:
                    res.errors.append(
                        f"duplicate fact {local} for contextRef {ctx_ref!r} "
                        f"has inconsistent values {item_seen[dkey]!r} vs {text!r}")
                else:
                    res.consistent_duplicate_items += 1
            else:
                item_seen[dkey] = text

    walk(root, ROOT_SCOPE)
    if not decls and res.taxonomy_resolved is False and not res.limitations:
        res.limitations.append("taxonomy concept declarations unavailable")
    res.ok = not res.errors
    return res


def resolve_locator(source: Path, locator: str) -> str:
    """Resolve an element-path locator recorded by check_instance back to the
    element's text. Raises VoucherValidationError when the locator does not
    resolve (source locator mismatch detection)."""
    root = _safe_parse(source)
    seq: dict[str, int] = {}
    target = locator.strip()
    found: Optional[str] = None
    for elem in root.iter():
        if not isinstance(elem.tag, str) or not elem.tag.startswith("{"):
            continue
        local = elem.tag.split("}")[-1]
        seq[local] = seq.get(local, 0) + 1
        if f"{local}[{seq[local]}]" == target:
            found = (elem.text or "").strip()
            break
    if found is None:
        raise VoucherValidationError(f"source locator mismatch: {locator!r} does not resolve")
    return found
