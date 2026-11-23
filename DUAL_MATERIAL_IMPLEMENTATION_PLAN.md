# Genie3D — Dual Material Intelligence Implementation Plan (`DUAL_MATERIAL_IMPLEMENTATION_PLAN.md`)

**Date**: 2026-10-23  
**Workspace**: `C:\Genie3D_TREE3_TEST`  
**Phase A Companion Document**: `C:\Genie3D_TREE3_TEST\DUAL_MATERIAL_RESEARCH.md`

---

## 1. Architectural Overview

Genie3D retains **Hunyuan3D 2.1** (`tencent/Hunyuan3D-2.1`) as its sole primary 3D geometry generator. Both new features are implemented as **modular, optional postprocessing providers** operating on the generated `trimesh.Trimesh` / `trimesh.Scene` after geometry synthesis (and optional Hunyuan UV painting / CADFit), with strict VRAM cleanup and non-destructive fallback:

```mermaid
flowchart TD
    A["Input Image / Segmented RGBA"] --> B["Hunyuan3D 2.1 Shape Generation"]
    B --> C["Optional Geometry Post-Process (Bas-Relief / CADFit)"]
    C --> D["Optional Hunyuan3D UV Texture Painting"]
    D --> E{"Toggle A: Advanced PBR (SUPRA-Tex)"}
    E -- "Enabled" --> F["SupraTexMaterialProvider: Full Upstream 3D Completion (if installed) OR Local Observation-Guided PBR (Albedo + MetallicRoughness + Normal Atlas)"]
    E -- "Disabled" --> G{"Toggle B: Semantic Materials (MaterialSeg3D)"}
    F --> G
    G -- "Enabled" --> H["MaterialSeg3DProvider: Multi-Cue 2D/3D Material Segmentation + MIO/MIO++ PBR Assignment + Face Adjacency Graph Regularization + Named Submesh/Material Slot Splitting"]
    G -- "Disabled" --> I["Export GLB & Verify"]
    H --> I
    I --> J["Viewport3D (Multi-Material PBR / Clay Toggle) & Native FBX / GLB Export"]
```

### Combination Matrix
| Generate UV Texture | Advanced PBR (`advanced_pbr`) | Semantic Materials (`semantic_materials`) | Resulting Pipeline Behavior |
|---|---|---|---|
| OFF | OFF | OFF | Standard untextured Hunyuan3D 2.1 geometry. |
| ON | OFF | OFF | Standard Hunyuan3D 2.1 UV base-color texture (`existing behavior preserved 100%`). |
| OFF / ON | ON | OFF | Runs Advanced PBR (`SupraTexMaterialProvider`) producing full PBR maps (`baseColorTexture`, `metallicRoughnessTexture`, `normalTexture`). |
| OFF | OFF | ON | Runs `MaterialSeg3DProvider`, segmenting the mesh into named semantic material slots (`Mat_Painted_Metal`, `Mat_Glass`, `Mat_Rubber`, `Mat_Metal`, `Mat_Fur`, `Mat_Skin`, etc.) with distinct MIO/MIO++ PBR parameters and regional base colors. |
| ON | OFF | ON | Runs Hunyuan3D UV texture first, then `MaterialSeg3DProvider` partitions faces into named semantic material slots while preserving UV coordinates and texture maps per slot alongside per-slot MIO/MIO++ metallic/roughness factors. |
| OFF / ON | ON | ON | Runs `SupraTexMaterialProvider` first for PBR maps, then `MaterialSeg3DProvider` partitions the textured mesh into independently editable named semantic material slots with per-slot PBR maps and factors. |

---

## 2. Exact File Inventory & Planned Modifications

### 2.1 Backend (`C:\Genie3D_TREE3_TEST\genie3d_api\`)

