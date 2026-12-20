import asyncio
import json
from types import SimpleNamespace as NS

import pytest

import aiops.report as report
from aiops.agent import run_incident
from aiops.rag import Retriever
from aiops.simulator import SCENARIOS, Infra
from pathlib import Path

RUNBOOKS = Path(__file__).resolve().parents[1] / "runbooks"


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "REPORT_DIR", tmp_path / "reports")
    monkeypatch.setenv("AIOPS_AUDIT", str(tmp_path / "audit.jsonl"))
    return tmp_path


def run(*a, **k):
    return asyncio.run(run_incident(*a, verbose=False, **k))


# ---------------------------- RAG ----------------------------
@pytest.mark.parametrize("name", list(SCENARIOS))
def test_rag_retrieves_correct_runbook(name):
    sc = SCENARIOS[name]
    query = f"{sc.service} " + " ".join(sc.logs)
    top = Retriever(RUNBOOKS).search(query, k=1)[0]
    assert top.action == sc.fix_action


def test_rag_returns_nothing_for_gibberish():
    assert Retriever(RUNBOOKS).search("zzzz qqqq xxxx") == []


# ------------------------ end-to-end agent -------------------
@pytest.mark.parametrize("name", list(SCENARIOS))
def test_agent_resolves_every_scenario(name):
    inc = run(name, apply=True, use_llm=False)
    assert inc.resolved and not inc.escalated
    assert inc.action == SCENARIOS[name].fix_action


def test_dry_run_changes_nothing():
    inc = run("memory_leak", apply=False, use_llm=False)
    assert not inc.resolved
    assert any("DRY-RUN" in s["result"] for s in inc.steps if s["tool"] == "restart_service")


def test_report_and_audit_written(isolate):
    run("disk_full", apply=True, use_llm=False)
    assert list((isolate / "reports").glob("incident_disk_full_*.md"))
    rec = json.loads((isolate / "audit.jsonl").read_text().splitlines()[-1])
    assert rec["tool"] == "rotate_logs" and rec["applied"] is True


# --------------------------- guardrails ----------------------
def test_server_guardrails(monkeypatch, isolate):
    monkeypatch.setenv("AIOPS_ALLOW_ACTIONS", "1")
    monkeypatch.setenv("AIOPS_SCENARIO", "traffic_spike")
    import importlib
    import aiops.mcp_server as srv
    srv = importlib.reload(srv)
    assert "REJECTED" in srv.scale_service("orders-api", 50, "because")
    assert "REJECTED" in srv.restart_service("orders-api", "  ")
    assert "unknown service" in srv.restart_service("nope", "x")


def test_wrong_fix_does_not_resolve():
    infra = Infra("memory_leak")
    ok, _ = infra.apply("rotate_logs", "checkout-service")
    assert not ok and infra.status("checkout-service") == "UNHEALTHY"


# ------------------------ LLM brain (fake client) -------------
class FakeClient:
    """Scripted stand-in for anthropic.Anthropic: calls one tool, then summarises."""

    def __init__(self):
        self.turn = 0
        self.messages = self

    def create(self, **kw):
        self.turn += 1
        if self.turn == 1:
            return NS(content=[NS(type="tool_use", id="t1", name="restart_service",
                                  input={"service": "checkout-service", "reason": "OOM per runbook"})])
        return NS(content=[NS(type="text", text="Root cause: heap exhaustion. Restarted checkout-service.")])


def test_llm_brain_loop_with_independent_verification():
    inc = run("memory_leak", apply=True, use_llm=True, client=FakeClient())
    assert inc.mode == "llm" and inc.resolved
    assert "heap exhaustion" in inc.summary
