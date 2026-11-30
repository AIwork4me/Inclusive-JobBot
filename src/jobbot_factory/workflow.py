"""Single-process, serial CPU reference executor; not production dispatch.

Trusted application code supplies tools, permissions and exact approvals.
Job Package text cannot grant permission. The reference refuses external or
concurrent effects. Model providers, durable business transactions and real
approval authority are explicitly out of scope.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass

from nanoagent.gateway.gateway import SafeToolGateway, ToolSpec, GatewayDenial, ToolError
from nanoagent.core.budget import BudgetController, BudgetSpec, BudgetExhausted
from .package import JobPackage, PackageError, value_matches


def _check_fields(value, fields):
    if not isinstance(value, dict) or set(value) != set(fields) or not all(
            value_matches(value[k], v) for k, v in fields.items()):
        raise PackageError("invalid input/output fields")


@dataclass(frozen=True)
class TrustedTool:
    """Host-pinned contract independent of any proposed Job Package."""
    contract_json: str
    handler: object

    @classmethod
    def bind(cls, contract, handler):
        return cls(json.dumps(contract,sort_keys=True,allow_nan=False),handler)

    def matches(self, declared):
        return self.contract_json == json.dumps(declared,sort_keys=True,allow_nan=False)


@dataclass(frozen=True)
class SyntheticApproval:
    package_sha256: str
    run_id: str
    step_id: str
    args: dict


def execute_cpu(package, inputs, trusted_tools, permissions, approvals, run_id):
    """Run a bounded serial synthetic episode with an isolated business store.

    The caller is trusted host code, never a model. Each run gets a fresh
    gateway. The synthetic approval object is a fixture, not a credential.
    """
    if not isinstance(package, JobPackage) or not isinstance(run_id, str) or not run_id:
        raise PackageError("invalid run identity")
    data = package.data()
    _check_fields(inputs, data["inputs"])
    inputs = copy.deepcopy(inputs)
    store, results, specs = {}, {}, {}
    fields = {k: {"string": "string", "integer": "integer", "boolean": "boolean"}[k]
              for k in ("string", "integer", "boolean")}
    for declared in data["tools"]:
        name = declared["id"]
        trusted = trusted_tools.get(name)
        if not isinstance(trusted, TrustedTool) or not callable(trusted.handler):
            raise PackageError("unregistered trusted tool")
        if not trusted.matches(declared):
            raise PackageError("package tool contract differs from trusted registry")
        # Validate output before the underlying transaction can commit.
        def checked(tool, args, draft, fn=trusted.handler, contract=declared):
            original = copy.deepcopy(draft)
            result = fn(tool, args, draft)
            _check_fields(result, contract["returns"])
            if contract["effect"] == "read" and draft != original:
                raise GatewayDenial("effect", "read tool attempted a state write")
            return copy.deepcopy(result)
        args = declared["arguments"]
        specs[name] = ToolSpec(name=name, handler=checked, permission=declared["permission"],
                               parameters={"type":"object", "properties":{k:{"type":fields[v]} for k,v in args.items()},
                                           "required":list(args), "additionalProperties":False},
                               requires_approval=declared["approval"],
                               effect_writes=declared["effect"]=="write",
                               idempotent=True)
    gateway = SafeToolGateway(specs, store)
    for permission in permissions:
        gateway.grant(permission)
    budget = BudgetController(BudgetSpec(model_calls=0, tool_calls=data["deployment"]["max_steps"]))
    try:
        for step in data["workflow"]:
            args = {}
            for key, ref in step["bind"].items():
                parts = ref.split(".")
                args[key] = inputs[parts[1]] if parts[0] == "$input" else results[parts[1]][parts[2]]
            call_key = run_id + ":" + step["id"]
            spec = specs[step["tool"]]
            if spec.requires_approval:
                if any(isinstance(a, SyntheticApproval) and a.package_sha256 == package.sha256
                       and a.run_id == run_id and a.step_id == step["id"]
                       and json.dumps(a.args,sort_keys=True,allow_nan=False) == json.dumps(args,sort_keys=True,allow_nan=False)
                       for a in approvals):
                    gateway.approve(call_key, tool=spec.name, args=args, operation_id=call_key)
            with budget.reserve("tool_calls", 1) as reservation:
                result = gateway.call(spec.name, args, call_key=call_key, effect_key=call_key)
                reservation.settle(1)
            results[step["id"]] = result
    except (GatewayDenial, PackageError, ToolError, BudgetExhausted) as exc:
        return {"scope":"CPU_SYNTHETIC", "status":"REFUSED", "reason":str(exc),
                "package_sha256":package.sha256,"outputs":results,"state":copy.deepcopy(gateway.store),
                "audit":copy.deepcopy(gateway.audit)}
    return {"scope":"CPU_SYNTHETIC", "status":"COMPLETED", "package_sha256":package.sha256,
            "outputs":results,"state":copy.deepcopy(gateway.store),"audit":copy.deepcopy(gateway.audit)}
