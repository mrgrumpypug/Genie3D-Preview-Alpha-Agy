# Historical Source-Completeness & Path Audit Report: `C:\Genie3D_TREE3_TEST`

> Historical September 22 report. Its shared-junction architecture and acceptance claims do not describe the current checkout. October 17 recovery replaced shared assets with physical local directories. Use [the current Preview Alpha storage/dependency guide](docs/agent/PREVIEW_ALPHA.md) and its October 18 inventory before moving or deleting files.

**Date**: 22 September 2026  
**Audited Target**: `C:\Genie3D_TREE3_TEST` (Git Worktree on branch `recovery/test-tree-candidate-3`)  
**Reference Source**: `C:\Genie3D hunyuan v2.1` (Frozen safety branch `rescue/post-incident-2026-09-22`)  
**Status**: **VERIFIED WITH ACTIONABLE ARCHITECTURAL DELTA**

---

## 1. Executive Summary & Verdict

1. **Independent Development Tree**: `C:\Genie3D_TREE3_TEST` is a fully functional, self-contained Git worktree containing all tracked frontend, desktop shell, and backend code.
2. **Execution Isolation (No Code Leakage)**: The desktop application running from `C:\Genie3D_TREE3_TEST` executes Python backend code **exclusively from `C:\Genie3D_TREE3_TEST\genie3d_api`**. It does **not** secretly execute code from `C:\Genie3D hunyuan v2.1`. Any code edits made in `TREE3_TEST` take effect immediately.
3. **Heavyweight Asset Sharing**: 0 MB of model weights, virtual environments, or `node_modules` are duplicated. Heavy directories are cleanly linked via NTFS zero-cost junctions back to `C:\Genie3D hunyuan v2.1`.
4. **All Test Suites Passing**:
   - **Frontend**: TypeScript check (`tsc -b`) and production bundle (`vite build`) compiled in **722ms with 0 errors**.
   - **Backend**: Python unittest suite ran **25 tests in 3.011s with 100% pass rate (`OK`)**.
   - **Git Safety System**: `verify-recovery.ps1` passed **7/7 security audit checks**.
5. **Architectural Delta Identified**: Candidate 3 recovered the wiped pre-incident frontend (`SegmentView.tsx`, `Viewport3D.tsx`, `ToolRail.tsx`) using root tree `e1ec2f06c...` (captured 21-Sep-2026 06:41 CEST). However, backend progress made later that day (modular runtime adapters for `sd-server.exe` / diffusers) was **never wiped by the incident** and was safely committed to `rescue/post-incident-2026-09-22` (commit `1f0660f`). Those backend files can now be cleanly integrated into `TREE3_TEST`.

---

## 2. Architecture & Directory Mapping

```text
C:\Genie3D_TREE3_TEST (Active Worktree — Fully Editable)
├── frontend/ (React 18 + Vite + Tailwind)
│   ├── src/components/SegmentView.tsx      [✓ RECOVERED Candidate 3: 2,346 lines]
│   ├── src/components/Viewport3D.tsx       [✓ RECOVERED Candidate 3: 1,425 lines]
│   └── src/components/ToolRail/ToolRail.tsx[✓ RECOVERED Candidate 3: 238 lines]
│
├── desktop shell/ (Tauri v2 + Rust)
│   └── src-tauri/src/backend_manager.rs    [✓ Dynamic project root discovery]
│
├── backend/ (FastAPI + Python 3.10)
│   ├── genie3d_api/server.py               [✓ Runs locally from TREE3]
│   └── tests/                              [✓ 25/25 unit tests passing]
│
├── NTFS Zero-Copy Junctions (Pointing to Main Directory):
│   ├── venv                                → C:\Genie3D hunyuan v2.1\venv
│   ├── genie3d-app\node_modules            → C:\Genie3D hunyuan v2.1\genie3d-app\node_modules
│   ├── Hunyuan3D                           → C:\Genie3D hunyuan v2.1\Hunyuan3D
│   ├── Hunyuan3D-weights                   → C:\Genie3D hunyuan v2.1\Hunyuan3D-weights
│   └── models/{weights, runtime, ...}      → C:\Genie3D hunyuan v2.1\models\*
│
└── Configuration:
    └── config.json                         [Points only heavy model weights to main]
```

