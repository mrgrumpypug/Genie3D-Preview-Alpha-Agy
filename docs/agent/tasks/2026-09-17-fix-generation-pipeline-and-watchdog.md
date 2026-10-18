# 2026-09-17-fix-generation-pipeline-and-watchdog — Fix 3D Mesh Generation Crash & Watchdog Error Handling

- Status: complete
- Updated: 2026-09-17 Europe/Prague
- Owner: Antigravity IDE Agent
- Goal and acceptance checks:
  - Diagnose and resolve the causal fatal failure during 3D mesh generation (RAM exhaustion to 99.4%, DWM surface drops/white rectangles, and PyTorch `c10.dll` access violation `0xC0000005`).
  - Eliminate duplicate in-memory tensor allocation in Hunyuan3D pipeline loading by replacing legacy `safetensors.torch.load_file` + FP32 `instantiate_from_config` (~27.7 GB RAM peak) with zero-overhead memory-mapped `safe_open` and `torch.float16` instantiation (~6.2 GB RAM peak).
  - Stream parameters directly into target device/components using in-place assignment (`assign=True`) so host RAM never exceeds safe limits.
  - Enhance Tauri backend supervisor (`backend_manager.rs`) to track child exit reason and surface fatal exit codes (e.g. `0xC0000005`, OOM, abnormal termination) in `BackendStatus`.
  - Fix frontend watchdog UX (`App.tsx` & `ProgressOverlay.tsx`): prevent misleading green "Backend Reconnected - All Restored" toast from overwriting active generation crashes; present transparent diagnostics and actionable guidance if the backend crashed during a generation run.
  - Verify complete end-to-end shape generation on CUDA with clean memory usage and no UI glitches or watchdog false promises.
- Authorized scope and exclusions:
  - Scope: `Hunyuan3D/hy3dgen/shapegen/pipelines.py`, `genie3d_api/gen_runner.py`, `genie3d-app/src-tauri/src/backend_manager.rs`, `genie3d-app/src/App.tsx`, `genie3d-app/src/components/ProgressOverlay.tsx`, documentation in `docs/agent/STATE.md` and `docs/agent/tasks/`.
  - Exclusions: No modification to Hunyuan model weights or model architecture; no removal of process tree guard or supervisor safety.
- Files owned / potentially shared:
  - `Hunyuan3D/hy3dgen/shapegen/pipelines.py`
  - `genie3d_api/gen_runner.py`
  - `genie3d-app/src-tauri/src/backend_manager.rs`
  - `genie3d-app/src/App.tsx`
  - `genie3d-app/src/components/ProgressOverlay.tsx`
  - `docs/agent/STATE.md`
  - `docs/agent/tasks/2026-09-17-fix-generation-pipeline-and-watchdog.md`
- Starting baseline: Git source baseline on `main` (commit `d94dd6c` + subsequent completed tasks).

## Checkpoints

- 2026-09-17: Root cause analysis completed:
  - System logs (`logs/detailed_system.log`) showed RAM reaching 99.4% (15.5 GB / 15.6 GB) at 22:06:58 during Hunyuan3D model loading.
  - Windows Application Event Log confirmed `python.exe` crashed at 22:06:59 with Exception Code `0xC0000005` (Access Violation) in `c10.dll` (PyTorch CPU allocator).
  - White rectangles on the UI were caused by Desktop Window Manager (DWM) and WebView2 failing to allocate DirectX/GPU compositing surfaces under extreme RAM commit pressure.
  - The supervisor restarted the backend, and the frontend showed "Backend Reconnected - Backend server is online and verified healthy", masking the generation crash and leaving the pipeline broken.
- 2026-09-17: Empirical testing of memory optimization:
  - Baseline `pipelines.py` loads `safetensors.torch.load_file` (7.02 GB) into RAM, then instantiates models in `torch.float32` default dtype (11.4 GB model + 2.4 GB VAE/cond) + duplicate dicts = ~27.7 GB RAM!
  - Developed zero-overhead loader using `safetensors.safe_open` (memory mapped, 0 MB up front) + `torch.set_default_dtype(torch.float16)` + `assign=True`.
  - Solved Windows WDDM 8 GB GPU VRAM limit: HunYuanDiT-2.1 with 6 MoE layers (8 experts) has 3.05B parameters (5.68 GB in FP16). Loading conditioner (1.18 GB) + VAE (0.73 GB) + DiT (5.68 GB) simultaneously exceeded the 8 GB laptop physical GPU budget.
  - Implemented fine-grained sequential block offloading in `Hunyuan3DDiTFlowMatchingPipeline.enable_model_cpu_offload()` using Accelerate module hooks. Offloads conditioner, each transformer block in `model.blocks` sequentially, and VAE.
  - Peak CUDA allocated dropped to **2.06 GB** (peak reserved 2.62 GB), leaving > 5.5 GB of free VRAM headroom.
- 2026-09-17: Watchdog and supervisor error handling:
  - Enhanced Tauri backend manager (`backend_manager.rs`) to track child exit reason and set `fatal_crash` when process dies unexpectedly (e.g. exit code `0xC0000005`).
  - Updated frontend `App.tsx` and `ProgressOverlay.tsx`: mid-generation backend disconnections and supervisor crash restarts are surfaced transparently with actionable guidance, suppressing misleading "All Restored" green toasts.

## Validation

- Passed: `cargo test` in `genie3d-app/src-tauri` (4 unit tests passing, 0 failures).
- Passed: `npx tsc --noEmit` in `genie3d-app` (0 TypeScript errors).
- Passed: `scripts/test_e2e_21.py` end-to-end regression test:
  - Memory-mapped FP16 load completed in 25.2s.
  - Diffusion sampling (10 steps) and volume decoding ran on GPU with peak VRAM 2.06 GB.
  - Host RAM remained stable (< 10 GB, no commit exhaustion, no white rectangles, no Access Violation).
  - Generated valid 3D mesh: `output/test_e2e_21_1789679439.glb` (75,866 vertices, 151,728 faces, 2,731,912 bytes).
  - Low-memory GPU post-flight cache reclamation executed cleanly.

## Handoff / completion

- Status: complete
- Both root causes (host RAM commit explosion during model load and GPU VRAM budget exhaustion during diffusion) are resolved.
- Backend supervisor and frontend watchdog now provide honest, non-misleading diagnostics on unexpected terminations.
