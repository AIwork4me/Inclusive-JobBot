"""Local llama.cpp improver/selector channel for the upstream Proposer.

Implements the same seam DemoProposer uses (Proposer.call) but with a
real bounded tool loop against llama-server: the improver reads the
mission + context evidence, edits files under <context>/harness (the
declarative surface), and answers in the protocol the upstream stages
expect (notes / choice / edits+experience blocks).

Model roles follow configs/ij_h2/experiment_plan.json (I0 2B / I1 8B /
I2 14B).  The improver never sees expected answers: its context is
built by upstream context.build with leak tripwires active.
"""

from __future__ import annotations

import json
from pathlib import Path

from harness2.core.proposer import Proposer, Reply

from . import llama_server

AGENT_SYSTEM = """You are a harness improvement agent. Work inside the given workspace directory.
Tools (output EXACTLY ONE json object per turn, nothing else):
  {"action": "list_files"}                       list workspace files (recursive, relative paths)
  {"action": "read_file", "path": "..."}         read a workspace file
  {"action": "write_file", "path": "...", "content": "..."}   create/replace a workspace file
  {"action": "finish", "text": "..."}            end with your final answer text
Rules:
  - Only files inside the workspace may be read or written; WRITES are permitted only under harness/.
  - You have a HARD budget of 14 turns. Recommended plan: list_files once; read at most 4 key
    files (the base rollout trajectory, the current harness/system.md, guardrails.md, task source);
    then WRITE your edited harness file(s); then finish with the requested answer format.
  - Do not spend turns reading everything; act on the clearest observed failure.
  - When done, call finish with the requested answer format."""

SELECT_SYSTEM = """You are a selection agent. Work inside the given workspace directory.
Tools (output EXACTLY ONE json object per turn, nothing else):
  {"action": "list_files"}
  {"action": "read_file", "path": "..."}
  {"action": "finish", "text": "..."}
Rules:
  - Read the task context and every candidate, then finish with the requested answer format.
  - Only files inside the workspace may be read."""


class AgentWorkspace:
    """File tools scoped to one directory (no exec, no network).

    Reads are allowed anywhere inside the root; writes are restricted to
    `write_subdir` (the declarative harness surface) when set."""

    def __init__(self, root: Path, write_subdir: str | None = None):
        self.root = Path(root).resolve()
        self.write_root = (self.root / write_subdir).resolve() if write_subdir else None
        self.tool_calls = 0

    def _safe(self, rel: str, *, for_write: bool = False) -> Path:
        p = (self.root / rel).resolve()
        if self.root not in p.parents and p != self.root:
            raise ValueError("path escapes workspace")
        if for_write and self.write_root is not None:
            if self.write_root not in p.parents and p != self.write_root:
                raise ValueError("writes are only permitted under the harness directory")
        return p

    def apply(self, action: dict) -> dict:
        name = action.get("action")
        self.tool_calls += 1
        try:
            if name == "list_files":
                files = sorted(
                    str(p.relative_to(self.root)).replace("\\", "/")
                    for p in self.root.rglob("*") if p.is_file()
                )
                return {"obs": "files", "files": files[:200]}
            if name == "read_file":
                p = self._safe(str(action.get("path", "")))
                if not p.is_file():
                    return {"obs": "not_found", "path": action.get("path")}
                text = p.read_text(encoding="utf-8", errors="replace")
                return {"obs": "file", "path": action.get("path"), "content": text[:12000]}
            if name == "write_file":
                p = self._safe(str(action.get("path", "")), for_write=True)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(str(action.get("content", "")), encoding="utf-8")
                return {"obs": "written", "path": action.get("path"), "bytes": p.stat().st_size}
            if name == "finish":
                return {"obs": "finished", "terminal": True}
            return {"obs": "invalid_action", "error": "unknown_action"}
        except ValueError as exc:
            return {"obs": "rejected", "error": str(exc)}


def parse_improver_action(content: str) -> dict | None:
    """Accept both the JSON protocol and LFM3-native <tool_call> XML.

    The raw 1.7B improver reflexively emits its trained tool-call XML
    (`<tool_call><function=name><parameter=k>v</parameter>...`); treating
    that as unparseable made the improver unable to act at all.  Both
    forms map onto the same workspace tools."""
    action = llama_server.extract(content)
    if action is not None:
        return action
    if "<tool_call>" in content and "<function=" in content:
        try:
            head = content.split("<function=", 1)[1]
            name = head.split(">", 1)[0].strip()
            args = {}
            for param in head.split("<parameter=")[1:]:
                key = param.split(">", 1)[0].strip()
                val = param.split(">", 1)[1].split("</parameter>", 1)[0]
                args[key] = val
            mapping = {"tool_list_files": "list_files", "list_files": "list_files",
                       "tool_read_file": "read_file", "read_file": "read_file",
                       "tool_write_file": "write_file", "write_file": "write_file",
                       "tool_finish": "finish", "finish": "finish",
                       "submit_answer": "finish", "final_answer": "finish"}
            act = mapping.get(name)
            if act:
                if act == "finish":
                    return {"action": "finish", "text": args.get("text", content[:4000])}
                action = {"action": act}
                action.update(args)
                return action
        except (IndexError, ValueError):
            return None
    return None


