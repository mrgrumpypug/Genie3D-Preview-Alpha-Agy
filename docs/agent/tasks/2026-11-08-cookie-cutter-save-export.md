# 2026-11-08-cookie-cutter-save-export — Use standard Save & Export presentation

- Status: complete
- Updated: 2026-11-08 Europe/Prague
- Owner: Codex /root
- Goal and acceptance checks: move cutter Save & print controls out of settings into the standard Save & Export dialog, entered from the toolbar save/dropdown; preserve correct cutter exports, saved designs, slicer handling and underlying reconstruction project.
- Authorized scope and exclusions: extract/reuse existing SaveExportHub dialog presentation and nav styles, cutter-specific content/actions, toolbar, focused browser diagnostic/docs. No reconstruction storage/schema changes, new formats, geometry edits or app restart.
- Files owned / potentially shared: save-export/SaveExportHub.tsx and new SaveExportDialog.tsx/CSS/saveExportStyles.ts; cookie-cutter workspace/CSS and new CutterSaveExport.tsx; existing cutter browser diagnostic; this task and narrow cutter/architecture/changelog documentation. Other agents' App/nativeFbx/project changes retained.
- Starting baseline: main; extensive unrelated existing tracked/untracked changes. Prior cutter toolbar/sidebar/New project fixes complete; existing standard hub calls useProjectStore and cannot safely export the independent cutter through project actions.

## Checkpoints

- Read actual standard hub/viewport save button, project save/export actions and cutter export contracts. Reuse presentation with cutter-local navigation/data, keeping standard project's existing actions intact.
- Plan standard glass dialog/navigation, toolbar split save/dropdown, cutter design/format/slicer panes. Settings remain focused on intake/geometry. Save valid editable JSON/SVG even when printable mesh generation fails; STL/3MF/slicer still require current validated mesh.
- Preserve dialog focus/Escape/backdrop behavior; isolate cutter keyboard handling while its Save & Export dialog is open. Run React quality checklist after multiple TSX edits.

## Validation

- PASS final `npm run build` in genie3d-app: TypeScript/Vite; existing manifold browser-externalization/large-chunk warnings. Initial build caught optional error-text typing, corrected before success.
- PASS `node --test genie3d-app/tests/cookie-cutter.test.mjs genie3d-app/tests/meaningful-save.test.mjs genie3d-app/tests/project-library.test.mjs`:37/37.
- PASS `node --test genie3d-app/tests/real-export.test.mjs genie3d-app/tests/slicer-preferences.test.mjs`:10/10.
- PASS scoped oxlint on four changed TSX components. Initial Fast Refresh helper-export warning resolved by moving nav styling into saveExportStyles.ts. React checklist reviewed: components at module level, local document/action ownership, stable effect-event subscription, focus return/trap, modal background inert, action-triggered state, existing async cancellation/snapshot retention.
- Browser-a PASS actual project hub panes, cutter React/WASM/Three editing/undo/export/draft and simulated native adapters with project snapshot unchanged. Browser-b/c and layout probe FAIL at immediate320px toolbar measurement; computed padding11.923px versus4px target shows in-flight shared button transition. Added settled-layout wait and compact narrow spacing; failed outputs retained.
- Browser-d PASS extended Ctrl+S isolation, focus/Escape,320px toolbar/popup and editable JSON recovery when valid narrow-notch outline cannot form printable geometry. Inspected actual desktop/menu and320px screenshots. This is synthetic fixture/browser verification, not user-photo/model/physical native acceptance.
- Browser-e PASS `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/cutter-save-export-20261108-e`, including explicit successful recovery-save feedback after separating geometric guidance from export failures. Final report status passed, zero browser errors; actual STL/design/SVG files and simulated STL/3MF slicer actions verified.
- Context audit `python scripts/agent_context.py check`: FAIL1 broad existing source fingerprint drift/stale generated index including intentional edits; no broad refresh. Owned tracked whitespace check PASS.

## Recovery / next action

Complete; no task-owned browser/server process remains after harness cleanup. Native app retained, no launcher/model run. Failed browser evidence remains under output/verification/cutter-save-export-20261108-*. Guardian private-index checkpoint follows without changing HEAD/shared index.

## Handoff / completion

Toolbar split save/dropdown opens the shared standard Save & Export presentation with cutter-local editable design, STL/3MF/SVG and slicer actions. Settings sidebar no longer contains Save & print. Ctrl+S is scoped to cutter; valid designs remain recoverable while solid construction needs correction. Project hub/store behavior and unrelated work retained. Updated cutter contract, architecture and changelog. Physical native acceptance remains unrun; browser/adapter evidence is explicitly bounded above.

- Guardian checkpoint7312b2376301921df7ba37ad9688c7844370e3c5 at refs/autosave/cutter-save-export-20261108; HEAD/shared index unchanged.
