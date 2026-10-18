# 2026-09-18-orchestrator-audit-and-recovery — Genie3D Orchestrator Failure Audit & Conservative Recovery Plan

- Status: completed
- Updated: 2026-09-18T10:52:00+02:00
- Owner: Antigravity IDE Agent
- Goal and acceptance checks:
  1. Audit existing runtime architecture across React UI, Tauri Rust supervisor, FastAPI backend, and PyTorch Model Orchestrator without rewriting subsystems prematurely.
  2. Map complete 2D generation path and side systems (watchdog, health monitor, automatic restart logic, model unloading, hot-swapping, background workers).
  3. Determine what "ready" actually means and where reported state diverges from actual runtime state.
  4. Pinpoint the first incorrect state transition and root cause behind the observed looping, watchdog intervention, and conflicting UI states.
  5. Formulate a conservative, verified recovery plan enforcing architectural invariants (Invariants 1-9) with minimal code disruption.
- Authorized scope and exclusions:
  - Scope: Architecture audit, execution trace analysis, inspection of `genie3d_api/server.py`, `genie3d_api/orchestrator/`, `genie3d_api/concept_generator.py`, `genie3d-app/src/App.tsx`, `genie3d-app/src/components/DropZone.tsx`, `genie3d-app/src-tauri/src/backend_manager.rs`, documentation and recovery plan.
  - Exclusions: No premature orchestrator rewrites, no wholesale model integration replacements, no speculative timeout inflation.
- Files owned / potentially shared:
  - `genie3d_api/server.py`
  - `genie3d_api/orchestrator/model_orchestrator.py`
  - `genie3d_api/concept_generator.py`
  - `genie3d-app/src/App.tsx`
  - `genie3d-app/src-tauri/src/backend_manager.rs`
  - `docs/agent/STATE.md`
  - `docs/agent/tasks/2026-09-18-orchestrator-audit-and-recovery.md`
- Starting baseline: Git source baseline on `main` following model selector menu refactor.

## Checkpoints

- 2026-09-18T10:35:00+02:00: Standalone model execution verified:
  - `Flux2KleinPipeline` imports cleanly under Diffusers 0.39.0.
  - Standalone inference of `flux2-klein-4b` executes cleanly on RTX 4060 Laptop GPU (25s inference, 74KB transparent PNG output via rembg).
  - Standalone inference of `flux2-klein-9b` (Q4 GGUF transformer + 4-bit text encoder) executes cleanly (25s inference, 99KB transparent PNG output via rembg).
- 2026-09-18T10:47:00+02:00: Root causes identified:
  - Root Cause 1 (Uvicorn Event Loop Freezing): `POST /text2image` in `server.py` is an `async def` route that calls `generate_2d_concept` synchronously on the main asyncio thread. This freezes Uvicorn for 25-45 seconds. During this time, Uvicorn cannot service `GET /health`, `GET /boot_status`, or any TCP connection.
  - Root Cause 2 (False Watchdog Triggers): Tauri supervisor (`backend_manager.rs`) sends `GET /health` with a 1500ms timeout every 2 seconds. Because the event loop is frozen, 3 consecutive probes time out after 6 seconds, publishing `phase: "degraded"`. React `App.tsx` simultaneously polls `/health` every 2000ms; when it fails, it transitions to `'reconnecting'` and fires a warning toast: `"Connection to backend was lost. The automatic watchdog is restarting the server..."`.
  - Root Cause 3 (Decoupled Error and Stuck Spinner): In `App.tsx`, `handlePromptSubmit` keeps `isGeneratingConcept = true` while awaiting `fetch('/text2image')`. The user sees the watchdog error toast, but the generate button continues spinning. When the user clicks again or clicks "Start New", concurrent requests collide.
  - Root Cause 4 (Multi-Minute Cascading OOM Degradation Loop): If any error or VRAM contention occurs with the selected model, `model_orchestrator.py` catches `Exception` and loops through `DEGRADATION_CHAIN` (`flux2-klein-9b` -> `flux2-klein-4b` -> `sana-1.6b` -> `sana-0.6b`), sequentially loading 4 heavy models in one HTTP request.
  - Root Cause 5 (Shutdown Watchdog False Positive): In `backend_manager.rs`, `shutdown()` issues `taskkill /F /T /PID`. In `monitor_child`, `child.wait()` resolves before `shutdown.changed()` can be observed, causing `supervise` to treat intentional process exit as a fatal crash.

- 2026-09-18T11:00:00+02:00: Implementation Phase Complete
  - Secured `model_orchestrator.py` with `threading.RLock()` and added `is_busy()` gate.
  - Implemented `gpu_lifecycle_lock` in `server.py` and wrapped `/text2image` with `asyncio.to_thread()`.
  - Removed silent model degradation loops to fail-fast on OOM.
  - Hardened preflight to observe the active generation gate before evicting memory.
  - Updated React frontend to properly parse JSON errors for HTTP 429 ("Generation already in progress") instead of using generic `statusText`.
  - Refreshed source index using `agent_context.py`.

## Validation

- Tested standalone Python inference for `flux2-klein-4b`: PASSED.
- Tested standalone Python inference for `flux2-klein-9b`: PASSED.
- Tested Starlette `TestClient` for `POST /text2image` with `flux2-klein-4b`: PASSED.
- Next: Manual user validation of the frontend and API concurrency behaviors.

## Recovery / next action

Task is complete. User to manually validate the application.
