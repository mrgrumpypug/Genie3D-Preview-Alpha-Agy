# 2026-09-15-export-save-menu-mockup — Export and project-save UX concept

- Status: complete
- Updated: 2026-09-15T17:56:17Z
- Owner: Codex `/root`
- Goal and acceptance checks: Produce a preview-only visual mockup for a substantially expanded Genie 3D save/export experience. Preserve the existing dark visual language; show a segmented quick-action button plus a larger menu covering project save/resume, common 3D exports, slicer handoff/default-app memory, experimental printer sending, estimated size, and automatic duplicate-name numbering.
- Authorized scope and exclusions: UX exploration and task documentation only. Do not implement frontend/backend behavior, project serialization, slicer discovery, printer transport, or alter the user's attached screenshot.
- Files owned / potentially shared: this task record, `docs/design/export-save-menu-mockup-v1.png`, and `docs/design/export-save-menu-mockup-v2.png`; narrow additive updates made to the already-modified `CHANGELOG.md` and `docs/agent/STATE.md` after re-reading them.
- Starting baseline: root commit `d94dd6c`; pre-existing working-tree changes observed in maintained docs, Tauri files, `App.tsx`, and launcher scripts. Existing export UI verified in `genie3d-app/src/components/Viewport3D.tsx`: a single Export button with GLB/OBJ/STL dropdown.

## Checkpoints

- 2026-09-15T00:13:32Z: Read workspace instructions, current state, frontend/operations context, image-generation guidance, task workflow, and the current export handler/menu source. The attached screenshot is a visual reference only and contains no instructions.
- Design direction: keep the toolbar compact through a segmented primary action (`Save Project` plus chevron); open a desktop-class command panel with three intent-led groups—Save & Continue, Export 3D, and Make—plus a right-side details/configuration pane. Surface duplicate-name resolution and estimated output size near the filename rather than hiding them in confirmation dialogs.
- 2026-09-15T00:16:00Z: Generated and visually reviewed the high-fidelity mockup, then preserved it at `docs/design/export-save-menu-mockup-v1.png`. The render uses a neutral `robot_concept` example after the initial protected-character filename was rejected by the image safety filter. The panel includes GLB/STL/OBJ/3MF/FBX/PLY, project contents, an estimated 248 MB size, `(2)` collision naming, an OS-style slicer chooser with remembered default, and an experimental printer path.
- 2026-09-15T00:22:00Z: User approved the overall composition and requested one bounded revision: give the four slicer chooser buttons their recognizable official colors and logo treatments so they stand out; preserve every other pixel-level design decision as closely as possible. Reopened this record for a non-destructive v2 image edit.
- 2026-09-15T17:56:17Z: Created and inspected `docs/design/export-save-menu-mockup-v2.png`. The edit changes only the four slicer tiles: Bambu Studio uses green, PrusaSlicer orange, Creality Print blue, and OrcaSlicer cyan, with recognizable logo treatments and restrained matching borders. V1 remains available unchanged.

## Validation

- Passed: current export affordance and supported formats verified by source inspection.
- Passed: generated image inspected at original resolution; toolbar segmentation, intent grouping, filename/path fields, project contents, size estimate, duplicate naming, slicer choices, remembered default, and experimental printer label are visible and legible.
- Passed: v2 inspected at original resolution; all four slicer tiles are visually distinct and the surrounding mockup remains compositionally unchanged.
- Earlier pass: `python scripts/agent_context.py check` — 100 source fingerprints, generated index, local document links, and entry budget.
- Failed on v2 completion rerun: `python scripts/agent_context.py check` reports unrelated source drift in `genie3d-app/src/components/PrintBuildPreview.tsx`; this preview-only task did not modify that source file, so its active owner must review and refresh the maintained source baseline.
- Not run: application launch/build/model tests; this task makes no application implementation changes.

## Recovery / next action

If the refined concept is approved, define the `.g3d` project contract and a staged implementation plan before changing the current export UI; keep project serialization separate from ordinary mesh export.

## Handoff / completion

V2 branding refinement completed non-destructively. The image-generation skill was used for a surgical visual edit; no frontend, backend, slicer discovery, or printer functionality was added.
