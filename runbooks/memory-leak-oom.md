---
title: JVM OutOfMemoryError and OOMKilled containers
symptoms: memory heap exhaustion OutOfMemoryError OOMKilled exit code 137 garbage collection GC overhead high memory latency growing request queue
action: restart_service
---
## Diagnosis
Heap above 90%, `OutOfMemoryError` or `OOMKilled (137)` in logs, latency growing with uptime.

## Remediation
1. Restart the service to reclaim memory (rolling restart, one replica at a time).
2. Open a ticket to profile the heap; a restart is mitigation, not a fix.

## Verify
Memory below 70% and p95 latency back under 300 ms within 2 minutes.
