# 2026-11-16-omnibox-batch-icon — Reference egg-carton icon

- Status: complete (reference structure restored; user visual acceptance pending)
- Updated: 2026-11-16
- Owner: Codex
- Goal and acceptance checks: recreate the supplied open six-egg carton as a vector, with approximately 10% thicker outlines; replace the omnibox batch boxes icon in both menu and selected pill; frontend build passes.
- Authorized scope and exclusions: batch ConnectionIcon geometry only, plus required task/changelog/handoff notes. No behavior, other icons, backend, app restart or model changes.
- Files owned / potentially shared: `genie3d-app/src/components/ConnectionIcon.tsx`; this task; append-only shared documentation updates.
- Starting baseline: main, extensively dirty workspace including ConnectionIcon.tsx; existing variants and unrelated edits will be retained. No narrower AGENTS.md found under the app/docs/scripts.

## Checkpoints

- Second user review rejects the three-egg simplification as unrecognizable. Restore the reference six-egg geometry, open lid and scalloped tray; tune stroke optically at actual menu size. Retain inherited foreground color. Prior style metrics/build passes are technical evidence only and do not imply user visual acceptance.
- Restored all reference paths: six eggs in two staggered rows, raised lid with inset lip, tray rim and scalloped underside. Main strokes increased to 26 reference units (initial rejected thin version: 11), with the narrow inset lip at 14 to preserve separation. Shared currentColor and dimensions retained; geometrically identical normalized stroke weights are unsuitable for this denser drawing. Actual-component render at menu/pill sizes inspected: `restored-review.png`; computed shared foreground color/dimensions pass in `restored-metrics.json`. User visual acceptance remains pending.

- Follow-up: user screenshot rejects the thin, dim, over-detailed rendering. The original used only 0.32 CSS-pixel strokes at 18px versus 1.24px on neighboring icons. Corrected to the same 32-unit viewBox, 2.2-unit currentColor stroke, and a simplified open-carton silhouette with three visible eggs that reads at menu size. User request supersedes literal 10% reference tracing.
- Style correction PASS: `npm run build --prefix genie3d-app`; actual React ConnectionIcon SSR with existing menu icon CSS rendered side by side. Browser measurements confirm identical viewBox, stroke width, computed stroke color and displayed 20x20 menu dimensions for batch/images/cutter. Selected-pill 18px render inspected too. Evidence: `style-review.png` and `style-metrics.json` in the same verification directory. Prior preview and prior acceptance claims above describe the rejected version.

- Read mandatory safety rules, shared handoff/latest updates, state, index, batch contract and Genie task skill. Both omnibox menu and selected pill use ConnectionIcon variant=batch.
- Overview packet command fails its existing 24,000-character limit (155,196 characters); relevant docs read directly. No broad generated-baseline refresh planned in this shared dirty workspace.

## Validation

- PASS: `npm run build --prefix genie3d-app` (TypeScript and Vite; existing dependency/chunk warnings only).
- PASS: isolated headless SVG preview inspected enlarged and at 18px, in neutral menu and blue selected-pill colors. Open lid, six eggs and scalloped base match the reference. Output: `output/verification/omnibox-batch-icon-20261116/preview.png` and `batch.svg`. Initial browser spawn was sandbox-blocked; approved escalation rendered successfully.
- `python scripts/agent_context.py check`: exit 1, source fingerprint drift and stale generated index in the pre-existing shared dirty workspace. ConnectionIcon.tsx already drifted before this edit. No broad refresh; no unrelated baseline changes.
- Native desktop interaction/restart not run; batch behavior unchanged. No new regression tests for this geometry-only edit.

## Recovery / next action

- Completed source replacement and verification. Git Guardian checkpoint receipt: `output/verification/omnibox-batch-icon-20261116/checkpoint.json`. Next: user visual review in their normal app session; no task-owned running workers.

## Handoff / completion

- Final icon restores the full reference structure, with optically heavier outlines and shared inherited foreground color. Three-egg simplification rejected by user and superseded. All older previews remain historical evidence. Final scoped checkpoint receipt: `restored-checkpoint.json` in the same evidence directory.
- Both menu and selected pill consume the same variant; no DropZone or behavioral edits required. Updated batch contract, current state, shared updates and changelog.
