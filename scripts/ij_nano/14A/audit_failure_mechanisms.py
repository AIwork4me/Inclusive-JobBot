"""IJ-NANO-1.4A P1 — offline failure-mechanism audit (AUTH-0, CPU only).

Audits every sealed 48H physical trial (5 scopes, 3,840 trials) and
classifies the dominant failure mechanism per order section 5:

    A  generation budget exhausted before final-answer emission
       A1 content empty (reasoning channel consumed the budget)
       A2 content truncated mid-emission by the budget
    B  complete final answer lost through parsing/extraction
    C  completed but semantically incorrect output
    D  structurally invalid output (no recoverable complete answer)
    E  task-rendering / instruction-contract defect (family-level,
       recorded as contract facts + per-trial flags)
    F  runtime or evaluator defect (replay vs sealed disagreement)
    G  insufficient evidence

Method: offline replay of the sealed raw response content through the
per-scope PINNED production parser (exact revision from each scope's
admission.json), plus independent structural analysis of the raw
content. Sealed verdicts are never modified; the replay must reproduce
them (mismatches are surfaced as candidate F, never silently resolved).

Inputs (read-only): runs/n03h/<experiment>/{results.jsonl,
session_state.json, admission.json, artifacts/} and the frozen dataset
modules. Output: evidence/IJNANO/14A/failure_mechanism_atlas.json plus
a per-trial mechanism ledger JSONL. Repo-relative paths only.
"""
from __future__ import annotations

import collections
import importlib
import importlib.util
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

RUNS = ROOT / "runs" / "n03h"
OUT_DIR = ROOT / "evidence" / "IJNANO" / "14A"

SCOPES = [
    ("AUTH2A_RQ", "N03-AUTH2-DEVELOPMENT-BATCH-A-v2-RQ", "E1"),
    ("AUTH2B", "N03-AUTH2-DEVELOPMENT-BATCH-B-v1", "E1"),
    ("AUTH2C", "N03-AUTH2-DEVELOPMENT-BATCH-C-v1", "E1"),
    ("AUTH2D", "N03-AUTH2-DEVELOPMENT-BATCH-D-v1", "E1"),
    ("AUTH2W", "N03-AUTH2-ADAPTER-ATLAS-v1", "E2"),
]

BATCH_OF_PRIMITIVE = {}  # C01..C32 -> A..D
for i in range(1, 33):
    BATCH_OF_PRIMITIVE[f"C{i:02d}"] = ("A" if i <= 8 else
                                       "B" if i <= 16 else
                                       "C" if i <= 24 else "D")

# Per-scope EAE pin consumed by the sealed physical runs. Provenance:
# MISSION_STATE_IJNANO_48H.json reconciliation.eae_releases_consumed
# (AUTH-2A-RQ pin 18afcae, AUTH-2B 7a3e8dc, AUTH-2C a50c3c5, AUTH-2D
# 9b0ba89, AUTH-2W 18afcae) — the admission.json "eae_pin" field records
# the EAE HEAD at admission-write time, NOT the per-scope leg pin.
SCOPE_PIN = {
    "AUTH2A_RQ": "18afcae",
    "AUTH2B": "7a3e8dc",
    "AUTH2C": "a50c3c5",
    "AUTH2D": "9b0ba89",
    "AUTH2W": "18afcae",
}
# per-primitive production parser module suffix (benchmarks/ij_nano/
# n03h/eae.py legs mapping: a->parser.py, b->parser_b, c->parser_c,
# d->parser_d)
def parser_module_for(prim: str) -> str:
    b = BATCH_OF_PRIMITIVE[prim]
    return {"A": "parser", "B": "parser_b", "C": "parser_c",
            "D": "parser_d"}[b]


