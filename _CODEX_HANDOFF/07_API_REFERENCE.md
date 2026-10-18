> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 07 — FastAPI Endpoints & Protocol Reference

**Target Audience:** Codex, Frontend Engineers, Integration Developers  
**Base URL:** `http://127.0.0.1:8765`  
**Protocol:** HTTP/1.1 REST + Server-Sent Events (SSE)  

---

## 1. System & Lifecycle Endpoints

### `GET /health`
Verifies backend connectivity and health.
- **Response `200 OK`:**
  ```json
  { "status": "ok", "app": "Genie 3D API" }
  ```

### `GET /hardware`
Inspects CUDA GPU attributes and returns recommended generation tier.
- **Response `200 OK`:**
  ```json
  {
    "vram_gb": 8.0,
    "tier": "Low",
    "gpu_name": "NVIDIA GeForce RTX 3070"
  }
  ```

### `POST /pipeline/prewarm`
Asynchronously pre-allocates downstream 3D pipeline context while the user evaluates segmentation.
- **Response `200 OK`:**
  ```json
  { "status": "ok", "message": "Downstream 3D pipeline pre-warm scheduled" }
  ```

---

## 2. Progressive Segmentation Endpoints

### `GET /segmentation/engines`
Returns dynamically discovered segmentation engines and hardware info.
- **Response `200 OK`:**
  ```json
  {
    "hardware": { "vram_gb": 8.0, "recommended_tier": "Low" },
    "engines": [
      {
        "id": "birefnet_general",
        "name": "BiRefNet General",
        "description": "High-fidelity dichotomous edge matting",
        "vram_cost_mb": 1400,
        "is_available": true
      }
    ]
  }
  ```

### `POST /segment/tier1_proposal`
Tier 1 Fast Salient Proposal (20–40 ms). Downsamples proxy buffer, extracts salient contours, and returns snapped crop box.
- **Form Data:**
  - `image`: UploadFile (Raw PNG/JPG)
  - `target_size`: int (default `256`)
  - `engine_preference`: str (default `"rmbg_standard"`)
- **Response `200 OK`:**
  ```json
  {
    "bbox": [32, 74, 480, 416],
    "score": 0.892,
    "elapsed_ms": 32.4,
    "preview_mask_b64": "<base64>"
  }
  ```

### `POST /segment/tier2_cropped`
Tier 2 Production Cropped Segmenter & Tier 3 Quality Gate.
- **Form Data:**
  - `image`: UploadFile
  - `bbox`: str (JSON array `[x1, y1, x2, y2]`)
  - `target_engine`: str (`"birefnet_general"`)
  - `context_margin`: float (default `0.10`)
  - `fill_cavities`: bool (default `true`)
  - `strip_shadows`: bool (default `true`)
  - `smooth_boundaries`: bool (default `true`)
- **Response `200 OK`:**
  ```json
  {
    "bbox": [28, 70, 485, 420],
    "rgba_b64": "<base64-png-bytes>",
    "elapsed_ms": 185.2,
    "quality_gates": {
      "plinth_expanded": true,
      "topological_refiner_used": false,
      "depth_cut_applied": false,
      "initial_crop": [32, 74, 480, 416],
      "expanded_bottom_px": 35
    }
  }
  ```

### `POST /segment_sam2`
Full-canvas auto, lasso ROI, or point-prompted segmentation.
- **Form Data:**
  - `image`: UploadFile
  - `mode`: str (`"auto"`, `"lasso"`, `"points"`)
  - `engine_id`: str (default `"birefnet_general"`)
  - `points`: str (JSON array `[[x, y], ...]`)
  - `labels`: str (JSON array `[1, 0, ...]`)
- **Response `200 OK`:**
  ```json
  {
    "bbox": { "x": 30, "y": 70, "w": 450, "h": 350 },
    "rgba_b64": "<base64>",
    "fallback": false,
    "engine_used": "birefnet_general"
  }
  ```

### `POST /segment/interactive_prompt`
Decodes real-time Smart Brush strokes against cached SAM 2.1 embeddings (<25 ms).
- **Form Data:**
  - `points`: str (JSON array `[[x, y]]`)
  - `labels`: str (JSON array `[1]` for Add, `[0]` for Subtract)
  - `session_id`: str (default `"default"`)
  - `mode`: str (`"add"` | `"subtract"`)
- **Response `200 OK`:**
  ```json
  {
    "status": "ok",
    "mask_b64": "<base64-png>",
    "mode": "add"
  }
  ```

---

## 3. Concept Generation Endpoint

### `POST /text2image`
Generates isolated 2D concept images from text prompts with studio background isolation tokens.
- **Form Data:**
  - `prompt`: str
  - `seed`: Optional[int]
- **Response `200 OK`:**
  ```json
  {
    "image_b64": "<base64-png>",
    "seed": 48192041,
    "prompt": "futuristic robot, single object, centered, solid plain white background..."
  }
  ```

---

## 4. 3D Generation & Asset Endpoints

### `POST /generate`
Submits a 3D mesh synthesis job to Hunyuan3D-2.
- **Form Data:**
  - `image`: Optional[UploadFile] (Segmented RGBA PNG)
  - `prompt`: Optional[str]
  - `generate_texture`: bool (default `false`)
  - `steps`: int (default `30`)
  - `guidance`: float (default `7.5`)
  - `octree_res`: int (`128`, `256`, `512`)
  - `bas_relief`: bool (default `false`)
  - `mesh_upscale`: bool (default `true`)
  - `model_version`: str (`"2.1"` | `"2.0"`)
- **Response `200 OK`:**
  ```json
  { "job_id": "8a3f1b" }
  ```
- **Response `429 Too Many Requests`:** Returned if another generation job is already in progress.

### `GET /status/{job_id}`
Server-Sent Events (SSE) stream tracking real-time generation progress.
- **Header:** `Content-Type: text/event-stream`
- **Stream Event Format:**
  ```
  data: {"status": "running", "progress": 0.45, "stage": "Diffusion Sampling Step 14/30", "elapsed_s": 12.4, "eta_s": 15.1}
  
  data: {"status": "complete", "progress": 1.0, "stage": "Mesh Complete", "glb_url": "/download/8a3f1b"}
  ```

### `GET /download/{job_id}`
Streams the compiled `.glb` binary mesh to the client.
- **Header:** `Content-Type: model/gltf-binary`

### `POST /export`
Converts active mesh to target digital fabrication format.
- **Form Data:**
  - `job_id`: str
  - `format`: str (`"stl"` | `"obj"`)
- **Response `200 OK`:** Binary file stream.

