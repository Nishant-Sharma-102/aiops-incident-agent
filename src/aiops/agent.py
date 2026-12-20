"""Agentic incident-response loop.

detect -> investigate (MCP tools) -> retrieve runbook (RAG) -> act (MCP) -> verify -> report

Two interchangeable "brains" drive the loop:
  * RuleBrain : deterministic, runbook-driven. Needs no API key (used in CI/tests/demo).
  * LLMBrain  : Claude decides which MCP tools to call (needs ANTHROPIC_API_KEY).
Both go through the same MCP client, the same server-side guardrails and the same
independent verification step.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from aiops.report import write_report
from aiops.simulator import SCENARIOS

SRC = Path(__file__).resolve().parents[1]
MIN_CONFIDENCE = 0.15   # below this retrieval score the agent escalates instead of acting

SYSTEM_PROMPT = """You are an SRE incident-response agent. Use the provided tools only.
Process: 1) find the unhealthy service, 2) read its metrics, logs and deployments,
3) call search_runbooks with the real symptoms, 4) follow the runbook's recommended action,
5) after acting, re-check metrics to verify recovery.
Rules: never act without runbook support; always pass a clear `reason`; if no runbook matches
or recovery fails, do NOT guess - escalate to the on-call engineer and say why.
Finish with a 2-3 sentence summary: root cause, action taken, result."""


@dataclass
class Incident:
    scenario: str
    mode: str
    applied: bool
    service: str = ""
    steps: list[dict] = field(default_factory=list)
    root_cause: str = ""
    action: str = ""
    resolved: bool = False
    escalated: bool = False
    summary: str = ""


class Toolbox:
    """Thin wrapper over the MCP session that records every call."""

    def __init__(self, session: ClientSession, incident: Incident, verbose: bool):
        self.s, self.inc, self.verbose = session, incident, verbose

    async def call(self, name: str, **args) -> str:
        res = await self.s.call_tool(name, args)
        text = "".join(c.text for c in res.content if getattr(c, "type", "") == "text")
        self.inc.steps.append({"tool": name, "args": args, "result": text})
        if self.verbose:
            short = text.replace("\n", " | ")
            print(f"  [mcp] {name}({', '.join(f'{k}={v}' for k, v in args.items())}) -> {short[:110]}{'...' if len(short) > 110 else ''}")
        return text


def _say(verbose: bool, msg: str) -> None:
    if verbose:
        print(msg)


async def _unhealthy(tb: Toolbox) -> list[dict]:
    services = json.loads(await tb.call("list_services"))
    return sorted((s for s in services if s["status"] != "healthy"), key=lambda s: -len(s["breaches"]))


# ------------------------------ rule brain ---------------------------------
async def rule_brain(tb: Toolbox, inc: Incident, verbose: bool) -> None:
    bad = await _unhealthy(tb)
    if not bad:
        inc.summary = "All services healthy; nothing to do."
        inc.resolved = True
        return
    svc = bad[0]["service"]
    inc.service = svc
    _say(verbose, f"[detect] {svc} is UNHEALTHY: {', '.join(bad[0]['breaches'])}")

    metrics = json.loads(await tb.call("get_metrics", service=svc))
    logs = await tb.call("get_logs", service=svc, lines=20)
    deployments = json.loads(await tb.call("get_deployments", service=svc))

    errors = " ".join(l for l in logs.splitlines() if l.startswith(("ERROR", "WARN")))
    query = f"{svc} {' '.join(bad[0]['breaches'])} {errors}"
    _say(verbose, "[rag] retrieving runbooks for the observed symptoms")
    hits = json.loads(await tb.call("search_runbooks", query=query, k=3))
    if not hits or hits[0]["score"] < MIN_CONFIDENCE:
        inc.escalated = True
        inc.summary = f"No confident runbook match for {svc}; escalated to on-call."
        return

    top = hits[0]
    inc.root_cause = top["title"]
    inc.action = top["action"]
    _say(verbose, f"[rag] best match: '{top['title']}' (score {top['score']}) -> action: {top['action']}")
    reason = f"runbook '{top['id']}': {top['title']}"

    if top["action"] == "restart_service":
        await tb.call("restart_service", service=svc, reason=reason)
    elif top["action"] == "rotate_logs":
        await tb.call("rotate_logs", service=svc, reason=reason)
    elif top["action"] == "rollback_deployment":
        stable = next((d["release"].split()[0] for d in deployments if d["stable"]), None)
        if not stable:
            inc.escalated = True
            inc.summary = f"Rollback needed for {svc} but no stable release found; escalated."
            return
        await tb.call("rollback_deployment", service=svc, to_version=stable, reason=reason)
    elif top["action"] == "scale_service":
        m = re.search(r"(\d+)\s+replicas", top["content"])
        n = int(m.group(1)) if m else metrics["replicas"] * 2
        await tb.call("scale_service", service=svc, replicas=n, reason=reason)
    else:
        inc.escalated = True
        inc.summary = f"Runbook action '{top['action']}' not supported; escalated."


# ------------------------------- llm brain ---------------------------------
async def llm_brain(tb: Toolbox, inc: Incident, verbose: bool, client=None) -> None:
    import anthropic  # imported lazily: not needed for the rule brain

    client = client or anthropic.Anthropic()
    model = os.environ.get("AIOPS_MODEL", "claude-sonnet-5-5")
    tools = [{"name": t.name, "description": t.description or "", "input_schema": t.inputSchema}
             for t in (await tb.s.list_tools()).tools]
    messages = [{"role": "user", "content": "An alert fired: service health degraded. Investigate and remediate."}]
    for _ in range(12):
        resp = client.messages.create(model=model, max_tokens=1500, system=SYSTEM_PROMPT,
                                      tools=tools, messages=messages)
        messages.append({"role": "assistant", "content": resp.content})
        uses = [b for b in resp.content if b.type == "tool_use"]
        if not uses:
            inc.summary = "".join(b.text for b in resp.content if b.type == "text").strip()
            return
        results = []
        for u in uses:
            out = await tb.call(u.name, **u.input)
            results.append({"type": "tool_result", "tool_use_id": u.id, "content": out})
        messages.append({"role": "user", "content": results})
    inc.escalated = True
    inc.summary = "Agent hit the step limit without finishing; escalated."


# ------------------------------ orchestration ------------------------------
async def run_incident(scenario: str, apply: bool, use_llm: bool, verbose: bool = True, client=None) -> Incident:
    inc = Incident(scenario, "llm" if use_llm else "rules", apply)
    env = {**os.environ, "AIOPS_SCENARIO": scenario, "PYTHONPATH": str(SRC),
           "AIOPS_ALLOW_ACTIONS": "1" if apply else "0"}
    params = StdioServerParameters(command=sys.executable, args=["-m", "aiops.mcp_server"], env=env)
    _say(verbose, f"\n=== Incident: {scenario} | brain={inc.mode} | mode={'APPLY' if apply else 'DRY-RUN'} ===")
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as session:
            await session.initialize()
            tb = Toolbox(session, inc, verbose)
            await (llm_brain(tb, inc, verbose, client) if use_llm else rule_brain(tb, inc, verbose))

            # independent verification: never trust the brain's own claim of success
            if inc.action or inc.steps and any(s["tool"] in ("restart_service", "rotate_logs", "scale_service", "rollback_deployment") for s in inc.steps):
                still_bad = await _unhealthy(tb)
                inc.resolved = not still_bad
                if not inc.service:
                    mut = next((s for s in inc.steps if "service" in s["args"] and s["tool"].startswith(("restart", "rotate", "scale", "rollback"))), None)
                    inc.service = mut["args"]["service"] if mut else ""
                if not inc.action and inc.steps:
                    inc.action = next((s["tool"] for s in inc.steps if s["tool"].startswith(("restart", "rotate", "scale", "rollback"))), "")
            if not inc.resolved and not inc.escalated and apply:
                inc.escalated = True
            if not inc.summary and inc.action:
                outcome = "service recovered" if inc.resolved else ("no change applied (dry-run)" if not apply else "recovery not confirmed")
                inc.summary = f"{inc.root_cause or 'Incident'} on {inc.service}. Runbook action: {inc.action}. Result: {outcome}."
            if not apply and inc.action:
                inc.summary = (inc.summary or "") + " (dry-run: no changes were applied)"

    verdict = "RESOLVED" if inc.resolved else ("ESCALATED to on-call" if inc.escalated else "NOT APPLIED (dry-run)")
    _say(verbose, f"[verify] {verdict}")
    path = write_report(inc)
    _say(verbose, f"[report] {path}")
    return inc


def main() -> None:
    p = argparse.ArgumentParser(description="AIOps incident-response agent (MCP + RAG + agentic loop)")
    p.add_argument("--scenario", default="memory_leak", help=f"one of {list(SCENARIOS)} or 'all'")
    p.add_argument("--apply", action="store_true", help="execute remediation (default: dry-run)")
    p.add_argument("--llm", action="store_true", help="use Claude as the decision brain (needs ANTHROPIC_API_KEY)")
    p.add_argument("--quiet", action="store_true")
    a = p.parse_args()
    if a.llm and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set. Run without --llm to use the deterministic runbook brain.")
    names = list(SCENARIOS) if a.scenario == "all" else [a.scenario]
    for n in names:
        if n not in SCENARIOS:
            sys.exit(f"unknown scenario '{n}'. choose from {list(SCENARIOS)}")
    results = [asyncio.run(run_incident(n, a.apply, a.llm, not a.quiet)) for n in names]
    if len(results) > 1:
        print("\nSummary:")
        for r in results:
            print(f"  {r.scenario:20s} {r.service:18s} {r.action or '-':22s} {'RESOLVED' if r.resolved else 'not resolved'}")


if __name__ == "__main__":
    main()