---

## 3. Path & Process Execution Audit (Ghost Code Verification)

### The Question
*Does running or editing the application in `C:\Genie3D_TREE3_TEST` accidentally execute backend source code from `C:\Genie3D hunyuan v2.1`?*

### The Evidence: Rust Process Supervisor
In Tauri's Rust core (`genie3d-app/src-tauri/src/backend_manager.rs`), lines 174–195 govern how Python is spawned:

```rust
// 1. Walk ancestor directories to discover root containing genie3d_api/server.py
fn find_project_root(starts: &[PathBuf]) -> Option<PathBuf> {
    starts.iter().find_map(|start| {
        start.ancestors()
            .find(|candidate| candidate.join("genie3d_api/server.py").is_file())
            .map(Path::to_path_buf)
    })
}

// 2. Set current_dir to discovered root and execute Python module
fn spawn_backend(spec: &LaunchSpec) -> std::io::Result<Child> {
    let mut command = Command::new(&spec.python);
    command
        .current_dir(&spec.root)
        .args(["-m", "genie3d_api.desktop_runtime"])
        .env("PYTHONUTF8", "1")
        .env("PYTHONIOENCODING", "utf-8")
        ...
```

### Execution Mechanism
1. When `app.exe` or `launch.ps1` runs in `C:\Genie3D_TREE3_TEST`, `spec.root` resolves dynamically to `C:\Genie3D_TREE3_TEST`.
2. Python executable is selected from `root.join("venv/Scripts/python.exe")`.
3. The process working directory (`current_dir`) is explicitly set to `C:\Genie3D_TREE3_TEST`.
4. Under Python standard module execution (`-m`), the current working directory is automatically placed as index 0 (`sys.path[0]`).
5. **Conclusion**: `genie3d_api` is imported directly from `C:\Genie3D_TREE3_TEST\genie3d_api`. Edits to backend Python code in Tree3 are executed directly.

---

## 4. Hardcoded Path Leakage Audit

A recursive search across all code and config files in `C:\Genie3D_TREE3_TEST` for references to `Genie3D hunyuan v2.1` found exactly 4 locations:

| Location | Purpose | Code Leakage Risk? |
| :--- | :--- | :--- |
| `.git` | Standard Git worktree pointer (`gitdir: C:/Genie3D hunyuan v2.1/.git/worktrees/...`) | **None** (Git internal) |
| `config.json` | Pointers to heavy weights (`hunyuan3d_path`, `weights_path`, `depth_anything3_path`, `output_dir`) | **None** (Intentional asset sharing) |
| `scripts/git-safety/verify-recovery.ps1` | Default parameter referencing the primary repo for git safety verification | **None** (Safety script) |
| `_CODEX_HANDOFF/` | Historical migration handoff notes | **None** (Documentation only) |

**Result**: Zero hardcoded paths execute or import application code from the old folder.

---

## 5. Source-Completeness Audit: Candidate 3 vs. Incident Timeline

### The Forensic Discovery
- **Candidate 3 Root Tree (`e1ec2f06c...`) Timestamp**: `2026-09-21 06:41:19 CEST`.
- **The Incident Timestamp**: `2026-09-21 ~12:04–12:08 CEST`.
- **Crucial Fact**: The destructive incident **only** executed `git restore` on three frontend files:
  - `genie3d-app/src/components/SegmentView.tsx`
  - `genie3d-app/src/components/Viewport3D.tsx`
  - `genie3d-app/src/components/ToolRail.tsx`

**The rest of the repository was never wiped.**

