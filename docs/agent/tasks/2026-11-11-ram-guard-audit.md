# RAM guard audit — user-directed pause of Surface v3 Stage 1

- Status: complete for audit and policy persistence; runtime removal not performed
- Updated: 2026-11-11, Europe/Prague
- Owner: Codex /root
- Goal: inspect RAM-based admission, wait, abort and policy checks in active application source and distinguish telemetry/VRAM/cardinality checks. User explicitly says RAM guards are unwanted and takes priority over older guard-preservation instructions.
- Scope: read active Python/React/Tauri/runtime-launch source and relevant tests; new audit document and task; user subsequently explicitly requested persistent global/project/architecture/skill memory of the preference. Global and project instruction/skill/rule/architecture updates authorized. Do not silently change runtime memory behavior or resume Stage 1.
- Owned: this task and docs/agent/RAM_GUARD_AUDIT_2026-11-11.md. Preserve all current dirty work and pending Stage 1 source.
- Baseline: main; extensive dirty/untracked source. MANDATORY/current/shared rules read in the ongoing turn. Stage 1 explicitly paused; 15 new unit tests and 53 old tests already completed, no owned process remains.

## Checkpoints

- Initial narrow search confirms checks beyond surfaces: preflight/hardware arbiter, generation admission, isolated worker pressure, CADFit, Fusion assembly/geometry and materials. Need inspect branches/call sites and defaults before counting effective blocks.
- Audit document completed: current direct checks, dependent queue/UI/callback behavior, actual commit-failure distinction, optional/experimental Fusion paths, diagnostic floors and old test expectations. Static source findings only; no app/model/guard-triggering pipeline launched.
- Persisted global ~/.codex/AGENTS.md; canonical user skill ~/.codex/skills/no-arbitrary-ram-guards with discovery junction ~/.agents/skills/no-arbitrary-ram-guards (same files, no divergent copies). Both user and project skill validators PASS. Updated global instructions were injected into this ongoing chat, verifying the rule is discoverable here.
- Project persistence: RAM_POLICY.md, D009, AGENTS.md, MANDATORY.md, ARCHITECTURE.md, genie-task + RAM workflow skills, alwaysApply .cursor/rules/ram-policy.mdc; current-state/index/changelog and supersession notes in surface/material/batch/operations docs. Older historical evidence retained. No runtime behavior edits after Stage 1 pause.

## Validation

Both skill quick validators PASS. New audit/policy/task/global instruction/skill local-link and whitespace checks PASS; discovery junction content equals canonical skill bytes. Context check final exits 1 for 220 source fingerprint differences and stale generated index (includes the 2 Stage1 source/test additions); no broad refresh. Initial new AGENTS.md size warning corrected by shortening only the new pointer; 3902 characters, final audit has no entry-size/link warning. Reports: output/verification/ram-policy-audit-20261111-a/context-check-final.txt.

No runtime behavior tests claimed by this audit. Do not equate code presence with proof that every branch is currently enabled. Stage 1's 15 new/53 old test receipts predate the audit and are not proof guard removal happened.

## Next action

Audit and persistence complete. Next code task, when requested: reconcile identified violations under RAM_POLICY.md, beginning with the new Stage1 service and integrated surface/material/preflight/batch paths; distinguish telemetry/actual OOM/known-workload reservations/GPU constraints. Stage1 remains explicitly paused; no app/model/worker process owned. Named Guardian checkpoint follows without changing HEAD/shared index; global preferences also backed up locally.

## Checkpoint receipt

Guardian checkpoint `11d9b47d8e90d1eab74eae57f55ea5989a65d38a` at `refs/autosave/ram-policy-20261111` captures named policy/audit/docs and paused Stage1 files. Shared HEAD/index hashes verified unchanged. This post-checkpoint receipt remains in the working task/log. Global instruction/skill backups are under the audit output directory; those user-home files are outside repository Git. No runtime guard-removal claim and no owned process pending.
