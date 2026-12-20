"""MCP server exposing infrastructure tools to the agent.

Run standalone:  python -m aiops.mcp_server        (stdio transport)

Guardrails (enforced here, server-side, so no client or LLM can bypass them):
  * mutating tools are DRY-RUN unless AIOPS_ALLOW_ACTIONS=1
  * every mutating call needs a non-empty `reason`
  * scale_service is capped at MAX_REPLICAS
  * every call is appended to an audit log (JSON lines)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from aiops.rag import Retriever
from aiops.simulator import SERVICES, THRESHOLDS, Infra

ROOT = Path(os.environ.get("AIOPS_HOME", Path.cwd()))   # runbooks/ and reports/ live here by default
MAX_REPLICAS = 10

INFRA = Infra(os.environ.get("AIOPS_SCENARIO") or None)
RETRIEVER = Retriever(os.environ.get("AIOPS_RUNBOOKS", ROOT / "runbooks"))
ALLOW = os.environ.get("AIOPS_ALLOW_ACTIONS") == "1"
AUDIT = Path(os.environ.get("AIOPS_AUDIT", ROOT / "reports" / "audit.jsonl"))

mcp = FastMCP("aiops-infra")


def _audit(tool: str, args: dict, outcome: str) -> None:
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "tool": tool, "args": args,
                            "outcome": outcome, "applied": ALLOW}) + "\n")


def _check_service(service: str) -> str | None:
    return None if service in SERVICES else f"unknown service '{service}'. valid: {SERVICES}"


# ----------------------------- read-only tools -----------------------------
@mcp.tool()
def list_services() -> str:
    """List all services with health status and any breached thresholds."""
    out = [{"service": s, "status": INFRA.status(s), "breaches": INFRA.breaches(s)} for s in SERVICES]
    return json.dumps(out)


@mcp.tool()
def get_metrics(service: str) -> str:
    """Current metrics for a service: cpu, mem, disk (%), error_rate (%), p95_ms, replicas, version."""
    if err := _check_service(service):
        return err
    return json.dumps({"service": service, **INFRA.state[service], "thresholds": THRESHOLDS})


@mcp.tool()
def get_logs(service: str, lines: int = 20) -> str:
    """Most recent log lines for a service."""
    if err := _check_service(service):
        return err
    return "\n".join(INFRA.log_buf[service][-max(1, min(lines, 100)):])


@mcp.tool()
def get_deployments(service: str) -> str:
    """Recent deployment history for a service; the stable release is marked."""
    if err := _check_service(service):
        return err
    sc = INFRA.scenario
    hist = sc.deployments if sc and sc.service == service and sc.deployments else [f"{INFRA.state[service]['version']} (stable)"]
    return json.dumps([{"release": h, "stable": "stable" in h} for h in hist])


@mcp.tool()
def search_runbooks(query: str, k: int = 3) -> str:
    """RAG: retrieve the most relevant runbooks for a symptom description. Returns title, recommended action, score and full content."""
    hits = RETRIEVER.search(query, k=max(1, min(k, 5)))
    docs = {d.id: d.body for d in RETRIEVER.docs}
    return json.dumps([{"id": h.id, "title": h.title, "action": h.action, "score": h.score, "content": docs[h.id]} for h in hits])


# ----------------------------- mutating tools ------------------------------
def _mutate(tool: str, service: str, reason: str, **kw) -> str:
    if err := _check_service(service):
        return err
    if not reason.strip():
        _audit(tool, {"service": service, **kw}, "rejected: reason required")
        return "REJECTED: a non-empty `reason` is required for any change."
    args = {"service": service, "reason": reason, **kw}
    if not ALLOW:
        _audit(tool, args, "dry-run")
        return f"DRY-RUN: would {tool}({service}, {kw}). Re-run with --apply to execute."
    ok, msg = INFRA.apply(tool, service, **kw)
    _audit(tool, args, "executed: " + ("resolved" if ok else "no effect"))
    return msg


@mcp.tool()
def restart_service(service: str, reason: str) -> str:
    """Rolling restart of a service. Requires a reason."""
    return _mutate("restart_service", service, reason)


@mcp.tool()
def rollback_deployment(service: str, to_version: str, reason: str) -> str:
    """Roll a service back to a previous stable version. Requires a reason."""
    return _mutate("rollback_deployment", service, reason, to_version=to_version)


@mcp.tool()
def scale_service(service: str, replicas: int, reason: str) -> str:
    """Scale a service to N replicas (max 10). Requires a reason."""
    if replicas > MAX_REPLICAS or replicas < 1:
        _audit("scale_service", {"service": service, "replicas": replicas}, "rejected: out of bounds")
        return f"REJECTED: replicas must be between 1 and {MAX_REPLICAS} (needs human approval above that)."
    return _mutate("scale_service", service, reason, replicas=replicas)


@mcp.tool()
def rotate_logs(service: str, reason: str) -> str:
    """Rotate and compress logs to free disk space. Requires a reason."""
    return _mutate("rotate_logs", service, reason)


if __name__ == "__main__":
    print("aiops-infra MCP server starting (stdio)", file=sys.stderr)
    mcp.run()