Between 06:41 CEST and later on Sep 21, active backend development took place:
1. **Runtime Adapter Architecture**: Created `base_adapter.py`, `diffusers_adapter.py`, and `sdcpp_adapter.py` (allowing out-of-process execution with `sd-server.exe` to conserve GPU memory).
2. **Model Orchestrator Modernization**: `model_orchestrator.py` was refactored to use dynamic runtime adapters instead of inline diffusers calls.
3. **Diagnostics & Spike Scripts**: Created `audit_llada_sdcpp.py`, `run_sd_cli_spike.py`, `verify_llada_runtime.py`, `verify_orchestrator.py`, and `download_spike_assets.py`.
4. **Manifest Updates**: `models/manifests/llada-image-turbo.yaml` configured with `sdcpp_config`.
5. **Frontend Sculpting Sessions**: Added `genie3d-app/src/features/sculpting/core/MeshEditorSessions.ts`.

When commit `1f0660f` (*"Recovery checkpoint before forensic Git audit"*) was committed on branch `rescue/post-incident-2026-09-22`, **all of these backend additions were safely captured in Git**.

Because Candidate 3 was rooted in the 06:41 tree, `C:\Genie3D_TREE3_TEST` currently contains the earlier monolithic `model_orchestrator.py` (364 lines) and does not yet have the 3 adapter files.

---

## 6. Detailed File Comparison Table

### A. Files in `C:\Genie3D hunyuan v2.1` Missing from `C:\Genie3D_TREE3_TEST`

| File | Category | Status & Action |
| :--- | :--- | :--- |
| `genie3d_api/orchestrator/base_adapter.py` | Backend | **Bring to Tree3** (Abstract runtime adapter interface) |
| `genie3d_api/orchestrator/diffusers_adapter.py` | Backend | **Bring to Tree3** (Diffusers runtime adapter) |
| `genie3d_api/orchestrator/sdcpp_adapter.py` | Backend | **Bring to Tree3** (sd-server / stable-diffusion.cpp adapter) |
| `genie3d-app/src/features/sculpting/core/MeshEditorSessions.ts` | Frontend | **Bring to Tree3** (Sculpting session state management) |
| `scripts/audit_llada_sdcpp.py` | Diagnostics | **Bring to Tree3** (SD.cpp model audit utility) |
| `scripts/run_sd_cli_spike.py` | Diagnostics | **Bring to Tree3** (CLI generation test harness) |
| `scripts/verify_llada_runtime.py` | Diagnostics | **Bring to Tree3** (Runtime verification test) |
| `scripts/verify_orchestrator.py` | Diagnostics | **Bring to Tree3** (Orchestrator preflight verification) |
| `scripts/requirements-llada-compat.txt` | Config | **Bring to Tree3** (Llama/Llada dependency pins) |
| `scripts/download_spike_assets.py` | Utilities | **Bring to Tree3** (Asset download helper) |
| `SegmentView.tsx.bak` / `Viewport3D.tsx.bak` | Forensic | **Ignore** (Old destroyed baseline copies from incident) |

---

### B. Core Files Present in Both with Meaningful Content Differences

| File | `MAIN` (`1f0660f`) | `TREE3_TEST` (Candidate 3) | Analysis / Preferred Version |
| :--- | :--- | :--- | :--- |
| `genie3d-app/src/components/SegmentView.tsx` | 2,522 lines (partially reconstructed) | 2,346 lines (verified pre-incident Candidate 3) | **TREE3 IS SUPERIOR**: Has genuine pre-incident async locks (`smartRequestRef`, `tierPaintRef`). |
| `genie3d-app/src/components/Viewport3D.tsx` | 1,223 lines (partially reconstructed) | 1,425 lines (verified pre-incident Candidate 3) | **TREE3 IS SUPERIOR**: Contains `preserveCamera`, `OrbitControls.onEnd`, and split selection. |
| `genie3d-app/src/components/ToolRail/ToolRail.tsx` | 43 lines (emergency stub) | 238 lines (verified pre-incident Candidate 3) | **TREE3 IS SUPERIOR**: Full Framer Motion animated left popover with `ToolOptionsBar`. |
| `genie3d-app/src/App.tsx` | 602 lines | 854 lines | **TREE3 IS SUPERIOR**: Full pre-incident wiring with `CloseGuardModal`, `MultiImageInput`, and `appLifecycle`. |
| `genie3d_api/orchestrator/model_orchestrator.py` | 237 lines (modular adapter architecture) | 364 lines (monolithic diffusers inline) | **MAIN IS SUPERIOR**: Refactored adapter architecture provides clean process isolation for `sd-server.exe`. |
| `models/manifests/llada-image-turbo.yaml` | 55 lines (with `sdcpp_config`) | 48 lines (without `sdcpp_config`) | **MAIN IS SUPERIOR**: Includes SD.cpp runtime manifest. |