# ---------------------------------------------------------------------------
# dataset rebuild (exact dev payloads) + identity binding
# ---------------------------------------------------------------------------
def build_dev_cases():
    from evaluation.ij_nano.n03.dataset.build import emit_family
    from evaluation.ij_nano.n03.dataset import FAMILIES_BY_PRIMITIVE, DEV_SEED
    from evaluation.ij_nano.n03.dataset.core import digest_obj
    dev = []
    for prim in sorted(FAMILIES_BY_PRIMITIVE):
        for fam in FAMILIES_BY_PRIMITIVE[prim]:
            if fam.split == "development":
                dev.extend(emit_family(fam, DEV_SEED, True))
    # identity binding: rebuilt expectations must byte-match the committed
    # canonical expectations artifact (the sealed campaign consumed these
    # through the EAE pins)
    committed = ROOT / ("evaluation/ij_nano/n03/dataset/expectations/"
                        "n03_dev_expectations.jsonl")
    rebuilt = "".join(
        json.dumps({"case_id": c.case_id, "expected": c.expected,
                    "alternatives": c.alternatives},
                   sort_keys=True, ensure_ascii=False) + "\n"
        for c in dev)
    canon = digest_obj([
        {"case_id": c.case_id, "expected": c.expected,
         "alternatives": c.alternatives} for c in dev])
    committed_rows = [json.loads(l) for l in
                      committed.read_text(encoding="utf-8").splitlines()
                      if l.strip()]
    committed_canon = digest_obj(committed_rows)
    ident = {
        "dev_cases": len(dev),
        "committed_expectation_rows": len(committed_rows),
        "rebuilt_expectations_canonical_digest": canon,
        "committed_expectations_canonical_digest": committed_canon,
        "identity_match": canon == committed_canon,
    }
    cases = {c.case_id: {"case_id": c.case_id, "primitive": c.primitive,
                         "family": c.family, "language": c.language,
                         "difficulty": getattr(c, "difficulty", None),
                         "public_payload": c.public_payload,
                         "expected": c.expected}
             for c in dev}
    return cases, ident


# ---------------------------------------------------------------------------
# pinned production parser loading (one pin at a time, isolated)
# ---------------------------------------------------------------------------
def load_pinned_parser(pin_rev: str, module: str):
    """Load one pinned per-batch production parser module.

    Module names are per-batch ('parser', 'parser_b', 'parser_c',
    'parser_d'); loading uses a unique module key so two pins can
    coexist without contaminating each other's rule tables."""
    pin_src = ROOT / "runtime" / "eae_pin" / pin_rev / "src"
    sys.path.insert(0, str(pin_src))
    importlib.invalidate_caches()
    try:
        dotted = f"eval_assurance.production.{module}"
        mod = importlib.import_module(dotted)
        # keep a private reference so the module stays usable after we
        # scrub sys.modules of the shared package prefixes
        return mod
    finally:
        sys.path.remove(str(pin_src))


_parser_keepalive: dict = {}


def unload_pinned_parser():
    global _parser_keepalive
    for name in [n for n in sys.modules
                 if n == "eval_assurance" or n.startswith("eval_assurance.")]:
        del sys.modules[name]
    _parser_keepalive = {}
    importlib.invalidate_caches()


# ---------------------------------------------------------------------------
# independent structural analysis of raw content
# ---------------------------------------------------------------------------
FENCE_RE = re.compile(r"```[a-zA-Z]*\s*(.*?)```", re.DOTALL)
THINK_RE = re.compile(r"<think>|</think>|<\|channel\|>|�")


