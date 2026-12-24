# zepa-sdk — Python SDK for Zepa

Stdlib-only Python (>=3.10) SDK for the
[Zepa](https://zepalang-dev.github.io/Zepa-Docs/) programming language:
CLI client with structured JSON diagnostics + AI-agent tool SDK.

Status: v0.2.0. Requires a `zepa` binary on PATH (or pass
`binary=`) — download Zepa v2.12.0 from
https://github.com/hidecard/zepa/releases/tag/v2.12.0 or build from
source. Honest status: the shipped CLI is still the Rust reference
(`self_hosted=false`); full B4 evidence on the renamed code is still
being re-earned, so no B4/full-green claim is made here. The AI-agent
registry governs calls made through it only — it is not an OS sandbox;
native `[permissions]` enforcement is a later increment.

## Install

```bash
pip install zepa-sdk
```

## CLI client

```python
from zepa_sdk import ZepaClient
zepa = ZepaClient()  # or ZepaClient(binary="/path/to/zepa", timeout=30)
result = zepa.check("./my-api")
if not result.ok:
    for d in result.diagnostics:
        print(f"{d.file}:{d.line}:{d.column} {d.code} {d.message}")
zepa.run("main.zp", ["--port", "8080"])
zepa.test("."); zepa.build("."); zepa.fmt("main.zp", check=True)
zepa.lint("main.zp"); zepa.doctor("."); zepa.version()
```

| Method | CLI | Result |
|---|---|---|
| check(path) | `zepa check --json <path>` | parsed diagnostics (schema v1 + legacy), exit 1 = data, exit 2 = error |
| run(file, args) | `zepa run <file> [args]` | raw code/stdout/stderr |
| test(path) / build(path) | `zepa test/build --json <path>` | JSON envelope when present, else raw |
| fmt(file, check) | `zepa fmt [--check] --json <file>` | changed flag on check |
| lint(file) / doctor(dir) | `zepa lint/doctor --json` | JSON envelope when present |
| init/add/remove/clean | same-named CLI commands | raw result |
| version() | `zepa --version` | trimmed string |

Exit contract: 0 ok / 1 diagnostics / 2 usage (`ZepaCliError`).
No shell, timeout (default 30s), output cap (default 8 MiB).
`binary_args=[...]` prefixes extra argv before the subcommand
(e.g. `ZepaClient(binary="node", binary_args=["fake-zepa.mjs"])` in tests).

## AI-agent SDK

Deny-by-default tool registry, same contract in every language:

- Tool: name, description, input schema (field -> type), permission,
  timeout, retry, handler.
- Grants are resource-scoped: `fs.read:./data` covers `./data/x`,
  not `./database`; `pure:` covers pure tools. No grant = denied.
- Invalid input = structured `schema_error` naming the missing field,
  never a crash. Unknown tool and step-budget overflow are also data.
- Every call appends an audit event (schema v1): seq, agent/session
  id, tool, input hash, output hash, permission
  (`allowed`/`denied`/`not_checked`), status, error, attempts.
  Secret values are never logged.
- `replay()` returns the audit sequence for deterministic review.

```python
from zepa_sdk import Tool, ToolRegistry
tools = ToolRegistry(grants=["fs.read:./data", "pure:"])
tools.define(Tool("read_note", lambda i: {"path": i["path"]},
                  input_schema={"path": "string"}, permission="fs.read"))
r = tools.call("read_note", {"path": "./data/n.txt"}, resource="./data/n.txt")
print(r, tools.audit)
```

Docs: [docs/API.md](docs/API.md) · [docs/AI_SDK.md](docs/AI_SDK.md) ·
Examples: `examples/check.py`, `examples/agent.py` · MIT.
