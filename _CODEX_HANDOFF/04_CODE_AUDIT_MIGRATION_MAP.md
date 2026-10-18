> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 04 — Code Audit & Migration Map

**Target Audience:** Codex, Core Maintainers, Refactoring Agents  
**Purpose:** Comprehensive tag-based migration inventory classifying every module, script, and directory across the repository.

---

## 1. Classification Tags Legend

- `[KEEP]` : Intentional, verified production architecture. Core to Genie 3D.
- `[REFACTOR]` : Functional and valuable, but requires cleanup, decoupling, or modular decomposition.
- `[REPLACE]` : Temporary prototype or hack that needs replacement with a robust implementation.
- `[REMOVE]` : Obsolete BrickGenius legacy code, orphaned scripts, or dead dependencies.
- `[TODO]` : Planned or known missing functionality.
- `[RISK]` : Technical debt, concurrency hazards, memory limits, or platform-specific fragility.
- `[QUESTION]` : Open architectural or product design decision requiring maintainer alignment.

---

## 2. Granular Codebase Audit

### 2.1. Root Workspace & Launch Infrastructure

| File / Path | Tag | Rationale & Next Steps |
| :--- | :--- | :--- |
| `launch.ps1` | `[KEEP]` | Master launcher for production. Kills stale processes on port 8765, checks health, spawns backend, launches Tauri desktop app, and sweeps processes on exit. |
| `launch_legacy.ps1` | `[REFACTOR]` | Browser-based dev launcher. Useful fallback when debugging WebGL in standard Chrome devtools, but duplicates logic from `launch.ps1`. |
| `start_services.ps1` | `[KEEP]` | Called by Tauri `beforeDevCommand` to initialize background services. |
| `Force_Downloads.ps1` | `[REMOVE]` | Script for downloading old BrickGenius LDraw zip archives. |
| `config.json` | `[KEEP]` | Central configuration file for Genie 3D (paths, port 8765, steps, guidance). |
| `config.py` | `[REMOVE]` | BrickGenius legacy file containing Rebrickable API keys. |
| `requirements.txt` | `[REFACTOR]` | Contains mixed requirements (e.g. `customtkinter` from legacy UI). Needs splitting into clean Genie3D requirements. |
| `README.md` | `[REPLACE]` | Root readme still says "BrickGenius" and references LEGO CAD parsers! Must be replaced with Genie 3D documentation. |
| `TAURI_CONVERSION_LEGACY_README.MD` | `[KEEP]` | Helpful context explaining the transition from browser to Tauri desktop app. |
| `_debug_*.png`, `_thumb_*.png`, `test_*.png` | `[REMOVE]` | Over 20 root-level test artifact images polluting the project root. Should be cleaned or moved to `tests/fixtures/`. |
| `temp_actual_ai_mesh.glb` | `[REMOVE]` | 15MB temporary GLB test file in the workspace root. |
| `test_gen_runner.py`, `test_transplant.py` | `[REFACTOR]` | Ad-hoc root test scripts. Should be formalized inside `tests/`. |

---

### 2.2. Backend Pipeline (`genie3d_api/`)

| File / Path | Tag | Rationale & Next Steps |
| :--- | :--- | :--- |
| `server.py` | `[KEEP]` `[REFACTOR]` | Active FastAPI backend (730+ lines). Robust routing and SSE streams, but endpoint definitions should be broken into separate APIRouters (`routes/segmentation.py`, `routes/generation.py`, `routes/system.py`). |
| `gen_runner.py` | `[KEEP]` `[RISK]` | Executes Hunyuan3D-2 shapegen and texgen. Handles stdout progress parsing and GPU memory releases. **[RISK]**: If volume decoding crashes due to OOM on 8GB GPUs, the process must cleanly reset without corrupting the job state. |
| `concept_generator.py` | `[REPLACE]` | Currently couples SD-Turbo locally with hardcoded tokens. Needs replacement by the new `AIProvider` interface. |
| `frontal_bas_relief.py` | `[KEEP]` | Implements Wei-Klette surface normal integration and depth displacement to recover facial and sharp geometry. |
| `geometry_transplant.py` | `[KEEP]` | Blends generated 3D geometry with high-resolution frontal relief. |
| `normal_estimator.py` | `[KEEP]` | Fast Sobel-based normal estimation from 2D images. |
| `sam2_segmentation.py` | `[KEEP]` | SAM 2.1 model loader and point-prompted segmentation. |
| `system_logger.py` | `[KEEP]` | Resource monitoring and execution tracing utilities. |
| `error_formatter.py` | `[KEEP]` | Standardizes Python tracebacks into clean user-facing error dialogs. |

