> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 09 — Historical Changelog & Development Roadmap

**Target Audience:** Codex, Future Maintainers, Product Architects  
**System:** Genie 3D (Hunyuan v2.1 Engine)  

---

## 1. Evolution from BrickGenius to Genie 3D

```
[ BrickGenius (Phases 1–12) ]
  • LDraw CAD parsing & SNOT adjacency graphs
  • Voxel-to-LEGO brick greedy optimization
  • Tkinter desktop interface
         │
         ▼ (Pivot)
[ Genie 3D Alpha (Phases 13–15) ]
  • Deprecated Tkinter in favor of browser Three.js canvas
  • Integrated Tencent Hunyuan3D-2 for neural 3D mesh synthesis
  • Established strict 8GB GPU VRAM discipline
         │
         ▼
[ Genie 3D Desktop Studio (Phases 16–18) ]
  • Converted to standalone Tauri v2 native desktop app (Rust shell)
  • Added WASM Manifold CSG 3D sculpting & eraser lab
  • Implemented Frontal Bas-Relief (Wei-Klette normal integration)
  • Added cached SAM 2.1 Smart Brush session (<25ms latency)
         │
         ▼
[ Genie 3D Production Engine (Phases 19–20) ]
  • Asynchronous 4-Tier Progressive Auto-Selection Pipeline
  • Plinth Clipping Guard (+20% downward crop expansion)
  • Interactive 8-handle Bounding Box with rule-of-thirds grid
  • Quality Preset dropdown (Low, Medium, High, Ultra, Custom)
  • Draggable Developer Tools with viewport clamping & position persistence
```

---

## 2. Detailed Phase Milestone Log

### Phase 16: Tauri v2 Native Desktop Conversion
- Replaced browser-only architecture with Tauri v2 + Rust desktop wrapper.
- Built custom frameless TitleBar with window minimization, maximization, and close handlers.
- Created `launch.ps1` with automated pre-flight process termination and port 8765 sweeping.
- Integrated `manifold-3d` WASM engine for client-side Boolean mesh sculpting without server round-trips.

### Phase 17: Frontal Bas-Relief & Normal Estimation
- Developed `frontal_bas_relief.py` implementing the Wei-Klette surface normal integration formula.
- Solved oversmoothing in diffusion models by capturing high-frequency facial features and embossing them directly onto front mesh vertices.

### Phase 18: SAM 2.1 Interactive Smart Brush & Multi-Engine Catalog
- Implemented `interactive_session.py` to pre-calculate SAM 2.1 image embeddings upon file drop.
- Enabled real-time Smart Brush drawing (Green = Add, Red = Subtract) decoding in `<25ms`.
- Added Lasso ROI circle-to-select tool.
- Built modular `engine_registry.py` supporting BiRefNet General, Depth-Guided matting, and Studio Color-Delta.

### Phase 19: 4-Tier Progressive Ingestion Pipeline & Plinth Guard
- Eliminated perceived drop latency via off-thread Web Worker Tier 0 alpha scan (<3ms).
- Built Tier 1 downsampled proposal (20–40ms) with center-weighted objectness scoring.
- Implemented Tier 2 padded crop execution, eliminating VRAM bloat from uncropped 4K textures.
- Engineered Tier 3 **Plinth Clipping Guard**: automatically detects contact with bottom crop edge and dynamically expands downward by **+20%** to preserve statue bases and pedestals.
- Designed `InteractiveBoundingBox.tsx` with 8 responsive handles and live rule-of-thirds grid.

### Phase 20: Ergonomic Refinements & Draggable DevTools
- Replaced segmented button group with standardized `QUALITY PRESET` dropdown (`Low`, `Medium`, `High`, `Ultra`, `Custom`) synchronized to inference sliders.
- Converted Tiered Auto-Selection into an experimental toggle in DevTools, defaulting to `false` and remembered across sessions.
- Defaulted DevTools accordion tabs to collapsed.
- Replaced broken transform-based dragging with direct fixed viewport pixel positioning (`left`, `top`) and pointer capture, enabling fluid window-wide dragging with `localStorage` persistence and quick docking reset (`↺` or double-click header).

---

## 3. Forward-Looking Roadmap & High-Priority TODOs

### Milestone 21: Pluggable AI Provider Layer (`[TODO]`)
- [ ] Implement `AIProvider` base class and request/response models in `genie3d_api/providers/`.
- [ ] Add `GeminiProvider` utilizing Google Gemini 2.0 Flash and Imagen 3 for zero-VRAM concept generation.
- [ ] Add `OpenAIProvider` for DALL-E 3 and GPT-4o vision analysis.
- [ ] Expose active provider selection in Developer Tools.

### Milestone 22: Codebase Decoupling & Legacy Retirement (`[CLEANUP]`)
- [ ] Archive `ldraw/`, `omr/`, and obsolete `scripts/` into a detached archive folder to free disk space.
- [ ] Replace root `README.md` with standard Genie 3D documentation.
- [ ] Move loose test images (`_debug_*.png`, `_thumb_*.png`) into `tests/fixtures/`.
- [ ] Decompose `SegmentView.tsx` (currently 113KB) into modular subcomponents:
  - `SegmentationCanvas.tsx`
  - `SegmentationControls.tsx`
  - `SegmentationPresets.tsx`

### Milestone 23: Digital Fabrication & Slicing Export (`[FEATURE]`)
- [ ] Support native export to Bambu Lab `.3mf` with pre-configured support geometries.
- [ ] Add hollow-infill wall thickness generator in `PrintBuildPreview.tsx` to optimize resin and filament usage.
- [ ] Integrate automatic model orientation algorithm to minimize overhang supports during 3D printing.

