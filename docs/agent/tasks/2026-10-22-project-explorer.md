# Project explorer

- Status: complete
- Owner: Codex
- Updated: 2026-10-22
- Goal: session-persistent project tree beside Back throughout the workflow; direct safe asset/model navigation, search, responsive drawer and existing Save & Export.
- Scope: frontend navigation/UI only; no archive/backend format changes or file management.
- Owned: new explorer components/state/tests; targeted App.tsx, Viewport3D.tsx, SegmentView.tsx and MultiImageInput.tsx integration. App.tsx and shared docs already contain unrelated changes; preserve them.
- Baseline: main; existing modifications in App/DropZone/BatchWorkspace and shared docs listed by git status. No Git mutations authorized or needed for implementation.

## Checkpoints
- First-screen follow-up complete: fresh intake/staging has no header, button, sidebar or reserved inset. Established project detection uses retained project assets/history or imported/saved/custom identity; returning home shows a floating upper-left Project button. Other workflow toolbars remain. Frontend build PASS; browser fresh-home AX/screenshot confirms full-height intake with no Project control. Returning-home branch verified in source, native existing-project interaction unrun. Temporary tab closed; no process restart or user-data writes.
- User follow-up: remove first-screen header entirely. Fresh intake (including staged files) must show no explorer button; returning home in an established project gets only a floating button with no reserved vertical space. Scope: App rendering/CSS and maintained docs; preserve other workflow toolbars. Validation pending.
- Implemented Project toggle beside Back, responsive shared sidebar, source/prompt preview, image/mask/model navigation, saved generation settings, and existing Save & Export entry.
- Shared editor guard serializes navigation and saves mesh/camera or mask before destination changes. Back/history use the same guard. Snapshot failures retain destination; active operations expose a disabled-state explanation. Removed the old asynchronous mask-switch save, which could race the new selected canvas.
- Initial build passed; a later settings display type error and test-harness cross-realm Error mismatch were corrected. Latest frontend build and all 19 focused explorer/history tests pass (negative save tests intentionally log errors).
- Browser checks in a separate temporary localhost tab: desktop panel/toolbar placement, empty sections, settings navigation, search no-results/clear, Escape/focus return, 800px overlay and close-after-selection, and existing Save & Export opening passed. No app/backend restart or GPU jobs. Restored browser viewport.
- Read mandatory rules, current state/index, shared handoff/latest updates, task workflow, navigation and store source. Overview packet exceeds its configured budget; used targeted source/doc reads.
- Design approved by user: 280px desktop pane, overlay below 900px, sources/concepts/masks/models/settings/export, safe edit snapshots, no destructive actions.

## Validation
- PASS: `node --test --test-isolation=none tests/project-explorer.test.mjs tests/generation-history.test.mjs` (20 checks; run in genie3d-app).
- PASS: `npm run build` (existing manifold browser-externalization and chunk-size warnings).
- PASS: targeted oxlint on new explorer TS/TSX; React checklist reviewed for hook lifecycle, native keyboard controls, URL cleanup, stable identities and serialization of navigation.
- PASS: browser desktop/settings/search/keyboard and800px overlay/export opening checks described above. Temporary tab closed; viewport restored. No user project saved or exported.
- PASS: reviewed documentation/source baseline refresh, `python scripts/agent_context.py check` (284 fingerprints), `git diff --check`.
- Not run: native loaded-model sculpt/switching acceptance or GPU tests. Automated existing store checks cover mesh/camera/mask history; browser checks used an empty project.

## Recovery / next action
- No owned process or pending job. Review/checkpoint only this task's hunks through Git Guardian; App.tsx/shared docs contain other agents' pre-existing edits. Native acceptance: open a project, edit a mesh/mask, navigate through explorer and return to confirm visual restoration. No restart required for the running development server; packaged release not rebuilt.

## Handoff / completion
- Implemented requested explorer without backend/archive changes. Existing unrelated source/docs preserved; no Git mutations. Changelog, architecture and STATE updated. Logical commit remains for a scoped Guardian checkpoint because shared files include unrelated uncommitted work.
