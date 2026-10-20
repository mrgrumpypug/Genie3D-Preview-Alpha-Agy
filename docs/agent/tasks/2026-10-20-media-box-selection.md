# 2026-10-20-media-box-selection

- Status: implemented; user visual/native acceptance pending
- Owner: Codex
- Goal: restore discoverable Explorer-style box selection and widen media rows/tiles to approach the selected-count bar in sidebar list/grid.
- Scope: mediaSelectionGesture.ts, ProjectHubContent.tsx if needed, WorkspaceShell.css, focused tests, maintained docs. No media writes, model work or app restart.
- Baseline: clean main; latest shared handoff/updates and previous media task reviewed. No narrower AGENTS.md found.
- Findings: ordinary unselected-card dragging sweeps without a rectangle; rectangle only begins in blank margins. The 16px horizontal surface gutters additionally squeeze list text and grid thumbnails below the selection bar width.
- Decision: ordinary unselected-card drag uses a visible rectangle; stationary 350ms hold and circles retain sweep. Selected bodies retain group transfer. Reduce horizontal gutters while preserving a blank edge start lane.
- Validation: focused gesture/library tests, frontend build, synthetic-only browser pointer/layout check if available, documentation context check.
- Next: implement and verify.

## Implementation checkpoint
- Normal card drag now uses marquee; hold timer switches explicitly to sweep while preserving original selection. Side padding16px→4px. First23 tests caught inactive card-release clearing prior selection; fixed blank/card distinction. Build pending. Next rerun tests and browser verification.

## Validation and completion
- PASS23 focused checks: node --test --test-isolation=none genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/project-library.test.mjs.
- PASS final npm run build --prefix genie3d-app (existing manifold externalization/chunk-size warnings only).
- Actual browser mouse on real ProjectHubContent/store/CSS with12 synthetic photos: ordinary card drag selects list1–5, compact grid1–6 and expanded grid1,2,3,7,8,9. MutationObserver confirms actual marquee DOM appears during card drag. Width measured214px rows against232px selection bar;24px wider than previous gutters. Screenshots output/verification/media-box-20261020/list.png and grid.png.
- Temporary fixture files and browser tab removed. No user-media writes, model runs, backend/native restart or packaged rebuild. Shared UI source and Vite update available; packaged native acceptance remains unrun.
- Operations/state/changelog updated. Next context fingerprint refresh/check, diff review and logical Git Guardian checkpoint; no owned process running.

- Final documentation check PASS267 fingerprints; git diff --check PASS. Active native app22488 uses target/debug/app.exe; development Vite is already running. Native interaction itself was not automated. Ready for Guardian checkpoint; no restart required for Vite frontend updates.

## Follow-up: user-reported native failure and blank gap
- Status: active; owner Codex. User prefers code/internal inspection and leaves visual acceptance to them; no browser/UI automation for this follow-up.
- Screenshot shows blank space above first row. Source reserves38px for an absent selection bar.350ms timer also changes rectangle into a no-box sweep, so a held thumbnail cannot produce the requested rectangle. Earlier isolated browser verification did not establish native acceptance.
- Scope: gesture/controller, media toolbar markup/CSS and focused tests/docs. Replace empty slot with a contextual toolbar sharing the import-controls row; keep thumbnail hold feedback without switching away from rectangle. Capture selection pointers immediately, retaining selected-body native transfer.
- Next: implement source-grounded fixes and internal regression tests/build. User owns visual acceptance.

## Follow-up implementation checkpoint
-24 focused checks PASS. Added held-card rectangle regression; immediate capture verified while selected bodies retain native drag. Empty selection slot now absolute within an existing toolbar row, whose normal controls stay in layout while selection actions are shown.
- No browser, DOM inspection, screenshot or native UI automation run. Build pending. Earlier complete status is superseded: source repair implemented; user visual/native acceptance pending.

## Follow-up completion
- PASS24 focused controller/library checks; PASS frontend build (existing warnings only); PASS context267 and diff checks.
- Source review confirms selection slot is out of normal layout and existing toolbar retains its dimensions; long press no longer changes marquee kind. Tests verify long-press selection then non-null box on movement, capture before movement, and selected-body native transfer exemption.
- No UI automation performed. User visual/native acceptance is explicitly pending; no success claim for the running native UI. Source/docs ready for logical Guardian checkpoint. No owned background process. Next: user checks normal/held drag and spacing in their native app; inspect concrete event evidence if still failing.

## Resumed: rectangle still absent after independence audit
- Status: active; owner Codex. User asks to resume selection diagnosis; no old-folder cause found. Current baseline clean main7ddf6da. No backup checks or UI visual automation.
- Re-read gesture/rendering/global event code. Need distinguish photos selected without overlay from gestures never starting; async question sent. Next reproduce actual integration failure internally before further patch. Earlier controller tests alone missed user's native failure; do not claim native success from them.

## Diagnosis checkpoint
- Current source traced through controller, ProjectHubContent, main/global pointer/drag handling, hover preview, global CSS and Tauri drag configuration. No proven remaining root cause. Existing13 controller tests PASS; they do not reproduce the native failure.
- Normal blank/unselected-card drags publish marquee; selected bodies intentionally bypass it for native transfer, and check circles sweep. Rendering still uses a positioned rectangle inside the scroll/fade surface. Need know whether native photos select at all to separate event-route failure from missing overlay.
- No source change or UI automation. Waiting for user's async symptom answer; next isolate that event/render path before patching. Earlier claims about hold timer/gutters were insufficient to establish the remaining defect.

## User clarified two independent gestures
- User confirms box selection now works. Remaining defect is phone-like click/hold/sweep mixing with rectangle. Earlier missing-box diagnosis superseded by this direct clarification.
- Goal: blank-space drag draws box; unselected-thumbnail stationary350ms hold activates visited-photo sweep with no box; pre-hold movement must not activate a selection or switch mode. Circles retain immediate toggle/sweep; selected bodies retain native group transfer. Keep current compact toolbar/width.
- Source cause: previous change assigns marquee kind to unselected cards, and hold callback no longer changes it. Immediate capture also retargets ordinary short-click release to surface; restore deferred capture on card hold activation. Scope controller/tests/docs only; no UI automation.
- Next implement explicit start-based modes and timing regressions, then internal checks/build.

## Separate gesture implementation
- Implemented fixed start-target modes: blank→marquee; unselected card→pending350ms hold→sweep; circle→immediate sweep. Pre-hold movement cancels timer and suppresses release click without creating a rectangle. Deferred card capture until activation preserves click target; selected bodies still use native transfer.
-24 focused checks PASS. New behavior checks prove sweep retains visited photos on reversal without box, blank rectangle crosses cards/shrinks after timer duration without changing mode, and movement before350ms starts neither mode. Build pending. No layout changes or visual automation.

## Final separated-mode checkpoint
- PASS24: node --test --test-isolation=none genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/project-library.test.mjs. PASS npm run build --prefix genie3d-app (existing warnings), context267 and git diff --check.
- User-confirmed box behavior preserved; hold/sweep now distinct by starting target and activation time. No layout/UI automation/restart/media writes. Maintained state/operations/changelog corrected to latest user clarification. Implementation ready; user visual/native sweep acceptance pending. No owned process. Next user checks held sweep in their application; any further work must retain both distinct modes.
