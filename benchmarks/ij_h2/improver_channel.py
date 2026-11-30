"""Local llama.cpp improver/selector channel for the upstream Proposer.

Implements the same seam DemoProposer uses (Proposer.call) but with a
real bounded tool loop against llama-server: the improver reads the
mission + context evidence, edits files under <context>/harness (the
declarative surface), and answers in the protocol the upstream stages
expect (notes / choice / edits+experience blocks).

Trust boundaries (IJ-H2-1.1 H2-D04 closure):

* Selector and reflection workspaces are READ-ONLY at the tool boundary --
  ``write_file`` is rejected by the workspace, not merely discouraged in the
  prompt.
* Missing / null / empty arguments are distinguished in observations.
* An ambiguous reply (multiple action fragments, JSON+XML mix) is rejected
  as a whole; the first valid fragment is never silently selected.
* A reply is only ``ok`` when the agent explicitly finished with a valid
  structured answer; valid NO_CHANGE, failed proposal and invalid response
  are three different outcomes recorded as such.
* Raw requests and responses (content, exact finish_reason, token usage)
  are preserved per call in the raw JSONL log.
"""

from __future__ import annotations

import json
import time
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
  - If the evidence does not justify any edit, answer NO_CHANGE instead of inventing one.
  - When done, call finish with the requested answer format."""

SELECT_SYSTEM = """You are a selection agent. Work inside the given workspace directory.
Tools (output EXACTLY ONE json object per turn, nothing else):
  {"action": "list_files"}
  {"action": "read_file", "path": "..."}
  {"action": "finish", "text": "..."}
Rules:
  - Read the task context and every candidate, then finish with the requested answer format.
  - Only files inside the workspace may be read. The workspace is read-only.
  - If no candidate is clearly better, finish with the exact word NO_CHOICE instead of guessing."""

EXPERIENCE_SYSTEM = """You are a reflection agent. Work inside the given workspace directory.
Tools (output EXACTLY ONE json object per turn, nothing else):
  {"action": "list_files"}
  {"action": "read_file", "path": "..."}
  {"action": "finish", "text": "..."}