| File Path | Action | Description |
|---|---|---|
| `genie3d_api/materials/__init__.py` | **Create** | Exports the unified material provider interface, capability preflight (`get_material_capabilities()`), and postprocessing orchestrator (`run_material_intelligence_pipeline()`). |
| `genie3d_api/materials/base.py` | **Create** | Defines `MaterialProviderStatus` (`available`, `model_required`, `loading`, `processing`, `unavailable`, `experimental`, `failed`), `MaterialProviderCapability`, `MaterialProcessResult`, and `BaseMaterialProvider`. |
| `genie3d_api/materials/mio_library.py` | **Create** | Embeds MaterialSeg3D’s verified `MIO` / `MIO++` physical material dictionary (`Roughness`, `Metallic`) and maps them to Genie3D’s target semantic classes (`metal`, `painted_metal`, `glass`, `rubber`, `plastic`, `wood`, `fabric`, `skin`, `fur`, `unknown`) with Blender/FBX-friendly slot names (`Mat_Metal`, `Mat_Painted_Metal`, `Mat_Glass`, `Mat_Rubber`, `Mat_Plastic`, `Mat_Wood`, `Mat_Fabric`, `Mat_Skin`, `Mat_Fur`, `Mat_Unknown`). |
| `genie3d_api/materials/supra_tex_provider.py` | **Create** | Implements `SupraTexMaterialProvider` (Toggle A — Advanced PBR):<br>1. Capability inspection for upstream `supratex` + `o_voxel` + `supra3d/supra-tex` weights (`supratex_native`) vs built-in local Observation-Guided PBR mode (`observation_pbr_local`).<br>2. Full upstream adapter (`_run_upstream_supratex`) preparing `geometry.pt`, `camera.json`, `condition_rgba.png`, `albedo.png`, `mra.png` and calling `supratex.inference.pipeline.run_completion`.<br>3. Built-in local Observation-Guided PBR synthesizer (`_run_local_observation_pbr`) that decomposes the reference image & UV atlas into delighted Albedo (`baseColorTexture`), glTF `metallicRoughnessTexture` (`G=roughness, B=metallic`), and tangent-space/screen-space `normalTexture` using visibility-checked front/multi-view projection and `xatlas` UV parameterization. |
| `genie3d_api/materials/material_seg3d_provider.py` | **Create** | Implements `MaterialSeg3DProvider` (Toggle B — Semantic Materials):<br>1. Capability inspection (`available` / `experimental`).<br>2. Multi-cue 2D/3D semantic material classifier supporting both rigid/vehicle assets (**Car**: `painted_metal`, `glass`, `rubber`, `metal`, `plastic`) and organic/animal assets (**Dog**: `fur`, `skin`, `plastic`/`unknown`) plus general objects (`wood`, `fabric`).<br>3. MaterialSeg3D connected-component 2D island solver (`solve_connected_islands`) + 3D mesh face-adjacency graph propagation (`regularize_face_materials`) with dihedral crease-angle weighting.<br>4. Multi-material `trimesh.Scene` builder (`build_editable_material_scene`) that splits faces by semantic class into distinct named submeshes and `PBRMaterial` slots while preserving UVs and textures. |
| `genie3d_api/gen_runner.py` | **Modify** | Add `advanced_pbr: bool = False` and `semantic_materials: bool = False` to `GenerationJob.__init__` and `submit_job()`. In `GenerationJob.run()`, after Stage 2 (UV texture generation), run `run_material_intelligence_pipeline()` inside a non-destructive `try/except` block so any provider error logs a clear warning and preserves the base generated mesh. Save `job.material_report` metadata. |
| `genie3d_api/server.py` | **Modify** | 1. Add `GET /materials/capabilities` endpoint returning live capability states (`available`, `model_required`, `experimental`, `unavailable`, execution mode, VRAM/RAM notes) for both providers.<br>2. Accept `advanced_pbr: bool = Form(False)` and `semantic_materials: bool = Form(False)` in `POST /generate` and `POST /reconstruct` and pass them to `gen_runner.submit_job()`.<br>3. Include `material_report` in `/status/{job_id}` completion event. |

### 2.2 Frontend & Rust (`C:\Genie3D_TREE3_TEST\genie3d-app\`)

