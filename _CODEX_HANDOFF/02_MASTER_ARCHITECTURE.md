> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 02 — Master Architecture Specification

**Target Audience:** Codex, Software Architects, Senior Engineers  
**System Name:** Genie 3D (Hunyuan v2.1 Engine)  
**Classification:** Source of Truth Architectural Document  

---

## 1. System Blueprint

```
Genie 3D
├── UI / Client (Desktop Native via Tauri v2 + React 19 + Three.js)
│   ├── Frameless TitleBar & Windows Desktop Integration
│   ├── DropZone & Fast Ingestion Stage
│   ├── Progressive Segmentation Canvas (Tier 0–3, Lasso, Smart Brush SAM 2.1)
│   ├── 3D Viewport & Interactive Sculpting Canvas (Three.js / Drei / R3F)
│   ├── Print/Build Slicer & Mesh Quality Diagnostics
│   └── Draggable Developer Tools Labs (Position persistence, Hardware profiler)
├── Generation Orchestrator (FastAPI @ Port 8765)
│   ├── Process Lifecycle Watchdog & Port Sweeper (launch.ps1)
│   ├── Asynchronous Job Dispatcher & SSE Streaming (/status/{job_id})
│   └── Hardware Profiler & VRAM Arbitrator (Low / Medium / High Tiers)
├── Model Providers (Decoupled Provider Interface)
│   ├── Local Models (SD-Turbo, SAM 2.1, BiRefNet, Depth Anything v2)
│   ├── Cloud APIs (Google Gemini, OpenAI / DALL-E, Anthropic Claude)
│   └── Local Server Providers (Ollama, vLLM, LocalAI)
├── 3D Generation Pipeline
│   ├── Hunyuan3D-2 ShapeGen (Diffusion Transformer + Sparse Octree Volume Decoder)
│   ├── Hunyuan3D-2 TexGen (Multi-view Normal & Texture Inpainting)
│   ├── Frontal Bas-Relief & Normal Estimator (Sobel / Wei-Klette Integration)
│   └── Alternate Backends (TRELLIS Structured Gaussian/Mesh, TripoSR)
├── Asset Processing & Geometric Mesh Engine
│   ├── Manifold-3D WASM Engine (Boolean CSG operations)
│   ├── Voxel SDF & Dynamic CLIP Semantic Eraser
│   ├── PyMeshLab & Trimesh Post-Processing (Laplacian smoothing, Decimation)
│   └── Multi-Format Exporters (GLB, STL, OBJ)
├── Storage / Projects & Job Queue
│   ├── Project Serialization (`projects/<id>/`)
│   ├── Ephemeral Output Buffers (`output/`)
│   └── Single-Job Exclusion Lock (Prevents multi-job VRAM collisions)
└── Configuration
    ├── `config.json` (Paths, port, inference settings)
    └── Dynamic Hardware Presets (Low: 8GB, Medium: 12GB, High: 16GB+)
```

---

## 2. End-to-End Data Flow & Lifecycle Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant DZ as DropZone / UI
    participant WW as Web Worker (Tier 0)
    participant API as FastAPI Orchestrator (8765)
    participant SEG as Tiered Segmentation Engine
    participant SAM as Cached SAM 2.1 Session
    participant HY3D as Hunyuan3D-2 Pipeline
    participant VP as 3D Viewport / Manifold CSG

    User->>DZ: Drag & drop image (Frame 1)
    DZ->>WW: Post raw image buffer
    WW->>DZ: Alpha Scan & Color-Delta (<3ms) -> Bounding Box visible
    DZ->>API: POST /pipeline/prewarm (Async background init)
    DZ->>API: POST /segment/tier1_proposal (Downsampled proxy)
    API->>DZ: Snapped candidate crop box + preview mask (20-40ms)
    
    DZ->>API: POST /segment/tier2_cropped (Native cropped crop)
    API->>SEG: BiRefNet + Plinth Guard (+20% expansion if clipped)
    SEG->>DZ: High-fidelity transparent PNG composite (150-250ms)
    API->>SAM: Compute SAM 2.1 image embeddings in background

    opt Interactive Refinement
        User->>DZ: Smart Brush stroke (Add / Subtract)
        DZ->>API: POST /segment/interactive_prompt (points, labels)
        API->>SAM: Decode cached embeddings (<25ms)
        SAM->>DZ: Real-time updated mask
    end

    User->>DZ: Click "Generate 3D"
    DZ->>API: POST /generate (image, steps, guidance, octree_res)
    API-->>DZ: Return { job_id }
    DZ->>API: Connect GET /status/{job_id} (SSE stream)
    
    API->>HY3D: Acquire GPU Lock -> ShapeGen (Diffusion + Volume Decode)
    loop Progress Events
        HY3D-->>API: Intercept stdout (percentage parsed)
        API-->>DZ: SSE event: { progress: 0.25..1.0, stage: "Diffusion..." }
    end
    
    opt Frontal Bas-Relief
        HY3D->>HY3D: Normal Estimator + Wei-Klette depth fusion
    end
    
    HY3D->>API: Export optimized GLB to output/
    API-->>DZ: SSE event: { status: "complete", glb_url: "/download/{job_id}" }
    DZ->>VP: Stream GLB into Three.js Scene
    User->>VP: Inspect, 3D Erase (Manifold CSG / Voxel SDF), Export STL/OBJ
