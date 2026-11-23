# 2026-11-08-cookie-cutter-two-bars — Separate workspace navigation and editing toolbar

- Status: complete
- Updated: 2026-11-08 Europe/Prague
- Owner: Codex /root
- Goal and acceptance checks: keep two workspace bars: top navigation/view modes/save, secondary horizontal editing toolbar with Undo and existing bottom controls/help/status. Square edge-to-edge outline/3D viewport; no bottom editor panel. Preserve actual point/detail editing and export flows.
- Authorized scope and exclusions: cutter workspace, outline/detail controls placement and cutter CSS; existing browser diagnostics and relevant docs. No geometry/inference/project architecture changes, fabricated project/history navigation, app restart or unrelated cleanup.
- Files owned / potentially shared: cookie-cutter/CookieCutterWorkspace.tsx, OutlineEditor.tsx, DetailEditor.tsx, cookieCutter.css; scripts/diagnostics/cookie_cutter_verify.mjs and cutter docs/changelog; this task. Existing unrelated shared changes retained.
- Starting baseline: main, prior Save & Export work complete; source still has one mixed header and editors' bottom controls/status. Review actual Viewport3D navbar versus ToolOptionsBar before edits.

## Checkpoints

- Confirmed point/stroke selection/drawing state lives in the editor components. Move those existing controls via a React portal into the secondary toolbar to retain one state owner and exact handlers. Move status/preview help above viewport; retain accessible messages.
- Top navigation retains Back, Outline/3D view and split Save & Export. Undo moves to secondary toolbar. Settings start below navigation alongside the editor column as in other workspaces. Remove viewport radius, border and surrounding card padding.

## Validation

- PASS final frontend `npm run build` (TypeScript/Vite), including CSS-only status-row compacting; existing manifold browser-externalization/chunk-size warnings.
- PASS scoped oxlint on CookieCutterWorkspace.tsx, OutlineEditor.tsx and DetailEditor.tsx. React checklist: editor selection/drawing remains locally owned, portals move controls without duplicating state or introducing effect synchronization; existing cancellation and save-menu focus/inert behavior retained.
- PASS `node --test genie3d-app/tests/cookie-cutter.test.mjs genie3d-app/tests/meaningful-save.test.mjs`:31/31.
- PASS `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/cutter-two-bars-20261108-a`: actual React/WASM/Three; two-bar locations, Undo outside navbar, point/stroke removal through top controls, freehand detail drawing and undo, square outline/preview, no bottom controls/status, current save/export/native-adapter/keyboard/mobile/project-isolation regressions. Final report passed with zero browser errors. Native adapters/AI replies simulated; no model run/user app restart.
- PASS final layout-only `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/cutter-two-bars-20261108-b --layout-only`: desktop square viewport and secondary toolbar placement,320px navbar scrollWidth/clientWidth320/320, zero browser errors. Final status flex-basis shares the desktop toolbar row where space permits. Visually inspected final desktop-outline.png, narrow-toolbar.png and browser-a detail-toolbar.png; both modes retain top editing controls and no rounded viewport/bottom panel.
- Context audit `python scripts/agent_context.py check`: FAIL1 broad pre-existing source fingerprint/index drift including intentional edits; no broad refresh. Tracked documentation whitespace PASS.

## Recovery / next action

Complete; no task-owned browser/server process remains after diagnostic cleanup. Native visual acceptance remains unrun; no app restart/model run. Guardian private-index checkpoint follows, preserving HEAD/shared index.

## Handoff / completion

Navigation/view/save remains in the first48px bar. Undo and existing outline/detail controls/help/status are in a separate toolbar above the square edge-to-edge viewport. React portals preserve each editor's existing state/handlers; no geometry behavior changed. Updated maintained cutter/architecture contract and changelog to retain the user's explicit two-bar rule. Tests and browser evidence above are bounded to synthetic fixtures/adapters.

- Guardian checkpointf299e18a12ce925c94c6bda154062e446046c266 at refs/autosave/cutter-two-bars-20261108; HEAD/shared index unchanged.
