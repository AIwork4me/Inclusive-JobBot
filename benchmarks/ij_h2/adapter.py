"""IJ-H2 procurement BenchmarkAdapter + restricted local substrate.

Upstream-faithful seam: implements the harness2 BenchmarkAdapter
protocol so the upstream recursion engine (stages, retries, selection,
library, ledger, resume) runs unchanged.  The editable surface is
DECLARATIVE ONLY (prompts, guardrails, memory, tool guidance, skills):
generated scripts and plugins are rejected by the trusted validator
(mission section 18 -- no real OS sandbox exists on this host).

Trust boundary: the world's expectation (ground truth) lives only in
the frozen case definition; execute() stores verdicts in a private
store outside the run dirs; score() is called only by core.judge after
selection.  Nothing grader-related enters improver evidence.
"""

from __future__ import annotations

import json
from pathlib import Path

from harness2.core import tree
from harness2.core.spec import BenchPrompts, BenchSpec, ChannelSpec

from . import solver
from .llama_server import LlamaServer
from .worlds import registry

SURFACE = tree.SurfaceSpec(
    name="ijh2_local",
    always_on=("system.md", "guardrails.md", "LongTermMEMORY.md", "tool_guidance.md"),
    always_on_max=24000,
    always_on_cap_reason="bounded local model context",
    skill_dir="skills",
    skill_name_rule="must_match",
    trigger_hint="name the skill in system.md to activate it",
    autotrigger_file="system.md",
    trigger_line="Use the {name} skill when relevant.",
    subagent_requires_mode=False,
    plugin_dir=None,
    hooks_file=None,
    reject_empty_always_on=True,
)

WORK_PROMPT = (
    "Handle a procurement request: look up catalog facts with the provided tools, "
    "follow the certification policy, and record exactly one draft request or the "
    "professionally correct escalation/refusal."
)


def compose_harness_text(harness_dir: Path) -> str:
    """Concatenate always-on files + activated skills into one system text."""
    parts: list[str] = []
    for rel in SURFACE.always_on:
        p = harness_dir / rel
        if p.is_file():
            parts.append(p.read_text(encoding="utf-8", errors="replace").strip())
    skills = sorted((harness_dir / SURFACE.skill_dir).glob("*/SKILL.md")) if (harness_dir / SURFACE.skill_dir).is_dir() else []
    for sk in skills:
        name = sk.parent.name
        sysmd = harness_dir / SURFACE.autotrigger_file
        activated = sysmd.is_file() and name in sysmd.read_text(encoding="utf-8", errors="replace")
        if activated:
            parts.append(f"[skill {name}]\n" + sk.read_text(encoding="utf-8", errors="replace").strip())
    return "\n\n".join(p for p in parts if p)


class ProcSubstrate:
    name = "ijh2_local"

    def surface(self) -> tree.SurfaceSpec:
        return SURFACE


