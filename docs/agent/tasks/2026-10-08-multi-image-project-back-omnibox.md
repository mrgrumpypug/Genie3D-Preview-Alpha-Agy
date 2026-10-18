# 2026-10-08-multi-image-project-back-omnibox — Fix back button navigation for multiple image projects

- Status: active
- Updated: 2026-10-08T13:07:00Z
- Owner: Antigravity
- Goal and acceptance checks:
  1. Opening a multiple image to mesh project and clicking the "Back" button in the 3D viewport returns to the initial Omnibox in DropZone rather than showing the 2D concept generation animation in SegmentView.
  2. The initial Omnibox displays the original source files staged with their thumbnails and settings.
  3. Multiple image project persistence properly packages all original source images into the `.genie3d` container and restores them upon import.
  4. Existing projects without embedded multi-file archives cleanly resolve their source files via reconstruction cache or media library without hardcoded filenames.
  5. Frontend and backend tests pass.
- Authorized scope and exclusions:
  - Scope: `genie3d-app/src/App.tsx`, `genie3d-app/src/components/DropZone.tsx`, `genie3d-app/src/store/useProjectStore.ts`, `genie3d_api/server.py`, `genie3d_api/project_service.py`.
  - Exclusions: No unrelated refactoring or changes outside the multi-image project workflow.
- Files owned / potentially shared:
  - `genie3d-app/src/App.tsx`
  - `genie3d-app/src/components/DropZone.tsx`
  - `genie3d-app/src/store/useProjectStore.ts`
  - `genie3d_api/server.py`
  - `genie3d_api/project_service.py`
- Starting baseline:
  - Branch `recovery/test-tree-candidate-3`

## Checkpoints

- Investigated issue: when opening a multi-image project, `conceptIterations` is empty and `multiFiles` was not stored in project state. Clicking Back in Viewport3D transitioned to `view: 'segment'`, where `SegmentView` displayed a permanent 2D concept generation animation because no active concept exists.
- Designed complete resolution:
  - Support multi-image persistence in `.genie3d` container (`multi/` entries and manifest).
  - Add `multiFiles` to `useProjectStore` and import/save pipelines.
  - Generic media resolver for existing projects using input count and sequence clustering.
  - Route Back button in multi-image projects to `view: 'drop'` with files staged in `DropZone`.
  - Fixed transition from DropZone to MultiImageInput: prevented handleContinueImages from clearing stagedFiles during multiview intake, guarded onStagedFilesChange against wiping state.multiFiles after navigation, added initialFiles sync and genie:load-media event listener in MultiImageInput, and eliminated the zero-image hang at "Preparing subject selection...".
- Verified: all 69 frontend unit tests and 7 backend tests pass; TypeScript compiles with zero errors; production build succeeds.
