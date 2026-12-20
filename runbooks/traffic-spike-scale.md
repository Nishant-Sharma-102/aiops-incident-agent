---
title: Traffic spike saturating CPU
symptoms: CPU saturation throttling traffic spike requests per second campaign capacity replicas fixed autoscaler latency high load
action: scale_service
---
## Diagnosis
CPU above 90% sustained, requests per second several times baseline, replica count fixed.

## Remediation
Scale the service out. Recommended: scale to 6 replicas for a campaign-sized spike (never above 10 without approval).
Longer term: enable the horizontal autoscaler.

## Verify
CPU under 70% per replica and p95 latency back to normal.