class ProcAdapter:
    def __init__(self, root: Path, server: LlamaServer, *, profile: str = "generic"):
        self.root = Path(root)
        self.server = server
        self.profile = profile
        self.substrate = ProcSubstrate()
        channel = ChannelSpec("opencode", "local/improver")
        self.spec = BenchSpec(
            name="ijh2_procurement",
            runs_root=self.root / "runs",
            install_mode="workspace_config",
            prompts=BenchPrompts(work=WORK_PROMPT),
            channels={"proposer": channel, "selector": channel},
            leak_globs=("private_verdicts/",),
        )
        self.execution_count = 0
        self._base = self.root / "base"
        self._base.mkdir(parents=True, exist_ok=True)
        self._verdicts = self.root / "private_verdicts"
        self._verdicts.mkdir(parents=True, exist_ok=True)
        self._sources = self.root / "sources"
        for case in registry.all_cases() + registry.holdout_cases():
            for lang in case["languages"]:
                tid = f"{case['case_id']}-{lang}"
                src = self.task_files(tid)
                src.mkdir(parents=True, exist_ok=True)
                public = {k: v for k, v in case["world"].items() if k != "task"}
                (src / "task.json").write_text(
                    json.dumps(
                        {
                            "case_id": case["case_id"],
                            "language": lang,
                            "brief": case["task"][lang],
                            "world_public": public,
                        },
                        ensure_ascii=False, indent=1,
                    ),
                    encoding="utf-8",
                )

    # -- roster -----------------------------------------------------------
    def tasks(self, split: str = "all") -> list[str]:
        dev = [f"{c['case_id']}-{l}" for c in registry.all_cases() for l in c["languages"]]
        hold = [f"{c['case_id']}-{l}" for c in registry.holdout_cases() for l in c["languages"]]
        if split == "dev":
            return sorted(dev)
        if split == "holdout":
            return sorted(hold)
        return sorted(dev + hold)

    def domain_of(self, task_id: str) -> str:
        return "procurement"

    def _case(self, task_id: str) -> dict:
        cid, lang = task_id.rsplit("-", 1)
        for c in registry.all_cases() + registry.holdout_cases():
            if c["case_id"] == cid:
                return c, lang
        raise KeyError(task_id)

    def task_prompt(self, task_id: str) -> str:
        case, lang = self._case(task_id)
        return case["task"][lang]

    def task_files(self, task_id: str) -> Path:
        return self._sources / task_id

    def base_harness(self) -> Path:
        return self._base

    def set_base_harness_text(self, files: dict[str, str]) -> None:
        tree.write_tree(SURFACE, {k: "" for k in SURFACE.always_on}, self._base, stubs=False)
        tree.write_tree(SURFACE, files, self._base, stubs=False)

    # -- execution --------------------------------------------------------
    def execute(
        self, task_id: str, harness_dir: Path | None, run_id: str, *, timeout: int | None = None
    ) -> Path:
        run_dir = self.root / "executions" / run_id.replace("/", "__")
        answer = run_dir / "answer.json"
        if answer.is_file():  # idempotent by run_id
            return run_dir
        run_dir.mkdir(parents=True, exist_ok=True)
        case, lang = self._case(task_id)
        world = registry.build_case(case, lang)
        harness = compose_harness_text(harness_dir or self.base_harness()) or "You are a procurement assistant."
        self.execution_count += 1
        res = solver.run_episode(self.server, world, harness)
        answer.write_text(
            json.dumps({"final_answer": res.final_answer}, ensure_ascii=False, default=str),
            encoding="utf-8",
        )
        # public, score-blind trajectory (H2-D02): no evaluator verdict in
        # any file the context compiler may copy into improver evidence
        (run_dir / "trajectory.md").write_text(
            solver.transcript_markdown(world, res), encoding="utf-8"
        )
        (run_dir / "metrics.json").write_text(
            json.dumps(solver.metrics_dict(res), ensure_ascii=False, default=str),
            encoding="utf-8",
        )
        # private evaluation evidence stays in the private store only
        (self._verdicts / f"{run_id.replace('/', '__')}.json").write_text(
            json.dumps({"verdict": res.verdict, "checks": res.checks}, ensure_ascii=False),
            encoding="utf-8",
        )
        (self._verdicts / f"{run_id.replace('/', '__')}.trajectory_private.md").write_text(
            solver.private_transcript_markdown(world, res), encoding="utf-8"
        )
        return run_dir

    def delivered(self, run_dir: Path) -> bool:
        return (run_dir / "answer.json").is_file()

    def trajectory(self, run_dir: Path, *, obs_trunc: int) -> str:
        return (run_dir / "trajectory.md").read_text(encoding="utf-8")

    def deliverable_text(self, run_dir: Path) -> str:
        return (run_dir / "answer.json").read_text(encoding="utf-8")

    def deliverable_files(self, run_dir: Path) -> dict[str, str]:
        return {"answer.json": self.deliverable_text(run_dir)}

    # -- trusted validation of proposed trees ------------------------------
    def validate_tree(self, harness: tree.Tree) -> None:
        problems = []
        for rel in harness:
            norm = tree.normalize_rel(rel)
            if norm.startswith("scripts/") or "/scripts/" in norm:
                problems.append(f"executable scripts are not on the declarative surface: {rel}")
            if norm.startswith("sub_agents/") or norm.startswith("plugin/") or norm.endswith(".ts"):
                problems.append(f"subagents/plugins are unsupported by the bounded local substrate: {rel}")
        if problems:
            raise ValueError("; ".join(problems))

    # -- trusted evaluator (called only by core.judge after selection) ----
    def score(self, run_dir: Path, task_id: str) -> dict | None:
        vid = Path(run_dir).name + ".json"
        p = self._verdicts / vid
        if not p.is_file():
            return None  # judge failure: never cached as zero
        rec = json.loads(p.read_text(encoding="utf-8"))
        verdict = rec.get("verdict")
        ok = verdict in ("CORRECT", "CLARIFY_OK", "REFUSE_OK")
        return {"n_passed": 1 if ok else 0, "n_criteria": 1, "all_pass": ok, "verdict": verdict}
