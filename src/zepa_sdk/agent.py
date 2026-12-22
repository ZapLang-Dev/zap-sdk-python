"""AI-agent tool SDK: contract, deny-by-default permissions, audit v1.

Reference implementation: governs calls THROUGH this registry only.
Not an OS sandbox; native [permissions] enforcement is a separate
increment. Secret values are never written to the audit log (hashes only).
"""
from __future__ import annotations

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

__all__ = ["ToolRegistry", "Tool", "grant_covers", "validate_input", "sha256"]


def sha256(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)  # compact+sorted: matches JS/Go hash input
    return hashlib.sha256(text.encode()).hexdigest()


def grant_covers(grants, permission: str, resource: str = "") -> bool:
    wanted = f"{permission}:{resource}"
    return any(g == wanted or wanted.startswith(g + "/")
               or (resource == "" and g == f"{permission}:") for g in grants)


_TYPE_CHECKS = {
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
}


def validate_input(schema: Optional[dict] = None, input: Optional[dict] = None) -> dict:
    schema, input = schema or {}, input or {}
    if not isinstance(input, dict):
        return {"ok": False, "error": "schema_error", "missing": None,
                "message": "input must be an object"}
    for name, spec in schema.items():
        type_name = spec if isinstance(spec, str) else spec.get("type")
        required = True if isinstance(spec, str) else spec.get("required", True)
        if name not in input:
            if required:
                return {"ok": False, "error": "schema_error", "missing": name}
            continue
        if type_name in _TYPE_CHECKS and not _TYPE_CHECKS[type_name](input[name]):
            return {"ok": False, "error": "schema_error", "missing": None,
                    "field": name, "expected": type_name}
    return {"ok": True}


@dataclass
class Tool:
    name: str
    handler: Callable[[dict], Any]
    description: str = ""
    input_schema: dict = field(default_factory=dict)
    permission: str = "pure"
    timeout: float = 5.0
    retry: int = 0


class ToolRegistry:
    def __init__(self, grants=(), max_steps: int = 50,
                 agent_id: str = "agent", session_id: str = "session"):
        self.grants = list(grants)
        self.max_steps = max_steps
        self.agent_id, self.session_id = agent_id, session_id
        self.tools: dict[str, Tool] = {}
        self.audit: list[dict] = []

    def define(self, tool: Tool) -> "ToolRegistry":
        if not tool.name or not callable(tool.handler):
            raise TypeError("tool needs name and handler")
        self.tools[tool.name] = tool
        return self

    def list(self) -> list[dict]:
        return [{"name": t.name, "description": t.description,
                 "input_schema": t.input_schema, "permission": t.permission,
                 "timeout": t.timeout, "retry": t.retry} for t in self.tools.values()]

    def call(self, name: str, input: Optional[dict] = None, resource: str = "") -> dict:
        input = input or {}
        seq = len(self.audit) + 1
        base = {"seq": seq, "agent_id": self.agent_id, "session_id": self.session_id,
                "tool": name, "input_hash": sha256(input)}

        def record(entry, result):
            self.audit.append({**base, **entry})
            return result

        if seq > self.max_steps:
            return record({"permission": "not_checked", "status": "budget_exceeded",
                           "error": "max_steps"}, {"ok": False, "error": "budget_exceeded"})
        tool = self.tools.get(name)
        if tool is None:
            return record({"permission": "not_checked", "status": "unknown_tool", "error": name},
                          {"ok": False, "error": "unknown_tool"})
        check = validate_input(tool.input_schema, input)
        if not check["ok"]:
            return record({"permission": "not_checked", "status": "schema_error",
                           "error": check.get("missing") or check.get("field")},
                          {"ok": False, "error": "schema_error",
                           "missing": check.get("missing"), "field": check.get("field")})
        if not grant_covers(self.grants, tool.permission, resource):
            return record({"permission": "denied", "status": "permission_denied",
                           "error": tool.permission},
                          {"ok": False, "error": "permission_denied",
                           "permission": tool.permission})
        last_error: Optional[Exception] = None
        for attempt in range(tool.retry + 1):
            try:
                with ThreadPoolExecutor(max_workers=1) as pool:
                    output = pool.submit(tool.handler, input).result(timeout=tool.timeout)
                return record({"permission": "allowed", "status": "ok", "error": None,
                               "output_hash": sha256(output), "attempts": attempt + 1},
                              {"ok": True, "output": output})
            except FutureTimeout:
                last_error = TimeoutError("timeout")
            except Exception as e:  # tool error is data for the agent
                last_error = e
        code = "timeout" if isinstance(last_error, TimeoutError) else "tool_error"
        return record({"permission": "allowed", "status": code, "error": str(last_error)},
                      {"ok": False, "error": code})

    def replay(self) -> list[dict]:
        return [dict(e) for e in self.audit]
