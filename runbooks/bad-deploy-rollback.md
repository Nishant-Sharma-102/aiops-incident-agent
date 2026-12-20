---
title: Elevated 5xx errors right after a deployment
symptoms: error rate 5xx spike after deploy rollout new version regression NullPointerException exception since release
action: rollback_deployment
---
## Diagnosis
Error rate jumped within minutes of a rollout and logs show a code-level exception tied to the new version.

## Remediation
Roll back to the previous stable version immediately. Do not debug in production.
Find the stable version in the deployment history (the one marked stable).

## Verify
Error rate under 1% and the running version equals the rollback target.
