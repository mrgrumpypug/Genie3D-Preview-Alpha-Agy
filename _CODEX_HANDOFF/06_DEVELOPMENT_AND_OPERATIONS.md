> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 06 — Development, Operations & Troubleshooting Guide

**Target Audience:** Codex, DevOps Engineers, Contributing Developers  
**Platform:** Windows 11 (PowerShell), CUDA 12.x, Tauri v2  

---

## 1. Environment Prerequisites

- **Operating System:** Windows 11 (64-bit).
- **Terminal Shell:** **PowerShell 7+ or Windows PowerShell 5.1**.
  > [!IMPORTANT]
  > Always chain commands in PowerShell using the semicolon `;`. The `&&` operator from Bash/CMD is not reliably supported in older PowerShell runtimes.
- **Python Environment:** Python 3.10 to 3.14 located at:
  `C:\Genie3D hunyuan v2.1\venv\Scripts\python.exe`
- **Hardware GPU:** Dedicated NVIDIA CUDA GPU with $\ge 8$ GB VRAM (RTX 3060, 3070, 3080, 4060, 4070, 4080, 4090).
- **Node.js:** Node.js v20+ and npm.
- **Rust Toolchain:** `rustc` and `cargo` installed via `rustup` (required for Tauri desktop compilation).

---

## 2. Launching & Managing the Application

### 2.1. Standard Production Mode
Run the master PowerShell launcher from the project root:
```powershell
.\launch.ps1
```
Behind the scenes, this script executes:
1. **Pre-flight Cleanup**: Sweeps port `8765` and terminates any orphaned `app.exe` or `python.exe` processes from previous crashed sessions.
2. **Build Verification**: Checks timestamp differences between `genie3d-app/src` and the compiled `app.exe`. Rebuilds automatically if changes are detected.
3. **Backend Initialization**: Spawns `genie3d_api.server:app` under Uvicorn and polls `http://127.0.0.1:8765/health` until ready.
4. **Desktop App Launch**: Spawns the compiled Tauri native window.
5. **Active Watchdog**: Monitors the backend PID. If the API crashes while the window is open, it automatically restarts it.
6. **Guaranteed Cleanup**: When the Tauri window closes, the script gracefully terminates the backend and frees GPU VRAM.

### 2.2. Development Mode (Hot Reloading)
For rapid frontend iteration with Vite hot module replacement:
```powershell
.\launch.ps1 -Dev
```
Starts the FastAPI backend and launches Vite dev server at `http://localhost:1420`.

### 2.3. Force-Kill & Port Sweep
If a process hangs or port 8765 is locked:
```powershell
.\launch.ps1 -Kill
```

---

## 3. Verification & Testing Commands

### Backend Automated Test Suite
Run the verified unit and integration test scripts using the project Python environment:
```powershell
# Test progressive tiered segmentation (Tier 0 alpha, Tier 1 proposal, Tier 2 crop, Tier 3 plinth guard)
.\venv\Scripts\python.exe tests/test_tiered_pipeline.py

# Test FastAPI endpoint contracts (/pipeline/prewarm, /segment/tier1_proposal, /segment/tier2_cropped)
.\venv\Scripts\python.exe tests/test_api_endpoints.py
```

### Frontend TypeScript & Bundle Build
```powershell
cd genie3d-app
npm run build
```
Confirms clean TypeScript compilation (`tsc -b`) and asset bundling with zero errors.

---

## 4. Known Hurdles & Battle-Tested Solutions

### Hurdle 1: Windows File Lock on `app.exe` during Build
- **Symptom:** Running `npx tauri build` or `.\launch.ps1 -Build` throws:
  `error: failed to remove file target\release\app.exe: Access is denied. (os error 5)`.
- **Root Cause:** Windows locks executing `.exe` binaries in memory; a previous instance of `app.exe` was still running.
- **Solution:** Terminate running app instances first:
  ```powershell
  Get-Process -Name app -ErrorAction SilentlyContinue | Stop-Process -Force
  ```
  Or simply execute `.\launch.ps1 -Kill`.

### Hurdle 2: Framer Motion Overriding CSS Transforms
- **Symptom:** Developer Tools modal refused to drag smoothly or snapped back to its initial position.
- **Root Cause:** Framer Motion compiles `animate={{ y: 0, scale: 1 }}` into an inline `transform: translateY(0px) scale(1)`, constantly stomping over React `style={{ transform: translate(...) }}` on every frame.
- **Solution:** Replaced `transform: translate(...)` with direct viewport coordinate properties:
  `style={{ position: 'fixed', left: position.x, top: position.y }}` and handled pointer events directly with boundary clamping.

### Hurdle 3: Port 8765 Zombie Processes
- **Symptom:** Starting the API fails with `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8765): only one usage of each socket address is normally permitted`.
- **Root Cause:** A previous Python crash left an orphaned Uvicorn sub-process holding the socket.
- **Solution:** `launch.ps1` includes an automatic TCP connection sweeper:
  ```powershell
  $conns = Get-NetTCPConnection -LocalPort 8765 -ErrorAction SilentlyContinue
  foreach ($c in $conns) {
      if ($c.OwningProcess -gt 0) { Stop-Process -Id $c.OwningProcess -Force }
  }
  ```

### Hurdle 4: PyTorch CUDA Out of Memory (OOM)
- **Symptom:** Hunyuan3D volume decoding crashes with `torch.cuda.OutOfMemoryError: CUDA out of memory`.
- **Root Cause:** Segmentation model (SAM 2.1 or BiRefNet) remained resident in GPU memory when Hunyuan3D began allocating volume tensors.
- **Solution:**
  1. Strict eviction protocol: `torch.cuda.empty_cache()` and `gc.collect()` run after every segmentation request.
  2. On GPUs with $\le 8$ GB VRAM, octree resolution is locked to `128` by default and mesh upscaling is performed on the CPU using PyMeshLab.

