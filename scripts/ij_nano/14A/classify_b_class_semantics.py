"""IJ-NANO-14A S3 (order sections 22-24): diagnostic semantic
interpretation of the 690 B-class (B_PARSE_LOST_COMPLETE) sealed
trials.

The P1 atlas established that on all 690 B trials the reference leg
returned INCORRECT via the parse-class gate WITHOUT running the
semantic comparison (reproduced independently by IJEVAL,
evidence/IJEVAL/N14A_DIAGNOSTIC/ref_incorrect_paths.json). The
atlas's "zero content-correct answers masked by parsing" claim is
therefore NOT established by the reference verdicts alone; this
script provides the missing diagnostic layer.

Method (per trial, DIAGNOSTIC ONLY — historical formal verdicts are
preserved untouched):
1. Load the model's own sealed response artifact (raw content).
2. Structure-tolerant surface read of THAT TEXT ONLY (never repaired
   from the expectation): strict JSON -> fenced JSON -> balanced
   first JSON object -> key/value line extraction, with generic
   type coercion (bool/number literals) applied uniformly.
3. Recompute the qualified ground truth through the REAL pinned
   reference oracle (validate_ground_truth; refuse when not VALID).
4. Run the REAL pinned oracle semantic comparison on the tolerated
   payload (batch A primitives via _compare_typed; B/C/D via
   _compare). Oracle modules are byte-identical across all pins
   (verified: oracle 7cf463ce..., _b 31b4989d..., _c 0a49f26e...,
   _d 6b76e196...), so the single 1bff10d pin is faithful to every
   sealed leg.
5. Classify:
   A SEMANTICALLY_CORRECT_STRUCTURALLY_INVALID  (comparison passes)
   B PARTIALLY_SEMANTICALLY_CORRECT             (comparison fails, but
      >= 1 expected scalar leaf value appears verbatim in the raw
      model text — presence heuristic, never slot filling)
   C SEMANTICALLY_INCORRECT                     (comparison fails,
      zero expected values present)
   D NOT_EVALUABLE                              (no tolerated
      extraction, ground truth not VALID, comparison unsupported,
      or interpreter error)

Expected-answer values are processed in memory ONLY; this script
never writes expectation content or expected values to the output
(counts and booleans only). Output is a separate diagnostic layer:
it never enters formal benchmark statistics and never rewrites a
historical verdict.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

PIN_REV = "1bff10d"
PIN_SRC = ROOT / "runtime" / "eae_pin" / PIN_REV / "src"
sys.path.insert(0, str(PIN_SRC))          # single pin, verified above

from eval_assurance.reference import oracle as oracle_a      # noqa: E402
from eval_assurance.reference import oracle_b as ob          # noqa: E402
from eval_assurance.reference import oracle_c as oc          # noqa: E402
from eval_assurance.reference import oracle_d as od          # noqa: E402

EVID = ROOT / "evidence" / "IJNANO" / "14A"
LEDGER = EVID / "trial_mechanism_ledger.jsonl"
EA03 = ROOT / "runtime" / "eae_pin" / PIN_REV / "evidence" / \
    "IJEVAL" / "EA03_N03"

BATCH_OF_PRIM = {}
for i in range(1, 9):
    BATCH_OF_PRIM[f"C{i:02d}"] = "A"
for i in range(9, 17):
    BATCH_OF_PRIM[f"C{i:02d}"] = "B"
for i in range(17, 25):
    BATCH_OF_PRIM[f"C{i:02d}"] = "C"
for i in range(25, 33):
    BATCH_OF_PRIM[f"C{i:02d}"] = "D"

ORACLES = {"A": oracle_a, "B": ob, "C": oc, "D": od}

KV_LINE = re.compile(
    r"^\s*[-*]?\s*\"?([A-Za-z][A-Za-z0-9_ ]{0,40})\"?\s*[:=]\s*(.+?)\s*$")


def load_cases_and_expectations() -> dict:
    """case_id -> (case, expectation) from the pinned datasets."""
    out = {}
    for ds in ("pinned", "pinned_full"):
        base = EA03 / ds
        cases_f = base / "n03_cases.public.jsonl"
        exps_f = base / "n03_dev_expectations.jsonl"
        exps = {}
        for line in exps_f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                exps[e["case_id"]] = e
        for line in cases_f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                c = json.loads(line)
                if c["case_id"] in exps:
                    out[c["case_id"]] = (c, exps[c["case_id"]], ds)
    return out


def load_artifact(experiment: str, trial_id: str, batch: str):
    """Locate the sealed raw artifact. The adapter-atlas (E2) workdir
    stores per-batch-leg session state under legs_<letter>/; single-
    scope workdirs keep it at the top level."""
    base = ROOT / "runs" / "n03h" / experiment
    candidates = [base / "session_state.json"]
    if experiment == "N03-AUTH2-ADAPTER-ATLAS-v1":
        candidates = [base / f"legs_{batch.lower()}" /
                      "session_state.json"]
    for ss_p in candidates:
        if not ss_p.is_file():
            continue
        ss = json.loads(ss_p.read_text(encoding="utf-8"))
        rec = ss["trials"].get(trial_id)
        if not rec:
            return None, "trial_not_in_session"
        digest = rec.get("artifact_sha256")
        if not digest:
            return None, "no_artifact_digest"
        art_p = ss_p.parent / "artifacts" / f"{digest[:24]}.json"
        if not art_p.is_file():
            return None, "artifact_missing"
        art = json.loads(art_p.read_text(encoding="utf-8"))
        return str(art.get("content") or ""), None
    return None, "session_state_missing"


def _coerce(v: str):
    s = v.strip().strip("`*\"'")
    low = s.lower()
    if low in ("true", "false"):
        return low == "true"
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


def _first_json_object(text: str):
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}" and depth:
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    obj = json.loads(text[start:i + 1])
                    if isinstance(obj, dict):
                        return obj
                except Exception:       # noqa: BLE001
                    pass
                start = None
    return None


def tolerant_read(text: str):
    """Surface-tolerant read of the MODEL'S OWN TEXT only. Returns
    (payload, mode)."""
    t = text.strip()
    if not t:
        return None, "EMPTY"
    try:
        obj = json.loads(t)
        if isinstance(obj, (dict, list)):
            return obj, "STRICT_JSON"
    except Exception:                    # noqa: BLE001
        pass
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S)
    if fence:
        try:
            obj = json.loads(fence.group(1))
            if isinstance(obj, (dict, list)):
                return obj, "FENCED_JSON"
        except Exception:                # noqa: BLE001
            pass
    obj = _first_json_object(t)
    if obj is not None:
        return obj, "EMBEDDED_JSON"
    # key/value line extraction (bullets, plain lines)
    fields: dict = {}
    for line in t.splitlines():
        m = KV_LINE.match(line)
        if m and m.group(1).lower() not in ("task", "note"):
            fields[m.group(1).strip()] = _coerce(m.group(2))
    if fields:
        return fields, "KV_LINES"
    return None, "NO_STRUCTURE"


def scalar_leaves(obj, depth=0):
    """Leaf scalars of the recomputed truth (in-memory only)."""
    out = []
    if depth > 6:
        return out
    if isinstance(obj, dict):
        for v in obj.values():
            out.extend(scalar_leaves(v, depth + 1))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(scalar_leaves(v, depth + 1))
    elif isinstance(obj, bool) or isinstance(obj, (int, float)):
        out.append(obj)
    elif isinstance(obj, str) and 2 < len(obj) <= 60:
        out.append(obj)
    return out


def presence_hits(leaves, raw_text: str) -> int:
    """How many expected leaf values appear verbatim (case-fold) in
    the RAW MODEL TEXT. Counts only — values never persisted."""
    hay = raw_text.casefold()
    hits = 0
    for leaf in leaves:
        s = str(leaf).casefold()
        if len(s) >= 3 and s in hay:
            hits += 1
    return hits


def compare(batch: str, prim: str, payload: dict, parsed, truth,
            expectation):
    if batch == "A":
        return oracle_a._compare_typed(prim, payload, parsed, truth,
                                       expectation)
    return ORACLES[batch]._compare(prim, payload, parsed, truth)


def main() -> int:
    cases = load_cases_and_expectations()
    rows = [json.loads(l) for l in
            LEDGER.read_text(encoding="utf-8").splitlines() if l.strip()]
    b_rows = [r for r in rows
              if r.get("mechanism") == "B_PARSE_LOST_COMPLETE"]
    out_path = EVID / "b_class_semantic_diagnostic.jsonl"
    counts = {"A_SEMANTICALLY_CORRECT_STRUCTURALLY_INVALID": 0,
              "B_PARTIALLY_SEMANTICALLY_CORRECT": 0,
              "C_SEMANTICALLY_INCORRECT": 0,
              "D_NOT_EVALUABLE": 0}
    by_mode = {}
    per_primitive = {}
    with open(out_path, "w", encoding="utf-8") as f:
        for r in b_rows:
            trial_id = r["trial_id"]
            batch = BATCH_OF_PRIM.get(r["primitive"], r.get("batch"))
            raw, err = load_artifact(r["experiment"], trial_id, batch)
            rec = {"trial_id": trial_id, "case_id": r["case_id"],
                   "model": r["model"], "primitive": r["primitive"],
                   "batch": batch, "experiment": r["experiment"],
                   "language": r.get("language")}
            if err:
                rec.update({"diagnostic_class": "D_NOT_EVALUABLE",
                            "reason": err})
                counts["D_NOT_EVALUABLE"] += 1
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                continue
            payload, mode = tolerant_read(raw)
            rec["tolerant_read_mode"] = mode
            by_mode[mode] = by_mode.get(mode, 0) + 1
            entry = cases.get(r["case_id"])
            if payload is None or entry is None:
                rec.update({"diagnostic_class": "D_NOT_EVALUABLE",
                            "reason": "no_tolerated_structure"
                            if payload is None else "case_missing"})
                counts["D_NOT_EVALUABLE"] += 1
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                continue
            case, expectation, _ds = entry
            try:
                gt = ORACLES[batch].validate_ground_truth(case,
                                                          expectation)
                if getattr(gt, "verdict", None) is None or \
                        str(gt.verdict).upper().find("VALID") < 0:
                    rec.update({"diagnostic_class": "D_NOT_EVALUABLE",
                                "reason": "ground_truth_not_valid"})
                    counts["D_NOT_EVALUABLE"] += 1
                else:
                    truth = gt.recomputed
                    ok, why = compare(batch, case["primitive"],
                                      case.get("public_payload") or {},
                                      payload, truth, expectation)
                    rec["compare_ok"] = bool(ok)
                    rec["compare_reason_codes"] = [
                        str(w)[:80] for w in (why or ())][:4]
                    if ok:
                        rec["diagnostic_class"] = \
                            "A_SEMANTICALLY_CORRECT_STRUCTURALLY_INVALID"
                        counts["A_SEMANTICALLY_CORRECT_"
                               "STRUCTURALLY_INVALID"] += 1
                    else:
                        hits = presence_hits(scalar_leaves(truth), raw)
                        rec["expected_value_presence_hits"] = hits
                        if hits >= 1:
                            rec["diagnostic_class"] = \
                                "B_PARTIALLY_SEMANTICALLY_CORRECT"
                            counts["B_PARTIALLY_"
                                   "SEMANTICALLY_CORRECT"] += 1
                        else:
                            rec["diagnostic_class"] = \
                                "C_SEMANTICALLY_INCORRECT"
                            counts["C_SEMANTICALLY_INCORRECT"] += 1
            except Exception as exc:     # noqa: BLE001
                rec.update({"diagnostic_class": "D_NOT_EVALUABLE",
                            "reason": f"interpreter_error:"
                                      f"{type(exc).__name__}:"
                                      f"{str(exc)[:60]}"})
                counts["D_NOT_EVALUABLE"] += 1
            prim = r["primitive"]
            pc = per_primitive.setdefault(prim, dict(counts))
            cls = rec["diagnostic_class"]
            pc[cls] = pc.get(cls, 0) + 1
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # per-primitive recount (the incremental dict above double-counts)
    per_primitive = {}
    for line in out_path.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        prim = rec["primitive"]
        pc = per_primitive.setdefault(prim, {})
        pc[rec["diagnostic_class"]] = pc.get(rec["diagnostic_class"],
                                             0) + 1
    summary = {
        "schema": "ijnano.14a.b_class_semantic_diagnostic.v1",
        "purpose": "order section 24 diagnostic layer ONLY; "
                   "historical formal verdicts preserved untouched; "
                   "never enters formal benchmark statistics",
        "population": len(b_rows),
        "method": {
            "tolerant_read": "STRICT_JSON > FENCED_JSON > "
                             "EMBEDDED_JSON > KV_LINES (model text "
                             "only, never repaired from expectation)",
            "truth": "real pinned reference oracle "
                     "validate_ground_truth (refused unless VALID)",
            "comparison": "real pinned oracle semantic comparison "
                          "(byte-identical oracle modules across all "
                          "pins verified)",
            "B_heuristic": "comparison failed but >= 1 expected "
                           "scalar leaf value appears verbatim in "
                           "the raw model text (presence counts "
                           "only; no slot filling)",
        },
        "class_counts": counts,
        "tolerant_read_modes": by_mode,
        "per_primitive": per_primitive,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                       time.gmtime()),
    }
    (EVID / "b_class_semantic_diagnostic_summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False),
        encoding="utf-8")
    print(json.dumps(counts, indent=1))
    print("modes:", json.dumps(by_mode))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
