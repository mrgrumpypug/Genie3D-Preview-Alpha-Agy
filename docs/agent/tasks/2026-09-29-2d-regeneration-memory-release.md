# 2026-09-29-2d-regeneration-memory-release — Make first 2D regeneration reliable and release host RAM safely

- Status: complete
- Updated: 2026-09-29T19:18:21+02:00
- Owner: /root
- Goal and acceptance checks: a 2D regeneration request should either complete on the first attempt or return one actionable error without terminating the backend; model teardown must release model-owned host RAM without racing the active request; focused backend/frontend regression tests and context checks pass.
- Authorized scope and exclusions: inspect and change only the active 2D regeneration request, model orchestration/unload lifecycle, backend supervision interaction, focused tests, and required maintained docs. Preserve unrelated working-tree changes. Do not stop or relaunch the user's app until process ownership and operations guidance are checked.
- Files owned / potentially shared: `genie3d_api/server.py`, `genie3d_api/orchestrator/model_orchestrator.py`, relevant FLUX adapter code/manifests, `genie3d-app/src/components/SegmentView.tsx`, focused tests, `CHANGELOG.md`, `docs/agent/STATE.md`. All already-modified shared files must be re-read immediately before edits.
- Starting baseline: branch `recovery/test-tree-candidate-3`; working tree has extensive pre-existing tracked and untracked changes, including all likely request-path files. No reset, restore, cleanup, or unrelated rewrite is authorized.

## Checkpoints

- Read `MANDATORY.md`, `AGENTS.md`, `docs/agent/STATE.md`, the context index, workflow skill, and prior reroll/orchestrator task records.
- User evidence: first regeneration reports the FLUX 4B 4 GiB available-RAM guard while system RAM reads about 15.1/16 GiB; afterward RAM falls to about 8.1/16 GiB, the backend exits/restarts, and the next request reports `Failed to fetch`. A later retry succeeds. This suggests teardown is occurring too late or via a fatal failure path, and requests are not restart-aware.
- Source root cause: `gen_runner.release_generation_models()` called `ModelOrchestrator.purge_gpu_memory()` and then performed another allocator/working-set cleanup, while the manual endpoint invoked both entrypoints. A single lifecycle transition could therefore repeat model unload, garbage collection, CUDA IPC cleanup and Windows working-set trimming. FLUX then sampled its available-RAM floor only once, immediately after that teardown.
- Implemented one cleanup topology: the orchestrator owns the complete cleanup pass and calls a mesh/enhancement owner-only helper; the public generation cleanup delegates once to the orchestrator. Automatic transitions no longer use Windows working-set trimming, while the explicit idle-memory endpoint retains its guarded process-local trim.
- FLUX RAM preflight now retries only the minimum-available-RAM decision for at most two seconds after cleanup; explicitly unavailable models and all other unsupported decisions still fail immediately. Partially initialized adapters purge their own members, and failed candidates no longer trigger multiple full cleanup passes.
- Added a frontend request helper that retries only a transport failure: it waits for `/health`, then resubmits the same `FormData` once. SegmentView supplies an explicit seed so the retry is deterministic. HTTP errors, including memory preflight responses, remain visible and are not retried.

## Validation

- Passed: Python compile for the five modified backend modules.
- Passed: `python tests/test_reference_memory_preflight.py` (2 tests).
- Passed: `python tests/test_generation_lifecycle.py` (5 tests, including single-pass cleanup delegation).
- Passed: `python tests/test_memory_cleanup.py` (3 tests; expected Starlette/httpx deprecation warning only).
- Passed: `node --test --test-isolation=none tests/reference-generation-request.test.mjs tests/generation-history.test.mjs` (16 tests; expected simulated save-error logging only).
- Passed: complete `node --test --test-isolation=none tests/*.test.mjs` frontend suite (56 tests; expected simulated save-error logging only).
- Passed: `npm run lint` with pre-existing warnings only; no new warning points at the request helper.
- Passed elevated after sandbox build-info write denial: `npm run build` (existing browser-externalization and chunk-size warnings only).
- Passed again with the workspace runtime: `venv` Python compile plus all 10 focused backend tests (expected Starlette/httpx deprecation warning only).
- Passed: targeted `git diff --check` and `python scripts/agent_context.py check` after reviewed fingerprint refresh (184 fingerprints).
- Not run: live FLUX generation, native supervised crash/restart, or loaded-model RAM measurement. The user's existing app/backend processes were not stopped or replaced.

## Recovery / next action

Restart/rebuild the desktop app so it loads these Python and frontend changes, then run one 2D regeneration immediately after a completed mesh job while watching RAM and supervisor status. Capture the supervisor exit code/backend log if the process still exits; the screenshot proves an exit occurred but does not identify its native/OS cause.

## Handoff / completion

- Complete in source and focused verification. The repeated cleanup defect and retry gap are fixed; live GPU/native acceptance remains explicitly pending.