Rules:
  - Read the evidence, then finish with the requested <edits>/<experience> blocks or NO_ENTRY.
  - Only files inside the workspace may be read. The workspace is read-only."""

NO_CHANGE_MARKER = "NO_CHANGE"


class AgentWorkspace:
    """File tools scoped to one directory (no exec, no network).

    Reads are allowed anywhere inside the root.  Writes are restricted to
    ``write_subdir`` when set; ``read_only=True`` rejects every write at
    the tool boundary (selector / reflection workspaces).
    """

    def __init__(self, root: Path, write_subdir: str | None = None, *,
                 read_only: bool = False):
        self.root = Path(root).resolve()
        self.write_root = (self.root / write_subdir).resolve() if write_subdir else None
        self.read_only = bool(read_only)
        self.tool_calls = 0
        self.writes: list[dict] = []

    def _safe(self, rel: str, *, for_write: bool = False) -> Path:
        p = (self.root / rel).resolve()
        if self.root not in p.parents and p != self.root:
            raise ValueError("path escapes workspace")
        if for_write and self.read_only:
            raise ValueError("workspace is read-only: writes are rejected")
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
                truncated = max(0, len(files) - 200)
                return {"obs": "files", "files": files[:200],
                        **({"files_truncated": truncated} if truncated else {})}
            if name == "read_file":
                # distinguish missing path argument from unknown path
                if "path" not in action:
                    return {"obs": "rejected", "error": "missing_argument",
                            "argument": "path"}
                if action.get("path") is None:
                    return {"obs": "rejected", "error": "null_argument",
                            "argument": "path"}
                p = self._safe(str(action.get("path")))
                if not p.is_file():
                    return {"obs": "not_found", "path": action.get("path")}
                text = p.read_text(encoding="utf-8", errors="replace")
                if len(text) > 12000:
                    return {"obs": "file", "path": action.get("path"),
                            "content": text[:12000], "content_truncated_chars": len(text) - 12000}
                return {"obs": "file", "path": action.get("path"), "content": text}
            if name == "write_file":
                if "content" not in action:
                    return {"obs": "rejected", "error": "missing_argument",
                            "argument": "content"}
                if action.get("content") is None:
                    return {"obs": "rejected", "error": "null_argument",
                            "argument": "content"}
                p = self._safe(str(action.get("path", "")), for_write=True)
                if action.get("path") in (None, ""):
                    return {"obs": "rejected", "error": "missing_argument",
                            "argument": "path"}
                content = str(action.get("content"))
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
                rec = {"path": action.get("path"), "bytes": p.stat().st_size,
                       "empty": content == ""}
                self.writes.append(rec)
                return {"obs": "written", **rec}
            if name == "finish":
                if "text" not in action:
                    return {"obs": "finished", "terminal": True,
                            "finish_argument": "missing"}
                if action.get("text") is None:
                    return {"obs": "finished", "terminal": True,
                            "finish_argument": "null"}
                return {"obs": "finished", "terminal": True,
                        "finish_argument": ("empty" if action.get("text") == ""
                                            else "ok")}
            return {"obs": "invalid_action", "error": "unknown_action"}
        except ValueError as exc:
            return {"obs": "rejected", "error": str(exc)}


def _json_regions(content: str) -> list[str]:
    """All balanced top-level {...} regions (fence-stripped), in order."""
    if not content:
        return []
    fence = content.find("```json")
    if fence >= 0:
        end = content.find("```", fence + 7)
        if end > fence:
            content = content[fence + 7:end]
    regions = []
    depth = 0
    start = -1
    in_str = False
    esc = False
    for i, c in enumerate(content):
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            if depth == 0:
                start = i
            depth += 1
        elif c == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start >= 0:
                    regions.append(content[start:i + 1])
                    start = -1
    return regions


def parse_improver_action(content: str) -> dict | None:
    """Accept both the JSON protocol and LFM3-native <tool_call> XML.

    Rejects ambiguity: if the reply contains MORE THAN ONE candidate action
    fragment (two JSON objects, or a JSON object plus a <tool_call> block),
    returns an ``__ambiguous__`` marker instead of silently selecting the
    first fragment (H2-D04).  A single valid JSON action or a single
    <tool_call> block still parses normally.
    """
    fragments = []
    for region in _json_regions(content):
        try:
            obj = json.loads(region)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("action"):
            fragments.append(obj)
    if "<tool_call>" in content and "<function=" in content:
        for chunk in content.split("<tool_call>")[1:]:
            try:
                head = chunk.split("<function=", 1)[1]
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
                        fragments.append({"action": "finish", "text": args.get("text", "")})
                    else:
                        a = {"action": act}
                        a.update(args)
                        fragments.append(a)
            except (IndexError, ValueError):
                pass
    if not fragments:
        return None
    if len(fragments) > 1:
        # ambiguity is resolved by the caller as an invalid action, never
        # by picking the first fragment
        return {"__ambiguous__": True, "n_fragments": len(fragments)}
    return fragments[0]


class RawCallLog:
    """Append-only raw request/response preservation for one channel."""

    def __init__(self, path: Path | None):
        self.path = Path(path) if path is not None else None

    def record(self, *, label: str, kind: str, request: list[dict],
               response: dict) -> None:
        if self.path is None:
            return
        choice = (response.get("choices") or [{}])[0]
        usage = response.get("usage") or {}
        rec = {
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "label": label, "kind": kind,
            "raw_request": request,
            "raw_response_content": (choice.get("message") or {}).get("content") or "",
            "finish_reason": choice.get("finish_reason"),
            "usage": {k: usage.get(k) for k in
                      ("prompt_tokens", "completion_tokens", "total_tokens")
                      if usage.get(k) is not None},
            "latency_s": response.get("_latency_s"),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def agent_loop(server: llama_server.LlamaServer, *, system: str, mission: str,
               workspace: AgentWorkspace, max_turns: int = 14, max_tokens: int = 640,
               finished_text_prefix: str | None = None,
               raw_log: RawCallLog | None = None, label: str = "") -> dict:
    """Run one bounded agent loop; returns a structured outcome.

    Returns ``{"text", "model_calls", "tool_calls", "finished", "finish_kind",
    "ambiguous", "writes"}``:
      * ``finished=False``  -> budget exhausted, never finished (invalid outcome)
      * ``finish_kind``     -> "ok" | "empty" | "null" | "missing"
      * ``ambiguous=True``  -> reply contained multiple action fragments
    An unparseable reply is an INVALID ACTION (observation fed back), never
    a silent finish -- a format mismatch must not terminate the episode.
    """
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": mission},
    ]
    final_text = ""
    calls = 0
    finished = False
    finish_kind = ""
    ambiguous = False
    # Compact rolling history: unbounded transcripts overflow the model
    # context (HTTP 500 -> stage fallback).  Keep at most the last two
    # exchanges, each clipped; truncation is marked, not silent.
    exchanges: list[tuple[str, dict]] = []
    for turn in range(max_turns):
        rebuilt = list(messages[:2])
        for reply_c, obs_c in exchanges[-2:]:
            rebuilt.append({"role": "assistant", "content": reply_c[:1500]})
            rebuilt.append({"role": "user", "content": json.dumps(obs_c, ensure_ascii=False)[:1500]})
        if len(exchanges) > 2:
            rebuilt.append({"role": "user",
                            "content": f"[history note: {len(exchanges) - 2} earlier "
                                       f"exchange(s) omitted by the bounded rolling window]"})
        resp = llama_server.chat(server, rebuilt, max_tokens=max_tokens)
        calls += 1
        choice = (resp.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content") or ""
        if raw_log is not None:
            raw_log.record(label=label, kind=kind_of(system), request=rebuilt,
                           response=resp)
        action = parse_improver_action(content)
        if action is not None and action.get("__ambiguous__"):
            ambiguous = True
            exchanges.append((content, {"obs": "invalid_action",
                                        "error": f"ambiguous reply: {action['n_fragments']} action "
                                                 "fragments found; output EXACTLY ONE json object"}))
            continue
        if action is None:
            exchanges.append((content, {"obs": "invalid_action",
                                        "error": "reply must be exactly one json object: "
                                                 "{\"action\": \"list_files\"|\"read_file\"|\"write_file\"|\"finish\", ...}"}))
            continue
        obs = workspace.apply(action)
        if action.get("action") == "finish":
            if "text" not in action:
                finish_kind = "missing"
            elif action.get("text") is None:
                finish_kind = "null"
            elif action.get("text") == "":
                finish_kind = "empty"
            else:
                finish_kind = "ok"
            final_text = str(action.get("text") or "")[:8000]
            finished = True
            break
        exchanges.append((content, obs))
    return {"text": final_text, "model_calls": calls,
            "tool_calls": workspace.tool_calls, "finished": finished,
            "finish_kind": finish_kind, "ambiguous": ambiguous,
            "writes": list(workspace.writes)}


def kind_of(system: str) -> str:
    if system == SELECT_SYSTEM:
        return "select"
    if system == EXPERIENCE_SYSTEM:
        return "experience"
    return "propose"


def classify_proposal(outcome: dict, *, expected_blocks: tuple[str, ...] = ()) -> dict:
    """Separate valid NO_CHANGE from failed proposal and invalid response.

    Returns ``{"kind": "no_change"|"proposal"|"invalid", "ok": bool,
    "reason": str}``.  A syntactically valid reply with no effective edit
    is ``no_change`` -- never counted as a successful modification.
    """
    if not outcome.get("finished"):
        return {"kind": "invalid", "ok": False,
                "reason": "budget exhausted without finish"}
    if outcome.get("finish_kind") != "ok":
        return {"kind": "invalid", "ok": False,
                "reason": f"finish without text ({outcome.get('finish_kind')})"}
    text = outcome.get("text") or ""
    if not text.strip():
        return {"kind": "invalid", "ok": False, "reason": "empty finish text"}
    if NO_CHANGE_MARKER in text:
        return {"kind": "no_change", "ok": True, "reason": "explicit NO_CHANGE"}
    missing = [b for b in expected_blocks if f"<{b}" not in text]
    if expected_blocks and missing:
        return {"kind": "invalid", "ok": False,
                "reason": f"missing required blocks: {missing}"}
    return {"kind": "proposal", "ok": True, "reason": "structured proposal"}


class LocalLlamaProposer(Proposer):
    """Upstream-faithful Proposer transport over a local llama.cpp improver."""

    def __init__(self, channel, server: llama_server.LlamaServer, *, log_path: Path | None = None):
        super().__init__(channel)
        self.server = server
        self.llama_calls = 0
        self.tool_calls = 0
        self.log_path = log_path
        self.raw_log = RawCallLog(log_path)
        self.raw_log_path = log_path

    def _log(self, label: str, kind: str, text: str, calls: int, tools: int) -> None:
        if self.log_path is None:
            return
        rec = {"label": label, "kind": kind, "llama_calls": calls, "tool_calls": tools,
               "text_chars": len(text), "text_head": text[:400]}
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def _reply(self, label: str, outcome: dict, *, read_only: bool,
               expected_blocks: tuple[str, ...] = ()) -> Reply:
        cls = classify_proposal(outcome, expected_blocks=expected_blocks)
        reply = Reply(label=label, text=outcome.get("text", ""),
                      ok=bool(cls["ok"]), attempts=outcome.get("model_calls", 1))
        reply.error = cls["reason"]
        reply.proposal_kind = cls["kind"]
        reply.finished = bool(outcome.get("finished"))
        reply.finish_kind = outcome.get("finish_kind", "")
        reply.ambiguous = bool(outcome.get("ambiguous"))
        reply.read_only_workspace = read_only
        return reply

    def call(self, mission, context_dir, label, **kwargs) -> Reply:
        context = Path(context_dir)
        if label.startswith("select."):
            # score-blind selector: READ-ONLY workspace at the tool boundary
            ws = AgentWorkspace(context, read_only=True)
            outcome = agent_loop(
                self.server, system=SELECT_SYSTEM, mission=mission, workspace=ws,
                raw_log=self.raw_log, label=label)
            self.llama_calls += outcome["model_calls"]
            self.tool_calls += outcome["tool_calls"]
            self._log(label, "select", outcome["text"], outcome["model_calls"], outcome["tool_calls"])
            return self._reply(label, outcome, read_only=True)
        if label.startswith("experience."):
            # reflection: READ-ONLY workspace at the tool boundary
            ws = AgentWorkspace(context, read_only=True)
            outcome = agent_loop(
                self.server,
                system=EXPERIENCE_SYSTEM,
                mission=mission,
                workspace=ws,
                raw_log=self.raw_log, label=label)
            self.llama_calls += outcome["model_calls"]
            self.tool_calls += outcome["tool_calls"]
            self._log(label, "experience", outcome["text"], outcome["model_calls"], outcome["tool_calls"])
            return self._reply(label, outcome, read_only=True,
                               expected_blocks=("edits", "experience"))
        # propose / aggregate / compose: read the whole evidence context,
        # write only under the declarative harness surface
        (context / "harness").mkdir(parents=True, exist_ok=True)
        ws = AgentWorkspace(context, write_subdir="harness")
        outcome = agent_loop(
            self.server, system=AGENT_SYSTEM, mission=mission, workspace=ws,
            raw_log=self.raw_log, label=label)
        self.llama_calls += outcome["model_calls"]
        self.tool_calls += outcome["tool_calls"]
        self._log(label, "propose", outcome["text"], outcome["model_calls"], outcome["tool_calls"])
        reply = self._reply(label, outcome, read_only=False)
        reply.workspace = context / "harness"
        reply.writes = list(outcome.get("writes", []))
        self._calls.append(reply)
        return reply
