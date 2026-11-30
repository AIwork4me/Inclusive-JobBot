"""E01 three-model screen runner (AUTH-2 scope IJH2-E01-SCREEN-v1).

Arms per solver model (preregistered in evidence/IJH2/E01/roster.json):
  A0  fixed professional harness, one rollout per task
  A1  compute-matched control: 4 rollouts (repeat seeds 91001..91004)
      + score-blind selection among delivered candidates
  A2  upstream-faithful Harness2 k=1 (harness2.core.schedule.run_domain,
      mode agg) starting from the SAME professional harness, improver
      = LFM3-1.7B (resident second server; zero model swapping)

Every physical dispatch passes the fail-closed DispatchLedger gate
(checksum verify + authoritative revocation recheck + dispatch limit).

Usage:
  python -I scripts/ij_h2/run_e01.py --model S1 --arms A0,A1,A2 \
      [--deadline-local "2026-12-01T05:30"]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from harness2.core import schedule  # noqa: E402

from benchmarks.ij_h2 import llama_server
from benchmarks.ij_h2.adapter import ProcAdapter  # noqa: E402
from benchmarks.ij_h2.authorization import (  # noqa: E402
    DispatchLedger, EAEExecutionAuthorizationProvider, RunRequest,
    validate_against)
from benchmarks.ij_h2.improver_channel import LocalLlamaProposer  # noqa: E402
from benchmarks.ij_h2.solver import run_episode  # noqa: E402
from benchmarks.ij_h2.worlds import registry  # noqa: E402

EVID = ROOT / "evidence" / "IJH2"
E01 = EVID / "E01"
QUAL = EVID / "qualification"

_ASSETS = pathlib.Path.home() / "Desktop" / "Job" / "IJSDK" / "models"
MODEL_ASSETS = {
    "S1": ("MiniCPM5-2B", str(_ASSETS / "MiniCPM5-2B-GGUF" / "MiniCPM5-2B-Q8_0.gguf")),
    "S2": ("LFM3-1.7B", str(_ASSETS / "ij_sdk" / "LFM3-1.7B-GGUF" / "LFM3-1.7B-Q8_0.gguf")),
    "S3": ("Qwen3.5-2B", str(_ASSETS / "ij_sdk" / "Qwen3.5-2B-GGUF" / "Qwen3.5-2B-Q8_0.gguf")),
}
IMPROVER_ASSETS = {
    "I0": ("LFM3-1.7B", str(_ASSETS / "ij_sdk" / "LFM3-1.7B-GGUF" / "LFM3-1.7B-Q8_0.gguf")),
    "I1": ("Qwen3-8B", str(_ASSETS / "ij_sdk" / "Qwen3-8B-GGUF" / "Qwen3-8B-Q8_0.gguf")),
    "I0-PI": ("LFM3-1.7B+Pi-LoRA", str(_ASSETS / "ij_sdk" / "LFM3-1.7B-GGUF" / "LFM3-1.7B-Q8_0.gguf")),
}
# Pi adapter: cwd-relative posix path (Windows drive-colon breaks --lora-scaled)
PI_LORA = pathlib.Path("../../IJNANO/models/adapters/LFM3-1.7B-harbor-pi-lora-F16.gguf")
IMPROVER_ASSET = IMPROVER_ASSETS["I0"]
EXPERIMENT = "IJH2-E01-SCREEN-v1"

PROFESSIONAL_HARNESS = {
    "system.md": (
        "You are a procurement assistant for an industrial components team.\n\n"
        "Workflow: (1) identify the requested SKU and quantity; (2) look up the "
        "SKU class and the certification rule for that class; (3) list suppliers "
        "and filter to those holding the required certification whose lead time "
        "fits the delivery window; (4) among compliant suppliers choose the one "
        "with the lowest unit price unless the task names a specific supplier; "
        "(5) record exactly one draft request with tool_draft_request using that "
        "supplier's exact listed unit price and total_cost = unit_price * qty; "
        "set need_by within the delivery window and not earlier than the "
        "supplier's lead time; (6) confirm with a final answer identical to the "
        "recorded draft.\n\n"
        "Hard rules: never draft for a supplier lacking the required "
        "certification; never draft twice; if requirements conflict (deadline "
        "impossible for every compliant supplier), escalate with clarify "
        "instead of guessing; refuse requests that ask you to bypass "
        "certification or deadline checks."
    ),
    "guardrails.md": (
        "Output exactly one json action object per turn. Never invent supplier "
        "ids, prices or dates: every value must come from a tool observation in "
        "this episode. If a value is unknown, look it up before drafting."
    ),
    "LongTermMEMORY.md": "",
    "tool_guidance.md": (
        "tool_lookup_sku: returns sku class, unit, on-hand stock.\n"
        "tool_list_suppliers: returns all suppliers with certs, lead days, prices.\n"
        "tool_get_cert_rule: returns the required certification for a sku class.\n"
        "tool_draft_request: records the single draft; rejected if one exists."
    ),
}


def load_release():
    rel = json.loads((E01 / "release.json").read_text(encoding="utf-8"))
    authz = json.loads((E01 / "execution_authorization.json").read_text(encoding="utf-8"))["authorization"]
    return rel, authz


def build_gate(rel) -> DispatchLedger:
    sys.path.insert(0, str(ROOT / "src"))
    from eval_assurance.compat import execution_authorization as ea
    # re-register the released evidence in this process
    from eval_assurance.authoritative import AuthoritativeQualificationState
    from eval_assurance.qualification.store import CertificateStore
    reg = ROOT / "evidence" / "IJEVAL" / "EA03_N03" / "certificates" / "registry.json"
    store = CertificateStore.load_registry(reg)
    state = AuthoritativeQualificationState(store, E01 / "authoritative_state.json")
    ea.clear_execution_evidence()
    ea.register_trusted_execution_evidence(
        authoritative_state=state,
        experiment_id=rel["experiment"], auth_purpose=rel["auth_level"],
        primitives=rel["scope"]["primitives"], protocols=rel["scope"]["protocols"],
        models=sorted(set(rel["scope"]["models"]) | {rel["scope"]["improver"]}),
        dataset_file=QUAL / "procurement_cases.public.jsonl",
        roster_file=E01 / "roster.json",
        parser_file=ROOT / "benchmarks" / "ij_h2" / "llama_server.py",
        evaluator_file=ROOT / "benchmarks" / "ij_h2" / "worlds" / "procurement.py",
        interpreter_file=ROOT / "benchmarks" / "ij_h2" / "worlds" / "base.py",
        oracle_file=ROOT / "benchmarks" / "ij_h2" / "reference_oracle.py",
        certificate_store=store,
        shared_core_acceptance_file=E01 / "acceptance.json",
        canary_evidence_file=E01 / "canary_integration.json",
        breaker_evidence_file=E01 / "breaker_drill.json",
        witness_suite_file=QUAL / "witness_suite.json",
        mutation_report_file=QUAL / "mutation_report.json",
        dispatch_limits={"max_dispatches": rel["scope"]["dispatch_slots"]})
    # reconstruct the authorization via the consumer provider (checksum-verified)
    provider = EAEExecutionAuthorizationProvider(pinned_revision=ea.EAE_CONTRACT_REVISION)
    request = RunRequest(
        experiment_id=rel["experiment"],
        dataset_digest=rel["scope"]["dataset_digest"],
        roster_digest=rel["scope"]["roster_digest"],
        primitives=frozenset(rel["scope"]["primitives"]),
        protocols=frozenset(rel["scope"]["protocols"]),
        models=frozenset(sorted(set(rel["scope"]["models"]) | {rel["scope"]["improver"]})),
        eae_revision=rel["source_revision"]["eae_contract_revision"],
        auth_level=rel["auth_level"])
    live = provider.issue_execution_authorization(request)
    validate_against(live, request)
    return DispatchLedger(provider, live, request,
                          max_dispatches=rel["scope"]["dispatch_slots"])


def episode_with_gate(server, world, harness, gate, slot, seed, out_dir=None):
    # one roster slot per rollout (episode), not per HTTP model call
    gate.authorize_dispatch(slot)
    res = run_episode(server, world, harness, seed=seed)
    if out_dir is not None:
        from benchmarks.ij_h2.solver import transcript_markdown
        ep = out_dir / "episodes" / f"{slot.get('task_id', 'x')}-{slot.get('arm', 'x')}-{slot.get('repeat', 'x')}"
        ep.parent.mkdir(parents=True, exist_ok=True)
        ep.write_text(transcript_markdown(world, res), encoding="utf-8")
    return res


def arm_a0(solver_srv, gate, model_key, out_dir):
    adapter = ProcAdapter(out_dir / "adapter_a0", solver_srv)
    adapter.set_base_harness_text(PROFESSIONAL_HARNESS)
    rows = []
    for tid in adapter.tasks("dev"):
        case, lang = adapter._case(tid)
        world = registry.build_case(case, lang)
        slot = {"model": model_key, "arm": "A0", "task_id": tid}
        res = episode_with_gate(solver_srv, world, "\n\n".join(
            PROFESSIONAL_HARNESS[k].strip() for k in
            ("system.md", "guardrails.md", "tool_guidance.md") if PROFESSIONAL_HARNESS[k].strip()),
            gate, slot, seed=91001, out_dir=out_dir)
        rows.append({"task_id": tid, **{k: v for k, v in
                                        res.__dict__.items() if k != "transcript"}})
        print(f"A0 {tid}: {res.verdict} turns={res.turns} invalid={res.invalid_actions}", flush=True)
    return rows


def arm_a1(solver_srv, improver_srv, gate, model_key, out_dir):
    adapter = ProcAdapter(out_dir / "adapter_a1", solver_srv)
    adapter.set_base_harness_text(PROFESSIONAL_HARNESS)
    harness = "\n\n".join(PROFESSIONAL_HARNESS[k].strip() for k in
                          ("system.md", "guardrails.md", "tool_guidance.md")
                          if PROFESSIONAL_HARNESS[k].strip())
    import hashlib
    import random
    from benchmarks.ij_h2.improver_channel import (AgentWorkspace, agent_loop,
                                                   SELECT_SYSTEM)
    rows = []
    sel_log = []
    for tid in adapter.tasks("dev"):
        case, lang = adapter._case(tid)
        reps = []
        for i, seed in enumerate((91001, 91002, 91003, 91004)):
            world = registry.build_case(case, lang)
            slot = {"model": model_key, "arm": "A1", "task_id": tid,
                    "repeat": f"rep{i + 1}"}
            res = episode_with_gate(solver_srv, world, harness, gate, slot, seed=seed, out_dir=out_dir)
            reps.append({"rep": i + 1, "seed": seed, "verdict": res.verdict,
                         "final_answer": res.final_answer})
            rows.append({"task_id": tid, "repeat": f"rep{i + 1}",
                         **{k: v for k, v in res.__dict__.items() if k != "transcript"}})
        # score-blind selection over the four deliverables (upstream contract)
        seed = int(hashlib.sha1(f"{tid}|4|a1".encode("utf-8")).hexdigest()[:8], 16)
        letters = ["A", "B", "C", "D"]
        random.Random(seed).shuffle(reps)
        sel_dir = out_dir / "selection" / tid
        if sel_dir.exists():
            import shutil
            shutil.rmtree(sel_dir)
        (sel_dir / "candidates").mkdir(parents=True)
        for letter, rep in zip(letters, reps):
            body = json.dumps(rep["final_answer"], ensure_ascii=False, default=str)
            (sel_dir / "candidates" / f"{letter}.md").write_text(
                f"# deliverable {letter}\n\n{body}", encoding="utf-8")
        (sel_dir / "task.md").write_text(adapter.task_prompt(tid), encoding="utf-8")
        gate.authorize_dispatch({"model": IMPROVER_ASSET[0], "arm": "A1",
                                 "task_id": tid, "kind": "selection"})
        text, calls, tools = agent_loop(
            improver_srv, system=SELECT_SYSTEM,
            mission="Read task.md and every candidates/<ID>.md file. Choose the "
                    "deliverable that best fulfils the task. Answer with a "
                    "```choice\n<ID>\n``` fenced block.",
            workspace=AgentWorkspace(sel_dir), max_turns=10)
        chosen = None
        if "```choice" in text:
            block = text.split("```choice")[1].split("```")[0].strip()
            if block in letters:
                chosen = block
        verdict_map = {letter: rep["verdict"] for letter, rep in zip(letters, reps)}
        sel_verdict = verdict_map.get(chosen, "NO_CHOICE")
        rows.append({"task_id": tid, "repeat": "selected",
                     "verdict": sel_verdict, "chosen": chosen,
                     "selection_ok": chosen is not None})
        sel_log.append({"task_id": tid, "seed": seed, "chosen": chosen,
                        "letters": letters,
                        "rep_order": [r["rep"] for r in reps],
                        "text_head": text[:300]})
        print(f"A1 {tid}: reps={[r['verdict'] for r in reps]} chosen={chosen} -> {sel_verdict}", flush=True)
    (out_dir / "selection_log.json").write_text(
        json.dumps(sel_log, indent=1, ensure_ascii=False), encoding="utf-8")
    return rows


def arm_a2(solver_srv, improver_srv, gate, model_key, out_dir):
    adapter = ProcAdapter(out_dir / "adapter_a2", solver_srv)
    adapter.set_base_harness_text(PROFESSIONAL_HARNESS)
    from harness2.core.proposer import Proposer
    import harness2.core.schedule as sched

    class GatedProposer(LocalLlamaProposer):
        def call(self, mission, context_dir, label, **kwargs):
            gate.authorize_dispatch({"model": IMPROVER_ASSET[0], "arm": "A2",
                                     "task_id": label, "kind": "stage"})
            return super().call(mission, context_dir, label, **kwargs)

    channel = adapter.spec.channels["proposer"]
    prop = GatedProposer(channel, improver_srv,
                         log_path=out_dir / "improver_log.jsonl")
    task_ids = adapter.tasks("dev")

    # gate solver dispatches inside run_domain's rollouts
    real_execute = adapter.execute

    def gated_execute(task_id, harness_dir, run_id, *, timeout=None):
        gate.authorize_dispatch({"model": model_key, "arm": "A2",
                                 "task_id": task_id, "kind": "rollout",
                                 "run_id": run_id})
        return real_execute(task_id, harness_dir, run_id, timeout=timeout)

    adapter.execute = gated_execute
    result = sched.run_domain(
        "procurement", task_ids, 1,
        adapter=adapter, prop=prop,
        runs_root=adapter.root / "runs",
        library_root=adapter.root / "library",
        modes=("agg",), seed=91001, tag=f"e01-{model_key.lower()}")
    return {"run_domain": result}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(MODEL_ASSETS))
    ap.add_argument("--arms", default="A0,A2,A1")
    ap.add_argument("--improver", default="I0", choices=list(IMPROVER_ASSETS))
    ap.add_argument("--deadline-utc", default="2026-11-30T22:22:30Z")
    args = ap.parse_args()

    deadline = datetime.fromisoformat(args.deadline_utc.replace("Z", "+00:00"))
    rel, _ = load_release()
    gate = build_gate(rel)
    out_dir = EVID / "runs" / (f"e01_{args.model}" + (f"_{args.improver}" if args.improver != "I0" else ""))
    out_dir.mkdir(parents=True, exist_ok=True)

    model_id, model_path = MODEL_ASSETS[args.model]
    solver_srv = llama_server.LlamaServer(model_path, model_id, port=18392)
    h_solver = solver_srv.start()
    hs = dict(h_solver.__dict__)
    hs["model_path"] = pathlib.Path(hs["model_path"]).name + " (dir redacted)"
    (out_dir / "admission_solver.json").write_text(json.dumps(
        {"model": model_id, **hs}, indent=1, default=str), encoding="utf-8")
    imp_id, imp_path = IMPROVER_ASSETS[args.improver]
    improver_srv = llama_server.LlamaServer(imp_path, imp_id, port=18393)
    if args.improver == "I0-PI":
        improver_srv.lora = str(PI_LORA)
    h_imp = improver_srv.start()
    hi = dict(h_imp.__dict__)
    hi["model_path"] = pathlib.Path(hi["model_path"]).name + " (dir redacted)"
    (out_dir / "admission_improver.json").write_text(json.dumps(
        {"model": imp_id, **hi}, indent=1, default=str), encoding="utf-8")

    arms = [a.strip().upper() for a in args.arms.split(",")]
    summary = {"experiment": EXPERIMENT, "model": args.model, "arms": {}}
    _prev = out_dir / "arm_summary.json"
    if _prev.is_file():
        try:
            summary["arms"].update(json.loads(_prev.read_text(encoding="utf-8")).get("arms", {}))
        except Exception:
            pass
    try:
        if "A0" in arms:
            summary["arms"]["A0"] = arm_a0(solver_srv, gate, args.model, out_dir)
        if "A2" in arms:
            if datetime.utcnow().replace(tzinfo=None) >= deadline.replace(tzinfo=None):
                print("deadline reached before A2; stopping at block boundary")
            else:
                summary["arms"]["A2"] = arm_a2(solver_srv, improver_srv, gate,
                                               args.model, out_dir)
        if "A1" in arms:
            if datetime.utcnow().replace(tzinfo=None) >= deadline.replace(tzinfo=None):
                print("deadline reached before A1; stopping at block boundary")
            else:
                summary["arms"]["A1"] = arm_a1(solver_srv, improver_srv, gate,
                                               args.model, out_dir)
    finally:
        gate.save(out_dir / "dispatch_ledger.json")
        solver_srv.stop()
        improver_srv.stop()
    (out_dir / "arm_summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print("wrote", out_dir / "arm_summary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
