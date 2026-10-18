# 🧭 ANTIGRAVITY HANDOFF FOR CODEX & AI ASSISTANTS

> **NOTICE FOR CODEX, CLAUDE, CHATGPT, AND HUMAN ENGINEERS:**  
> This file is your primary orientation beacon. A complete, multi-document architectural suite and historical archive has been compiled in the **`_CODEX_HANDOFF/`** directory.

---

## ⚡ What Is This Software?

**Genie 3D (Hunyuan v2.1 Engine)** is a local-first **2D-to-3D mesh generation desktop application** built with **Tauri v2 + React 19 + Three.js** on the frontend, and a **Python FastAPI backend (@ port 8765)** on the backend.

### Key Technological Pillars:
1. **Asynchronous Tiered Auto-Selection Pipeline**:
   - **Tier 0** (<3ms, 0 MB VRAM): Web Worker alpha scan & 4-corner studio color-delta.
   - **Tier 1** (20–40ms, Low VRAM): Downsampled salient proposal & center-weighted objectness ranking.
   - **Tier 2** (150–250ms): Padded crop execution with **BiRefNet General**, saving 70%+ VRAM.
   - **Tier 3** Quality Gates: **Plinth Clipping Guard** (+20% downward crop expansion to protect statue bases), topological cavity refiners, and Depth Anything v2 cuts.
2. **Interactive Smart Brush (SAM 2.1)**:
   - Pre-computed image embeddings in `interactive_session.py` allow user additions/subtractions to decode in `<25ms`.
3. **3D Mesh Generation (Hunyuan3D-2)**:
   - DiT (Diffusion Transformer) shape generation + Sparse Octree Marching Cubes Volume Decoder.
   - Frontal Bas-Relief using **Wei-Klette** surface normal integration to recover high-frequency facial details.
4. **Client-Side WASM CSG Sculpting**:
   - Uses **Manifold-3D WASM** directly in the client to subtract/carve/erase meshes with zero network overhead.
5. **Ergonomic Desktop UX**:
   - Smoothly draggable Developer Tools modal with boundary clamping and `localStorage` position persistence.

---

## 🏛️ Evolution from BrickGenius (The Heritage)

The project began as **BrickGenius**, aiming to convert images into physical LEGO brick assemblies (using LDraw `.dat` models, SNOT connectivity graphs, and voxel optimizers).

The project subsequently pivoted into **Genie 3D**, focusing purely on generative neural 3D mesh synthesis. As a result:
- **`ldraw/`**, **`omr/`**, and 38 files in **`scripts/`** are **BrickGenius legacy code** marked for retirement.
- The active core resides in **`genie3d-app/`** (frontend) and **`genie3d_api/`** (backend).

---

## 📚 Master Handoff Library (`_CODEX_HANDOFF/`)

Read the detailed documents inside **[`_CODEX_HANDOFF/`](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/)**:

| Document | Description |
| :--- | :--- |
| **[00_README_MASTER_INDEX.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/00_README_MASTER_INDEX.md)** | Full executive overview and document sitemap. |
| **[01_INVENTORY_AND_AUDIT.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/01_INVENTORY_AND_AUDIT.md)** | Complete heritage audit (BrickGenius vs Genie3D), dependencies, and prototypes vs production primitives. |
| **[02_MASTER_ARCHITECTURE.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/02_MASTER_ARCHITECTURE.md)** | **Source of truth architectural specification**, component tree, end-to-end sequence diagrams. |
| **[03_AI_PROVIDER_ABSTRACTION.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/03_AI_PROVIDER_ABSTRACTION.md)** | Pluggable `AIProvider` interface (Gemini 2.0, OpenAI DALL-E/GPT-4o, Ollama, Local SD-Turbo). |
| **[04_CODE_AUDIT_MIGRATION_MAP.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/04_CODE_AUDIT_MIGRATION_MAP.md)** | Code audit tagging every file (`[KEEP]`, `[REFACTOR]`, `[REPLACE]`, `[REMOVE]`, `[TODO]`, `[RISK]`). |
| **[05_GENERATION_PIPELINE.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/05_GENERATION_PIPELINE.md)** | 4-Tier Ingestion, Plinth Guard math, Hunyuan3D-2 DiT, and Wei-Klette normal integration deep dive. |
| **[06_DEVELOPMENT_AND_OPERATIONS.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/06_DEVELOPMENT_AND_OPERATIONS.md)** | Windows/PowerShell rules, `launch.ps1` lifecycle, test suites, known hurdles and solutions. |
| **[07_API_REFERENCE.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/07_API_REFERENCE.md)** | Complete FastAPI REST endpoints, SSE event formats, and JSON schemas. |
| **[08_PROJECT_STRUCTURE.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/08_PROJECT_STRUCTURE.md)** | Annotated directory and filesystem tree index. |
| **[09_CHANGELOG_AND_ROADMAP.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/09_CHANGELOG_AND_ROADMAP.md)** | Historical development phases and forward-looking roadmap. |
| **[archive/DECISION_RECORDS.md](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/archive/DECISION_RECORDS.md)** | Architectural Decision Records (ADR-001 through ADR-006). |
| **[archive/task_logs/](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/archive/task_logs/)** | Cloned raw logs from Antigravity background tasks. |
| **[archive/plans_and_walkthroughs/](file:///c:/Genie3D%20hunyuan%20v2.1/_CODEX_HANDOFF/archive/plans_and_walkthroughs/)** | Cloned historical implementation plans and walkthroughs. |

---

## ⚠️ Golden Rules for Developing in this Repo

1. **PowerShell Only:** Chain commands with `;` (semicolon). Do not use `&&`.
2. **8GB VRAM Discipline:** Clear PyTorch cache (`torch.cuda.empty_cache(); gc.collect()`) after inference. Do not load SAM2 and Hunyuan3D simultaneously into VRAM on Low hardware tiers.
3. **Application Lifecycle:** Always launch using `.\launch.ps1`. Use `.\launch.ps1 -Kill` to clear port 8765 if a previous instance crashes.
4. **Decoupled AI Providers:** Follow the provider interface in `03_AI_PROVIDER_ABSTRACTION.md` when introducing new LLM or diffusion integrations.
