# 2026-11-21-filmstrip-responsive — Panels overlap before history becomes compressed

- Status: complete; user visual review pending
- Updated: 2026-11-21
- Owner: Codex (/root)
- Goal: keep reference filmstrip thumbnails whole as Preview/Project/navigation panels reduce space; panels should overlap the editor below its usable minimum. Preserve existing visual design and context-menu/progress-pill changes.
- Scope: SegmentView and Viewport3D root minimum sizing, concept rail width, shared CSS and focused browser verification. No shell/dock redesign, backend/model/native menu changes or restarts.
- Baseline: main; extensive existing edits including these components. Latest loading-pill work is complete and must be preserved. Exact source copies saved under output/verification/filmstrip-responsive-20261121 before editing.
- Acceptance: 68px thumbnails remain whole; a single concept fits without a scrollbar at the supplied layout; image/model editors stop shrinking at the existing 640px workspace token; Preview and Project layers cover overflowing editor content, not vice versa. Multiple items remain horizontally scrollable; context command remains usable. Outer workspace still clips overflow.

## Checkpoints

- Traced document-dock right inset, Project workflow left offset, navigation reflow and fixed 320px image settings. Concept rail subtracts 240px from already small canvas. Model rail reserves corner controls and its canvas has no fixed settings column, so retain that deduction there.
- Plan: reuse --min-workspace-width only on the two history editors and replace concept rail max-width deduction with 32px edge clearance. Preserve shell/panel geometry and existing z-order.

## Validation

- Full-App synthetic layout diagnostic `node output/verification/filmstrip-responsive-20261121/verify.mjs output/verification/filmstrip-responsive-20261121`: PASS 9 checks, zero JS errors. Actual SegmentView/Viewport3D, shell, Project and Preview used. One-item no-scrollbar, eight-item scroll, fixed 68px thumbnails, 640px floor, outer overflow containment and Preview hit-testing at 1140/900/720px with Project closed/open pass. Existing startup/list endpoints intercepted; no inference. Visually inspected panels-overlap-1140.png.
- `node scripts/diagnostics/filmstrip_preview_verify.mjs`: PASS 16 checks, zero JS errors; context/selection/progress changes retained.
- `npm run build` in genie3d-app: PASS with existing browser-external/chunk warnings. React best-practices review applied to the two changed TSX roots: class/style sizing only, no hooks/subscriptions/semantic changes or new imports.
- Actual desktop: two complete reference thumbnails with Preview open, then with Project+Preview open. Saved genie3d-filmstrip.png and genie3d-panels.png; Project restored closed afterward. Preview visibly covers overflowing settings while thumbnails remain whole. No model/generation/restart.
- `python scripts/agent_context.py check`: exit 1, inherited broad fingerprint drift plus scoped changes and stale generated index. No broad refresh.

## Recovery / next action

Source change is two root class names, one shared minimum-width rule and one concept rail max-width value. No shell/dock geometry or z-order changed. Exact-file checkpoint requested after final docs/context; screenshot review is next. No owned browser/server remains; user app retained.
