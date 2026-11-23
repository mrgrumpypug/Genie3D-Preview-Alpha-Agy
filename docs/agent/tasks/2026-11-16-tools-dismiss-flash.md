# 2026-11-16-tools-dismiss-flash — Remove Tools deselection flash

- Status: complete
- Updated: 2026-11-16
- Owner: Codex
- Goal: remove the brief rectangular border when clearing the Batch/Cookie cutter tool or dismissing Tools; retain keyboard focus visibility.
- Scope: DropZone action-button transition and scoped focus styles, focused actual-component browser verification and required documentation. Preserve icon work and other dirty changes. No app restart/backend changes.
- Baseline: main, extensively dirty including DropZone.tsx/globals.css. Read mandatory safety rules and latest shared updates. Existing source: tool pill uses square borderless inner button, then switches to a circular bordered button with `transition: all`. Border shorthand transitions can interpolate the former currentColor border into transparent while the shape changes; focus is transferred synchronously by clear.
- Acceptance: inspect frame samples through both tool-clear transitions and menu dismissal; no intermediate visible rectangular border. Keyboard Tab focus remains visible; build passes.

## Checkpoints

- Before editing: source and existing menu/focus styles inspected. Working hypothesis is structural border interpolation, not an actual Tab outline (`outline: none` already applies).
- Reproduced with actual DropZone in an isolated Vite fixture: baseline has 19 sampled visible-border frames after Batch clear and 29 after Cookie cutter clear. No live app/model changes or external API requests.
- Replaced `transition: all` with explicit background-color/color/box-shadow/transform transitions. Border width/color/style/radius now switch immediately. Scoped `:focus-visible` styles retain a deliberate keyboard focus outline on action triggers and clear buttons, without pointer focus outlines.

## Validation / next action

- PASS: `node scripts/diagnostics/omnibox_focus_verify.mjs output/verification/tools-dismiss-flash-20261116`: zero visible-border frames for both clears, pointer focus restoration without keyboard outline, outside dismissal, Escape, visible Tab focus and Enter reopening. Browser JS errors empty. Evidence: baseline.json, report.json and screenshots in that directory.
- PASS: `npm run build --prefix genie3d-app` (existing dependency/chunk warnings only).
- Mandatory context check: existing source fingerprint drift/stale index persists; no broad refresh. Receipt: context-check.txt in the evidence directory.
- Next: normal user app interaction review; native restart not performed. Scoped Guardian checkpoint: checkpoint.json in the evidence directory. No remaining task-owned browser/server processes.
