"""Strict declarative Job Package v0.1 subset. No dynamic code or imports.

An ordered DAG with typed references only. Knowledge and guardrail text are
documentation; actual enforcement lives in registered tools and EAE.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

SCHEMA = "jobbot.package/0.1"
TYPES = {"string": str, "integer": int, "boolean": bool}
ID = re.compile(r"[a-z][a-z0-9_-]{0,63}")
DIGEST = re.compile(r"[a-f0-9]{64}")


class PackageError(ValueError):
    pass


def _check(condition, reason):
    if not condition:
        raise PackageError(reason)


def _keys(obj, keys, label):
    _check(isinstance(obj, dict) and set(obj) == set(keys.split()), "invalid fields: " + label)


def _id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _fields(value):
    _check(isinstance(value, dict) and all(_id(k) and isinstance(v, str) and v in TYPES
                                         for k, v in value.items()), "invalid typed fields")


def _list(value):
    _check(isinstance(value, list) and all(_text(v) for v in value), "invalid text list")


def _unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        _check(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def value_matches(value, kind):
    return kind in TYPES and type(value) is TYPES[kind]


def _validate(data):
    _keys(data, "schema job_id version description knowledge inputs tools workflow capabilities guardrails evaluation deployment", "package")
    _check(data["schema"] == SCHEMA, "unsupported package schema")
    _check(_id(data["job_id"]) and isinstance(data["version"], str) and
           re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", data["version"]), "invalid package identity")
    _check(_text(data["description"]), "missing description")
    for field in ("knowledge", "capabilities", "guardrails"):
        _list(data[field])
    _check(bool(data["guardrails"]), "missing guardrails")
    _fields(data["inputs"])
    tools = {}
    _check(isinstance(data["tools"], list) and data["tools"], "missing tools")
    for tool in data["tools"]:
        _keys(tool, "id permission effect approval arguments returns", "tool")
        tid = tool["id"]
        _check(_id(tid) and tid not in tools and _text(tool["permission"]), "invalid/duplicate tool")
        _check(tool["effect"] in ("read", "write") and type(tool["approval"]) is bool, "invalid effect")
        _check(tool["effect"] != "write" or tool["approval"], "write requires approval")
        _fields(tool["arguments"])
        _fields(tool["returns"])
        tools[tid] = tool
    seen = {}
    _check(isinstance(data["workflow"], list) and data["workflow"], "missing workflow")
    for step in data["workflow"]:
        _keys(step, "id tool depends_on bind", "workflow step")
        sid = step["id"]
        _check(_id(sid) and sid not in seen and _id(step["tool"]) and step["tool"] in tools,
               "invalid or duplicate step/tool")
        dep = step["depends_on"]
        _check(isinstance(dep, list) and all(_id(d) and d in seen for d in dep)
               and len(set(dep)) == len(dep), "invalid dependency or cycle")
        target = tools[step["tool"]]
        bind = step["bind"]
        _check(isinstance(bind, dict) and set(bind) == set(target["arguments"]), "incomplete binding")
        for key, ref in bind.items():
            _check(isinstance(ref, str), "reference must be string")
            parts = ref.split(".")
            if len(parts) == 2 and parts[0] == "$input":
                actual = data["inputs"].get(parts[1])
            elif len(parts) == 3 and parts[0] == "$step" and parts[1] in dep:
                actual = seen[parts[1]]["returns"].get(parts[2])
            else:
                raise PackageError("invalid or undeclared reference")
            _check(actual == target["arguments"][key], "binding type mismatch")
        seen[sid] = target
    ev = data["evaluation"]
    _keys(ev, "oracle_id dataset_sha256 scope", "evaluation")
    _check(_id(ev["oracle_id"]) and isinstance(ev["dataset_sha256"], str)
           and DIGEST.fullmatch(ev["dataset_sha256"]) and ev["scope"] == "CPU_SYNTHETIC", "unqualified evaluation scope")
    deploy = data["deployment"]
    _keys(deploy, "provider max_steps", "deployment")
    _check(deploy["provider"] == "SCRIPTED_CPU" and type(deploy["max_steps"]) is int
           and len(seen) <= deploy["max_steps"] <= 100, "unqualified provider or step budget")


@dataclass(frozen=True)
class JobPackage:
    canonical_json: str

    def __post_init__(self):
        # Even direct dataclass construction must validate and canonicalize.
        data = json.loads(self.canonical_json, object_pairs_hook=_unique_pairs)
        _validate(data)
        object.__setattr__(self, "canonical_json", _canonical(data))

    @classmethod
    def load(cls, raw):
        if not isinstance(raw, str):
            raise PackageError("expected JSON text")
        try:
            return cls(raw)
        except (TypeError, KeyError, json.JSONDecodeError) as exc:
            raise PackageError("malformed package") from exc

    @property
    def sha256(self):
        return hashlib.sha256(self.canonical_json.encode("utf-8")).hexdigest()

    def data(self):
        return json.loads(self.canonical_json)
