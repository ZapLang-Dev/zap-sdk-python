# AI-agent SDK (Python)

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

Timeouts run the handler in a worker thread (thread may outlive the
timeout; native timeout kill is a runtime increment).