---

### 2.3. Multi-Tier Segmentation Engine (`genie3d_api/segmentation/`)

| File / Path | Tag | Rationale & Next Steps |
| :--- | :--- | :--- |
| `tiered_pipeline.py` | `[KEEP]` | Implements Tier 1 Fast Salient Proposal, Tier 2 Padded Crop BiRefNet, and Tier 3 Plinth Guard (+20% downward expansion). Fully unit-tested. |
| `interactive_session.py` | `[KEEP]` | Caches SAM 2.1 image embeddings for sub-25ms smart brush responsiveness. |
| `engine_registry.py` | `[KEEP]` | Modular engine catalog (BiRefNet General, SAM 2.1, Depth-Guided, Studio Delta). |
| `lasso_segmentation.py` | `[KEEP]` | Polyline bounding box ROI extraction for custom polygon selections. |
| `base_engine.py` | `[KEEP]` | Abstract base class for segmentation engines. |
| `engines/*.py` | `[KEEP]` | Individual engine implementations (BiRefNet, Rembg, Studio Delta). |
| `postprocessing/*.py` | `[KEEP]` | Morphological cavity filling, island pruning, and shadow removal. |

---

### 2.4. Frontend Client (`genie3d-app/src/`)

| File / Path | Tag | Rationale & Next Steps |
| :--- | :--- | :--- |
| `App.tsx` | `[KEEP]` | Root client orchestrator managing active view transitions (`drop` $\rightarrow$ `segment` $\rightarrow$ `3d`). |
| `components/DropZone.tsx` | `[KEEP]` | Drag-and-drop ingestion zone with instant pre-warming dispatch. |
| `components/SegmentView.tsx` | `[KEEP]` `[REFACTOR]` | 113KB master segmentation view! Highly functional with zoom, pan, brush, lasso, presets dropdown, but is too large. Should be split into smaller subcomponents. |
| `components/Viewport3D.tsx` | `[KEEP]` | 3D inspection and sculpting canvas using Three.js / R3F / Drei. |
| `components/PrintBuildPreview.tsx` | `[KEEP]` | Slicing plane and build volume preview for 3D printing prep. |
| `components/ProgressOverlay.tsx` | `[KEEP]` | Visual overlay during 3D generation tracking SSE status and percentage. |
| `components/DevTools/DevToolsModal.tsx` | `[KEEP]` | Floating, smoothly draggable developer tools modal with `localStorage` position persistence and docking reset. |
| `features/segmentation/InteractiveBoundingBox.tsx` | `[KEEP]` | 8-handle bounding box with real-time 60 FPS nudging and rule-of-thirds grid. |
| `features/segmentation/useTieredSegmentation.ts` | `[KEEP]` | Hook coordinating off-thread Web Worker and progressive tier transitions. |
| `features/sculpting/engines/ManifoldCSGEngine.ts` | `[KEEP]` | High-performance WASM Boolean mesh subtraction engine. |
| `features/sculpting/engines/VoxelSDFEngine.ts` | `[KEEP]` | Voxel-based signed distance field eraser. |
| `features/sculpting/engines/DynamicClipEngine.ts` | `[KEEP]` | Plane-based slicing and clipping engine. |
| `workers/segmentationWorker.ts` | `[KEEP]` | Off-thread Web Worker executing Tier 0 alpha scan and CIE-LAB color-delta. |
| `store/useAppStore.ts` | `[KEEP]` | Zustand global application state store. |
| `store/useDevStore.ts` | `[KEEP]` | Developer tools state store with persisted experimental toggles. |