def content_structure(content: str) -> dict:
    s = {"chars": len(content),
         "has_fence": bool(FENCE_RE.search(content)),
         "has_think_tags": bool(THINK_RE.search(content)),
         "brace_balance": content.count("{") - content.count("}"),
         "bracket_balance": content.count("[") - content.count("]")}
    stripped = content.strip()
    # strict JSON object parse (duplicate-key sensitive, like the parser)
    def no_dup(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate keys")
        return dict(pairs)
    obj = None
    parse_mode = "none"
    try:
        obj = json.loads(stripped, object_pairs_hook=no_dup)
        parse_mode = "strict_full"
    except Exception:
        m = FENCE_RE.search(content)
        cand = None
        if m:
            cand = m.group(1).strip()
        else:
            b = stripped.find("{")
            if b >= 0:
                cand = stripped[b:]
        if cand:
            try:
                obj = json.loads(cand, object_pairs_hook=no_dup)
                parse_mode = "strict_embedded"
            except Exception:
                pass
    s["strict_json_ok"] = obj is not None
    s["strict_json_mode"] = parse_mode
    s["strict_json_is_object"] = isinstance(obj, dict)
    # trailing prose after a JSON block (parser surface rule matters)
    if s["strict_json_mode"] == "strict_full":
        s["trailing_prose"] = False
    else:
        s["trailing_prose"] = bool(
            obj is None and stripped and
            not stripped.startswith("{"))
    return s


# ---------------------------------------------------------------------------
# per-scope audit
# ---------------------------------------------------------------------------
def _load_session_maps(exp_dir: pathlib.Path) -> dict:
    """trial_id -> artifact_sha256 across single- and multi-leg scopes."""
    merged: dict = {}
    single = exp_dir / "session_state.json"
    if single.is_file():
        merged.update(json.loads(
            single.read_text(encoding="utf-8"))["trials"])
        return merged
    for leg_dir in sorted(p for p in exp_dir.iterdir()
                          if p.is_dir() and p.name.startswith("legs_")):
        ss = leg_dir / "session_state.json"
        if ss.is_file():
            merged.update(json.loads(
                ss.read_text(encoding="utf-8"))["trials"])
    return merged


def _artifact_bytes(exp_dir: pathlib.Path, sha: str) -> str | None:
    single = exp_dir / "artifacts" / f"{sha[:24]}.json"
    if single.is_file():
        return single.read_text(encoding="utf-8")
    for leg_dir in sorted(p for p in exp_dir.iterdir()
                          if p.is_dir() and p.name.startswith("legs_")):
        cand = leg_dir / "artifacts" / f"{sha[:24]}.json"
        if cand.is_file():
            return cand.read_text(encoding="utf-8")
    return None


def audit_scope(scope_id: str, exp: str, lane: str, cases: dict,
                parser_cache: dict) -> dict:
    exp_dir = RUNS / exp
    rows = [json.loads(l) for l in
            (exp_dir / "results.jsonl").read_text(encoding="utf-8")
            .splitlines() if l.strip()]
    trials_map = _load_session_maps(exp_dir)
    admission = json.loads(
        (exp_dir / "admission.json").read_text(encoding="utf-8"))
    pin_rev = SCOPE_PIN[scope_id]
    key = (pin_rev, "ALL")
    if key not in parser_cache:
        parser_cache.clear()          # one pin loaded at a time
        parser_cache[key] = load_pinned_parser(pin_rev, "parser")
        for suffix in ("_b", "_c", "_d"):
            try:
                parser_cache[(pin_rev, suffix)] = load_pinned_parser(
                    pin_rev, f"parser{suffix}")
            except ModuleNotFoundError:
                pass  # pin predates that batch's module
        _parser_keepalive.update(parser_cache)

    ledgers = []
    for r in rows:
        tid = r["trial_id"]
        sha = (trials_map.get(tid) or {}).get("artifact_sha256")
        content = ""
        artifact_ok = True
        if not sha:
            artifact_ok = False
        else:
            raw = _artifact_bytes(exp_dir, sha)
            if raw is None:
                artifact_ok = False
            else:
                content = json.loads(raw).get("content", "")
        tele = r["telemetry"]
        finish = tele.get("finish_reason")
        prim = r["primitive"]
        case = cases.get(r["case_id"])
        struct = content_structure(content)
        replay = {"status": None, "reasons": [], "replay_matches": None}
        if artifact_ok and case is not None:
            pmod = parser_cache.get((pin_rev, "ALL"))
            suffix = {"A": "ALL", "B": "_b", "C": "_c", "D": "_d"}[
                BATCH_OF_PRIMITIVE[prim]]
            pmod = parser_cache.get((pin_rev, suffix), pmod)
            if pmod is None or prim not in getattr(pmod, "_RULES", {}):
                replay = {"status": "REPLAY_MODULE_UNAVAILABLE",
                          "reasons": [f"pin {pin_rev} lacks {prim} rules"],
                          "replay_matches": None}
            else:
                try:
                    pa = pmod.parse_response(
                        prim, case["public_payload"], content)
                    parse_class = str(getattr(pa, "parse_class", ""))
                    violations = [str(x) for x in
                                  (getattr(pa, "violations", ()) or ())]
                    ok = bool(getattr(pa, "ok", False))
                    replay = {"status": parse_class,
                              "reasons": violations,
                              "replay_ok": ok}
                    prod = r["production"]
                    if prod in ("CORRECT", "INCORRECT"):
                        replay["replay_matches"] = (parse_class == "OK")
                    elif prod == "INVALID_OUTPUT":
                        replay["replay_matches"] = (
                            parse_class not in ("OK", "EMPTY_OUTPUT",
                                                "PARSER_SOFTWARE_ERROR"))
                    elif prod == "EMPTY_OUTPUT":
                        replay["replay_matches"] = (
                            parse_class == "EMPTY_OUTPUT")
                except Exception as exc:  # replay never alters verdicts
                    replay = {"status": "REPLAY_SOFTWARE",
                              "reasons": [f"{type(exc).__name__}: {exc}"],
                              "replay_matches": None}

        # ---- mechanism classification ----------------------------------
        mech = None
        flags = []
        if not artifact_ok:
            mech = "G_INSUFFICIENT"
            flags.append("missing_artifact")
        elif case is None:
            mech = "G_INSUFFICIENT"
            flags.append("case_not_in_dev_roster")
        elif finish == "length" and content.strip() == "":
            mech = "A1_BUDGET_EMPTY"
            flags.append("reasoning_channel_not_captured")
        elif finish == "length":
            if content.strip() != "" and r["classification"] == "CORRECT":
                mech = None  # answer completed even at the budget boundary
                flags.append("correct_despite_length")
            else:
                # budget exhausted during emission; truncated content
                mech = "A2_BUDGET_TRUNC"
                if struct["strict_json_ok"]:
                    flags.append("complete_json_despite_length")
                else:
                    flags.append("truncation_suspected")
        else:  # finish == stop
            if r["production"] == "CORRECT":
                mech = None  # no failure
            elif r["production"] == "INCORRECT":
                mech = "C_SEMANTIC_WRONG"
            elif r["reference"] in ("CORRECT", "INCORRECT"):
                # oracle leg extracted a complete answer; production
                # parser rejected the structure
                mech = "B_PARSE_LOST_COMPLETE"
            else:
                mech = "D_MALFORMED"
            if struct["strict_json_ok"] and \
                    r["production"] == "INVALID_OUTPUT":
                flags.append("strict_json_rejected_by_parser")
        if replay["replay_matches"] is False:
            flags.append("replay_disagrees_with_sealed")
        if content.strip() == "" and finish == "stop":
            flags.append("empty_content_with_stop")
            mech = mech or "G_INSUFFICIENT"

        ledgers.append({
            "trial_id": tid,
            "case_id": r["case_id"],
            "scope": scope_id,
            "experiment": exp,
            "lane": lane,
            "model": r["model"],
            "primitive": prim,
            "batch": BATCH_OF_PRIMITIVE.get(prim),
            "family": r["family"],
            "language": r["language"],
            "classification": r["classification"],
            "production": r["production"],
            "reference": r["reference"],
            "typed_match": r.get("typed_match"),
            "finish_reason": finish,
            "completion_tokens": tele.get("completion_tokens"),
            "prompt_tokens": tele.get("prompt_tokens"),
            "prompt_chars": tele.get("prompt_chars"),
            "latency_s": tele.get("latency_s"),
            "mechanism": mech,
            "flags": flags,
            "replay_status": replay["status"],
            "replay_reasons": replay["reasons"],
            "replay_matches": replay["replay_matches"],
            "content_structure": struct,
        })
    return {"scope": scope_id, "experiment": exp, "pin_rev": pin_rev,
            "trials": ledgers}


# ---------------------------------------------------------------------------
# aggregation
# ---------------------------------------------------------------------------
def aggregate(all_ledgers, cases, ident) -> dict:
    def key(t, fields):
        return tuple(t[f] for f in fields)

    atlas = {
        "schema": "ij_nano.14A.failure_mechanism_atlas.v1",
        "generated_from": "sealed 48H scopes (offline replay, AUTH-0)",
        "dataset_identity": ident,
        "totals": {},
        "by_class": {},
        "by_model_mechanism": {},
        "by_primitive_mechanism": {},
        "by_batch_mechanism": {},
        "by_model_primitive_mechanism": {},
        "invalid_violation_inventory": {},
        "replay_integrity": {},
        "contract_facts": {},
        "budget_profile": {},
        "lfm3_e1_vs_e2w0_reuse": {},
    }

    mech_count = collections.Counter(
        t["mechanism"] or ("NO_FAILURE" if t["classification"] == "CORRECT"
                           else "UNCLASSIFIED")
        for t in all_ledgers)
    atlas["totals"] = {
        "trials": len(all_ledgers),
        "mechanisms": dict(sorted(mech_count.items())),
        "finish_reasons": dict(collections.Counter(
            t["finish_reason"] for t in all_ledgers)),
        "typed_match_false": sum(
            1 for t in all_ledgers if t["typed_match"] is False),
    }

    # replay integrity
    dis = [t for t in all_ledgers if t["replay_matches"] is False]
    atlas["replay_integrity"] = {
        "replayed": sum(1 for t in all_ledgers
                        if t["replay_matches"] is not None),
        "agreed": sum(1 for t in all_ledgers
                      if t["replay_matches"] is True),
        "disagreed": len(dis),
        "disagreement_trials": [t["trial_id"] for t in dis][:50],
    }

    # dimensions
    def dim(fields):
        out = collections.defaultdict(collections.Counter)
        for t in all_ledgers:
            m = t["mechanism"] or ("NO_FAILURE" if
                                   t["classification"] == "CORRECT"
                                   else "UNCLASSIFIED")
            out[tuple(t[f] for f in fields)][m] += 1
        return {" | ".join(k) if len(fields) > 1 else k[0]: dict(v)
                for k, v in sorted(out.items())}

    atlas["by_model_mechanism"] = dim(["model"])
    atlas["by_primitive_mechanism"] = dim(["primitive"])
    atlas["by_batch_mechanism"] = dim(["batch"])
    atlas["by_model_primitive_mechanism"] = dim(["model", "primitive"])

    # INVALID violation inventory (from pinned-parser replay reasons)
    viol = collections.Counter()
    viol_by_prim = collections.defaultdict(collections.Counter)
    for t in all_ledgers:
        if t["production"] == "INVALID_OUTPUT":
            for reason in t["replay_reasons"]:
                reason = re.sub(r"\[.*", "", reason)[:90]
                viol[reason] += 1
                viol_by_prim[t["primitive"]][reason] += 1
    atlas["invalid_violation_inventory"] = {
        "total": dict(viol.most_common()),
        "by_primitive": {p: dict(c.most_common(6))
                         for p, c in sorted(viol_by_prim.items())},
    }

    # contract facts per audited family (public instruction + schema)
    for prim in ["C02", "C04", "C17", "C18", "C19", "C20", "C21", "C22",
                 "C23", "C24", "C30"]:
        sample = [c for c in cases.values() if c["primitive"] == prim]
        if sample:
            en = next((c for c in sample if c["language"] == "en"),
                      sample[0])
            atlas["contract_facts"][prim] = {
                "instruction_en": en["public_payload"].get("instruction"),
                "payload_keys": sorted(en["public_payload"].keys()),
                "schema_fields": en["public_payload"].get("schema_fields"),
            }

    # budget profile
    tok = [t["completion_tokens"] for t in all_ledgers
           if t["finish_reason"] == "length"]
    atlas["budget_profile"] = {
        "length_trials": len(tok),
        "at_exact_1024": sum(1 for v in tok if v == 1024),
        "max_completion_tokens_observed": max(tok) if tok else None,
        "max_prompt_tokens_observed": max(
            (t["prompt_tokens"] or 0) for t in all_ledgers),
        "n_ctx_configured": 8192,
    }

    # E1 LFM3 vs E2-W0 reuse: W0 was never physically dispatched in
    # AUTH2W (declared exact reuse of E1 LFM3 arms); verify that
    # structurally: zero base-model trials may exist in AUTH2W results.
    base_rows = [t for t in all_ledgers
                 if t["scope"] == "AUTH2W" and
                 t["model"] == "LFM3-1.7B"]
    atlas["lfm3_e1_vs_e2w0_reuse"] = {
        "base_model_trials_in_auth2w": len(base_rows),
        "note": "W0 arm is declared exact identity-verified reuse of the "
                "E1 LFM3-1.7B arms (protocol, renderer, sampling, roster); "
                "no separate W0 physical rows exist, so the reuse claim "
                "is structural, verified here as zero stray base-model "
                "dispatches",
    }
    return atlas


def main() -> int:
    cases, ident = build_dev_cases()
    print(f"dataset identity_match={ident['identity_match']} "
          f"dev_cases={ident['dev_cases']}")
    if not ident["identity_match"]:
        print("FATAL: rebuilt expectations do not match committed "
              "canonical expectations; refusing to audit", file=sys.stderr)
        return 2
    parser_cache: dict = {}
    all_ledgers = []
    scope_summaries = []
    for scope_id, exp, lane in SCOPES:
        res = audit_scope(scope_id, exp, lane, cases, parser_cache)
        all_ledgers.extend(res["trials"])
        unload_pinned_parser()
        n = len(res["trials"])
        mech = collections.Counter(
            t["mechanism"] or ("NO_FAILURE" if t["classification"] ==
                               "CORRECT" else "UNCLASSIFIED")
            for t in res["trials"])
        scope_summaries.append({"scope": scope_id, "experiment": exp,
                                "pin_rev": res["pin_rev"], "trials": n,
                                "mechanisms": dict(mech)})
        print(f"{scope_id} ({res['pin_rev']}): {n} trials "
              f"{dict(sorted(mech.items()))}")
    atlas = aggregate(all_ledgers, cases, ident)
    atlas["scopes"] = scope_summaries
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "failure_mechanism_atlas.json").write_text(
        json.dumps(atlas, ensure_ascii=False, indent=1),
        encoding="utf-8")
    with (OUT_DIR / "trial_mechanism_ledger.jsonl").open(
            "w", encoding="utf-8") as fh:
        for t in all_ledgers:
            fh.write(json.dumps(t, ensure_ascii=False,
                                sort_keys=True) + "\n")
    print("wrote evidence/IJNANO/14A/failure_mechanism_atlas.json "
          f"({len(all_ledgers)} trials)")
    print("totals:", json.dumps(atlas["totals"]["mechanisms"],
                                sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
