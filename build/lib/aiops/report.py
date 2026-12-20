"""Post-incident report writer (blameless-postmortem style)."""
from __future__ import annotations

import os
import time
from pathlib import Path

# Where postmortems are written. Override with AIOPS_REPORTS (the Docker image sets it to /app/reports).
REPORT_DIR = Path(os.environ.get("AIOPS_REPORTS", Path.cwd() / "reports"))


def write_report(inc) -> Path:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    path = REPORT_DIR / f"incident_{inc.scenario}_{stamp}.md"
    status = "RESOLVED" if inc.resolved else ("ESCALATED" if inc.escalated else "DRY-RUN (no change applied)")
    lines = [
        f"# Incident report: {inc.scenario}", "",
        f"- **Service:** {inc.service or 'n/a'}",
        f"- **Status:** {status}",
        f"- **Decision brain:** {inc.mode}",
        f"- **Root cause (runbook match):** {inc.root_cause or 'n/a'}",
        f"- **Action:** {inc.action or 'none'}", "",
        "## Summary", inc.summary or "n/a", "",
        "## Timeline (every MCP tool call)", "",
    ]
    for i, s in enumerate(inc.steps, 1):
        args = ", ".join(f"{k}={v}" for k, v in s["args"].items())
        res = s["result"].replace("\n", " ")[:160]
        lines.append(f"{i}. `{s['tool']}({args})` -> {res}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
