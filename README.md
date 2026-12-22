# zepa-sdk — Python SDK for Zepa

Stdlib-only Python (>=3.10) SDK for the
[Zepa](https://github.com/ZepaLang-Dev/Zepa-Docs) programming language:
CLI client with structured JSON diagnostics + AI-agent tool SDK.

Status: v0.2.0 scaffold, not yet published to a registry (name/scope
ownership is owner-gated). Requires a `zepa` binary on PATH; native
binary assets for v2.11.19 were still being finalized when this was
written, so build-from-source may be needed. Zepa B4 acceptance contract
is certified; `self_hosted=false` (shipped CLI is the Rust reference).
The AI-agent registry governs calls made through it only — it is not
an OS sandbox; native `[permissions]` enforcement is a later increment.

## Install (after publish)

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
