# Reconstruction memory lifecycle

- Status: implemented; native/GPU acceptance pending
- Owner: Codex /root
- Updated: 2026-10-09
- Goal: release app-owned RAM between reconstruction stages and on failure; replace blind retry guidance with measured recovery information.
- Scope: reconstruction worker lifecycle, stage ownership, focused regression checks and relevant documentation. Preserve geometry settings and existing unrelated work.
- Baseline: branch recovery/test-tree-candidate-3; extensive pre-existing changes including isolated_worker.py, fusion_engine.py, gen_runner.py and server.py. No Git recovery or cleanup.
- Potential files: genie3d_api/isolated_worker.py, fusion_pipeline.py, fusion_engine.py, tests/test_isolated_worker.py; refine scope after inspection.

## Checkpoints

- Read mandatory rules, state, operations, Fusion contract and task workflow. Git status and branch inspected. Overview packet exceeded its default budget (53967 > 24000); no packet was exported.
- Screenshot warning located in isolated_worker.py: a 768 MiB global available-RAM guard aborts Fusion workers. This is not evidence of the source of the reported post-crash RAM growth.

## Validation

- 12 isolated-worker tests passed, including nested crash/cancellation release, resource typing, measured wait/recovery/timeout/cancellation.
- Ownership test passed (both upload and borrowed-photo cases), proving release before worker launch and after failure. First sandbox run failed on temporary-directory permissions; approved unsandboxed rerun passed.
- Five model-free Fusion integration tests passed, including generation-before-alignment and no resource-error fallback.
- One scene disposal regression passed (shared geometry/materials/textures and ImageBitmap released once). Initial Node subprocess test hit sandbox EPERM; `--test-isolation=none` passed.
- Frontend production build passed after correcting empty typed-array reset types. Existing bundle-size and manifold node:module warnings remain.
- Python syntax checks passed. No GPU inference, native restart, or repeated-run memory acceptance performed.
- Three focused frontend tests passed (scene disposal and existing viewport performance contracts).
- Final frontend build passed with approved access to linked node_modules cache after sandbox EPERM. Scoped diff check passed; whole-tree diff check found an unrelated pre-existing trailing blank line in test_project_library.py, left unchanged.
- Initial release desktop build passed in 63 seconds. Running desktop uses target/debug/app.exe and was left open. Final incremental release build incorporates the lazy editing-table change; result recorded below.
- Final release build passed in 35.97 seconds: genie3d-app/src-tauri/target/release/app.exe. Final context refresh/check passed (223 fingerprints). No native restart or GPU acceptance claim.

## Implementation checkpoint

- Added API owner release before reconstruction; retained orchestrator locking and existing final cleanup.
- Persist all prior paths before alignment so heavyweight model loads do not overlap accumulated candidate meshes/evaluation arrays.
- Added 15-second cancellable memory settlement wait with measured available RAM and explicit 1.5 GiB launch reserve. This is not a stage peak estimate. Kept 768 MiB emergency guard.
- Introduced ReconstructionResourceError across worker protocol, separate from quality fallback; memory guard reports post-cleanup availability.
- Live read-only process inspection found the app WebView at about 4.3 GiB private commit / 1.4 GiB RSS and API at about 1.7 GiB private commit. These are a snapshot, not proof of a leak or full attribution of the reported increase.
- Viewer fixes: exclusively owned GLTF loads, late-arrival disposal, geometry/material/texture/ImageBitmap disposal and cleared editor arrays. Applied React best-practices review to effects and ownership. Changed FusionInspector.tsx, Viewport3D.tsx, new disposeScene.ts and scene-memory.test.mjs in addition to backend files/tests.
- Existing source changes remain preserved; no Git mutations or app/process termination performed.
- Removed unused boundary/component tables from viewport initialization. Smoothing adjacency now builds on first Smooth use and invalidates on geometry changes, avoiding eager per-vertex JavaScript tables while viewing.

## Recovery / next action

### Follow-up: repeated failure after lifecycle fixes

- Read-only latest job status and preserved stage manifests inspected after user reported another reserve stop. Latest job completed DA3 for five photos, then failed during first Hunyuan 2.1 candidate generation. Settings: 256 extraction, 40 steps, no texture. No prior mesh exported. This is not evidence of candidate accumulation or a higher extraction setting causing this failure.
- Latest stage log: 7.93 GiB system available before first candidate; emergency guard fired; 7.80 GiB available after owned-worker cleanup. Confirms new cleanup/error code is active and substantial release occurs. System-wide availability is not an exact worker allocation measurement.
- Actual configured Hunyuan pipeline matches inspected local source. Loader constructs on CPU and enables sequential model CPU offload for CUDA; thus substantial host RAM is intentional even with GPU inference. Specific allocation responsible for this peak remains unprofiled. Do not lower reserve based on speculation or claim CPU offload itself is newly introduced.
- Next engineering action: profile first-candidate loader/offload/inference allocation peaks, including private commit and CUDA usage, in a bounded worker. Previous lifecycle fixes do not establish that an individual candidate fits. No new model run or reserve change was performed during this diagnosis.

- Next runtime step: save current project and restart into the rebuilt release via normal launch, then measure reconstruction plus preview switching with available RAM and per-process private commit. Do not claim this completes all RAM handling: stage peak estimation and within-stage allocation peaks remain unmeasured. Mixed pre-existing changes require a scoped Git Guardian commit review.
