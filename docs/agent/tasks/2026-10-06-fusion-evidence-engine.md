# Fusion evidence engine

- Status: active
- Owner: Codex /root
- Goal: implement the approved evidence-driven Fusion plan, with geometry and texture validation on overlapping and sparse sets; local 8 GB GPU / 16 GB RAM.
- Scope: reconstruction engine, worker lifecycle, routing, model capability reporting, project persistence, reconstruction UI, focused tests and benchmarks. No unrelated cleanup or vendor rewrites.
- Baseline: recovery/test-tree-candidate-3; independent Git Guardian snapshot `26e72dfa3f60211ccb5e0150bfaa163fa5cd8fca`, ref `refs/autosave/fusion-engine-baseline`. Existing dirty files preserved, not claimed as this task's changes.
- Shared source: fusion_pipeline.py, isolated_worker.py, gen_runner.py, server.py, project_service.py and reconstruction UI. Re-read before changes.
- Decisions: detailed static assets, textures and geometry equally important; both sparse and overlapping sets; varied synthetic fixtures plus preserved real van. New path experimental until real hardware acceptance passes.

## Checkpoints

- Read-only audit confirmed first-view prior, no iterative evidence loop, car-specific deformation, ignored texture/upscale options, and VGGT selection executing DA3. Existing GPU claims are historical, not rerun evidence.
- Baseline snapshot verified before edits. Initial sandbox Git shell failed; approved Guardian retry succeeded.
- Implemented evidence contracts, calibration math, distinct-photo agreement, CPU rasterization, generic prior alignment, bounded SDF proposals and per-view acceptance. Kept legacy deformation function for comparison.
- Implemented sequential two-seed priors, persistent artifacts, photo texture baking with generated fallback, optional project reconstruction archives, read-only support viewer and add-photo intake. Integration verification remains active.
- 2026-10-06: first real four-photo GPU run completed in 444.59 s, 34,084 vertices, watertight. SDF proposal failed per-view fidelity gates and was correctly rejected. This is a working fallback, NOT demonstrated reconstruction-quality improvement. GPU returned to idle after workers exited.
- Synthetic initial benchmark: 40/40 closed meshes across five objects and 2/4/8/20 views; objective regressions observed. These are analytic fixtures, not learned-model acceptance. Nine geometry unit tests pass. Frontend build passed before final inspector wiring; repeat required.
- Texture preflight initially misidentified an incomplete full Hugging Face snapshot; corrected to inspect only the required paint/delight subfolders. Both cached components are available.
- 2026-10-07: complete textured run `output/verification/5bfe251e-3e49-48b4-8bc9-7aa18bf339d2.glb` finished in 299.68 s with cached priors, 2048 atlas and 30.69% photo texels. Sampled tree RSS 8.10 GiB, device usage 7,068 MiB; free RAM fell to ~9 MiB. Memory gate FAILED; no inference worker remained after completion.
- Visual orbit inspection found the numerically improved surface had jagged patches. Superseded this implementation with regularized displacement, local triangle-altitude/edge bounds and triangle-distortion rejection. Keep its artifacts for comparison, not as the preferred result.
- Corrected cached run `output/verification/b344b6a9-636a-4018-b682-a817ff258ad6.glb` finished in 108.09 s, 30.73% photo texels, neutral unsupported color, ~0.68 GiB sampled tree RSS / 91 MiB device usage / 0.915 GiB minimum available RAM. No new evidence/prior model inference. Print derivative was withheld due to a small ambiguous shell. CPU contact sheet: `output/verification/fusion-final-contact-20261007.png`.
- Added model/engine/config/texture fingerprints, actual upstream paint seeds, sampled resource accounting, source RGB disk cache, in-sample texture reprojection errors, portable result/print artifacts and immutable reconstruction identities.
- Corrected add-photo seed/settings restoration, project source identity remapping and failed-import cleanup. Mesh-only saves no longer advertise absent reconstruction sources. Successful-route integration verifies preserved 1800x900 source resolution and applied texture/seed/previous-state controls.
- Alternative runtime: separate Python 3.11.16, Torch 2.14.1+cu130, RoMa 0.1.2, PyCOLMAP 4.2.1 and pinned MoGe v3 import successfully. Six real matching pairs found; original camera solve failed. Bounded track merging from cached pairs registered 2/4 photos and 35 points (0.467 px mean reprojection error). Incomplete registration rejects before MoGe loading. NOT promoted; MoGe inference/memory/fidelity not verified.
- Maintained blueprint/status now in `docs/agent/GENIE_FUSION_PLAN.md`. Latest benchmark artifacts: `output/verification/fusion-benchmark-final-20261007`. 40 exact-prior proposals rejected, preserving better geometry; four of five imperfect-prior categories improve after expanded volume bounds, thin-feature proposal rejected. Synthetic photo-blur test is only a depth-blur proxy.
- Added a labelled prior-only fallback for degenerate calibrated evidence with zero observed coverage, two deterministic candidates and no invented evaluation scores. Integration uses simulated model stages. Added separate print-copy orientation/nesting checks; cavities and separate components preserved in analytic fixtures.
- Actual van archive round trip passed through HTTP import: four source/mask hashes preserved, evidence reloaded, embedded textures/UVs validated, streamed mesh bytes unchanged and reconstruction identity remapped. Artifact: `output/verification/fusion-project-roundtrip-20261007/fusion-roundtrip.genie3d` (82,499,975 bytes). Only output-location configuration and unrelated media-library ingestion were replaced during this diagnostic.
- Added full-504-pixel photo overlays and residual report: `output/verification/fusion-reprojection-20261007.png` and JSON. In-sample silhouette IoU 0.838/0.911/0.909/0.876, median normalized depth residual 0.0317/0.0152/0.0314/0.0180. These compare to estimated depth, not ground truth. Future quality coverage uses triangle-area weighting rather than vertex counts.

## Validation

- Final reviewed documentation refresh/check passed: 206 source fingerprints, generated inventory, local links and entry budget. This is separate from runtime acceptance.
- Geometry/contract tests: 13 passed; texture/export/archive/prior-only integration: 4 passed; routing/control tests: 4 passed. Model stages are mocked only in the prior-failure/API contract cases, explicitly not GPU acceptance.
- Worker tests: 7 passed, including nested cancellation, timeout, typed failure and hard parent crash with descendant PID disappearance.
- Project transfer: 3 passed, including reconstruction remapping and missing-source rollback; existing project-container checks passed earlier.
- Frontend: 21 focused history/multiview tests passed. TypeScript/Vite production build passed; full lint completed with existing warnings. Inspector state resets now use keyed identity and its edited-component lint is clean; a local error boundary contains missing support-mesh failures. Initial restricted build could not write the shared node_modules build cache; approved retry succeeded. Native UI acceptance remains unrun.
- `git diff --check` still reports a pre-existing trailing blank line in `genie3d_api/project_library.py`; left unrelated work untouched. No isolated inference worker remains running.

## Recovery / next action

- Verified-code checkpoint: Git Guardian commit `1d77bd7bc1237781978d2893b8ed7c6542ddc40b`, ref `refs/autosave/fusion-engine-verified-checkpoint`. This captures the implementation and evidence record without changing the working branch or index.
- Active experimental task; do not mark professional-quality acceptance complete. No model job remains running. Preserve all recorded run identities and baseline snapshots.
- Next: native support/add-photo/save/reopen flow; model repeats with sufficient free RAM; additional real objects/held-out photos (user asked asynchronously for existing dataset folders); complete alternative registration/depth and camera-gauge tests; fix print shell ambiguity on the derivative only. Re-run final focused checks and context validation after any further source changes.
