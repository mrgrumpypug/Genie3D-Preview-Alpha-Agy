# BrickGenius Engine - Phase 12 Master Handoff
**Generated:** 2026-08-17 13:06:57

## 1. System Architecture & Constraints (NON-NEGOTIABLE)
*   **OS:** Windows 11.
*   **Terminal:** PowerShell ONLY (chain commands strictly with `;`).
*   **Hardware Rules:** Strict 8GB GPU VRAM limit. All spatial indexing, LDraw parsing, DAG extraction, matrix transformations, and SQLite queries MUST execute exclusively in CPU RAM (NumPy/SciPy).
*   **Emulation:** `torchmcubes` replaced by `skimage`; `spconv` replaced by NumPy sparse arrays.

## 2. Current Pipeline State (Phase 12 Completed)
*   **Data Ingestion:** LDraw `.dat` primitives are recursively parsed into $4 \times 4$ matrices.
*   **Knowledge Graph:** `brickgenius_graph.db` (SQLite) is active.
    *   Cached Part Boundaries: 32 unique geometries.
    *   Ingested Models: 14 `.ldr` DAG sequences.
    *   SNOT Edges: 9980 lateral snapping relationships mapped via Euclidean proximity.
*   **UI Architecture:** Tkinter is DEPRECATED. The frontend is a decoupled WebGL Three.js canvas served by a headless Python FastAPI backend (`ui/api_server.py`), prepared for an eventual Electron/WebView2 wrapper.

## 3. Next Immediate Objectives (Phase 13)
1. Initialize the generative foundation models (TRELLIS/Hunyuan3D-2) under strict VRAM management.
2. Route the output SDF/voxel meshes through the CPU-bound Knowledge Graph to match generative shapes with real-world SNOT topologies.
3. Stream the procedural assembly steps to the Three.js viewport.

## 4. Initialization Directive
*As the Lead Systems Architect, acknowledge receipt of this handoff document and await the first codebase execution prompt for Phase 13.*
