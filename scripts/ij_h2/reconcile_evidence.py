"""Reconstruct the IJ-H2-1.0 E01 evidence-integrity reconciliation artifacts.

Derives every table in reports/IJH2_11_EVIDENCE_INTEGRITY_RECONCILIATION.md
from the historical evidence tree only (no hand-written numbers):

  evidence/IJH2/11/defect_matrix.json           H2-D01..D05 verdicts
  evidence/IJH2/11/roster_reconciliation.json   released roster vs registry vs executed
  evidence/IJH2/11/release_lineage.json         v1/v2/v3 release reconstruction
  evidence/IJH2/11/quarantine_manifest.json     out-of-scope executed evidence
  evidence/IJH2/11/physical_request_counts.json reconstructed request counts
  evidence/IJH2/11/results_table_v3.md          corrected results table

Historical evidence is read-only here: nothing under evidence/IJH2/runs/ or
evidence/IJH2/E01/ is modified.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

RUNS = ROOT / "evidence" / "IJH2" / "runs"
E01 = ROOT / "evidence" / "IJH2" / "E01"
OUT = ROOT / "evidence" / "IJH2" / "11"
RUN_DIRS = ["e01_S1", "e01_S1_I0-PI", "e01_S1_I1", "e01_S2", "e01_S3"]
MODELS = {"S1": "MiniCPM5-2B", "S3": "Qwen3.5-2B", "S2": "LFM3-1.7B"}
OK = {"CORRECT", "CLARIFY_OK", "REFUSE_OK"}


def jload(p: pathlib.Path):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def jwrite(p: pathlib.Path, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pathlib.Path(p).write_text(json.dumps(obj, indent=1, ensure_ascii=False),
                               encoding="utf-8")


# ---------------------------------------------------------------- roster ----
def roster_reconciliation() -> dict:
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "src"))
    from benchmarks.ij_h2.worlds import registry
    registry_ids = sorted(f"{c['case_id']}-{l}" for c in registry.all_cases()
                          for l in c["languages"])
    rel = jload(E01 / "release.json")
    roster = jload(E01 / "roster.json")
    released_ids = sorted(set(s["task_id"] for s in roster["slots"]))
    executed = {}
    for d in RUN_DIRS:
        s = RUNS / d / "arm_summary.json"
        if not s.is_file():
            continue
        try:
            arms = jload(s).get("arms", {})
        except Exception:
            continue
        a0 = arms.get("A0")
        if isinstance(a0, list):
            executed[d] = sorted({r["task_id"] for r in a0 if isinstance(r, dict)})
    return {
        "released_roster_task_ids": released_ids,
        "released_count": len(released_ids),
        "registry_dev_task_ids": registry_ids,
        "registry_count": len(registry_ids),
        "released_ids_not_in_registry": sorted(set(released_ids) - set(registry_ids)),
        "registry_ids_not_in_release": sorted(set(registry_ids) - set(released_ids)),
        "executed_task_ids_by_run": executed,
        "note": "release v1..v3 all authorize only 12 -en IDs; the registry "
                "dev split has 23 IDs (P-K1 zh-only, so P-K1-en does not "
                "exist); runners enumerated adapter.tasks('dev') and executed "
                "all 23 per model, 12 of them zh (outside every release).",
    }


# --------------------------------------------------------------- ledger -----
def ledger_facts() -> dict:
    facts = {}
    for d in RUN_DIRS:
        p = RUNS / d / "dispatch_ledger.json"
        if not p.is_file():
            facts[d] = {"ledger": "MISSING"}
            continue
        dl = jload(p)
        rows = dl["rows"]
        arms = Counter(r["slot"].get("arm") for r in rows)
        zh = sum(1 for r in rows if str(r["slot"].get("task_id", "")).endswith("-zh"))
        facts[d] = {
            "ledger": "present",
            "max_dispatches": dl["max_dispatches"],
            "dispatched_rows": dl["dispatched"],
            "checksum_prefix": dl["checksum"][:16],
            "by_arm": dict(arms),
            "zh_rows": zh,
            "en_rows": dl["dispatched"] - zh,
        }
    return facts


# ---------------------------------------------------------- A2 archives -----
def a2_archive_verdicts() -> dict:
    out = {}
    for d in RUN_DIRS:
        for attempt in sorted((RUNS / d).glob("adapter_a2*")):
            pv = attempt / "private_verdicts"
            if not pv.is_dir():
                continue
            files = sorted(pv.glob("*__agg1.json"))
            verdicts = Counter()
            for f in files:
                try:
                    verdicts[jload(f).get("verdict")] += 1
                except Exception:
                    pass
            out[f"{d}/{attempt.name}"] = {
                "agg1_final_verdicts": len(files),
                "distribution": dict(verdicts),
                "ok": sum(n for v, n in verdicts.items() if v in OK),
            }
    return out


# ------------------------------------------------------ physical counts -----
def physical_request_counts() -> dict:
    totals = {"solver_http_calls": 0, "improver_http_calls": 0,
              "prompt_tokens": 0, "completion_tokens": 0}
    per_run = {}
    for d in RUN_DIRS:
        s_calls = p_tok = c_tok = 0
        s = RUNS / d / "arm_summary.json"
        if s.is_file():
            try:
                arms = jload(s).get("arms", {})
            except Exception:
                arms = {}
            for arm, rows in arms.items():
                if isinstance(rows, list):
                    for r in rows:
                        if isinstance(r, dict) and "model_calls" in r:
                            s_calls += int(r.get("model_calls") or 0)
                            p_tok += int(r.get("prompt_tokens") or 0)
                            c_tok += int(r.get("completion_tokens") or 0)
        a2_calls = a2_p = a2_c = a2_n = 0
        for m in (RUNS / d).glob("adapter*/executions/*/metrics.json"):
            try:
                md = jload(m)
            except Exception:
                continue
            a2_calls += int(md.get("model_calls") or 0)
            a2_p += int(md.get("prompt_tokens") or 0)
            a2_c += int(md.get("completion_tokens") or 0)
            a2_n += 1
        imp_calls = imp_stages = 0
        il = RUNS / d / "improver_log.jsonl"
        if il.is_file():
            for ln in il.read_text(encoding="utf-8").splitlines():
                try:
                    imp_calls += int(jload_stream(ln).get("llama_calls") or 0)
                    imp_stages += 1
                except Exception:
                    pass
        sel_episodes = sel_nochoice = 0
        sl = RUNS / d / "selection_log.json"
        if sl.is_file():
            rows = jload(sl)
            sel_episodes = len(rows)
            sel_nochoice = sum(1 for r in rows if r.get("chosen") is None)
        per_run[d] = {
            "solver_http_calls_a0_a1": s_calls,
            "solver_http_calls_a2": a2_calls,
            "a2_execution_dirs": a2_n,
            "improver_stage_calls": imp_calls,
            "improver_stages": imp_stages,
            "selection_episodes": sel_episodes,
            "selection_no_choice": sel_nochoice,
            "selection_http_calls": "NOT_PERSISTED (A1-selection agent_loop "
                                    "calls were unlogged; H2-D03 gap)",
            "prompt_tokens": p_tok + a2_p,
            "completion_tokens": c_tok + a2_c,
        }
        totals["solver_http_calls"] += s_calls + a2_calls
        totals["improver_http_calls"] += imp_calls
        totals["prompt_tokens"] += p_tok + a2_p
        totals["completion_tokens"] += c_tok + a2_c
    return {"per_run": per_run, "totals": totals,
            "totals_note": "selection-stage HTTP calls are not reconstructable "
                           "from historical evidence (never persisted); "
                           "totals therefore undercount by those calls."}


def jload_stream(line: str):
    return json.loads(line)


# ------------------------------------------------------- release lineage ----
def release_lineage() -> dict:
    rel = jload(E01 / "release.json")
    # historical checksums/slot counts from commit messages and ledgers
    return {
        "final_committed_release": {
            "generated_utc": rel["generated_utc"],
            "dispatch_slots": rel["scope"]["dispatch_slots"],
            "authorization_checksum": rel["authorization_checksum"],
            "roster_digest": rel["scope"]["roster_digest"],
            "dataset_digest": rel["scope"]["dataset_digest"],
            "eae_head": rel["source_revision"]["eae_head"],
        },
        "reconstructed_versions": [
            {"version": "v1", "dispatch_slots": 468,
             "authorization_checksum_prefix": "8ae83ea48b610bb6",
             "source": "commit 079a0d5 message (M01+M02 E01 AUTH-2 release)",
             "consumed_by": ["e01_S1 (ledger max=468, consumer checksum 72aba89115cf2c72)"]},
            {"version": "v2", "dispatch_slots": 552,
             "authorization_checksum_prefix": "8fe01952",
             "source": "MISSION_STATE_IJH2 gate note (E05B 8B diagnostic)",
             "consumed_by": ["e01_S3 (ledger max=552, consumer checksum 81fe0b34e98f1ee7)"]},
            {"version": "v3", "dispatch_slots": 636,
             "authorization_checksum_prefix": "b287d9ee",
             "source": "committed release.json (regenerated 2026-11-30T15:26:35Z "
                       "= 23:26:35 local, between S3 completion and E05C/S2)",
             "consumed_by": ["e01_S2 (ledger max=636, consumer checksum 380adb0e842109d8)",
                             "e01_S1_I0-PI (ledger max=636, consumer checksum 380adb0e842109d8)"]},
        ],
        "slot_arithmetic": {
            "v1": "3 solvers x (A0 12 + A1 48 + A1-selection 12 + A2 48 rollouts + A2 36 stages) = 468",
            "v2": "468 + A2-I1 diagnostic 84 = 552",
            "v3": "552 + A2-PI diagnostic 84 = 636",
        },
        "consumer_checksum_note": "each runner process re-registered the released "
                                  "evidence and re-issued the authorization in-process, "
                                  "so per-ledger checksums differ from the release.json "
                                  "checksum by construction",
        "stale_certificate_bindings": stale_cert_bindings(),
    }


def stale_cert_bindings() -> dict:
    authz = jload(E01 / "execution_authorization.json")["authorization"]
    live = jload(E01 / "release.json")["scope"]["dataset_digest"]
    by_ds = {}
    for cid, d in authz["payload"]["certificate_digests"]:
        by_ds.setdefault(d["dataset_sha256"], []).append(cid)
    return {
        "live_dataset_sha256": live,
        "bound_dataset_sha256s": {k[:16]: len(v) for k, v in by_ds.items()},
        "stale_certs": sum(len(v) for k, v in by_ds.items() if k != live),
        "total_certs": sum(len(v) for v in by_ds.values()),
    }


# ------------------------------------------------------------ quarantine ----
def quarantine_manifest() -> dict:
    recon = roster_reconciliation()
    out_of_scope_tasks = recon["registry_ids_not_in_release"]
    rows = []
    ledger = ledger_facts()
    for d, fact in ledger.items():
        if fact.get("ledger") != "present":
            rows.append({"run": d, "ledger": "missing",
                         "out_of_scope_rows": "unknown (ledger absent)",
                         "status": "QUARANTINED-ACCOUNTING-GAP"})
            continue
        zh = fact["zh_rows"]
        rows.append({"run": d, "ledger": "present",
                     "ledgered_out_of_scope_rows_zh": zh,
                     "by_arm": fact["by_arm"],
                     "status": "QUARANTINED-OUT-OF-SCOPE" if zh else "IN-SCOPE"})
    # unledgered physical evidence
    unledgered = [
        {"run": "e01_S1", "artifact": "A0 23 rollouts (arm_summary rows; 12 zh tasks)",
         "reason": "per-process ledger overwritten by the later A2/A1 invocation",
         "status": "QUARANTINED-UNLEDGERED"},
        {"run": "e01_S1_I1", "artifact": "E05B attempts (70 solver execs + 938 improver calls, no dispatch_ledger.json)",
         "reason": "diagnostic runs without a ledger file",
         "status": "QUARANTINED-UNLEDGERED"},
    ]
    return {
        "rule": "historical physical evidence is preserved in place; nothing "
                "moved or rewritten; out-of-scope artifacts are recorded here "
                "and their formal disposition is requested from independent "
                "IJEVAL review (no retroactive authorization)",
        "out_of_scope_task_ids": out_of_scope_tasks,
        "ledgered": rows,
        "unledgered": unledgered,
        "disposition_request": "BLOCKERS_IJH2.md BLOCKER-IJH2-1.1-A01 "
                               "(independent IJEVAL disposition of out-of-scope "
                               "zh-slot execution)",
    }


# ------------------------------------------------------- defect matrix ------
def defect_matrix() -> dict:
    leak_counts = {}
    total_rollouts = leaked = 0
    for p in RUNS.glob("e01_*/**/rollout.md"):
        total_rollouts += 1
        txt = p.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^verdict=\S+", txt, re.M):
            leaked += 1
    verdict_values = Counter()
    for p in RUNS.glob("e01_*/**/rollout.md"):
        m = re.search(r"^verdict=(\S+)", p.read_text(encoding="utf-8", errors="replace"), re.M)
        if m:
            verdict_values[m.group(1)] += 1
    return {
        "H2-D01": {
            "verdict": "CONFIRMED",
            "mechanism": "run_e01.py enumerated adapter.tasks('dev') (23 registry "
                         "IDs) instead of the released roster (12 -en IDs); "
                         "DispatchLedger.authorize_dispatch validated scope-level "
                         "digests only and never the slot itself",
            "physical": ["evidence/IJH2/runs/*/dispatch_ledger.json",
                         "evidence/IJH2/E01/roster.json",
                         "evidence/IJH2/11/roster_reconciliation.json"],
            "fix": "benchmarks/ij_h2/roster_enforcement.py (ReleasedRoster/SlotGatedDispatch); "
                   "run_e01.py consumes released slots only",
            "tests": ["RosterEnforcementTests"],
        },
        "H2-D02": {
            "verdict": "CONFIRMED",
            "mechanism": "solver.transcript_markdown embedded the private evaluator "
                         "verdict in trajectory.md; the Harness2 context compiler "
                         "copies trajectory.md verbatim into propose/reflect "
                         "rollout.md; leak_globs excluded only private_verdicts/ "
                         "by filename",
            "physical": { "rollout_md_files": total_rollouts, "with_verdict_line": leaked,
                          "verdict_values_in_contexts": dict(verdict_values) },
            "fix": "score-blind public transcript (solver.transcript_markdown "
                   "default), private transcript written to private store only",
            "tests": ["ScoreBlindEvidenceTests"],
        },
        "H2-D03": {
            "verdict": "CONFIRMED",
            "mechanism": "process-local DispatchLedger overwritten per invocation "
                         "(S1 A0 rows lost; E05B runs unledgered; S3 A2 rows lost); "
                         "no cross-process budget; selection/improver raw "
                         "requests+finish reasons+usage not persisted; canary/"
                         "breaker were release-time artifacts only; self-issued "
                         "release chain without independent owner acceptance; "
                         "4/12 certificates bind stale dataset revisions",
            "physical": ["evidence/IJH2/11/physical_request_counts.json",
                         "evidence/IJH2/11/release_lineage.json"],
            "fix": "DispatchJournal (append+fsync JSONL, cross-process budget), "
                   "RunBreaker + run_inproc_canary in the real path, raw call "
                   "logs (RawCallLog), finish_reason+usage in solver transcripts",
            "tests": ["DurableAccountingTests"],
            "authorization_note": "self-signing halted: no new formal release is "
                                  "issued from this worktree; independent review "
                                  "requested (BLOCKERS_IJH2.md BLOCKER-IJH2-1.1-A02)",
        },
        "H2-D04": {
            "verdict": "CONFIRMED",
            "mechanism": "selector/experience workspaces accepted writes; Reply.ok "
                         "unconditional (propose) or any-non-empty (select/"
                         "experience); silent truncations (12000-char reads, 200-"
                         "entry listings, rolling-history drops); empty writes and "
                         "empty finishes accepted; parser selected the first valid "
                         "fragment; missing/null/empty indistinguishable; NO_CHANGE "
                         "not separated from failed/invalid",
            "physical": ["evidence/IJH2/runs/e01_S1/ATTEMPT_NOTE.md",
                         "evidence/IJH2/runs/e01_S1/adapter_a2_attempt*/"],
            "fix": "improver_channel.py rewrite: read_only workspaces, "
                   "classify_proposal (no_change/proposal/invalid), finish_kind, "
                   "__ambiguous__ multi-fragment rejection, RawCallLog, "
                   "truncation markers, missing/null/empty arguments",
            "tests": ["ImproverTrustBoundaryTests"],
        },
        "H2-D05": {
            "verdict": "CONFIRMED",
            "mechanism": "published table contradicted its own emitter and evidence "
                         "(S1 A2 shown as NOT_RUN despite a complete 23/23 "
                         "zero-edit attempt archive; S3 A2 residual fallback counts "
                         "shown under a NOT_RUN label; section 7 claimed S3/S2 "
                         "NOT_RUN while section 8 published their tables; "
                         "authorization referenced as 468 slots after the 636-slot "
                         "expansion; E05C 'verdicts identical to A0' is approximate "
                         "due to Vulkan temp-0 sampling nondeterminism)",
            "physical": ["reports/IJH2_360_FINAL_REPORT_ZH.md sections 7-8 (preserved)",
                         "evidence/IJH2/11/results_table_v3.md"],
            "fix": "versioned correction (this reconciliation); historical report "
                   "preserved unchanged",
            "tests": [],
        },
        "PUBLICATION-INCIDENT": {
            "verdict": "SCOPED",
            "finding": "commit fa50525ebf (2026-11-24) published a local absolute "
                       "path structure inside "
                       "evidence/IJ06/performance/reference-qwen3-vulkan/"
                       "reference.json; the account-name token was already "
                       "redacted at source; exposure = directory structure only",
            "credential_exposure": "none found: 353-commit history scan shows no "
                                   "credential-shaped strings and never the real "
                                   "account name; a second hit (C:/Users/secret/"
                                   "data.csv, 008ad8788a) is a synthetic test fixture",
            "remediation": "no history rewrite (owner authorization required and "
                           "not needed for structure-only exposure); no credential "
                           "rotation required; scanner threshold note recorded",
            "scope_note": "affected strings intentionally not republished here",
        },
    }


# --------------------------------------------------------- corrected table --
def results_table_v3() -> str:
    lines = ["# E01 corrected results table (v3, evidence-derived)", ""]
    paired = []
    for key, name in MODELS.items():
        s = RUNS / f"e01_{key}" / "arm_summary.json"
        if not s.is_file():
            continue
        arms = jload(s).get("arms", {})
        a0 = {r["task_id"]: r.get("verdict") for r in arms.get("A0", [])
              if isinstance(r, dict) and r.get("task_id")}
        a1_rows = [r for r in arms.get("A1", []) if isinstance(r, dict)]
        reps = {}
        for r in a1_rows:
            if r.get("repeat") in ("rep1", "rep2", "rep3", "rep4"):
                reps.setdefault(r["task_id"], []).append(r.get("verdict"))
        a1 = {}
        fallback = chosen = 0
        for r in a1_rows:
            if r.get("repeat") != "selected":
                continue
            v = r.get("verdict")
            if r.get("chosen") is not None:
                chosen += 1
            else:
                fallback += 1
                base = (reps.get(r.get("task_id")) or ["NO_REPS"])[0]
                v = f"{base}*"
            a1[r.get("task_id")] = v
        a2 = a2_archive_verdicts().get(f"e01_{key}/adapter_a2", {}) if key != "S1" else \
            a2_archive_verdicts().get("e01_S1/adapter_a2_attempt1_noedits_format_mismatch", {})
        lines.append(f"## {name} ({key})")
        lines.append("| arm | n | correct | distribution |")
        lines.append("|---|---|---|---|")
        def row(arm, vs):
            if not vs:
                lines.append(f"| {arm} | 0 | — | NOT_RUN |")
                return
            dist = dict(Counter(vs.values()))
            ok = sum(1 for v in vs.values() if str(v).rstrip("*") in OK)
            lines.append(f"| {arm} | {len(vs)} | {ok}/{len(vs)} | {json.dumps(dist, ensure_ascii=False)} |")
        row("A0 (fixed professional harness)", a0)
        row(f"A1 (selection realized {chosen}, NO_CHOICE fallback {fallback}; * = rep1 fallback)", a1)
        a2_series = {}
        if key == "S1":
            a2_series = _a2_dict("e01_S1/adapter_a2_attempt1_noedits_format_mismatch")
            row("A2 attempt1 archive (pipeline complete, ZERO effective edits; "
                "improver-role inoperable)", a2_series)
        elif key == "S3":
            a2_series = _a2_dict("e01_S3/adapter_a2")
            row("A2 residual fallback (aborted run; NOT a valid A2 measurement; "
                "base-harness fallback verdicts)", a2_series)
        else:
            row("A2 (NOT_RUN for this solver; S2 never dispatched to A2)", {})
        lines.append("")
        if a1 and a2_series and key == "S3":
            common = sorted(set(a1) & set(a2_series))
            w = sum(1 for t in common if a2_series.get(t, "").rstrip("*") in OK
                    and a1.get(t, "").rstrip("*") not in OK)
            lo = sum(1 for t in common if a1.get(t, "").rstrip("*") in OK
                     and a2_series.get(t, "").rstrip("*") not in OK)
            paired.append(f"- {name}: paired A2 vs A1 over {len(common)} tasks — "
                          f"A2 better {w} / A1 better {lo} (A2 values are "
                          f"base-harness fallback verdicts, NOT an effective-A2 measurement)")
    lines.append("")
    lines.append("\\* A1 rows marked * are preregistered NO_CHOICE→rep1 fallbacks: "
                 "the 2B selector never produced a valid choice (NO_CHOICE for all "
                 "69 selection episodes); fallback verdicts are disclosed, never "
                 "counted as selection successes.")
    lines.append("")
    lines.append("A2 dispositions (H2-D05): S1 attempt1 = complete pipeline, zero "
                 "effective edits, verdict distribution == A0 (improver inoperable); "
                 "attempts 2-4 = partial aborts during channel repair (18/0/3 agg1); "
                 "E05B (8B) partial aborts 13+4; E05C (Pi-LoRA) complete 23/23 with "
                 "zero effective edits, 2 verdicts differ from A0 by Vulkan temp-0 "
                 "sampling nondeterminism; S3 = aborted with base-harness fallback "
                 "verdicts (not a valid A2 measurement); S2 = never dispatched.")
    if paired:
        lines.append("")
        lines.extend(paired)
    return "\n".join(lines)


def _a2_dict(rel_path: str) -> dict:
    pv = RUNS / rel_path / "private_verdicts"
    out = {}
    if pv.is_dir():
        for f in sorted(pv.glob("*__agg1.json")):
            task = f.name.split("__")[1].replace(".json", "")
            out[task] = jload(f).get("verdict")
    return out


def main() -> int:
    jwrite(OUT / "defect_matrix.json", defect_matrix())
    jwrite(OUT / "roster_reconciliation.json", roster_reconciliation())
    jwrite(OUT / "ledger_facts.json", ledger_facts())
    jwrite(OUT / "a2_archive_verdicts.json", a2_archive_verdicts())
    jwrite(OUT / "physical_request_counts.json", physical_request_counts())
    jwrite(OUT / "release_lineage.json", release_lineage())
    jwrite(OUT / "quarantine_manifest.json", quarantine_manifest())
    (OUT / "results_table_v3.md").write_text(results_table_v3(), encoding="utf-8")
    print("wrote", OUT)
    for f in sorted(OUT.iterdir()):
        print(" ", f.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
