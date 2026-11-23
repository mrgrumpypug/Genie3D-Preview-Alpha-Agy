---
name: genie-ram-policy
description: Enforce the user's no-arbitrary-host-RAM-guards requirement when changing Genie3D resource admission, memory handling, scheduling, surface or model processing. Preserve actual allocation-error handling and documented reservations for known workloads.
---

Read [RAM_POLICY.md](../../agent/RAM_POLICY.md) before introducing or retaining a memory-based admission, wait, abort or quality policy. It is the current user requirement and supersedes historical reserves in older plans and tests.

Trace metrics to actual behavior. Passive telemetry and efficient ownership/streaming are allowed; guessed free-RAM/commit floors are not. A reservation needs a named known workload, justified amount, reason, lifetime and release point. Record conflicting current source in the task/audit and change it only within authorized scope. Do not weaken data/geometry integrity or GPU-specific constraints under this host-RAM instruction.
