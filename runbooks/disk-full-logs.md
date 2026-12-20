---
title: Disk full caused by unrotated logs
symptoms: disk full No space left on device Errno 28 volume 98 percent log file huge no rotation write failed
action: rotate_logs
---
## Diagnosis
`No space left on device` and a log directory that has grown to several GB with no rotation.

## Remediation
Rotate and compress logs on the affected service to free space. Never delete application data volumes.
Longer term: configure logrotate (size/age limits) and a disk usage alert at 80%.

## Verify
Disk usage below 70% and writes succeed again.
