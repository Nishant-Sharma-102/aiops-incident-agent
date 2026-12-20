"""A small, deterministic simulation of a production microservice stack.

It exists so the agent can be developed, tested and demoed safely: no real
infrastructure is touched. Each scenario injects one realistic fault into one
service; only the *correct* remediation clears it.
"""
from __future__ import annotations

from dataclasses import dataclass, field

HEALTHY = {"cpu": 32.0, "mem": 55.0, "disk": 48.0, "error_rate": 0.2, "p95_ms": 120.0}

THRESHOLDS = {"cpu": 85.0, "mem": 90.0, "disk": 90.0, "error_rate": 5.0, "p95_ms": 800.0}

SERVICES = ["checkout-service", "payment-service", "orders-api", "pgbouncer"]


@dataclass
class Scenario:
    name: str
    service: str
    description: str
    metrics: dict
    logs: list[str]
    fix_action: str            # remediation tool that actually resolves it
    fix_arg: dict = field(default_factory=dict)
    deployments: list[str] = field(default_factory=list)


SCENARIOS: dict[str, Scenario] = {
    "memory_leak": Scenario(
        "memory_leak", "checkout-service", "JVM heap exhaustion after hours of uptime",
        {"mem": 97.0, "cpu": 78.0, "p95_ms": 2400.0, "error_rate": 9.5},
        [
            "WARN  GC overhead limit approaching: heap 96% used",
            "ERROR java.lang.OutOfMemoryError: Java heap space",
            "ERROR container checkout-service-7d9f OOMKilled (exit code 137)",
            "WARN  request queue depth 412 and growing",
        ],
        "restart_service",
    ),
    "bad_deploy": Scenario(
        "bad_deploy", "payment-service", "Regression introduced by the latest release",
        {"error_rate": 38.0, "p95_ms": 1500.0},
        [
            "INFO  deployed version v2.4.1 (rollout complete 6 minutes ago)",
            "ERROR NullPointerException in PaymentMapper.toLedgerEntry(PaymentMapper.java:88)",
            "ERROR 5xx responses at 38% since v2.4.1 rollout",
            "INFO  previous stable version: v2.4.0",
        ],
        "rollback_deployment", {"to_version": "v2.4.0"},
        ["v2.4.1 (6 min ago)", "v2.4.0 (3 days ago, stable)", "v2.3.9 (9 days ago)"],
    ),
    "db_pool_exhaustion": Scenario(
        "db_pool_exhaustion", "pgbouncer", "Connection pool saturated, upstream queries queueing",
        {"cpu": 40.0, "p95_ms": 3100.0, "error_rate": 14.0},
        [
            "ERROR FATAL: remaining connection slots are reserved for non-replication superuser connections",
            "WARN  pool 'orders' cl_waiting=287 maxwait=31s",
            "ERROR orders-api: could not obtain connection from pool within 30s",
        ],
        "restart_service",
    ),
    "disk_full": Scenario(
        "disk_full", "orders-api", "Unrotated logs filled the volume",
        {"disk": 98.0, "error_rate": 7.0, "p95_ms": 950.0},
        [
            "ERROR OSError: [Errno 28] No space left on device: '/var/log/orders-api/app.log'",
            "WARN  /var/log/orders-api is 4.1 GB with no rotation policy applied",
            "ERROR failed to write audit record, request rejected",
        ],
        "rotate_logs",
    ),
    "traffic_spike": Scenario(
        "traffic_spike", "orders-api", "Marketing campaign traffic exceeds capacity",
        {"cpu": 96.0, "p95_ms": 2100.0, "error_rate": 6.5},
        [
            "WARN  CPU throttling: 96% sustained for 9 minutes",
            "INFO  requests per second 4.8x baseline (campaign 'winter-sale' started)",
            "WARN  autoscaler disabled for this service; replicas fixed at 2",
        ],
        "scale_service", {"replicas": 6},
    ),
}


class Infra:
    """Mutable infrastructure state for one simulated incident."""

    def __init__(self, scenario: str | None = None):
        self.state = {s: {**HEALTHY, "replicas": 2, "version": "v2.4.0" if s == "payment-service" else "v1.9.2",
                          "restarts": 0} for s in SERVICES}
        self.scenario = SCENARIOS[scenario] if scenario else None
        self.log_buf = {s: [f"INFO  {s} healthy, serving traffic"] for s in SERVICES}
        if self.scenario:
            sc = self.scenario
            self.state[sc.service].update(sc.metrics)
            if sc.name == "bad_deploy":
                self.state[sc.service]["version"] = "v2.4.1"
            if sc.name == "traffic_spike":
                self.state[sc.service]["replicas"] = 2
            self.log_buf[sc.service] = list(sc.logs)
        self.resolved = self.scenario is None

    # ---- read side -------------------------------------------------
    def breaches(self, service: str) -> list[str]:
        m = self.state[service]
        return [f"{k}={m[k]}{'%' if k != 'p95_ms' else 'ms'} (limit {lim})"
                for k, lim in THRESHOLDS.items() if m[k] >= lim]

    def status(self, service: str) -> str:
        return "UNHEALTHY" if self.breaches(service) else "healthy"

    # ---- write side ------------------------------------------------
    def apply(self, action: str, service: str, **kw) -> tuple[bool, str]:
        """Apply a remediation. Returns (resolved_fault, message)."""
        sc = self.scenario
        if action in ("restart_service", "rotate_logs", "rollback_deployment", "scale_service"):
            if action == "restart_service":
                self.state[service]["restarts"] += 1
            if action == "scale_service":
                self.state[service]["replicas"] = kw.get("replicas", 2)
        correct = bool(sc and not self.resolved and service == sc.service and action == sc.fix_action
                       and all(kw.get(k) == v for k, v in sc.fix_arg.items() if k != "replicas")
                       and (action != "scale_service" or kw.get("replicas", 0) >= sc.fix_arg["replicas"] - 2))
        if correct:
            self.state[service].update(HEALTHY)
            if action == "rollback_deployment":
                self.state[service]["version"] = kw["to_version"]
            self.log_buf[service].append(f"INFO  {action} completed, service recovering")
            self.resolved = True
            return True, f"{action} on {service} succeeded; metrics recovering"
        self.log_buf[service].append(f"INFO  {action} executed (no change in symptoms)")
        return False, f"{action} on {service} executed, but symptoms persist"