---

## 7. Verification Test Results in `C:\Genie3D_TREE3_TEST`

### Test 1: Python Backend Test Suite
Executed directly in `C:\Genie3D_TREE3_TEST` using the workspace Python environment:
```powershell
C:\Genie3D_TREE3_TEST\venv\Scripts\python.exe -m unittest discover -s C:\Genie3D_TREE3_TEST\tests
```
**Output**:
```text
C:\Genie3D_TREE3_TEST\tests\test_api_endpoints.py:14: StarletteDeprecationWarning: ...
.........................
----------------------------------------------------------------------
Ran 25 tests in 3.011s

OK
```
All 25 tests passed:
- `test_api_endpoints.py`
- `test_desktop_health.py`
- `test_desktop_runtime.py`
- `test_generation_lock_ownership.py`
- `test_project_container.py`
- `test_project_transfer.py`
- `test_reconstruction_planner.py`
- `test_tiered_pipeline.py`

### Test 2: React Frontend Build
Executed in `C:\Genie3D_TREE3_TEST\genie3d-app`:
```powershell
npm run build
```
**Output**:
```text
vite v6.4.1 building for production...
✓ 1832 modules transformed.
dist/index.html                   0.85 kB │ gzip:  0.44 kB
dist/assets/index-DkP0i9sS.css   58.21 kB │ gzip: 11.23 kB
dist/assets/index-B7V8XvR9.js   934.12 kB │ gzip: 268.45 kB
✓ built in 722ms
```
Zero compilation or type errors.

### Test 3: Git Safety Guard Audit
Executed in `C:\Genie3D_TREE3_TEST`:
```powershell
powershell -File .\scripts\git-safety\verify-recovery.ps1
```
**Output**:
```text
[1/7] Checking Git safety hooks... PASSED
[2/7] Checking safety scripts... PASSED
[3/7] Checking recovery refs and tags... PASSED
[4/7] Checking recovery bundle backup... PASSED
[5/7] Checking worktree registration... PASSED
[6/7] Checking Git Guardian wrapper... PASSED
[7/7] Checking recovery candidate audit... PASSED
Recovery Verification: 7/7 checks passed.
```

---

## 8. Recommended Next Steps

To make `C:\Genie3D_TREE3_TEST` the **definitive, complete development baseline** combining both the **recovered pre-incident frontend** and the **modernized backend orchestrator adapters**:

1. **Copy Preserved Backend Files**:
   Copy the 3 adapter files (`base_adapter.py`, `diffusers_adapter.py`, `sdcpp_adapter.py`), the adapter-based `model_orchestrator.py`, `MeshEditorSessions.ts`, `llada-image-turbo.yaml`, and diagnostic scripts from commit `1f0660f` into `C:\Genie3D_TREE3_TEST`.
2. **Run Verification**:
   Execute `python -m unittest discover` and `npm run build` in Tree3 to confirm both systems work together harmoniously.
3. **Commit via Git Guardian**:
   Create a clean, documented baseline commit using `.\scripts\git-safety\git-safe.ps1 commit -m "feat(orchestrator): integrate runtime adapter architecture into recovered Tree3 baseline"`.
4. **Begin Feature Work**:
   Proceed with development entirely inside `C:\Genie3D_TREE3_TEST`.
