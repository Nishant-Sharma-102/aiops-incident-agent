---
title: Database connection pool exhaustion (pgbouncer)
symptoms: connection slots reserved pool exhausted cl_waiting maxwait could not obtain connection timeout database queries queueing pgbouncer
action: restart_service
---
## Diagnosis
`remaining connection slots are reserved` or `cl_waiting` climbing means clients are blocked waiting for a connection.

## Remediation
Restart pgbouncer to drop leaked/stuck server connections, then watch upstream latency.
Longer term: tune `default_pool_size` and add connection timeouts to the client.

## Verify
`cl_waiting` returns to 0 and upstream p95 latency recovers.
