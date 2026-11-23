# Genie3D — Dual Material Intelligence Research (`DUAL_MATERIAL_RESEARCH.md`)

**Date**: 2026-10-23  
**Target Workspace**: `C:\Genie3D_TREE3_TEST`  
**Detected Host Hardware**: NVIDIA GeForce RTX 4060 Laptop GPU (8,188 MiB VRAM, Driver 616.92), Windows 11 x86_64  
**Primary 3D Engine (Preserved)**: Hunyuan3D 2.1 (`tencent/Hunyuan3D-2.1`)

---

## 1. Executive Summary

This document records the technical investigation of two open-source material intelligence repositories requested for optional, experimental integration into Genie3D’s right sidebar (`3D Options`):

1. **SUPRA-Tex** (`https://github.com/Supra-3D/SUPRA-Tex`) — Observation-guided 3D PBR texture & material completion (`Albedo`, `Roughness`, `Metallic`, normal/detail preservation).
2. **MaterialSeg3D** (`https://github.com/PROPHETE-pro/MaterialSeg3D`) — 3D surface material segmentation and physical PBR material property assignment (`MIO` / `MIO++` material dictionaries).

Both repositories were cloned into isolated scratch storage (`C:\Users\filip\.gemini\antigravity\brain\3cd99647-a0aa-443c-ad81-a7db31a1cc98\scratch\research_repos\`) and inspected directly at source level before planning any edits to Genie3D.

---

## 2. Upstream Repository 1: SUPRA-Tex

### 2.1 Pinned Commit & License
- **Repository URL**: `https://github.com/Supra-3D/SUPRA-Tex`
- **Pinned Commit**: `e1c5c02805225d33b82fc9d69dd5ebd623d1f2e0` (`HEAD` of `main`)
- **Code License**: **Apache License 2.0** (`LICENSE`).
- **Model & Dependency Licenses**:
  - `supra3d/supra-tex` HuggingFace weights (`completion/denoiser_step0030000.safetensors`, `material/adapter_model.safetensors`): Apache-2.0.
  - `microsoft/TRELLIS.2-4B` (4 sparse-voxel VAEs used in stage 2 completion): MIT License.
  - `Qwen/Qwen-Image-2.1` or `FireRedTeam/FireRed-Image-Edit-1.1` (base 2D material map predictor): Apache-2.0 / respective upstream model terms.
  - `Ruicheng/moge-2-vitl-normal` (`MoGe-2` monocular camera/geometry estimator): MIT License.

### 2.2 Inspected Source Files & Responsibilities

| File Path | Inspected Role & Exact Input/Output Contract |
|---|---|
| `texturing.py` | CLI entrypoint for existing-mesh texturing. Accepts `--input-dir` (or `--image` + `--mesh` + `--camera`) and `--output`, `--resolution` (`512` or `1024`), `--steps` (`12`), `--cfg-strength` (`3.5`), `--texture-size` (`2048`), `--low-vram`. Calls `prepare_existing_mesh_input_dir()` then `run_completion()`. |
| `supratex/frontend/pipeline.py` | Orchestrates 2D material map generation before 3D completion (`run_frontend` and `prepare_existing_mesh_input_dir`):<br>1. `prepare_image` (`supratex/frontend/preprocess.py`): Takes RGBA image (or segments via `birefnet`), crops to foreground bounding box, pads to square RGBA (`condition_rgba.png`) with binary alpha (`>= 254`).<br>2. `estimate` (`supratex/frontend/camera.py`): Runs `MoGe-2` (`Ruicheng/moge-2-vitl-normal`) to estimate `camera_angle_x` (radians) and `distance` (`camera.json`), or reuses user-supplied `camera.json`.<br>3. `predict_material_maps` (`supratex/frontend/material_qwen.py` / `material_firered.py`): Runs `Qwen-Image-2.1` + LoRA adapter (`material/adapter_model.safetensors`, 134 MB) to synthesize 1024×1024 `albedo.png` (RGB) and `mra.png` (`R=metallic, G=roughness, B=alpha`).<br>4. Normalizes mesh vertices into `[-0.5, 0.5]^3` and writes `geometry.pt` (`{"verts": float32[N,3], "faces": int64[M,3]}`). |
| `supratex/inference/native_observation.py` | `extract_native_observation()`: Voxelizes the input mesh into an `o_voxel` sparse grid (`resolution=512` or `1024`), projects sparse voxel centers into the aligned camera view (`camera_angle_x`, `distance`), performs CPU Numba-JIT 3D DDA raycasting (`_dda_visibility_kernel`) to filter occluded voxels, and samples `albedo.png` + `mra.png` into a 6-channel sparse tensor (`[rgb(3), metallic(1), roughness(1), alpha(1)]`) alongside an observation mask. |
| `supratex/pipelines/observation_guided_completion.py` | `ObservationGuidedCompletionPipeline`: Encodes clean mesh shape via `shape_vae_encoder`, encodes partial front-projected texture via `tex_vae_encoder`, runs rectified flow-matching diffusion (`denoiser_step0030000.safetensors`, 2.1B params, 8.38 GB) conditioned on DINOv3 image features + observed latent mask, and decodes full 3D sparse-voxel PBR attributes (`base_color`, `metallic`, `roughness`, `alpha`) via `shape_vae_decoder` + `tex_vae_decoder`. |
| `supratex/inference/pipeline.py` | Implements `_run_completion` and `_run_completion_low_vram` (sequential GPU stage loading with `gc.collect()` + `torch.cuda.empty_cache()` between stages) and exports the textured GLB via `o_voxel.postprocess.to_glb()`. |
| `supratex/models/checkpoints.py` | Resolves weights from `--weights-dir` or HuggingFace (`supra3d/supra-tex` + `microsoft/TRELLIS.2-4B`). |

### 2.3 Hardware, OS & Dependency Findings for SUPRA-Tex
1. **Upstream Full 3D Completion Stack**:
   - Upstream `SUPRA-Tex` requires four compiled CUDA C++ extensions from the TRELLIS.2 ecosystem (`o_voxel`, `cumesh`, `flex_gemm`, `nvdiffrast`) and ~20+ GB of external model weights (`Qwen-Image-2.1` + `microsoft/TRELLIS.2-4B` + `supra3d/supra-tex`).
   - Upstream benchmarks on Linux RTX 3090 (24 GB VRAM) with `--low-vram` measure **12.6 GiB peak VRAM**, **32.4 GiB system RAM**, and **~665s runtime** (`README.md`).
2. **Current Genie3D Host Reality (RTX 4060 Laptop GPU, 8 GB VRAM, Windows)**:
   - Neither `o_voxel`/`cumesh`/`flex_gemm` nor the 20+ GB `supra3d/supra-tex` + `TRELLIS.2-4B` checkpoints are installed in `C:\Genie3D_TREE3_TEST\Hunyuan3D-weights`.
   - However, Genie3D **already** has:
     - Hunyuan3D 2.1 shape + UV texture painting (`load_texture_pipeline` in `gen_runner.py`).
     - Marigold camera-space normal estimation (`genie3d_api/normal_estimator.py`: `prs-eth/marigold-normals-v1-1`) and Wei-Klette / Poisson-DCT normal integration (`genie3d_api/geometry_transplant.py`).
     - `xatlas` UV parameterization and `trimesh.visual.material.PBRMaterial` export (`metallicRoughnessTexture`, `normalTexture`, `baseColorTexture`).
3. **Architecture Decision for Provider 1 (`supra_tex` / Advanced PBR)**:
   - Implement a modular `SupraTexMaterialProvider` in `genie3d_api/materials/supra_tex_provider.py` that:
     1. **Inspects runtime & checkpoint availability honestly** (`inspect_supra_tex_capabilities()`): checks whether native `supratex` + `o_voxel` + `supra3d/supra-tex` checkpoints exist locally (or via configured `SUPRATEX_ROOT` / `SUPRATEX_WEIGHTS_DIR`).
     2. **Full Upstream Mode (`supratex_native`)**: When upstream `supratex` modules, CUDA extensions, and checkpoints are installed, prepares the exact SUPRA-Tex `--input-dir` format (`geometry.pt`, `camera.json`, `condition_rgba.png`, `albedo.png`, `mra.png`) and invokes `supratex.inference.pipeline.run_completion(..., low_vram=True)` in an isolated worker.
     3. **Local Observation-Guided PBR Fallback Mode (`observation_pbr_local`)**: On 8 GB Windows systems where the 24 GB Linux-only `TRELLIS.2` sparse-voxel completion weights/extensions are absent, clearly reports the upstream checkpoint/extension status in capability diagnostics while providing an optional, real **Observation-Guided PBR Material Synthesizer** that reuses SUPRA-Tex’s exact MRA decomposition contract (`albedo`, `metallic`, `roughness`, plus tangent/object-space normal map from reference image + chromaticity/specular-highlight/micro-contrast decomposition + visibility-weighted raycast projection onto the mesh's UV atlas) to embed real `baseColorTexture`, `metallicRoughnessTexture` (glTF standard `G=roughness, B=metallic`), and `normalTexture` into the exported GLB!
     4. Never claims full upstream 24 GB TRELLIS.2 completion ran when running in local observation-PBR mode or when `model_required` is reported—every status badge and job log states the exact execution mode truthfully.

---

## 3. Upstream Repository 2: MaterialSeg3D

### 3.1 Pinned Commit & License
- **Repository URL**: `https://github.com/PROPHETE-pro/MaterialSeg3D`
- **Pinned Commit**: `981d72eee2bc526b1c72fb37460445c59d25fd0e` (`HEAD` of `main`)
- **Code & Asset License**: Public research release accompanying *"MaterialSeg3D: Segmenting Dense Materials from 2D Priors for 3D Assets"* (arXiv:2404.13973). `MIO.pkl` and `MIO++.pkl` are small physical PBR lookup tables (~8 KB each) included directly in the repository.

### 3.2 Inspected Source Files & Responsibilities

| File Path | Inspected Role & Exact Input/Output Contract |
|---|---|
| `gradio_demo.py` | Demo pipeline for rigid categories (`car, furniture, building, instrument, plant`). Renders 41 views via Blender 2.90, runs an `mmsegmentation` 2D checkpoint (`work_dir/<category>/ckpt.pth`), remaps class indices via `mapping = {3:2, 4:2, 5:3, 6:4, 7:5, 8:6, 9:6, 10:7, 11:7, 12:8, 13:9, 14:10, 15:11, 16:12, 17:13, 18:14, 19:15}`, and calls `Text2Tex/scripts/view_2_UV.py`. |
| `MIO.pkl` & `MIO++.pkl` | Python pickled dictionaries mapping semantic material class IDs (`0..15`) to `(Roughness, Metallic)` tuples in `255`-scale:<br>• `0` (Background): `(255, 0)` → `R=1.00, M=0.00`<br>• `1` (Metal): `(51, 229.5)` → `R=0.20, M=0.90`<br>• `2` (Painted Metal / Car Body): `(51, 204)` → `R=0.20, M=0.80`<br>• `3` (Wood): `(153, 0)` → `R=0.60, M=0.00`<br>• `4` (Glass / Translucent): `(0, 0)` → `R=0.00, M=0.00` (with specular/opacity)<br>• `5` (Plastic / Polymer): `(153, 0)` → `R=0.60, M=0.00`<br>• `6` (Rubber / Tire): `(229.5, 0)` → `R=0.90, M=0.00`<br>• `7` (Fabric / Cloth): `(229.5, 0)` → `R=0.90, M=0.00`<br>• `8` (Leather): `(127.5, 0)` → `R=0.50, M=0.00`<br>• `9` (Ceramic / Stone): `(127.5, 51)` → `R=0.50, M=0.20`<br>• `10` (Foliage / Organic): `(178.5, 0)` → `R=0.70, M=0.00`<br>• `11..15` (Additional structural/surface classes). |
| `Text2Tex/scripts/view_2_UV.py` | Back-projects multi-view 2D material class predictions onto UV texels via PyTorch3D `MeshRasterizer`, runs a BFS connected-component solver (`solve(matrix)`, lines 261–283) to regularize noisy small islands (`count <= 200`), and writes a single `ORM.png` (`R=0, G=roughness, B=metalness`). |
| `material_glb.py` | Loads a `.glb` via `pygltflib`, replaces `images[1]` uri with `ORM.png`, and saves `<name>_material.glb`. |
| `Text2Tex/scripts/generate_material.py` | Uses Apple’s Dense Material Segmentation (`DMS46_v1.pt`) TorchScript model to predict 46 dense 2D material classes from rendered images. |

### 3.3 Critical Upstream Limitations Identified During Inspection
1. **Upstream `material_glb.py` and `view_2_UV.py` do NOT create editable material slots**:
   - Upstream only overwrites a single `ORM.png` texture on a single unified mesh primitive. Opening the upstream output in Blender yields **one single material**—a user cannot select "Glass" or "Rubber" or "Car Paint" as a separate material slot in Blender!
2. **Upstream `gradio_demo.py` requires Blender 2.90 CLI + PyTorch3D + 5 category-specific Google Drive checkpoints**:
   - Furthermore, the 5 upstream checkpoints (`car, furniture, building, instrument, plant`) have **zero coverage for organic/animal classes** (`skin`, `fur/hair`, `dog`).

### 3.4 How Genie3D’s Semantic Materials Provider Solves Both Limitations
To satisfy all requirements of **Toggle B — Semantic Materials (Experimental)** (including **Test A — Car** and **Test B — Dog** and **editable named material slots in both GLB and native FBX**):
1. **Reuse MaterialSeg3D’s `MIO` / `MIO++` physical material dictionary** extended with Genie3D’s 9 target semantic classes:
   - `metal` (`Mat_Metal`: `roughness=0.20, metallic=0.90`)
   - `painted_metal` (`Mat_Painted_Metal`: `roughness=0.22, metallic=0.78`)
   - `glass` (`Mat_Glass`: `roughness=0.05, metallic=0.00, opacity=0.45`)
   - `rubber` (`Mat_Rubber`: `roughness=0.90, metallic=0.00`)
   - `plastic` (`Mat_Plastic`: `roughness=0.55, metallic=0.00`)
   - `wood` (`Mat_Wood`: `roughness=0.62, metallic=0.00`)
   - `fabric` (`Mat_Fabric`: `roughness=0.88, metallic=0.00`)
   - `skin` (`Mat_Skin`: `roughness=0.68, metallic=0.00`)
   - `fur` (`Mat_Fur`: `roughness=0.85, metallic=0.00`)
   - `unknown` (`Mat_Unknown`: `roughness=0.65, metallic=0.05`)
2. **2D-to-3D Semantic Material Segmentation & Mesh Graph Regularization**:
   - Supports optional external checkpoint weights (`DMS46_v1.pt` or `MaterialSeg3D` `ckpt.pth` if placed in `Hunyuan3D-weights/materialseg3d/`) **AND** includes a zero-cloud, local **Multi-Cue Semantic Material Classifier + 3D Face Graph Regularizer** that works out-of-the-box on 8 GB GPUs:
     - Projects visible mesh faces into the aligned foreground RGBA reference image (and existing UV baseColor texture if present) using depth-buffered rasterization/visibility testing.
     - Extracts per-region HSV/LAB chromaticity, specular highlight intensity, local micro-texture Gabor/Laplacian variance (crucial for distinguishing `fur/hair` vs `skin`/muzzle/eyes on **Dog**, and `rubber` tires vs `glass` windows vs `painted_metal` body vs `metal` rims/trim on **Car**), and spatial-normal priors (e.g., lower cylindrical wheel/tire regions, upper angled glazing/windshield regions, organic high-frequency fur regions vs smooth dark nose/eye regions).
     - Regularizes 2D pixel predictions using MaterialSeg3D’s connected-component island absorber (`solve()`).
     - Propagates labels to occluded/back-facing triangles across `trimesh.graph.face_adjacency` weighted by dihedral crease angles and vertex colors/UV colors (so material boundaries snap cleanly to geometric creases!).
3. **True Mesh-Level Material Slot Partitioning (GLB + Native FBX)**:
   - Splits the mesh faces by their assigned semantic material ID into a `trimesh.Scene` containing distinct, named submeshes (`Mat_Painted_Metal`, `Mat_Glass`, `Mat_Rubber`, `Mat_Metal`, `Mat_Fur`, `Mat_Skin`, etc.), each carrying its own named `trimesh.visual.material.PBRMaterial` (preserving existing UV coordinates and `baseColorTexture` when combined with UV texturing or Advanced PBR, and setting distinct `baseColorFactor`, `metallicFactor`, `roughnessFactor`, and `alphaMode`/`opacity`).
   - Updates `nativeFbx.ts` and `src-tauri/src/fbx_export.rs` so that material names, roughness/shininess, specular/metallic factors, and opacity from each GLB primitive are preserved verbatim in the binary FBX 7.4 `Material` nodes!
   - Updates `Viewport3D.tsx` so multi-mesh `trimesh.Scene` GLBs render their distinct PBR material slots (color, roughness, metalness, opacity) even when no bitmap `map` texture is attached, while still supporting Clay view when `Textures OFF` is toggled!

---

## 4. Genie3D Codebase Inspection Findings

1. **Right Sidebar (`GenerationSettingsControls.tsx` & `useGenerationSettings.ts`)**:
   - Currently renders `3D Generation Settings`, `Model`, `Resolution (Octree)`, `Inference Settings`, and `3D Options` (`Generate UV Texture`, `CADFit`, `Mesh Upscale`, `Bas-Relief`).
   - Uses `SettingsTipIcon` + `SettingsTipPopup` (`SettingsTipPopup.tsx`) for hover/focus/click informational popovers with SVG diagrams.
   - `useGenerationSettings.ts` persists settings to `localStorage` under `genie3d_saved_settings_v1`.
2. **Backend Generation Orchestration (`gen_runner.py` & `server.py`)**:
   - `POST /generate` (`server.py` line 754) accepts form fields and passes them to `gen_runner.submit_job()` -> `GenerationJob.run()`.
   - In `GenerationJob.run()` (`gen_runner.py` lines 821–869), Stage 2 runs optional `load_texture_pipeline()` after unloading the shape pipeline, then exports `out_path = os.path.join(OUTPUT_DIR, f"{self.job_id}.glb")`.
   - Adding Stage 3 (Material Intelligence Postprocessing) right after Stage 2 (and before final GLB verification) allows both **Advanced PBR** and **Semantic Materials** to operate on the generated mesh with clean VRAM handoff and non-destructive fallback if a provider fails!
3. **3D Viewport Rendering (`Viewport3D.tsx`)**:
   - **Important Bug/Quirk Found in `Viewport3D.tsx` (lines 451–485)**:
     Currently, when `showTexture` is `true`, `Viewport3D.tsx` checks `const desiredMap = (showTexture && originalMap) ? originalMap : null; if (desiredMap) { ... } else { std.color.set('#9ca3af'); std.roughness = 0.65; std.metalness = 0.05; }`.
     This means if a mesh has **semantic PBR materials without a bitmap texture** (e.g. `Mat_Painted_Metal` with red `color`, `metalness=0.8`, `roughness=0.2`), `Viewport3D.tsx` would overwrite them with flat grey `#9ca3af` unless `originalMap` is non-null!
     **Fix**: In `Viewport3D.tsx`, when `showTexture` is `true`, restore `orig.color`, `orig.roughness`, `orig.metalness`, and `orig.opacity`/`orig.transparent` for **all** materials (whether textured with a bitmap or assigned semantic PBR material factors), and only switch to `#9ca3af` clay shading when `showTexture` is `false`!
   - Also in `App.tsx` (line 839) and `Viewport3D.tsx` (line 1575): `hasTexture` should be `true` whenever `generateTexture || advancedPbr || semanticMaterials` is enabled, so the `Textures ON/OFF` toggle in the top toolbar is active for material-processed models!
4. **Native FBX Export (`nativeFbx.ts` & `src-tauri/src/fbx_export.rs`)**:
   - Currently, `nativeFbx.ts` extracts `name: object.name || material?.name || 'Mesh_i'`, `color`, `opacity`, and `texture`.
   - In `fbx_export.rs`, the `Material` node is named `format!("{}\0\x01Material", mesh.name)` and only writes `DiffuseColor` and `TransparencyFactor`.
   - **Enhancement**: Pass `materialName`, `roughness`, and `metalness` from `nativeFbx.ts` to `FbxMesh` in `fbx_export.rs`, use `material_name` for the FBX `Material` node name (e.g. `Mat_Painted_Metal`, `Mat_Glass`, `Mat_Rubber`), and write `ShininessExponent` / `SpecularColor` / `SpecularFactor` / `ReflectionFactor` into `Properties70` so Blender and Unreal/Unity import both the exact semantic material slot names and their physical specular/roughness response!
