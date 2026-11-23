# 2026-10-26-phone-pairing-label — Distinguish pairing from connection

- Status: complete
- Updated: 2026-10-26
- Owner: Codex (phone button task)
- Goal and acceptance checks: Remembered pairing must not display Phone connected or a green online indicator; preserve the existing phone action and heartbeat behavior. Frontend build and context check.
- Authorized scope and exclusions: Desktop phone entry button copy, styling and tooltip only; no transport, native Companion, model or process changes.
- Files owned / potentially shared: genie3d-app/src/components/GenieLinkPanel.tsx; this task. Append-only shared notes/changelog; small maintained pairing-doc addition.
- Starting baseline: main; GenieLinkPanel.tsx already modified before this task, alongside extensive unrelated work. Inspected existing changes; preserve them. Latest shared notes concern completed compact Companion composer builds, with no active edit of this button recorded.

## Checkpoints

- Follow-up: user requests green Phone online for an active phone. Wire button to existing Companion runtime connected state as well as the local-link heartbeat, preserving neutral remembered pairing. PeerDesktop already tracks authenticated commands with a 20-second freshness window checked every 10 seconds; no new transport behavior required. Scope includes consuming that existing runtime status.

- Read mandatory rules, shared handoff/latest updates, state, index, Genie task skill and relevant pairing source/docs. No narrower AGENTS.md under genie3d-app found.
- Confirmed isConnected combines recent legacy heartbeat with remembered pairing. Replace combined status with separate copy; green styling/dot only follow phoneConnected. Remembered pairing uses neutral Phone paired and explanatory tooltip.
- Overview packet command failed its 24,000-character ceiling (107,864 characters); retrieved relevant docs directly instead.

## Validation

- `npm run build` from genie3d-app: PASS (TypeScript and Vite; existing module-externalization/chunk-size warnings).
- `python scripts/agent_context.py check`: FAIL for broad source-fingerprint drift and stale generated source index, already reported by prior task. Includes this changed component. Did not refresh unrelated baselines.
- Reviewed diff: preserved earlier pairing hook/pending-request effect and mode-tab edits. No new tests for this bounded presentation change; native visual acceptance not run.

## Recovery / next action

- Delivered button edit and pairing docs/changelog. No app/backend restart or Git mutation performed. Logical commit recommended after the owner reviews the shared file's pre-existing changes; avoid staging unrelated edits.

## Handoff / completion

- Final follow-up supersedes the first implementation: remembered pairing alone shows neutral Phone paired, no green dot, and tooltip/accessibility explanation. Existing Companion runtime connected state OR recent local-link heartbeat now displays green Phone online. PeerDesktop expires presence after 20 seconds of inactivity checked every 10 seconds. No transport changes.
- Follow-up validation: npm run build PASS; node --test tests/peer-connectivity.test.mjs PASS (5 tests). Context check still FAIL for broad fingerprint drift/stale generated index. Native visual and physical-phone transition acceptance unrun. Next: inspect online-to-paired transition during normal desktop use. No pending owned processes or restarts.
