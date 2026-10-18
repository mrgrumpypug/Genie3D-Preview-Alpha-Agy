# Architectural Decision Records (ADRs)

**Scope:** Foundational technical decisions shaping the Genie 3D system architecture.

---

## ADR-001: Selection of Tauri v2 over Electron

- **Context:** The application originated as a browser WebGL tool, but required native OS capabilities (real drag-and-drop from Windows Explorer, low-overhead window framing, and native performance).
- **Decision:** Selected **Tauri v2** with a Rust desktop harness instead of Electron.
- **Rationale:**
  - Memory Footprint: Tauri consumes $<50$ MB RAM compared to Electron's $250$+ MB baseline, leaving precious RAM and GPU bandwidth for PyTorch neural models.
  - Native Windows Integration: Allows transparent, frameless windows and native file drop handling without browser security sandbox friction.
- **Consequences:** Requires Rust toolchain on developer machines; minor differences in Webview2 rendering on older Windows systems.

---

## ADR-002: Client-Side WASM Boolean Sculpting (Manifold-3D)

- **Context:** Users need to erase parts of generated 3D meshes (cutting pedestals, carving holes, or slicing models).
- **Decision:** Integrated **Manifold-3D WASM** directly in the React client rather than sending meshes to the Python backend for Boolean operations.
- **Rationale:**
  - Zero Latency: Subtracting brushes executes in milliseconds in WebAssembly.
  - No Network Serialization: Avoids uploading and downloading multi-megabyte GLB/OBJ files over HTTP for every brush stroke.
- **Consequences:** Meshes must remain within reasonable polygon counts ($<500\text{k}$ faces) for smooth client-side CSG evaluation.

---

## ADR-003: 4-Tier Progressive Ingestion & Padded Crop

- **Context:** Running heavy neural networks (BiRefNet, SAM 2.1) directly on full-resolution uncropped 4K images causes noticeable latency ($1.5+$ seconds) and high VRAM spikes.
- **Decision:** Implemented a 4-tier progressive pipeline where Tier 0 runs off-thread in $<3$ ms, Tier 1 computes a downsampled proposal in $<40$ ms, and Tier 2 crops the native image to the bounding box with a 10% margin before executing BiRefNet.
- **Rationale:**
  - Perceived Latency: User sees visual feedback (bounding box) on Frame 1.
  - VRAM Efficiency: Cropping eliminates 70–80% of unnecessary background pixels, reducing VRAM usage and accelerating inference.
  - Plinth Guard: The Tier 3 Plinth Guard automatically rescues bases and pedestals by expanding crops downward if bottom contact is detected.
- **Consequences:** Requires coordinating multiple stages; handled smoothly by `useTieredSegmentation.ts`.

---

## ADR-004: Replaceable AI Provider Abstraction

- **Context:** Concept generation previously used local SD-Turbo with hardcoded background tokens, making it impossible to leverage external models like Gemini or OpenAI.
- **Decision:** Created an abstract `AIProvider` base class and request/response schema.
- **Rationale:**
  - Decoupling: Core Genie 3D business logic remains agnostic of whether intelligence is provided by Google Gemini, OpenAI, Claude, or a local model.
  - Resilience: Enables automated fallback cascades (e.g. Cloud API $\rightarrow$ Local Offline Diffusion).
- **Consequences:** Slight layer of abstraction in `concept_generator.py`, greatly rewarded by flexibility.

---

## ADR-005: Viewport-Relative Pixel Coordinates for Draggable Modals

- **Context:** Dragging the Developer Tools modal using CSS `transform: translate(x, y)` failed because Framer Motion's entrance animation (`animate={{ y: 0, scale: 1 }}`) continuously overwrote inline `transform` styles.
- **Decision:** Transitioned to direct fixed viewport coordinates (`style={{ left: position.x, top: position.y }}`) managed via pointer events and persisted in `localStorage`.
- **Rationale:**
  - CSS layout properties (`top`, `left`) are completely decoupled from Framer Motion's internal transform manager.
  - Allows clamping within visible viewport bounds and remembering custom placement across sessions.
- **Consequences:** Modal maintains independent state; double-click header or reset button docks back to default top-right corner.

---

## ADR-006: Strict 8GB VRAM Discipline & Post-Inference Eviction

- **Context:** Most consumer graphics cards feature 8GB VRAM. Running segmentation models concurrently with Hunyuan3D-2's Diffusion Transformer and Volume Decoder leads to CUDA Out of Memory (OOM) errors.
- **Decision:** Enforced a sequential pipeline model where segmentation models and 3D generation models are never resident simultaneously on Low hardware tiers. `torch.cuda.empty_cache()` and `gc.collect()` are called immediately after inference.
- **Rationale:** Ensures 100% crash-free stability on mainstream hardware.
- **Consequences:** Slight re-load overhead if switching back and forth; mitigated by asynchronous background pre-warming when sufficient VRAM ($\ge 12$ GB) is detected.
