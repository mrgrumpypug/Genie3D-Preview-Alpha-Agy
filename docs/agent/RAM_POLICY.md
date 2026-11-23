# Host-RAM policy — explicit user requirement

Accepted: 11 November 2026. Applies to Genie3D and to new applications created for Filip.

**Default: no arbitrary RAM guard.** A low available-physical-memory value, high RAM usage percentage, estimated model footprint or guessed commit-headroom threshold must not block admission, keep a queue waiting, abort a running job, disable a feature, or reduce requested resolution/quality. The OS manages virtual memory and paging; an actual allocation failure is handled as an actual failure.

The sole reservation exception is a specific workload we deliberately know needs RAM reserved. Record the workload/owner, justified amount, design reason, lifetime and release condition. The reservation must follow an explicit user requirement or a concrete agreed application scheduling need. Generic OS headroom and inherited constants such as 2 GiB, 3 GiB or 768 MiB do not qualify.

Keep:

- Passive RAM/RSS/commit telemetry, without predicting a quality failure from an arbitrary floor.
- Correct model/array ownership, explicit unload, disk buffering, streaming and bounded temporary work.
- Cancellation, atomic writes, source preservation and handling of real MemoryError, native allocator failure or OS allocation errors.
- Separately justified GPU VRAM constraints, explicit workload concurrency choices and independent input/index/API/algorithm correctness limits. These are not authorization to disguise a host-RAM cutoff as a different limit.

Do not:

- Add or restore a free-RAM/commit-floor check because an old implementation, test, plan or handoff says to preserve it.
- Ask the user to close unrelated apps merely to satisfy a guessed RAM threshold.
- Call a predicted RAM rejection an actual OOM or geometry/quality failure.
- Treat Windows paging or high RAM utilization alone as proof a job must stop.

This policy supersedes earlier guard-preservation instructions in Surface v1/v2/v3 plans, material/batch/Fusion notes, historical task records and operational descriptions. Those records may still describe existing code and historical tests; they are not permission to retain the policy indefinitely. **Documentation adoption does not itself remove the existing runtime checks.**

[Historical source audit](RAM_GUARD_AUDIT_2026-11-11.md), [completed runtime fixes and validation](RAM_RUNTIME_FIX_2026-11-11.md), [decision D009](DECISIONS.md), [workflow](../skills/ram-policy/SKILL.md). The audited app-owned checks have now been removed in source and the development backend refreshed; packaged updates and high-memory workload qualification remain separate.
