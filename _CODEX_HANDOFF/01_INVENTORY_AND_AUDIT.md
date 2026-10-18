> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 01 — Comprehensive Inventory & Codebase Audit

**Target Audience:** Codex, Claude, Human Architects & Core Engineers  
**Context:** Codebase evolution from **BrickGenius** (LDraw/LEGO Generative Engine) to **Genie 3D** (Local 2D-to-3D Mesh Synthesis Studio).

---

## 1. Executive Summary of the Heritage

The repository at `c:\Genie3D hunyuan v2.1\` represents an ambitious evolution. It originated as **BrickGenius**, an AI-driven pipeline designed to take 2D concept images, generate voxel geometry, and decompose the voxels into physical LEGO assemblies (LDraw `.dat`/`.ldr` files, SNOT [Studs Not On Top] DAG connectivity graphs, and Stud.io archives).

During development, the core mission pivoted to **Genie 3D**: a high-performance, local-first 2D-to-3D mesh generation studio powered by Tencent's **Hunyuan3D-2**, **BiRefNet**, **SAM 2.1**, **Depth Anything v2**, and a native **Tauri v2 + React 19 + Three.js** desktop application.

Because this transition occurred rapidly in the same workspace, significant BrickGenius legacy files remain alongside the active Genie 3D production pipeline. This audit clarifies what is active, what is reused, what is dead code, and what should be cleanly retired.

---

## 2. Legacy BrickGenius vs. Genie 3D Breakdown

| Component / Subsystem | Heritage | Status | Analysis & Action |
| :--- | :--- | :--- | :--- |
| `genie3d-app/` | **Genie 3D** | `[KEEP]` | Native desktop UI (Tauri v2, React 19, Three.js, Zustand, Framer Motion). |
| `genie3d_api/` | **Genie 3D** | `[KEEP]` | Active FastAPI backend serving on port 8765, generation orchestrator, tiered segmentation. |
| `Hunyuan3D/` & `Hunyuan3D-weights/` | **Genie 3D** | `[KEEP]` | Core generative model weights and inference code (shapegen + texgen). |
| `launch.ps1` | **Genie 3D** | `[KEEP]` | Master desktop lifecycle manager (starts FastAPI, checks health, launches Tauri, auto-sweeps on exit). |
| `config.json` | **Genie 3D** | `[KEEP]` | Active configuration (paths, port 8765, inference parameters). |
| `tests/` | **Genie 3D** | `[KEEP]` | Verified test suites for progressive tiered segmentation and FastAPI endpoints. |
| `config.py` | **BrickGenius** | `[REMOVE]` | Contains `REBRICKABLE_API_KEY` for LEGO part lookups. Irrelevant to 3D mesh synthesis. |
| `ldraw/` | **BrickGenius** | `[REMOVE]` | Complete LDraw parts library (`.dat` CAD files for LEGO bricks). Consumes significant disk space. |
| `omr/` | **BrickGenius** | `[REMOVE]` | Official Model Repository cache for official LEGO sets. Dead code. |
| `scripts/*.py` (39 files) | **BrickGenius** | `[REMOVE / AUDIT]` | Scripts for LEGO DAG scraping, SNOT connectivity, MECABRICKS ingestion, and LDraw parsing. |
| `ui/legacy_tkinter/` | **BrickGenius** | `[REMOVE]` | Original Python Tkinter desktop window. Deprecated in Phase 12. |
| `ui/api_server.py` | **BrickGenius** | `[REMOVE]` | Prototype FastAPI server for early browser-based LEGO visualizer. Superseded by `genie3d_api/server.py`. |
| `docs/ARCHITECTURAL_MASTER_DOC.md` | **BrickGenius** | `[ARCHIVE]` | Historical specification of LEGO SNOT solver and brick optimization. |
| `TRELLIS/` & `TripoSR/` | **Hybrid** | `[REFACTOR]` | Alternate 3D generative backends. Currently secondary to Hunyuan3D-2. |

---

## 3. Reused vs. Removed Components

### What Is Being Reused
1. **Mathematical & Mesh Transformations**:
   - Voxel signed distance field (SDF) math from early experiments was adapted into the 3D sculpting eraser engine (`VoxelSDFEngine.ts` and `ManifoldCSGEngine.ts`).
   - Normal estimation techniques (`normal_estimator.py`) and depth-guided bas-relief enhancements (`frontal_bas_relief.py`).
2. **GPU Memory Discipline**:
   - The strict 8GB VRAM constraint established in BrickGenius remains fundamental. All heavy PyTorch models must clear cache (`torch.cuda.empty_cache()`) and invoke garbage collection (`gc.collect()`) immediately after running.
3. **Hardware Profiling**:
   - Dynamic GPU detection logic was adapted to automatically tune the `QUALITY PRESET` (Low, Medium, High, Ultra) in the Genie 3D interface.

### What Is Being Removed (Technical Debt)
1. **LDraw & LEGO Graph Dependencies**:
   - `brickgenius_graph.db` (SQLite graph database).
   - LDraw color tables, connectivity matrix parsers, and stud collision detectors.
2. **Rebrickable API Integration**:
   - External calls to Rebrickable's parts database.
3. **Tkinter UI Wrapper**:
   - All legacy Tkinter windows, threaded UI dispatchers, and custom Tkinter themes.
4. **Duplicate API Server**:
   - `ui/api_server.py` runs on the same port concepts as `genie3d_api/server.py` but with obsolete endpoints.

---

## 4. Current Dependencies & System Matrix

### Backend Python Stack (`venv/` & `requirements.txt`)
- **Web Framework**: `fastapi>=0.110.0`, `uvicorn[standard]>=0.29.0`, `python-multipart>=0.0.9`.
- **Deep Learning / Neural Models**:
  - `torch>=2.0.0` (with CUDA 12.x support).
  - `diffusers>=0.30.0`, `transformers>=4.36.0`, `accelerate>=0.25.0`, `huggingface_hub>=0.20.0`.
  - `rembg>=2.0.57` (ONNX / PyTorch background removal).
  - `sam2` (Segment Anything 2.1 via Facebook Research checkpoint).
  - `BiRefNet` (Bilateral Reference Network for High-Resolution Dichotomous Segmentation).
  - `Depth Anything v2` (Monocular depth estimation).
- **Geometry & Mesh Processing**:
  - `trimesh>=4.0.0`, `scipy>=1.10.0`, `numpy>=2.0.0`, `scikit-image>=0.22.0`.
  - `xatlas>=0.0.7` (UV unwrapping).
  - `pymeshlab>=2023.12` (Mesh decimation, Laplacian smoothing, quadric edge collapse).
  - `PyMCubes>=0.1.0` (Marching cubes mesh extraction).
- **Utilities**: `pillow>=10.0.0`, `opencv-python-headless>=4.8.0`, `psutil>=5.9.0`, `einops>=0.7.0`.

### Frontend Stack (`genie3d-app/package.json`)
- **App Shell**: `@tauri-apps/api@^2.11.1`, `@tauri-apps/cli@^2.11.4` (Rust desktop backend).
- **Core Framework**: `react@^19.2.8`, `react-dom@^19.2.8`, `vite@^8.2.2`, `typescript@~6.0.2`.
- **3D Graphics**: `three@^0.185.1`, `@react-three/fiber@^9.7.0`, `@react-three/drei@^10.7.8`.
- **Geometric CSG Engine**: `manifold-3d@^3.5.3` (WASM-accelerated manifold Boolean operations).
- **State Management & UI**: `zustand@^5.0.15`, `framer-motion@^13.1.1`, `react-dropzone@^20.1.1`.

### Desktop Rust Harness (`genie3d-app/src-tauri/Cargo.toml`)
- **Tauri Core**: `tauri = { version = "2.1", features = ["tray-icon"] }`.
- **Native Interop**: Custom Rust brush math command handlers for vertex displacement.

---

## 5. Environment Variables & Path Configuration

The system uses `config.json` at the root as its primary configuration contract:

```json
{
  "app_name": "Genie 3D",
  "hunyuan3d_path": "C:/Genie3D hunyuan v2.1/Hunyuan3D",
  "weights_path": "C:/Genie3D hunyuan v2.1/Hunyuan3D-weights",
  "output_dir": "C:/Genie3D hunyuan v2.1/output",
  "depth_anything3_path": "C:/Genie3D hunyuan v2.1/models/DepthAnythingV3",
  "api_port": 8765,
  "num_inference_steps": 30,
  "guidance_scale": 7.5
}
```

Key environment overrides during execution:
- `HY3DGEN_MODELS`: Set to `weights_path` so Hunyuan3D-2 loads local weights without polling HuggingFace.
- `CUDA_VISIBLE_DEVICES`: Defaults to GPU device 0.

---

## 6. Hacks, Prototypes vs. Things Worth Preserving

### Prototypes / Hacks (To Replace or Polish)
1. **Direct `fetch()` URLs**: Some frontend hooks have hardcoded `http://127.0.0.1:8765` instead of reading from a unified client environment config.
2. **Text-to-2D Concept Generation**: `concept_generator.py` relies on `sd-turbo` locally with a synthetic gradient fallback when diffusers fails. This should be decoupled behind an abstract `AIProvider` interface supporting Gemini/ChatGPT.
3. **Synchronous Mesh Upscale**: Mesh smoothing and subdivision can occasionally block the worker thread on models exceeding 500k polygons.
4. **Window File Lock on Rebuild**: If `app.exe` is running, `npx tauri build` errors with `Access is denied (os error 5)` because Windows locks active binaries.

### Production Primitives (Worth Preserving & Guarding)
1. **Asynchronous Tiered Auto-Selection Pipeline**:
   - Tier 0 Web Worker alpha scan (<3 ms).
   - Tier 1 downsampled proposal (20–40 ms).
   - Tier 2 padded crop with BiRefNet (150–250 ms).
   - Tier 3 Plinth Guard (+20% downward crop expansion) preserving statues and baseplates.
2. **Cached SAM 2.1 Interactive Session**:
   - Image embeddings computed once on drop; interactive Smart Brush add/subtract decodes complete in `<25ms`.
3. **Draggable Developer Tools Modal**:
   - Direct viewport positioning with pointer capture, boundary clamping, and `localStorage` persistence.
4. **Guaranteed Process Sweeper**:
   - `launch.ps1` reliably kills any orphaned processes on port 8765 and prevents GPU memory leaks.

