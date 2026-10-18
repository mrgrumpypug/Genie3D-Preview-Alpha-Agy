# TASK_ID — Short objective

- Status: planned / active / blocked / complete
- Updated: UTC timestamp
- Owner: agent or human identifier
- Goal and acceptance checks:
- Authorized scope and exclusions:
- Files owned / potentially shared:
- Starting baseline: commit if available; otherwise source fingerprints and known pre-existing edits

## Checkpoints

Record completed actions and evidence after meaningful steps; save before long-running operations. Include exact commands/results, unresolved assumptions, and links to changed files. Never store secrets or raw private logs.

## Validation

Distinguish passed, failed, and not run. Include reason for omissions.

## Recovery / next action

Specify the very next operation, pending processes/job IDs when known, and what must be inspected before retrying. After a crash verify current files and process ownership; do not assume an operation failed or succeeded from an incomplete note.

## Handoff / completion

Summarize outcome, remaining risks, relevant decision IDs, and required documentation updates. A replacement agent records takeover here after checking the previous owner is inactive.
