> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 05 — 3D Generation & Segmentation Pipeline Deep Dive

**Target Audience:** Codex, Computer Vision Engineers, 3D Graphics Specialists  
**Focus:** 4-Tier Progressive Ingestion, 3D Mesh Synthesis, and Memory Discipline  

---

## 1. The 4-Tier Progressive Ingestion Pipeline

To deliver instantaneous user feedback without freezing the UI thread or running heavy neural networks on 4K textures, Genie 3D implements a **4-Tier Progressive Auto-Selection Architecture**.

```
[ Drag & Drop Image ]
        │
        ├──► Tier 0 (<5 ms, 0 MB VRAM)
        │      ├─ Web Worker Alpha Scan & 4-Corner Studio Color-Delta
        │      └─ Immediate UI State: Bounding box visible on Frame 1
        │
        ├──► Tier 1 (20–40 ms, Low VRAM)
        │      ├─ Downsample (256x256) ➔ Fast Salient Proposal (MobileSAM / RMBG-1.4)
        │      ├─ Center-weighted objectness score: Score = AreaRatio * (1 - Dist / MaxDist)
        │      └─ Immediate UI State: Coarse preview mask + snapped crop box
        │
        ├──► Tier 2 (150–250 ms, Target Engine)
        │      ├─ Padded Crop (Tier 1 BBox + 10% Margin) ➔ BiRefNet General
        │      ├─ Sub-pixel edge resolution & base preservation
        │      └─ UI State: High-fidelity matte crossfade
        │
        └──► Tier 3 (Dynamic Fallbacks & Quality Gates)
               ├─ Plinth Clipping Guard: Bottom boundary collision ➔ Dynamic vertical padding (+20% down)
               ├─ Topological Discontinuity Gate: High fragmentation ➔ SAM 2.1 Refiner pass
               └─ Low-Contrast Fusion Gate: Low RGB boundary gradient ➔ Depth Anything v2 disparity cut
```

---

### Tier 0: Canvas Alpha Scan & 4-Corner Color-Delta (<3 ms, 0 MB VRAM)
- **Execution Target:** Dedicated Web Worker (`segmentationWorker.ts`).
- **Mechanism:**
  - **Direct Alpha Check**: Inspects the 4th channel (`A`) of every 4th pixel. If $\ge 2\%$ of non-border pixels are transparent ($A < 250$), it computes the tight bounding box around opaque pixels in under 2 ms.
  - **Studio Color-Delta**: If alpha is uniform, samples $16\times 16$ pixel patches from all 4 corners. Transforms sRGB $\rightarrow$ CIE-XYZ $\rightarrow$ CIE-LAB:
    $$\Delta E_{ab}^* = \sqrt{(\Delta L^*)^2 + (\Delta a^*)^2 + (\Delta b^*)^2}$$
    If corners match a studio background ($\Delta E < 12.0$), the background is identified immediately on Frame 1.

---

### Tier 1: Fast Salient Proposal (20–40 ms, Low VRAM)
- **Endpoint:** `POST /segment/tier1_proposal` (`genie3d_api/segmentation/tiered_pipeline.py`).
- **Mechanism:**
  - Downsamples proxy buffer to a uniform $256\times 256$ resolution.
  - Executes lightweight MobileSAM or RMBG-1.4 proxy pass.
  - Ranks candidate contours using a composite objectness metric:
    $$\text{Score} = \text{AreaRatio} \times \left(1.0 - \frac{\text{Distance}(\text{Center}_{\text{box}}, \text{Center}_{\text{image}})}{\text{MaxDistance}}\right)$$
  - Snaps initial 8-handle bounding box around the highest-scoring subject.

---

### Tier 2: Padded Crop & High-Resolution Segmentation (150–250 ms)
- **Endpoint:** `POST /segment/tier2_cropped`.
- **Mechanism:**
  - Rather than feeding the entire uncropped 4K image to BiRefNet (which would consume excessive VRAM and slow down inference), the backend crops the native image strictly to the Tier 1 bounding box with a **10% contextual margin**.
  - Runs **BiRefNet General** (`ZhengPeng7/BiRefNet-general-epoch_244.pth`) on the cropped patch.
  - Composites the resulting alpha matte back into the full canvas at native pixel dimensions.

---

### Tier 3: Dynamic Quality Gates & Safeguards

