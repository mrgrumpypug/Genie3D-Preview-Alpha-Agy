# 2026-11-08-cookie-cutter-toolbar-toasts — Align controls and separate viewport messages

- Status: complete
- Updated: 2026-11-08 Europe/Prague
- Owner: Codex /root
- Goal and acceptance checks: align all editor/history buttons on one horizontal row. Move tutorial hint and live status into two distinct toast-style viewport overlays, without adding toolbar rows or obstructing editing. Preserve both bars, curves/history, current save/export and source intake work.
- Authorized scope and exclusions: cutter workspace/editor portals/CSS, existing browser diagnostic and required docs. No geometry/state-history/model changes, app restart or unrelated cleanup.
- Files owned / potentially shared: cookie-cutter/CookieCutterWorkspace.tsx, OutlineEditor.tsx, DetailEditor.tsx, cookieCutter.css; existing cutter browser diagnostic; this task, cutter contract/changelog/shared notes.
- Starting baseline: main; extensive existing edits retained. Latest completed curves/intake changes preserved. Tutorial shares the portaled button group and status participates in wrapping toolbar flex layout, causing the pictured misalignment.

## Checkpoints

- Keep one state owner in each editor: portal its action buttons to toolbar and its context-sensitive hint to a separate viewport toast target. Keep status message accessible/live as a second toast. Overlay messages should not intercept viewport pointer input; toolbar remains one centered row and horizontally scrolls on narrow widths.

## Validation

- PASS frontend `npm run build` (TypeScript/Vite); existing manifold browser-externalization and large-chunk warnings. Scoped lint on three changed TSX components clean. React checklist: controls/hints portal separately without duplicating editor selection/drawing state; retained existing async cleanup/history/focus logic.
- PASS `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/cutter-toolbar-toasts-20261108-a`: eight existing actual React/WASM/Three browser groups. Added44px toolbar/common vertical button-center checks for outline/detail, exactly two viewport cards, no messages in toolbar, pointer transparency and dynamic drawing tutorial. Existing point/detail/Undo/Redo/export/shortcut/mobile/project isolation passes; zero browser errors.
- PASS `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/cutter-toolbar-toasts-curves-20261108-a --curves-only`: actual cubic editor/worker/STL/SVG, sharp outline/detail nodes, curve-aware insertion, history/draft, straight mode and320px. Zero browser errors.
- Visually inspected detail-toolbar.png and mobile-outline.png from full browser run: centered single-row controls, independent Tip/Status cards with readable error styling and square viewport. Native/model/AI adapters simulated; no live inference/restart.
- Context audit FAIL1 broad pre-existing source fingerprint/index drift including intentional changes; no broad refresh. No new unit tests for presentation/portal placement; meaningful behavior is covered by existing browser flows.

## Recovery / next action

Complete; no owned browser/server/build/model process remains. Native visual acceptance unrun; no app/API restart. Guardian private-index checkpoint follows without changing HEAD/shared index.

## Handoff / completion

Buttons occupy one44px row; narrow widths scroll horizontally. Tutorial and status are two distinct top-right viewport cards, with pointer input passing through. Error/live semantics and context-sensitive drawing hints remain; no geometry/history changes. Updated cutter/architecture contract and changelog; preserved prior intake/curve/save work.

- Guardian checkpointffea9e974a1a23d8e72bae307a7678b1aee116c8 at refs/autosave/cutter-toolbar-toasts-20261108; HEAD/shared index unchanged.
