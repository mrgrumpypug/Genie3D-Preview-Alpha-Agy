# 2026-09-15-desktop-ui-interaction-polish — Desktop UI interaction polish (text selection, image drag, context menus)

- Status: complete
- Updated: 2026-09-15T01:30:00Z
- Owner: Antigravity
- Goal and acceptance checks:
  1. UI text (titles, subtitles, buttons, labels) is unselectable (`user-select: none`), preventing accidental blue highlight boxes when clicking and dragging.
  2. Text inputs and textareas remain fully selectable and editable with a customized electric blue selection highlight.
  3. Default browser right-click context menu ("Save image as...", "Copy image", etc.) is suppressed on canvases, viewports, images, and UI surfaces, but preserved inside text inputs.
  4. 2D Segment viewport (`SegmentView`) and 3D viewport (`Viewport3D`) prevent native browser context menus; `SegmentView` gains right-click dragging for smooth viewport panning.
  5. Images and canvases cannot be ghost-dragged across the screen like browser images.
- Authorized scope and exclusions:
  - Scope: `genie3d-app/src/styles/globals.css`, `genie3d-app/src/main.tsx`, `genie3d-app/src/components/SegmentView.tsx`, `genie3d-app/src/components/PrintBuildPreview.tsx`, `genie3d-app/src/components/Viewport3D.tsx`.
  - Exclusions: No backend, API, or 3D generation logic changes.
- Files owned / potentially shared:
  - `genie3d-app/src/styles/globals.css`
  - `genie3d-app/src/main.tsx`
  - `genie3d-app/src/components/SegmentView.tsx`
  - `genie3d-app/src/components/PrintBuildPreview.tsx`
  - `genie3d-app/src/components/Viewport3D.tsx`
- Starting baseline:
  - Git baseline on `main`.

## Checkpoints

- 2026-09-15T01:25:00Z: Initialized task file after user approved implementation plan.
- 2026-09-15T01:27:00Z: Updated `globals.css` with global `user-select: none;`, explicit text selection on `input, textarea, [contenteditable="true"], .selectable`, disabled image/canvas selection and drag-ghosting, and styled modern `::selection`.
- 2026-09-15T01:28:00Z: Added global `contextmenu` and `dragstart` interceptors in `main.tsx`.
- 2026-09-15T01:29:00Z: Updated `SegmentView.tsx` with canvas context-menu suppression, `draggable={false}`, and right-click viewport panning.
- 2026-09-15T01:29:30Z: Updated `PrintBuildPreview.tsx` with `pointerEvents: 'none'`, `draggable={false}`, and context-menu suppression on preview images.
- 2026-09-15T01:30:00Z: Updated `Viewport3D.tsx` with context-menu suppression and `userSelect: 'none'` on the 3D canvas container.

## Validation

- `npm --prefix genie3d-app run build`: Passed (0 errors, Vite bundle generated).
- `npm --prefix genie3d-app run lint`: Passed (0 errors, 25 pre-existing warnings in unrelated files).
- `npm --prefix genie3d-app run test:eraser`: Passed (11/11 tests passing).
- `python scripts/agent_context.py refresh`: Refreshed fingerprints after reviewing all 5 modified source files.
- `python scripts/agent_context.py check`: Passed with 0 drift errors.

## Recovery / next action

Complete. No background processes or launchers were interrupted.

## Handoff / completion

All acceptance criteria met. Text across the UI is no longer selectable; images in viewports cannot be dragged or right-clicked to trigger browser context menus; inputs remain fully functional; and 2D viewport supports smooth right-click panning.