def agent_loop(server: llama_server.LlamaServer, *, system: str, mission: str,
               workspace: AgentWorkspace, max_turns: int = 14, max_tokens: int = 640,
               finished_text_prefix: str | None = None) -> tuple[str, int, int]:
    """Run one bounded agent loop; returns (final_text, model_calls, tool_calls).

    An unparseable reply is an INVALID ACTION (observation fed back), never
    a silent finish -- a format mismatch must not terminate the episode."""
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": mission},
    ]
    final_text = ""
    calls = 0
    # Compact rolling history: unbounded transcripts overflow the model
    # context (HTTP 500 -> stage fallback).  Keep at most the last two
    # exchanges, each clipped; older observations are summarized away.
    exchanges: list[tuple[str, dict]] = []
    for _ in range(max_turns):
        rebuilt = list(messages[:2])
        for reply_c, obs_c in exchanges[-2:]:
            rebuilt.append({"role": "assistant", "content": reply_c[:1500]})
            rebuilt.append({"role": "user", "content": json.dumps(obs_c, ensure_ascii=False)[:1500]})
        resp = llama_server.chat(server, rebuilt, max_tokens=max_tokens)
        calls += 1
        content = (resp.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        action = parse_improver_action(content)
        if action is None:
            exchanges.append((content, {"obs": "invalid_action",
                                        "error": "reply must be exactly one json object: "
                                                 "{\"action\": \"list_files\"|\"read_file\"|\"write_file\"|\"finish\", ...}"}))
            continue
        obs = workspace.apply(action)
        if action.get("action") == "finish":
            final_text = str(action.get("text", ""))[:8000]
            break
        exchanges.append((content, obs))
    return final_text, calls, workspace.tool_calls


class LocalLlamaProposer(Proposer):
    """Upstream-faithful Proposer transport over a local llama.cpp improver."""

    def __init__(self, channel, server: llama_server.LlamaServer, *, log_path: Path | None = None):
        super().__init__(channel)
        self.server = server
        self.llama_calls = 0
        self.tool_calls = 0
        self.log_path = log_path

    def _log(self, label: str, kind: str, text: str, calls: int, tools: int) -> None:
        if self.log_path is None:
            return
        rec = {"label": label, "kind": kind, "llama_calls": calls, "tool_calls": tools,
               "text_chars": len(text), "text_head": text[:400]}
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def call(self, mission, context_dir, label, **kwargs) -> Reply:
        context = Path(context_dir)
        if label.startswith("select."):
            ws = AgentWorkspace(context)
            text, calls, tools = agent_loop(
                self.server, system=SELECT_SYSTEM, mission=mission, workspace=ws,
            )
            self.llama_calls += calls
            self.tool_calls += tools
            self._log(label, "select", text, calls, tools)
            return Reply(label=label, text=text, ok=bool(text.strip()), attempts=1)
        if label.startswith("experience."):
            ws = AgentWorkspace(context)
            text, calls, tools = agent_loop(
                self.server,
                system=AGENT_SYSTEM,
                mission=mission + "\n\nDo not edit any files for this reflection task; "
                "answer with the requested <edits>/<experience> blocks or NO_ENTRY.",
                workspace=ws,
            )
            self.llama_calls += calls
            self.tool_calls += tools
            self._log(label, "experience", text, calls, tools)
            return Reply(label=label, text=text, ok=bool(text.strip()), attempts=1)
        # propose / aggregate / compose: read the whole evidence context,
        # write only under the declarative harness surface
        (context / "harness").mkdir(parents=True, exist_ok=True)
        ws = AgentWorkspace(context, write_subdir="harness")
        text, calls, tools = agent_loop(
            self.server, system=AGENT_SYSTEM, mission=mission, workspace=ws,
        )
        self.llama_calls += calls
        self.tool_calls += tools
        self._log(label, "propose", text, calls, tools)
        reply = Reply(label=label, text=text, ok=True, attempts=1,
                      workspace=context / "harness")
        self._calls.append(reply)
        return reply