```

---

## 3. Subsystem Architecture

### 3.1. Client / UI Architecture (`genie3d-app/`)
- **Tauri v2 Harness**:
  - The application window runs frameless (`decorations: false`, `transparent: true`) with a custom `TitleBar` supporting standard Windows window controls (minimize, maximize, close).
  - Native OS drag-and-drop is handled via `tauri.conf.json` (`dragDropEnabled: false`) to let React DropZone capture high-resolution native file drops without Tauri IPC overhead.
- **State Management (Zustand)**:
  - `useAppStore.ts`: Coordinates active navigation view (`drop` $\rightarrow$ `segment` $\rightarrow$ `3d`), current image buffers, generation job IDs, and active 3D model URLs.
  - `useDevStore.ts`: Controls Developer Tools modal visibility, experimental tiered segmentation toggle (`enableTieredSegmentation`), active eraser engine (`manifold-csg`, `voxel-sdf`, `dynamic-clip`), and diagnostic telemetry.
- **Viewport 3D Engine (`Viewport3D.tsx`)**:
  - Built with `@react-three/fiber` and `@react-three/drei`.
  - Implements custom camera orbits, studio lighting rigs, shadow maps, wireframe overlays, and slicing plane visualizations for 3D printing prep.
  - Integrates `ManifoldCSGEngine` for real-time constructive solid geometry (subtracting brushes from meshes in WASM).

### 3.2. Generation Orchestrator (`genie3d_api/server.py`)
- **Asynchronous Execution & Concurrency**:
  - FastAPI runs under Uvicorn on port `8765`.
  - All heavy PyTorch generation tasks run inside worker threads via `asyncio.to_thread` to ensure the event loop remains responsive for SSE streaming and health checks.
  - A mutual exclusion lock (`_generate_route_lock`) prevents simultaneous generation requests from overflowing GPU VRAM.
- **Server-Sent Events (SSE)**:
  - `/status/{job_id}` streams real-time status packets (`status`, `progress`, `stage`, `elapsed_s`, `eta_s`, `log_line`) parsed directly from stdout progress patterns.

### 3.3. Multi-Engine Progressive Segmentation Pipeline
- **Tier 0 (Instant, Off-Thread)**: Web Worker scans raw pixel buffers for alpha channel transparency and 4-corner CIE-LAB studio color-delta.
- **Tier 1 (Proxy Proposal)**: Downsamples image to $256\times 256$, extracts salient contour proposals, and calculates center-weighted objectness score.
- **Tier 2 (Target Crop)**: Crops native high-res image to the proposed bounding box with 10% contextual padding, running BiRefNet General.
- **Tier 3 (Quality Gates)**:
  - *Plinth Clipping Guard*: Detects contact with bottom crop edge and dynamically expands downward by +20% to safeguard bases and pedestals.
  - *Topological Discontinuity Gate*: Detects fragmented floating islands and repairs them using SAM 2.1.
  - *Low-Contrast Fusion*: Measures Sobel boundary gradients and blends Depth Anything v2 disparity edges where color contrast fails.

### 3.4. 3D Generative Synthesis (`genie3d_api/gen_runner.py`)
- **Shape Generation**:
  - Integrates Tencent Hunyuan3D-2 DiT (Diffusion Transformer) for volumetric latent sampling.
  - Decodes volume into triangle meshes via Marching Cubes / Sparse Octree decoder at 128, 256, or 512 resolution.
- **Frontal Bas-Relief & Normal Estimation**:
  - Computes surface normal maps from the input image using monocular depth and Sobel gradient filters.
  - Integrates normal fields using the **Wei-Klette** formulation to recover high-frequency facial and micro-geometry details that diffusion models frequently oversmooth.
- **Texture Generation (Optional)**:
  - Multi-view camera projection inpainting for UV texture maps when `generate_texture=True`.

### 3.5. Asset Processing & Geometric Sculpting
- **Manifold-3D WASM**:
  - Executes real-time Boolean CSG subtraction directly in the client browser/WebView without sending multi-megabyte meshes back to the server.
- **Voxel SDF Engine**:
  - Discretizes mesh bounding box into a 3D signed distance grid for organic clay-like sculpting and hole healing.
- **Exporters**:
  - Standardized export pipeline converting generated meshes into `.glb` (web / AR), `.stl` (3D printing), and `.obj` + `.mtl` (traditional CAD/rendering).

---

## 4. Hardware Profiles & Resource Management

The system classifies host hardware into three functional operating tiers:

| Hardware Tier | GPU VRAM | Max Octree Resolution | Max Inference Steps | Pre-warming Behavior |
| :--- | :--- | :--- | :--- | :--- |
| **Low (Default)** | $\le$ 8 GB | 128 (Mesh Upscale on) | 20–30 steps | On-demand load & aggressive GC eviction |
| **Medium** | 10–12 GB | 256 | 30–40 steps | Background model caching enabled |
| **High / Ultra** | $\ge$ 16 GB | 256–512 | 50 steps | Full pipeline pre-warmed on drop |

### Memory Eviction Protocol
Immediately following any inference step (Diffusion or Volume Decoding):
1. Delete intermediate PyTorch tensor references.
2. Invoke `torch.cuda.empty_cache()` to return unallocated memory to the OS driver.
3. Trigger Python garbage collection `gc.collect()` to release lingering COM/C-extension handles.