| File Path | Action | Description |
|---|---|---|
| `src/components/SettingsTipPopup.tsx` | **Modify** | Add `'advanced-pbr'` and `'semantic-materials'` to `SettingsTipId`. Add custom SVG diagrams (`AdvancedPbrGraphic`, `SemanticMaterialsGraphic`) and user-facing copy in `TIP_CONTENT`:<br>• **Advanced PBR**: *"Generates physically based surface materials and preserves fine visual detail such as panel lines, trim, fabric weave, and surface wear."*<br>• **Semantic Materials (Experimental)**: *"Detects real-world materials such as metal, glass, rubber, plastic, wood, fabric, skin, and fur, then creates separate editable material slots for export."* |
| `src/components/useGenerationSettings.ts` | **Modify** | Add `advancedPbr: boolean` and `semanticMaterials: boolean` (default `false`) to `GenerationParameters`, `SavedSettings`, `useGenerationSettings()`, and `generationParameters()`. Poll `GET /materials/capabilities` alongside `/hardware` so the UI knows provider capability status (`available`, `experimental`, `model_required`, `unavailable`). |
| `src/components/GenerationSettingsControls.tsx` | **Modify** | Under `3D Options`, right below `Generate UV Texture`, add:<br>1. **Toggle A — `Advanced PBR`** with `SettingsTipIcon` (`tipId="advanced-pbr"`), subtitle *"Generate realistic materials and preserve fine surface details using AI-powered PBR texturing."*, and truthful status badge.<br>2. **Toggle B — `Semantic Materials`** with `Experimental` badge, `SettingsTipIcon` (`tipId="semantic-materials"`), and subtitle *"Automatically identify surface materials and create independently editable material regions."* |
| `src/components/SegmentView.tsx` | **Modify** | Pass `advanced_pbr` and `semantic_materials` in `handleConfirm` -> `onConfirm`. |
| `src/App.tsx` | **Modify** | Append `advanced_pbr` and `semantic_materials` to `FormData` in `handleSegmentConfirm`, and set `generateTexture: Boolean(generateTexture || params.advanced_pbr || params.semantic_materials)` so `Viewport3D` enables the `Textures ON/OFF` toggle whenever any texture/material option is active. |
| `src/components/Viewport3D.tsx` | **Modify** | Fix material display toggle (lines 451–485) so multi-material / semantic PBR materials without bitmap `map` textures retain their true `orig.color`, `orig.roughness`, `orig.metalness`, and `orig.opacity` when `showTexture` is `ON`, and switch to studio clay `#9ca3af` when `showTexture` is `OFF`. |
| `src/features/save-export/nativeFbx.ts` | **Modify** | Extract `materialName: material?.name || object.name || 'Material_i'`, `roughness: material?.roughness ?? 0.6`, and `metalness: material?.metalness ?? 0.0` for each `THREE.Mesh` primitive in the exported scene. |
| `src-tauri/src/fbx_export.rs` | **Modify** | Add optional `material_name`, `roughness`, and `metalness` fields to `FbxMesh`. Write `material_name` as the FBX `Material` node name (so Blender displays `Mat_Painted_Metal`, `Mat_Glass`, `Mat_Rubber`, `Mat_Fur`, `Mat_Skin`) and write physical `ShininessExponent`, `SpecularColor`, `SpecularFactor`, and `ReflectionFactor` properties into `Properties70`. |

---

## 3. Verification, Test Assets & Rollback Strategy

### 3.1 Automated & End-to-End Verification (`tests/test_dual_material_intelligence.py`)
1. **Test A — Car Validation Asset**:
   - Synthesize a realistic Car test asset (segmented RGBA car reference image with red painted metal body, dark rubber tires, cyan/translucent glass windshield, silver metallic wheel rims + matching 3D car mesh).
   - Run **Toggle A (`Advanced PBR`)**: verify exported `.glb` contains embedded `baseColorTexture`, `metallicRoughnessTexture`, and `normalTexture` with spatially varying metallic/roughness values.
   - Run **Toggle B (`Semantic Materials`)**: verify exported `.glb` contains distinct, named geometry/material slots (`Mat_Painted_Metal`, `Mat_Glass`, `Mat_Rubber`, `Mat_Metal`) with MIO/MIO++ PBR parameters (`roughness`, `metallic`, `opacity`), and verify that **unobserved/back-side faces** receive coherent material assignments via 3D face-adjacency regularization.
   - Run **Combined (`Advanced PBR` + `Semantic Materials`)**: verify both PBR textures and distinct named semantic material slots are preserved together.
2. **Test B — Dog Validation Asset**:
   - Synthesize a realistic Dog test asset (segmented RGBA dog reference image with textured golden/brown fur body and smooth dark nose/muzzle/eyes + matching 3D dog mesh).
   - Run **Toggle A (`Advanced PBR`)** and **Toggle B (`Semantic Materials`)**: verify organic surface classification (`Mat_Fur`, `Mat_Skin`) without falsely classifying the dog as rigid metal/glass, and verify smooth region transitions across the 3D mesh.
3. **Native FBX Multi-Material Export Test (`cargo test` + `vitest`)**:
   - Verify that exporting a multi-material GLB through `nativeFbx.ts` and `fbx_export.rs` produces a binary FBX 7.4 file containing distinct named `Material` nodes (`Mat_Painted_Metal`, `Mat_Glass`, `Mat_Rubber`, etc.) with distinct `DiffuseColor`, `TransparencyFactor`, `SpecularFactor`, and `ShininessExponent`.

### 3.2 Resource Impact & Rollback Procedure
- **Resource Impact**:
  - When both toggles are `OFF` (default): **0 MB VRAM / 0 MB RAM / 0 ms runtime overhead**.
  - Local Observation-Guided PBR (`advanced_pbr`): ~0.4 GB peak RAM, <3s on CPU/GPU, 0 GB extra checkpoint download required.
  - Semantic Materials (`semantic_materials`): ~0.3 GB peak RAM, <2s for 20k–50k faces, 0 GB extra checkpoint download required.
- **Rollback Procedure**:
  - All new backend logic lives in `genie3d_api/materials/` and is gated behind `advanced_pbr` and `semantic_materials` booleans (default `False`). Reverting or disabling those two flags immediately restores exact baseline Hunyuan3D 2.1 behavior.