```
[ Tier 2 Cropped Output ]
         │
         ├── Check Bottom Edge Collision ──► Contact Detected? ──► Expand Bottom +20% & Re-run (Plinth Guard)
         │
         ├── Check Connected Components  ──► Fragmented Islands? ─► Refine via SAM 2.1 (Topological Gate)
         │
         └── Check Sobel Edge Contrast   ──► Low Color Gradient? ─► Fuse Depth Anything v2 Cut (Contrast Gate)
```

1. **Plinth Clipping Guard**:
   - In 3D generation, truncating a statue's base or a product's stand destroys structural integrity.
   - Tier 3 samples the lowest 3 horizontal rows of the cropped output. If foreground pixels intersect the bottom boundary, it automatically triggers downward crop expansion:
     $$y_2^{\text{new}} = \min(\text{Height}, y_2 + 0.20 \times (y_2 - y_1))$$
   - The crop is re-segmented, successfully restoring the pedestal.
2. **Topological Discontinuity Gate**:
   - Detects disconnected floating islands using OpenCV connected components. Prunes dust artifacts while preserving intended multi-part geometry.
3. **Low-Contrast Depth Fusion**:
   - When object and background share near-identical color (e.g. white statue on light-grey studio backdrop), RGB gradients fail.
   - Fuses Depth Anything v2 depth boundary estimates to cleanly bisect the subject.

---

## 2. Interactive Smart Brush SAM 2.1 Decoding (<25 ms)

For user-guided adjustments (adding missed parts or erasing unwanted elements):
- **Image Embeddings Initialization:** Upon image ingestion, `interactive_session_manager.set_image()` pre-computes SAM 2.1 image embeddings in a background thread.
- **Interactive Decoding (`POST /segment/interactive_prompt`):**
  - When the user draws with the Smart Brush (Green = Add, Red = Subtract), coordinate points and labels are sent to the backend.
  - SAM 2.1 decodes the lightweight prompt tokens against the pre-cached embeddings in `<25 ms`.
  - The updated mask is returned to the client and crossfaded smoothly on the canvas.

---

## 3. Hunyuan3D-2 3D Generative Mesh Synthesis

Once segmentation is approved, clicking **Generate 3D** dispatches the job to `gen_runner.py`:

```
[ Segmented RGBA Image ]
           │
           ▼
[ Hunyuan3D-2 DiT Volume Sampler ] ── (30 Steps, Guidance: 7.5, Progress: 25%..75%)
           │
           ▼
[ Sparse Octree Volume Decoder ] ── (Resolution: 128 / 256 / 512, Progress: 75%..80%)
           │
           ▼
[ Frontal Bas-Relief & Normal Fusion ] ── (Wei-Klette Integration, Progress: 80%..90%)
           │
           ▼
[ Optional Texture Inpainting (TexGen) ] ── (Multi-view Normal Projector, Progress: 90%..98%)
           │
           ▼
[ GLB Export & PyMeshLab Cleanup ] ── (Complete: 100%)
```

### Key Generation Parameters
- **Octree Resolution:**
  - `128`: Low VRAM (safe for 8GB GPUs). Produces watertight base mesh fast (~30–45s).
  - `256`: Recommended production preset (requires $\ge 12$ GB VRAM). High surface fidelity.
  - `512`: Ultra preset ($\ge 16$ GB VRAM). Maximum geometric density.
- **Frontal Bas-Relief (Wei-Klette Integration):**
  - Synthesizes surface normal maps from the input image using Sobel gradients and monocular depth.
  - Integrates the 2D vector field using the **Wei-Klette** formulation to project micro-relief (facial contours, engraved patterns, fabric textures) directly onto the front vertices of the generated 3D mesh.

---

## 4. 8GB VRAM Management & Memory Eviction Protocols

To ensure 100% stability on standard 8GB consumer GPUs (RTX 3070, RTX 4060):
1. **Pipeline Isolation:** Segmentation models (SAM 2.1, BiRefNet) and 3D generation models (Hunyuan3D DiT) are never resident in GPU memory at the same time on Low hardware tiers.
2. **Post-Inference Cleanup:**
   ```python
   # Explicit eviction pattern after every stage
   del intermediate_tensors
   if torch.cuda.is_available():
       torch.cuda.empty_cache()
       torch.cuda.ipc_collect()
   gc.collect()
   ```
3. **Mutual Exclusion Lock:** `_generate_route_lock` in `server.py` rejects concurrent generation requests with `429 Too Many Requests`, protecting VRAM from unexpected spikes.