---

### 2.5. Desktop Rust Harness (`genie3d-app/src-tauri/`)

| File / Path | Tag | Rationale & Next Steps |
| :--- | :--- | :--- |
| `tauri.conf.json` | `[KEEP]` | Window config (1280x800, frameless, transparent, native file drop disabled). |
| `src/main.rs` | `[KEEP]` | Rust entry point initializing Tauri application and command handlers. |
| `Cargo.toml` | `[KEEP]` | Rust package manifest for Tauri desktop executable. |

---

### 2.6. BrickGenius Legacy Directories (To Retire)

| Directory / File | Tag | Action Plan |
| :--- | :--- | :--- |
| `ldraw/` | `[REMOVE]` | Complete LDraw library. Safe to delete or move to a separate historical archive. |
| `omr/` | `[REMOVE]` | Official Model Repository cache for LEGO sets. Safe to delete. |
| `scripts/` (39 files) | `[REMOVE / AUDIT]` | 38 of 39 files are pure LEGO scripts (`LDraw_Parser...`, `LEGO_Builder_DAG...`, `Voxel_to_Brick...`). Only `download_hunyuan21.py` belongs to Genie3D. |
| `ui/legacy_tkinter/` | `[REMOVE]` | Deprecated desktop UI. |
| `ui/api_server.py` | `[REMOVE]` | Superseded by `genie3d_api/server.py`. |
| `docs/ARCHITECTURAL_MASTER_DOC.md` | `[REMOVE / ARCHIVE]` | Old BrickGenius architecture spec. |
| `docs/SYSTEM_AUDIT_LOG.md` | `[REMOVE / ARCHIVE]` | Old BrickGenius audit log. |
| `docs/BRICKGENIUS_PHASE12_HANDOFF.md` | `[REMOVE / ARCHIVE]` | Old BrickGenius handoff. |

---

### 2.7. 3D Model Weights & Neural Backends

| Directory | Tag | Notes |
| :--- | :--- | :--- |
| `Hunyuan3D/` | `[KEEP]` | Core Hunyuan3D-2 Python source package (`hy3dgen`). |
| `Hunyuan3D-weights/` | `[KEEP]` | Local model checkpoints (DiT, VAE, text encoder). |
| `models/DepthAnythingV3/` | `[KEEP]` | Monocular depth estimation weights. |
| `TRELLIS/` & `TRELLIS_v1/` | `[QUESTION]` | Secondary generative backends. Evaluate if user wants to maintain Trellis support or standardize strictly on Hunyuan3D-2. |
| `TripoSR/` | `[QUESTION]` | Fast procedural reconstruction. Rarely used since Hunyuan3D-2 v2.1 yields superior geometry. |

---

## 3. High-Priority Migration Action Items

1. **[REPLACE Root README]**: Replace root `README.md` (which still describes LEGO assemblies) with a clean Genie 3D overview pointing to `_CODEX_HANDOFF/`.
2. **[CLEAN Root Artifacts]**: Move all loose `_debug_*.png`, `_thumb_*.png`, and `test_*.png` files into an ignored scratch or fixtures folder.
3. **[ISOLATE AI Provider]**: Implement the abstract `AIProvider` specification from `03_AI_PROVIDER_ABSTRACTION.md` in `genie3d_api/providers/`.
4. **[SEPARATE BrickGenius Legacy]**: Move `ldraw/`, `omr/`, and obsolete `scripts/` into a detached archive folder (e.g. `_legacy_brickgenius/`) to reclaim disk space and eliminate confusion for AI coding assistants.

