"""zepa-sdk — stdlib-only wrapper around the zepa CLI.

Parses both legacy ``check --json`` (flattened diagnostic) and schema v1
({schema:"zepa.check", schema_version:1, diagnostics[]}). No shell,
timeout + output caps, structured errors. Requires a zepa binary.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence

from .agent import Tool, ToolRegistry, grant_covers, validate_input  # noqa: E402

__all__ = ["ZepaClient", "ZepaCliError", "Diagnostic", "CheckResult", "RawResult",
           "parse_check_json", "Tool", "ToolRegistry", "grant_covers", "validate_input"]
__version__ = "0.2.0"


class ZepaCliError(Exception):
    def __init__(self, message: str, *, code: Optional[int] = None,
                 diagnostics: Optional[list] = None, stdout: str = "", stderr: str = ""):
        super().__init__(message)
        self.code = code  # 0 ok / 1 diagnostics / 2 usage
        self.diagnostics = diagnostics or []
        self.stdout = stdout
        self.stderr = stderr


@dataclass
class Diagnostic:
    code: Optional[str] = None
    kind: Optional[str] = None
    severity: str = "error"
    file: Optional[str] = None
    line: Optional[int] = None
    column: Optional[int] = None
    message: str = ""
    notes: list = field(default_factory=list)
    help: Optional[str] = None

    @classmethod
    def from_dict(cls, d: dict) -> "Diagnostic":
        return cls(code=d.get("code"), kind=d.get("kind"),
                   severity=d.get("severity", "error"), file=d.get("file"),
                   line=d.get("line"), column=d.get("column"),
                   message=d.get("message") or d.get("error") or "",
                   notes=d.get("notes") or [], help=d.get("help"))


@dataclass
class CheckResult:
    ok: bool
    schema: Optional[str] = None
    schema_version: Optional[int] = None
    project: Optional[str] = None
    diagnostics: list = field(default_factory=list)
    exit_code: Optional[int] = None


def parse_check_json(text: str) -> CheckResult:
    try:
        payload = json.loads(text)
    except (ValueError, TypeError):
        raise ZepaCliError("zepa check --json did not return JSON", stdout=text)
    if isinstance(payload.get("diagnostics"), list):
        return CheckResult(ok=bool(payload.get("ok")), schema=payload.get("schema"),
                           schema_version=payload.get("schema_version"),
                           project=payload.get("project"),
                           diagnostics=[Diagnostic.from_dict(d) for d in payload["diagnostics"]])
    diagnostics = [] if payload.get("ok") else [Diagnostic.from_dict(payload)]
    return CheckResult(ok=bool(payload.get("ok")), project=payload.get("project"),
                       diagnostics=diagnostics)


@dataclass
class RawResult:
    code: int
    stdout: str
    stderr: str


class ZepaClient:
    def __init__(self, binary: str = "zepa", binary_args: Sequence[str] = (),
                 timeout: float = 30.0, max_output_bytes: int = 8 * 1024 * 1024,
                 cwd: Optional[str] = None):
        self.binary = binary
        self.binary_args = list(binary_args)
        self.timeout = timeout
        self.max_output_bytes = max_output_bytes
        self.cwd = cwd

    def run_raw(self, args: Sequence[str], cwd: Optional[str] = None) -> RawResult:
        try:
            proc = subprocess.run([self.binary, *self.binary_args, *args],
                                  cwd=cwd or self.cwd,
                                  shell=False, capture_output=True, text=True,
                                  timeout=self.timeout)
        except FileNotFoundError as e:
            raise ZepaCliError(f"cannot start zepa binary {self.binary!r}: {e}")
        except subprocess.TimeoutExpired:
            raise ZepaCliError(f"zepa {args[0]} timed out after {self.timeout}s")
        if len(proc.stdout) + len(proc.stderr) > self.max_output_bytes:
            raise ZepaCliError(f"zepa {args[0]} output exceeded {self.max_output_bytes} bytes")
        return RawResult(code=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)

    def check(self, path: str = ".", cwd: Optional[str] = None) -> CheckResult:
        r = self.run_raw(["check", "--json", path], cwd=cwd)
        if r.code == 2:
            raise ZepaCliError("zepa check usage error", code=2, stdout=r.stdout, stderr=r.stderr)
        result = parse_check_json(r.stdout)
        result.exit_code = r.code
        return result

    def run(self, file: str, args: Sequence[str] = (), cwd: Optional[str] = None) -> RawResult:
        return self.run_raw(["run", file, *args], cwd=cwd)

    def fmt(self, file: str, check: bool = False, cwd: Optional[str] = None) -> dict:
        args = ["fmt"] + (["--check"] if check else []) + ["--json", file]
        r = self.run_raw(args, cwd=cwd)
        return {"code": r.code, "changed": bool(check and r.code == 1),
                "stdout": r.stdout, "stderr": r.stderr}

    def _json_command(self, args: list, cwd: Optional[str] = None) -> dict:
        r = self.run_raw(args, cwd=cwd)
        try:
            payload: Any = json.loads(r.stdout)
        except ValueError:
            payload = None  # older CLI without JSON envelope
        return {"code": r.code, "payload": payload, "stdout": r.stdout, "stderr": r.stderr}

    def lint(self, file: str, cwd: Optional[str] = None) -> dict:
        return self._json_command(["lint", "--json", file], cwd=cwd)

    def doctor(self, dir: Optional[str] = None, cwd: Optional[str] = None) -> dict:
        return self._json_command(["doctor", "--json"] + ([dir] if dir else []), cwd=cwd)

    def test(self, path: str = ".", cwd: Optional[str] = None) -> dict:
        return self._json_command(["test", "--json", path], cwd=cwd)

    def build(self, path: str = ".", cwd: Optional[str] = None) -> dict:
        return self._json_command(["build", "--json", path], cwd=cwd)

    def init(self, name: str, cwd: Optional[str] = None) -> RawResult:
        return self.run_raw(["init", name], cwd=cwd)

    def add(self, pkg: str, cwd: Optional[str] = None) -> RawResult:
        return self.run_raw(["add", pkg], cwd=cwd)

    def remove(self, pkg: str, cwd: Optional[str] = None) -> RawResult:
        return self.run_raw(["remove", pkg], cwd=cwd)

    def clean(self, path: str = ".", cwd: Optional[str] = None) -> RawResult:
        return self.run_raw(["clean", path], cwd=cwd)

    def version(self, cwd: Optional[str] = None) -> str:
        r = self.run_raw(["--version"], cwd=cwd)
        if r.code != 0:
            raise ZepaCliError("zepa --version failed", code=r.code,
                              stdout=r.stdout, stderr=r.stderr)
        return r.stdout.strip()
