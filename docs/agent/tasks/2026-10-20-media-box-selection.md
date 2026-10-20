# 2026-10-20-media-box-selection

- Status: complete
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
