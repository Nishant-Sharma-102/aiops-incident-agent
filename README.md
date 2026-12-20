# 🚨 AIOps Incident Agent: MCP + RAG + Agentic AI

An autonomous incident-response agent. It **detects** an unhealthy service, **investigates** it through
**MCP** tools, **retrieves** the right runbook with **RAG**, **remediates** behind server-side guardrails,
**verifies** recovery independently and writes a blameless postmortem.

![Architecture](docs/images/1_architecture.png)

## How it works

![Dashboard](docs/images/2_dashboard.png)

*Illustrative dashboard of the simulated bad-deploy incident: error rate and latency spike after the release, then recover after the agent's rollback.*

| Layer | What | Where |
|---|---|---|
| **Agentic loop** | detect → investigate → retrieve → act → verify → report | `src/aiops/agent.py` |
| **RAG** | Runbook knowledge base + TF-IDF/cosine retriever, with a confidence gate | `runbooks/`, `src/aiops/rag.py` |
| **MCP server** | 5 read tools + 4 guarded remediation tools over stdio ([official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)) | `src/aiops/mcp_server.py` |
| **Infra simulator** | 4 services, 5 realistic fault scenarios, no real infrastructure touched | `src/aiops/simulator.py` |

Two interchangeable **brains** drive the same loop and the same MCP client:

- **Runbook brain** (default): deterministic, follows the retrieved runbook. Needs no API key. Used in CI and the demo.
- **LLM brain** (`--llm`): Claude chooses which MCP tools to call. Needs `ANTHROPIC_API_KEY`.

### Scenarios

| Scenario | Fault | Correct remediation |
|---|---|---|
| `memory_leak` | JVM heap exhaustion, OOMKilled | `restart_service` |
| `bad_deploy` | 5xx spike after a release | `rollback_deployment` to the stable release |
| `db_pool_exhaustion` | pgbouncer pool saturated | `restart_service` |
| `disk_full` | unrotated logs fill the volume | `rotate_logs` |
| `traffic_spike` | CPU saturated, fixed replicas | `scale_service` |

Only the correct action clears a fault. A wrong action leaves symptoms in place.

## Quick start

```bash
git clone https://github.com/Nishant-Sharma-102/aiops-incident-agent.git
cd aiops-incident-agent
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

aiops-agent --scenario bad_deploy              # DRY-RUN: shows what it would do
aiops-agent --scenario bad_deploy --apply      # executes the remediation
aiops-agent --scenario all --apply             # all five incidents
pytest -q                                      # 16 tests
```

With Claude as the brain:

```bash
export ANTHROPIC_API_KEY=...        # PowerShell: $env:ANTHROPIC_API_KEY = "..."
aiops-agent --scenario memory_leak --apply --llm
```

## Live run

![Live run](docs/images/4_terminal_audit_report.png)

The terminal output, audit entry and incident report above are from a real run; the test list is the real `pytest -v` output.

Each run also writes `reports/incident_<scenario>_<timestamp>.md` (timeline of every MCP call) and appends to `reports/audit.jsonl`.

## Guardrails

Enforced **in the MCP server**, so no client or LLM can bypass them:

- Mutating tools are **dry-run** unless the run uses `--apply`.
- Every change needs a **non-empty `reason`**.
- `scale_service` is **capped at 10 replicas**.
- Every tool call is written to a **JSONL audit log**.

Enforced **in the agent**:

- **Confidence gate:** a weak runbook match means escalate, don't guess.
- **Independent verification:** after acting, health is re-checked from scratch. The agent never self-certifies success.

## Docker

```bash
docker build -t aiops-incident-agent .
docker run --rm -v "$(pwd)/reports:/app/reports" aiops-incident-agent --scenario all --apply
```

CI (`.github/workflows/ci.yml`) runs the tests, an end-to-end smoke test over all scenarios, then builds and runs the Docker image.

## Honest scope

- The infrastructure is **simulated**. The agent loop, RAG, MCP server, guardrails and tests are real.
- Retrieval is lexical (TF-IDF). The `Retriever` interface is small on purpose, so embeddings plus a vector DB can replace it.
- The LLM brain is unit-tested with a scripted client in CI. It is not exercised against the live API in CI.

## Roadmap

![Incident thread concept](docs/images/3_incident_thread.png)

*Concept view: chat notifications are not implemented yet. The content comes from a real agent run.*

- [ ] Real MCP servers for Prometheus / Kubernetes in place of the simulator
- [ ] Embeddings + vector database for retrieval
- [ ] Slack human-approval step for risky actions
- [ ] Alertmanager webhook trigger

## Tech stack

Python · MCP (official SDK) · RAG · Anthropic API · Docker · GitHub Actions · pytest

## License

MIT
