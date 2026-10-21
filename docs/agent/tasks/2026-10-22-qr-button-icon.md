# 2026-10-22-qr-button-icon — iOS-style QR symbol

- Status: active
- Updated: 2026-10-22
- Owner: Codex
- Goal and acceptance checks: Replace the Send from phone button glyph with a clear iOS-inspired QR symbol; frontend build and existing Genie Link checks pass.
- Authorized scope and exclusions: Inline SVG only; retain button behavior and pairing QR data.
- Files owned / potentially shared: genie3d-app/src/components/GenieLinkPanel.tsx; this task; append-only shared updates and changelog; source fingerprint metadata.
- Starting baseline: main; existing unrelated frontend/backend/docs edits preserved. GenieLinkPanel.tsx initially clean. No narrower AGENTS.md found in frontend.

## Checkpoints

- Read mandatory safety, shared handoff/latest updates, state/index, operations and workflow skill. Overview packet failed its size limit (92695 > 24000); relevant documents read directly.
- Current icon is a 16px outline with tiny fragments. Use 18px rounded finder squares with filled centers and a simpler lower-right pattern.

## Validation

- Pending build, existing Genie Link tests, context check and diff review.

## Recovery / next action

- Apply SVG-only change and verify. No app launch or owned process.

## Completion
- Status: complete. Inline decorative SVG updated only; aria-hidden and existing button accessible label retained.
- PASS: npm run build (existing bundle/externalization warnings); node --test genie3d-app/tests/genie-link.test.mjs (6/6); git diff --check.
- python scripts/agent_context.py check reports GenieLinkPanel plus concurrent DropZone/backend/batch source drift and stale index. Baseline not refreshed over concurrent work.
- Native visual acceptance not run. No active process. Next user visual review; scoped source/task Guardian checkpoint.
