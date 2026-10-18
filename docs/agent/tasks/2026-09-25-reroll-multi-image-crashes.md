# 2026-09-25-reroll-multi-image-crashes — Stabilize 2D reroll and multi-image 3D generation

- Status: complete
- Updated: 2026-09-25
- Owner: /root
- Goal and acceptance checks: the first 2D concept reroll no longer terminates or disconnects the backend; selecting or dropping multiple images opens and submits the multi-image workflow without an immediate app/backend crash; focused regression tests and static checks pass.
- Authorized scope and exclusions: inspect and change only the active React/Tauri/Python generation request paths and focused tests/docs needed for these two defects. Preserve all unrelated working-tree changes. Do not launch or stop application/model processes before reading operations guidance, and do not run heavy GPU inference without a scoped reason.
- Files owned / potentially shared: likely `genie3d-app/src/components/SegmentView.tsx`, `genie3d-app/src/components/MultiImageInput.tsx`, `genie3d-app/src/App.tsx`, `genie3d_api/server.py`, reconstruction/orchestrator code, focused tests, `CHANGELOG.md`, and `docs/agent/STATE.md`. These files may contain pre-existing user/agent edits and must be re-read immediately before patching.
- Starting baseline: branch `recovery/test-tree-candidate-3`; working tree already has extensive tracked and untracked changes, including `App.tsx`, `SegmentView.tsx`, `DropZone.tsx`, project state, `STATE.md`, and `CHANGELOG.md`. No reset, restore, cleanup, or unrelated rewrite is authorized.

## Checkpoints

- Read `MANDATORY.md`, `AGENTS.md`, current state, context index, this repository's workflow skill, and the active generation architecture record. The overview packet exceeded its default size and was not used as evidence.
- Initial evidence: reroll is submitted from `SegmentView.tsx` to `/text2image`; multi-image intake exists in `MultiImageInput.tsx` and submits through `/reconstruct`. Exact failure mechanisms remain under investigation.
- Root cause evidence: `/text2image` used only an asyncio request lock while mesh generation retained hardware in a background thread under a different lock. Either path could therefore allocate or unload over the other. FLUX preflight also treated nearly-full 8 GB VRAM as `Tight` without a minimum available-RAM floor; the inspected machine had only about 1.3 GiB available RAM. Multi-image review rendered original object URLs, forcing WebView to decode all full-resolution photos, and the backend kept full-resolution RGBA sources through foreground preparation.
- Implemented one process-wide hardware reservation shared by FLUX reference generation and Hunyuan mesh workers. Busy races return HTTP 409 and never begin a competing load. Added explicit available-RAM floors to FLUX manifests and Hunyuan 2mv route preflight so unsafe starts fail without terminating the backend.
- Multi-image review now accepts at most eight <=32 MiB images and renders 512-pixel thumbnail blobs. Canonical is the working default because the arbitrary-photo VGGT adapter remains unavailable. Backend intake applies EXIF orientation and bounds sources to 1536 pixels; the worker frames each canonical view to 512 before 2mv inference.
- Reroll failures now parse backend details, reopen the prompt popup, and display the actionable error instead of logging it invisibly. Updated architecture/state/changelog and refreshed generated source fingerprints after review.

## Validation

- Passed: `python -m py_compile genie3d_api/server.py genie3d_api/gen_runner.py genie3d_api/orchestrator/model_orchestrator.py`.
- Passed: `python tests/test_generation_lifecycle.py` (3 tests: reservation acquisition, conflict, and release on validation failure).
- Passed elevated due Windows sandbox temp ACLs: `python tests/test_reconstruction_routing.py` (4 tests, including real multipart normalization and low-memory 409 without job submission).
- Passed: `node --test --test-isolation=none tests/generation-history.test.mjs` (10 tests, including bounded multi-image intake; expected simulated save-error logging remains in output).
- Passed: `npm run lint` with pre-existing warnings only; this task's new lint warnings were removed.
- Passed elevated after sandbox EPERM on TypeScript build-info files: `npm run build` (Vite chunk-size and manifold browser-externalization warnings remain).
- Passed: targeted `git diff --check` for task-owned files and `python scripts/agent_context.py check` (167 fingerprints).
- Not run: live FLUX reroll or Hunyuan 2mv GPU inference/native desktop interaction. The already-running backend was not restarted or stopped because it was not task-owned and did not contain these source edits.

## Recovery / next action

Restart the application/backend so it loads the updated Python and frontend bundle, then exercise one first reroll and a two-view canonical 2mv submission on a machine with the required free memory. If the preflight refuses, close memory-heavy applications; do not bypass the guard.

## Handoff / completion

Complete. The two reported crash paths are guarded at UI intake, API preflight, and shared hardware ownership. Arbitrary unlabeled photographs still require the unfinished VGGT adapter; named front/left/back/right Hunyuan3D-2mv is the supported multi-image route.
