# Antigravity-to-Codex Master Architecture & Codebase Handoff Suite

This plan details the creation of the comprehensive **Antigravity-to-Codex Master Handoff** documentation suite. It organizes the complete knowledge base, technical inventory, architectural blueprint, code audit with migration tags, AI provider abstraction layer, and cloned execution history into a dedicated, discoverable repository location.

---

## User Review Required

> [!IMPORTANT]
> **Handoff Location & Discovery Strategy**:
> - A root beacon file **`README_ANTIGRAVITY_HANDOFF_FOR_CODEX.md`** will be created directly at the root of `C:\Genie3D hunyuan v2.1\` so any incoming AI agent (Codex, Claude, etc.) or developer immediately discovers it.
> - A dedicated master folder **`_CODEX_HANDOFF/`** will be created at the repository root. The leading underscore guarantees it sorts to the top in file tree explorers.
> - An archive directory **`_CODEX_HANDOFF/archive/`** will contain cloned Antigravity implementation plans, walkthroughs, and task execution logs.

> [!NOTE]
> **Documentation Scope**:
> No existing application source files or production assets will be modified or deleted in this pass. This phase is purely additive and audit-focused, establishing the single source of truth for the codebase's evolution from **BrickGenius** to **Genie 3D (Hunyuan v2.1)**.

---

## Open Questions

None at this time. The passes and specifications requested by the user are well-defined.

---

## Proposed Changes

We will create a cohesive suite of Markdown documents and historical archives organized into 5 major passes:

### Pass 1: Inventory & Audit (`01_INVENTORY_AND_AUDIT.md`)
- **BrickGenius Legacy Audit**: Complete catalog of what exists from BrickGenius (`ldraw/`, `omr/`, `scripts/*.py`, `config.py`, `ui/legacy_tkinter`, `ui/api_server.py`).
- **Reuse vs. Removal vs. Preservation Analysis**:
  - Reused components (e.g. geometric normal estimation, voxel SDF math, mesh IO).
  - Deprecated components marked for removal (e.g., SNOT knowledge graph, LDraw DAG parsers, Tkinter wrappers, Rebrickable API calls).
  - Genie3D-specific core modules (`genie3d_api/`, `genie3d-app/`, `Hunyuan3D/`, `interactive_session.py`, `tiered_pipeline.py`, `ManifoldCSGEngine.ts`).
- **Dependencies & Environment Audit**: Python packages (`requirements.txt`), Node dependencies (`genie3d-app/package.json`), Rust crate dependencies (`src-tauri/Cargo.toml`), GPU VRAM tiers (8GB / 12GB / 16GB+), and local model weights (`Hunyuan3D-weights`, `DepthAnythingV3`, `SAM 2.1`, `BiRefNet`).
- **Prototypes vs. Production Core**: Identification of hacks/temporary workarounds (e.g., polling timers, synthetic fallback images) versus battle-tested production primitives.

---

### Pass 2: Master Architecture (`02_MASTER_ARCHITECTURE.md`)
- **System Blueprint & Component Hierarchy**:
  ```
  Genie 3D (Hunyuan v2.1)
  ├── UI / Client (Tauri v2 + React 19 + Three.js + Zustand + Framer Motion)
  │   ├── TitleBar & Frameless Window Harness
  │   ├── DropZone & Instant Ingestion
  │   ├── Progressive Segmentation Viewport (Tier 0–3, Lasso, Smart Brush SAM 2.1)
  │   ├── 3D Viewport & Interactive Sculptor (Manifold CSG, Voxel SDF, CLIP Eraser)
  │   ├── Print/Build Slicer & Mesh Diagnostics
  │   └── Draggable Developer Tools Labs (Position persistence, Hardware profiler)
  ├── Generation Orchestrator (FastAPI @ Port 8765)
  │   ├── Process Lifecycle Watchdog & Port Sweeper (launch.ps1)
  │   ├── SSE Streaming Job Monitor (/status/{job_id})
  │   └── Hardware Profiler & VRAM Arbitrator
  ├── Model Providers (Replaceable AI Interface)
  │   ├── Local Diffusion (sd-turbo, isolated concept generation)
  │   ├── Local Vision-Language / SAM 2.1 / BiRefNet / Depth Anything v2
  │   └── Cloud AI Interfaces (Gemini, OpenAI, Ollama)
  ├── 3D Generation Pipeline
  │   ├── Hunyuan3D-2 ShapeGen (Geometry Diffusion & Volume Decoding)
  │   ├── Hunyuan3D-2 TexGen (UV Texture Synthesis)
  │   ├── Frontal Bas-Relief & Normal Estimation
  │   └── Alternate Backends (TRELLIS, TripoSR)
  ├── Asset Processing & Mesh Engine
  │   ├── Manifold-3D WASM & Rust Vertex Transform Harness
  │   ├── Trimesh, PyMeshLab, xatlas, Open3D Post-Processors
  │   └── Export Serializers (GLB, STL, OBJ)
  ├── Storage / Projects & Job Queue
  │   ├── Local File System Projects (`projects/`)
  │   └── Asynchronous Threadpool / Job Locks
  └── Configuration (`config.json`, launch parameters)
  ```
- **Data Flow & Lifecycle Sequences**: Mermaid diagrams tracing a file drop from Frame 1 to final 3D GLB export.

---

### Pass 3: AI-Provider Abstraction (`03_AI_PROVIDER_ABSTRACTION.md`)
- **Architectural Decoupling**: Eliminating hardcoded provider calls (Gemini/OpenAI/local SD) in favor of a pluggable provider interface.
- **Provider Interface Design**:
  - Python abstract base class `AIProvider` defining `generate_concept()`, `analyze_image()`, `segment_assistance()`, and `stream_prompt()`.
  - Structured request/response dataclasses: `ConceptRequest`, `ConceptResponse`, `ProviderCapabilities`.
  - Concrete provider implementations:
    - `LocalSDTurboProvider` (current offline default)
    - `GeminiProvider` (Google Gemini 2.0 Flash / Pro)
    - `OpenAIProvider` (ChatGPT / DALL-E 3 / GPT-4o)
    - `OllamaProvider` (Local LLM/VLM execution)
  - Runtime configuration and dynamic fallback cascade.

---

### Pass 4: Code Audit Migration Map (`04_CODE_AUDIT_MIGRATION_MAP.md`)
- Granular tagging across every module and directory using standard tags:
  - `[KEEP]` - Intentional, verified production architecture
  - `[REFACTOR]` - Functional but requires cleanup or modularization
  - `[REPLACE]` - Temporary prototype implementation
  - `[REMOVE]` - BrickGenius legacy debt
  - `[TODO]` - Documented missing functionality
  - `[RISK]` - Technical or architectural concern (e.g., Windows file locking, 8GB VRAM peak allocation)
  - `[QUESTION]` - Requires design decision by the project maintainer

---

### Pass 5: Specialized Deep Dives & Operational Guides
- **`05_GENERATION_PIPELINE.md`**: Deep dive into the 4-Tier Progressive Ingestion Pipeline, plinth clipping guard (+20% down), topological cavity filling, SAM 2.1 smart brush prompt caching, and Hunyuan3D-2 geometry synthesis.
- **`06_DEVELOPMENT_AND_OPERATIONS.md`**: Environment setup, PowerShell semicolon syntax rules, `launch.ps1` lifecycle, port 8765 cleanup, Tauri build steps, troubleshooting hurdles encountered, and OS-level debugging.
- **`07_API_REFERENCE.md`**: OpenAPI/FastAPI endpoint specification with exact request forms, JSON schemas, SSE stream events, and error codes.
- **`08_PROJECT_STRUCTURE.md`**: Complete annotated directory tree mapping every file to its purpose.
- **`09_CHANGELOG_AND_ROADMAP.md`**: Chronological milestone record from BrickGenius to Genie3D Hunyuan v2.1, and future roadmap.

---

### Pass 6: Historical Archives & Antigravity Logs (`_CODEX_HANDOFF/archive/`)
- **`archive/task_logs/`**: Clone and preserve all task logs from Antigravity background tasks (`task-121.log`, `task-131.log`, `task-223.log`, `task-261.log`, `task-329.log`, `task-407.log`, `task-413.log`, `task-419.log`, `task-87.log`, `task-93.log`).
- **`archive/plans_and_walkthroughs/`**: Cloned copies of the full implementation plans and walkthroughs created during the development trajectory.
- **`archive/DECISION_RECORDS.md`**: Architectural Decision Records (ADRs) explaining key decisions (e.g., why Tauri v2 was selected, why Framer Motion `translate` was replaced with viewport coordinates, why BiRefNet is gated behind Tier 2 crops).

---

## Verification Plan

### Automated Verification
1. **Directory & File Structure Integrity**: Verify all markdown documents and archives are generated in `_CODEX_HANDOFF/` and the root beacon `README_ANTIGRAVITY_HANDOFF_FOR_CODEX.md` is valid.
2. **Markdown Syntax & Cross-Link Validation**: Ensure all markdown links point to valid relative paths within the handoff directory or codebase.
3. **Application Build & Tests**:
   - `npm run build` in `genie3d-app/` to confirm frontend builds cleanly.
   - `.\venv\Scripts\python.exe tests/test_tiered_pipeline.py` and `tests/test_api_endpoints.py` to confirm backend test suites pass.

### Manual Verification
1. Review documents for clarity, precision, and thoroughness to ensure any new developer or Codex agent can immediately understand the architecture and continue development seamlessly.
