# 2026-10-17-phone-eyebrow — Remove phone popup eyebrow

- Status: complete
- Updated: 2026-10-17
- Owner: Codex
- Goal and acceptance checks: remove GENIE3D LINK eyebrow from phone pairing popup and collapse its heading spacing; production build and context check pass.
- Authorized scope and exclusions: GenieLinkPanel popup presentation and explicitly requested QR refresh behavior; no recovery changes.
- Files owned / potentially shared: `genie3d-app/src/components/GenieLinkPanel.tsx`, this task; shared changelog/update log and context fingerprint.
- Starting baseline: branch codex/independent-recovery-20261017, GenieLinkPanel clean; existing recovery/landing edits preserved. Previously read mandatory/shared/workflow docs still apply; latest updates/status inspected.

## Checkpoints

- Follow-up authorized: center title/description above QR. Replace asymmetric right padding with centered text while preserving24px top padding and corner close. Next build/context checks.
- Follow-up authorized: lower title/instruction block by one line using24px top padding on header. Close remains absolutely positioned in corner. Next build and context/diff checks.
- Source audit found native `genie_link_start` returns an existing unexpired session. QR refresh therefore explicitly awaits `genie_link_stop`, clears old session, then starts fresh; ordinary open/start retains existing behavior. No Rust changes required. Prior first-pass build/tests passed before this correction; rerun final build and validate reset ordering.
- Follow-up authorized: position close at top/right8px relative to card; reserve heading space; make QR a semantic button invoking existing start/reset handler with accessible label/tooltip. Scope includes QR reset interaction; no native/backend changes. Next build, existing phone tests, diff/context checks.
- Follow-up authorized: remove header reload control and replace boxed close with a standalone large cross. Keep expired-state pairing controls. Scope extends to header controls only; next edit/build/check.
- Source verified: eyebrow directly precedes h2 with 7px top margin. Remove eyebrow and reset heading top margin to zero.

## Validation

- Center-heading follow-up PASS: `npm run build` (existing warnings), context refresh/check259 and diff check. Title/description centered over QR; native visual acceptance not run.
- Title-spacing follow-up PASS: `npm run build` (existing dependency/chunk warnings), `git diff --check`, and context refresh/check259. Header has24px top padding; close corner offsets unchanged. Native visual check not run.
- Corner/QR follow-up PASS: final `npm run build`; five existing `node --test --test-isolation=none tests/genie-link.test.mjs` checks; ad-hoc Node execution of actual extracted start callback with stubbed Tauri/state verifies normal start, awaited stop-before-start on refresh, and no new start on stop failure. Native interactive pairing/visual check not run.
- Header-controls follow-up PASS: `npm run build` (existing warnings), `git diff --check`, and context refresh/check (259). Reviewed header source: single accessible close cross, no header reload. Native visual check not run.
- PASS: `npm run build` (TypeScript/Vite; existing dependency/chunk-size warnings), `git diff --check`, and `python scripts/agent_context.py check` (259 fingerprints) after documentation review/refresh. Source search confirms eyebrow absent. Native visual check not run.

## Recovery / next action

- Complete; ready for logical Git Guardian checkpoint of owned paths. No app restart or pending processes.
