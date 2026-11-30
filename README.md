# AI Agent Sandbox & Governance Platform

A policy-controlled execution gateway for AI agents. It evaluates proposed tool actions, applies allow/deny rules, routes sensitive operations through human approval, and records an auditable event trail.

> **Demo scope:** This repository simulates agent tool requests. It does not execute real CRM, email, file, shell, or cloud operations. The in-memory store is for local evaluation only—not production security infrastructure.

## Console preview

![Illustrative governance console](docs/screenshots/governance-console-preview.svg)

*Illustrative UI concept. The runnable demo exposes a FastAPI service and Swagger UI; a browser dashboard is not included.*

## Why this matters

As agents gain access to business tools, teams need a control layer between model decisions and external side effects. This demo makes that boundary explicit:

- What tool and operation is the agent requesting?
- Is the action covered by a policy?
- Does it require a human decision?
- Who approved or rejected it, and why?
- Can the team inspect the action history?

## Features

- **Policy evaluation** for tool/operation combinations.
- **Three decision states:** allowed, denied, and pending approval.
- **Human approval endpoint** for sensitive actions such as CRM updates and email sending.
- **Explicit deny rules** for destructive or prohibited operations.
- **Audit events** for requests and reviewer decisions.
- **Action history** with reasons and simulated execution state.
- FastAPI + Pydantic, synthetic examples, automated tests, Docker, and GitHub Actions CI for Python 3.11/3.12.

## Architecture

![Governance architecture](docs/architecture.svg)

```mermaid
flowchart LR
  A[Agent proposes tool action] --> B[Policy evaluation]
  B -->|No matching policy| C[Denied]
  B -->|Read or draft| D[Allowed]
  B -->|Sensitive operation| E[Pending approval]
  E --> F{Human review}
  F -->|Approve| G[Approved action record]
  F -->|Reject| C
  C --> H[Audit event]
  D --> H
  G --> H
```

## Quick start

Requires Python 3.11+.

```bash
git clone https://github.com/HardikPaghdar/ai-agent-sandbox-governance.git
cd ai-agent-sandbox-governance
python -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for interactive API documentation. No API key is required.

## Try the workflow

**1. Inspect available policies**

```bash
curl http://127.0.0.1:8000/api/policies
```

**2. Request a read-only action (allowed)**

```bash
curl -X POST http://127.0.0.1:8000/api/actions \
  -H "Content-Type: application/json" \
  -d '{"actor":"support-agent","tool":"crm","operation":"read","resource":"customer/C-104","reason":"Check account status"}'
```

**3. Request a sensitive action (approval required)**

```bash
curl -X POST http://127.0.0.1:8000/api/actions \
  -H "Content-Type: application/json" \
  -d '{"actor":"sales-agent","tool":"crm","operation":"update","resource":"customer/C-104","reason":"Update account owner after review"}'
```

Copy the returned `action_id`, then record a reviewer decision:

```bash
curl -X POST http://127.0.0.1:8000/api/actions/ACTION_ID/approval \
  -H "Content-Type: application/json" \
  -d '{"reviewer":"ops-lead","decision":"approved","note":"Reviewed change request"}'
```

**4. Inspect the audit trail**

```bash
curl http://127.0.0.1:8000/api/audit
```

## API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/policies` | Policy definitions and blocked operations |
| POST | `/api/actions` | Evaluate and register an agent action |
| GET | `/api/actions` | List action records |
| POST | `/api/actions/{action_id}/approval` | Approve or reject a pending action |
| GET | `/api/audit` | Read audit events |

## Example policy behavior

| Tool / operation | Result | Reason |
|---|---|---|
| `crm.read` | Allowed | Explicit read policy |
| `files.read` | Allowed | Explicit read policy |
| `email.draft` | Allowed | Draft does not send |
| `crm.update` | Pending approval | Changes business data |
| `email.send` | Pending approval | External communication |
| `crm.delete_all` | Denied | No grant / prohibited operation |

The policy table is intentionally small and easy to extend in `app/main.py`.

## Project structure

```text
app/main.py                              # Policy engine, API routes and audit events
examples/action_requests.json           # Synthetic request examples
tests/test_api.py                       # Policy and approval tests
docs/architecture.svg                   # System flow diagram
docs/screenshots/governance-console-preview.svg
.github/workflows/ci.yml                # Python 3.11 / 3.12 CI
pyproject.toml
Dockerfile
```

## Tests and Docker

```bash
pytest -q
docker build -t ai-agent-sandbox-governance .
docker run --rm -p 8000:8000 ai-agent-sandbox-governance
```

Then open http://127.0.0.1:8000/docs.

## Security model and limitations

- All actions are simulated; there are no external tool adapters.
- Policy definitions are static demo configuration, not a centrally managed policy service.
- Approval and audit records are held in process memory and reset when the server restarts.
- Authentication, authorization, tenant isolation, cryptographic audit integrity, and persistent storage are not implemented.
- The demo does not provide OS/container isolation or protect a real agent runtime.
- A production deployment needs a threat model, least-privilege credentials, signed identities, durable logs, secret management, rate limits, and independent security review.

Do not treat this prototype as a production sandbox or security boundary.

## Possible extensions

- Docker/gVisor-based isolated tool workers.
- OPA or Cedar policy integration.
- Role-based approval routing and multi-tenant policies.
- Durable PostgreSQL audit records and tamper-evident event chaining.
- Tool adapters with scoped credentials and per-action budgets.
- OpenTelemetry traces and policy analytics.

## Related projects

- [MCP Server Developer Toolkit](https://github.com/HardikPaghdar/mcp-server-developer-toolkit) — MCP server patterns and tool integrations.
- [LLM Security & Prompt Injection Lab](https://github.com/HardikPaghdar/llm-security-prompt-injection-lab) — threat scenarios and prompt-injection defenses.
- [AI Agent Evaluation Platform](https://github.com/HardikPaghdar/ai-agent-evaluation-platform) — agent quality and evaluation workflows.
- [More projects on my portfolio](https://hardikpaghdar.netlify.app/).

## License

MIT — see [LICENSE](LICENSE).
