# Remove redundant horizontal UI dividers

- Status: complete
- Owner: Codex (Auto batch chat)
- Updated: 2026-11-21
- Goal: replace decorative horizontal rules with spacing/indentation wherever they redundantly separate already-grouped content.
- Scope: existing chooser/menu/settings, metadata rows, batch summaries and form/action footers. Preserve input/popup outlines, actual viewport/toolbars/dock boundaries, resize handles, image guides, metric-table rules and vertical dividers. No behavior, backend/native/menu transport, model or queue changes.
- Files: globals.css; GenerationSettingsControls/FusionSettingsControls/ViewportZoomControl/Viewport3D/SegmentView; ProjectExplorer.css; DevToolsModal; batch review/workspace CSS; cookie cutter settings/footer CSS; save/export navigation/panes; docs/checkpoints. Pre-existing modifications in all shared paths retained. No active overlapping owner in latest notes (library work is separate).
- Baseline: main, extensive pre-existing dirty work. Mandatory/handoff/latest updates/state/index and genie-task workflow read. Prompt rows are already divider-free; visible chooser-heading rule and settings/menu rules are redundant. No blanket CSS override.
- Acceptance: affected sections group through existing padding/gaps/headings; controls, outlines, geometry guides and structural boundaries remain functional. Existing frontend build, focused browser checks and visual screenshots; context audit outcome recorded separately. No new tests for this reversible style edit.

## Checkpoints

- Source audit identifies explicit border-top/bottom declarations and 1px divider divs. Excludes bounding-box thirds guides, hidden file inputs, progress drawer resize boundary and toolbar/dock chrome.
- Removed decorative rules from chooser heading, single/Fusion/batch settings, zoom/viewport popups, project metadata, DevTools headers, cookie-cutter form/footer and export/batch summary areas. Existing padding/headings/gaps remain; popup menu group rules became8px blank spaces. The prompt editor already had no row/header separators.
- React quality checklist applied: only presentation declarations/decorative elements changed; no hooks, handlers, state, model paths or accessibility-control roles altered. Blank menu spacers are aria-hidden.

## Validation

- PASS: npm run build in genie3d-app; existing manifold node:module/chunk-size warnings.
- PASS: node scripts/diagnostics/omnibox_tools_verify.mjs output/verification/redundant-dividers-20261121/omnibox —25actual-component checks, zero JS errors. Desktop chooser PNG inspected; no heading rule, shared glass/hover/focus retained.
- PASS: node scripts/diagnostics/surface_settings_verify.mjs output/verification/redundant-dividers-20261121/settings —3grouped actual single/Fusion/batch settings flows, zero JS errors. Batch settings PNG inspected. Initial run failed before browser startup because the parent evidence directory did not exist; created that directory and reran unchanged diagnostic successfully.
- No new tests added for this reversible presentation change. Inference and all live user-data writes substituted in fixtures. No app/backend/native/model restart or real generation.
- Mandatory python scripts/agent_context.py check: exit1, inherited broad source drift and stale generated index plus scoped changes; report output/verification/redundant-dividers-20261121/context-check.txt. No broad refresh.

## Recovery / next action

- User review. Both browser/Vite fixtures and build have exited; no task-owned process remains. Scoped Guardian checkpoint follows; existing changes in shared source files retained.
