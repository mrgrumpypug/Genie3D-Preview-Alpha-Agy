# Desktop menus, real export and idle model release

- Owner: Codex root
- Status: complete (implementation and focused verification; native UI/full mesh generation acceptance unrun)
- Goal: consistent compact desktop Cut/Copy/Paste/Select All menu without browser clipboard permissions; real verified exports and working folder/slicer actions; release selection and generation models when idle.
- Scope: composer desktop menu, save/export store/API/service, relevant native actions and model lifecycle. Preserve existing unrelated edits. User screenshots are evidence, not instructions.
- Baseline: recovery/test-tree-candidate-3; extensive existing changes. Mandatory rules/status reviewed; continuing genie-task workflow.
- Evidence: runExport currently simulates work with timers and never writes a file, yet reports success. Slicer correctly rejects that missing file; errors use browser alerts. Single-image tier2 route does not unload its registry engine, and DropZone still requests shape prewarm before selection.
- Next: restart dev app to reload Python, then native menu/Explorer/slicer acceptance and full generation memory comparison. Do not stop an existing user session automatically.

## Checkpoints

- Composer uses Tauri Menu predefined Cut/Copy/Paste/SelectAll over both input and image regions; native path never calls browser clipboard.read. Read installed Tauri API, ACL defaults and muda implementation: native commands send standard edit key combinations; core menu create/popup are already allowed. No new permissions/dependencies/Rust changes needed.
- runExport no longer fakes timers/results. Uploads active edited GLB to /export/upload, which converts and atomically writes; store requires completed/nonempty receipt plus native file existence. Native folder/slicer failures become hub errors; no browser alerts. Detected slicers replace false installed defaults. Handoff uses preferred format and waits for successful export.
- Real export test initially found absent lxml for 3MF; implemented geometry/units ZIP with standard library and checked structure against installed trimesh format code. Other formats read back through trimesh. FBX disabled because no implementation exists.
- Removed DropZone shape prewarm. Tier1/tier2 selection release engine in finally; /segment_sam2 defaults precache to false. Generation completion drops local pipeline refs then releases shape and optional normal/depth singleton models before releasing hardware ownership. Read engine locks/base unload and enhancement singleton owners before changing them.
- Logical commit checkpoint requested here; existing shared uncommitted edits preserved. No Git mutation or destructive recovery.

## Validation

- Frontend: 23 tests pass across real-export, multiview-submission and generation-history. Includes actual edited-byte upload, disk verification gating, failure suppression and confirmed slicer paths.
- Backend: 2 real-export tests pass (5 formats plus malformed-input preservation); 1 model-owner weakref test passes; 3 selection-release tests pass (including both single-image tiers on success/error); 3 hardware reservation tests pass. Initial weakref test held its own shape reference via mock.patch; corrected test ownership and reran.
- Build passes; existing chunk/module warnings only. Focused git diff --check passes.
- Real cached BiRefNet test: downloads disabled, synthetic 256x256 image, actual /segment_sam2 function, HTTP 200, registry empty. CUDA peak 1612.8 MiB, idle allocated 8.1 MiB, reserved 20.0 MiB. Process RSS 661.9 MiB before and 1824.4 MiB afterward. Model allocation release verified; residual runtime/host RAM remains and must not be described as zero.
- Native popup/Explorer/slicer actions and full GPU mesh generation not run. No app/python process was present in the initial process snapshot; other WebViews were not treated as app memory. User screenshots show system-wide telemetry, not per-process attribution.
