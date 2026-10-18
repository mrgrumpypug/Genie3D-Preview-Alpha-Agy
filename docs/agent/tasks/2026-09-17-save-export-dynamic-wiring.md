# 2026-09-17-save-export-dynamic-wiring — Replace hardcoded placeholders with dynamic project state, deterministic/heuristic sizing, and real collision detection

- Status: complete
- Updated: 2026-09-17T00:40:00Z
- Owner: Antigravity
- Goal and acceptance checks:
  1. Eliminate all hardcoded placeholders (`conceptIterationsCount: 6`, `meshVersionsCount: 3`, fake collision warning, static 258MB size calculation). [PASSED]
  2. Implement real collision detection in Tauri (`check_project_collision`) and FastAPI (`/project/check-collision`): warning banner only appears when a file actually exists on disk, calculating the real next available `(2)`, `(3)` candidate name. [PASSED]
  3. Implement deterministic & heuristic size estimation in `SaveProjectPane` and `ExportConfigPane` based on real loaded assets (source image bytes, concept image bytes, active mesh GLB bytes / vertex counts, sculpt edit bytes) with realistic heuristic fallbacks when unmeasured. [PASSED]
  4. Dynamically track session assets in `useProjectStore`: real concepts generated/re-rolled, active mesh and mesh revisions, sculpt strokes from `Viewport3D`, and source images. [PASSED]
  5. Pluralize and disable/handle empty project assets cleanly in `SaveProjectPane` (e.g. "1 concept iteration", "1 mesh version", "Sculpt history (none)"). [PASSED]
  6. Wire real project saving to FastAPI `/project/save` passing actual asset blobs/files into the `.genie3d` ZIP64 container. [PASSED]
  7. Pass all automated tests (`tests/test_project_container.py`, frontend build, linter, `agent_context.py check`). [PASSED]
- Authorized scope:
  - `genie3d-app/src-tauri/src/native_dialogs.rs`
  - `genie3d-app/src-tauri/src/lib.rs`
  - `genie3d-app/src/store/useProjectStore.ts`
  - `genie3d-app/src/features/save-export/panes/SaveProjectPane.tsx`
  - `genie3d-app/src/features/save-export/panes/ExportConfigPane.tsx`
  - `genie3d-app/src/features/save-export/SaveExportHub.tsx`
  - `genie3d-app/src/App.tsx`
  - `genie3d-app/src/components/SegmentView.tsx`
  - `genie3d-app/src/components/Viewport3D.tsx`
  - `genie3d_api/server.py`
  - `genie3d_api/project_service.py`
  - `tests/test_project_container.py`

## Checkpoints

- 2026-09-17T00:30:00Z: Created implementation plan and verified mock placeholder issues.
- 2026-09-17T00:32:00Z: User approved implementation plan. Starting implementation of Tauri collision check and backend endpoints.
- 2026-09-17T00:33:00Z: Added `check_project_collision` command in `native_dialogs.rs` and registered it in `lib.rs`. `cargo check` passed with 0 errors.
- 2026-09-17T00:34:00Z: Added `/project/check-collision` endpoint in `genie3d_api/server.py` and enhanced `ProjectService.save_project` to accept in-memory byte buffers or file paths. `tests/test_project_container.py` passed all 5 test suites.
- 2026-09-17T00:36:00Z: Replaced static counts and fake warning in `useProjectStore.ts` with dynamic asset tracking (`sourceAsset`, `conceptIterations`, `meshVersions`, `sculptEditsCount`, `sculptHistoryBytes`), real collision checking via Tauri/FastAPI, and full `.genie3d` ZIP64 serialization.
- 2026-09-17T00:37:00Z: Updated `SaveProjectPane.tsx` with deterministic and heuristic sizing (sub-50MB realistic estimates instead of 258MB), dynamic pluralization ("1 concept iteration", "1 mesh version"), disabled empty checkboxes, and conditional collision banner. Updated `ExportConfigPane.tsx` with mesh-derived size estimation.
- 2026-09-17T00:38:00Z: Wired application lifecycle in `App.tsx`, `SegmentView.tsx`, and `Viewport3D.tsx` (recording source images on drop, concept iterations on diffusion/re-roll, active mesh on generation complete, sculpt edits on stroke finish, and active mesh supplier for export/saving).
- 2026-09-17T00:39:00Z: Build and linter verified (`npm run build` bundled cleanly in 4.12s, `npm run lint` 0 errors, `cargo check` 0 errors).

## Validation

- Passed: `cargo check` in `genie3d-app/src-tauri` (exit code 0).
- Passed: `npm run build` in `genie3d-app` (exit code 0).
- Passed: `npm run lint` in `genie3d-app` (exit code 0, 0 errors).
- Passed: `python tests/test_project_container.py` (exit code 0, 5/5 test suites passed).
- Passed: `/project/check-collision` endpoint test client verified non-existence and auto-increment candidate generation.

## Recovery / next action

All mock placeholders eliminated and dynamic logic wired. Ready for walkthrough.
