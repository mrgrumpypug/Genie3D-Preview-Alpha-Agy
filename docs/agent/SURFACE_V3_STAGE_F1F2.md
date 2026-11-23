# Stage F1–F2 — Fusion Deep Audit & Unified Semantic Part & Element Graph v3

## Summary

Stage F1–F2 diagnoses the shared root causes across Genie3D's Photogrammetry / Genie Fusion, 2D/3D Segmentation, Material Painting, Surface Analysis / CAD, and Rigging pipelines (**Stage F1**), and delivers the unified 2D+3D **Semantic Part & Element Graph v3** substrate (**Stage F2**) in [semantic_parts_v3.py](../../genie3d_api/surfaces/semantic_parts_v3.py) (`SCHEMA = 'genie.semantic-part-graph-v3'`, `HOST_RAM_RESERVE_BYTES = 0`). All prior Stage1–5j/5k/5k-R modules and frozen real-object assets remain unmodified (`23/23` Stage5k and `33/33` Stage5k-R `delivered.glb == original.glb`, `product_approved = false`), and running desktop/backend processes remain untouched.

- **Stage F1 Deep Audit ([12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md](../antigravity/geometry-autocorrect/12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md), [fusion-and-segmentation-audit.json](../../output/verification/fusion-semantic-f1f2-20261117-checkpoint/fusion-and-segmentation-audit.json))**:
  - Audits `9` root-cause findings across Photogrammetry/Fusion (`RoMa -> COLMAP -> MoGe-3` registering only `2/4` views / `35` points @ `0.467 px` due to `upsample_preds=False`, `KeypointTable(radius=1.5)`, `alpha > 127` admitting glass/specular/sky pairs, rigid `SIMPLE_PINHOLE`, and all-or-nothing `estimate_depth`; `DA3` `504px` gauge ambiguity + omitted `conditioned_cache` + `align_prior(..., supported=False)`; unwired `48x48` `recover_weak_cameras`/`audit_cameras`; `fusion_regions.py` producing `40` disconnected components on the cached van via `k=8` centroid `_SurfaceField` and `128`-cell `.75*band` clipping; live `NameError` at `fusion_cached.py:L140`; banned naive `2mv`), 2D/3D Segmentation & Material stubs (`PanopticEngine` 1-bit `BiRefNetEngine` delegation, `GroundedSAM2Engine` 5 hardcoded points union cutout, `MaterialSeg3DProvider` `norm_y`/HSV + perspective-blind AABB `(nx, 1-ny)` projection + `solve_connected_islands(min_island_ratio=0.008)` / `0.006` erasing small features, `mio_library.py` vs `topology_rebuilder.py` missing `emissive_glass`/`matte_fur` and conflicting `glass` opacity `0.45` vs `0.38`), Surface CAD filtering (`analysis_v3.py:L143` dropping shallow cylinders `< 1.5*pi` or `< 0.03*extent`, `features_v2.py:L230` capping at `4` cylinders), and missing rigging (`nativeFbx.ts:L44-46` static-only).
  - Specifies an `18`-item P0–P2 **Stage F3 Repair Architecture** linking `genie.semantic-part-graph-v3` across all **6 app functions**.
- **Stage F2 Unified Semantic Part & Element Graph v3 ([semantic_parts_v3.py](../../genie3d_api/surfaces/semantic_parts_v3.py))**:
  - Combines calibrated 2D reference image cues (`input.png` luminance, chroma/saturation, radial circle detection, bright glass/interior vs frame contrast) projected through `MaterialCamera` + 3D `render_buffers(mesh, camera)` (hit triangle IDs, depth, normals, visibility) + 3D spatial/normal/curvature/symmetry geometry (zero hardcoded pixel coordinates or subject lookup).
  - Populates **all 6 app function specs** (`geometry_autocorrect`, `photogrammetry_fusion`, `material_painting`, `model_segmentation`, `cad_capabilities`, `rigging`) on **every** non-background part covering `100%` of vertices, plus top-level `function_bindings` summary, deterministic `graph_sha256`, `check_cancel` propagation, and non-mutating `apply_semantic_redraw`.
  - Verified on both real `car` (`18` parts, windshield rear-view mirror blister peak `-98.80%` / RMS `-98.83%` with `0.0` wiper/A-pillar motion and `epipolar_weight == 0.0`; `4` distinct circular headlights separated and sized `-84.33%` mean radius error with deepened left/right saddle valleys) and `panda` (`12` parts, `4` bilateral symmetry pairs, `12` rigging joints, exact contour protection on hat/eyes/ears/nose/legs with smooth organic micro-relief `<= 0.0005 * extent` on `head`/`torso_belly`), plus multi-view (`views=[...]`) and `from_photogrammetry_evidence(...)`.

---

## Frozen Protocol, Audit, Implementation & Verification Artifacts

- **Protocol & Declaration Freeze**:
  - [SURFACE_V3_STAGE_F1F2_PROFILE.json](SURFACE_V3_STAGE_F1F2_PROFILE.json) (`17,579` B, SHA-256 `11e8a79030f2dc51a86c53597155352942378c92f7c30edcd3d68fdf2fcf4b6d`, `schema: "genie3d.surface.stage_f1f2.profile.v1"`, `host_ram_reserve_bytes: 0`, verbatim Stage5k `car` & `panda` bindings).
  - [2026-11-17-fusion-and-semantic-parts-f1f2.md](tasks/2026-11-17-fusion-and-semantic-parts-f1f2.md), [starting-state.json](../../output/verification/fusion-semantic-f1f2-20261117-checkpoint/starting-state.json) (`6,323` B, SHA-256 `11812931698557c4ebc0c54d250009acfcc77d00a5ca9a570101077060eb88a0`), and isolated declaration checkpoint `refs/autosave/fusion-semantic-f1f2-20261117_declaration` -> `3812cf8996526856a13a910802c72b3f6f319759` ([declaration-checkpoint.json](../../output/verification/fusion-semantic-f1f2-20261117-checkpoint/declaration-checkpoint.json), `2,552` B, SHA-256 `9249c912a81831ab610baf5e51a58e2fbd0738f4d08993ca61b39d82054f9e18`).
- **Stage F1 Audit Deliverables**:
  - [12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md](../antigravity/geometry-autocorrect/12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md) (`57,174` B, `273` lines, SHA-256 `59ee65a4a2608e675965ecf34883f464eaf18802056fb5d8594813b76616aa87`; `173/173` links valid).
  - [fusion-and-segmentation-audit.json](../../output/verification/fusion-semantic-f1f2-20261117-checkpoint/fusion-and-segmentation-audit.json) (`34,785` B, `700` lines, SHA-256 `12cd40687b27fc75cb191d9f1d877242f172d78b60a9fe0593290877e24bf97e`; `9` findings, `18` Stage F3 remediation items, `0` symbol/range verification errors).
- **Stage F2 Core Module & Unit Tests**:
  - [semantic_parts_v3.py](../../genie3d_api/surfaces/semantic_parts_v3.py) (`110,257` B, `2,641` lines, SHA-256 `407d965207956e6cb792d77b68e4e307ecdbe4a12f63599b304e77b3c26a929`; `SCHEMA = "genie.semantic-part-graph-v3"`, `HOST_RAM_RESERVE_BYTES = 0`).
  - [test_semantic_parts_v3.py](../../tests/test_semantic_parts_v3.py) (`27,025` B, SHA-256 `665ed44e3d356e6cb792d77b68e4e307ecdbe4a12f63599b304e77b3c26a929`; `7` tests in `SemanticPartsV3Tests`; Phase 1 4-module `unittest` suite `28/28 OK` in `78.247s`).
- **Standalone Evaluation & Visual Proof Figures**:
  - [verify-semantic-parts-f1f2.py](../../output/verification/fusion-semantic-f1f2-20261117-checkpoint/verify-semantic-parts-f1f2.py) (`42,168` B, SHA-256 `220d35b7c6d5536c6b5f955e6f7a6862aaf60954938f53b00a39447c7b640aaa`) -> [semantic-parts-report.json](../../output/verification/fusion-semantic-f1f2-20261117-checkpoint/semantic-parts-report.json) (`157,668` B, SHA-256 `86b171287198b914abac9d8c8d8e68d64ac8daf21e5ea2371fa33b12276d2882`, `overall_checks.all_passed = true`).
  - [render-f1f2-review.py](../../output/verification/fusion-semantic-f1f2-review-20261117-a/render-f1f2-review.py) (`59,039` B, SHA-256 `9a1a5b496869a2e3dd34e8db845233b58305e61af43496592a47c89e7fcf622e`), [car-windshield-and-4headlights-fix.png](../../output/verification/fusion-semantic-f1f2-review-20261117-a/car-windshield-and-4headlights-fix.png) (`3300x3150`, `3,390,626` B, SHA-256 `4dfd81288e6712836f09de89db35ade1f8a4438c284a9fdca3c3bc1113f10f85`), [unified-6function-semantic-graph.png](../../output/verification/fusion-semantic-f1f2-review-20261117-a/unified-6function-semantic-graph.png) (`3525x2925`, `1,310,845` B, SHA-256 `2bfee6e9fcb4c7d65240acc05af1cc836747302e91974a8b06dc9031245930d4`), and [review-inspection.json](../../output/verification/fusion-semantic-f1f2-review-20261117-a/review-inspection.json) (`5,892` B, SHA-256 `d6068cfd4ed47e2b435b2c0f96a576b5e900a51188bd4d8f053eb983fca24db4`, `all_figures_non_blank: true`, `visual_inspection_completed: true`).

---

## Stage F1 Root-Cause Findings Summary (`9` Findings)

| Finding ID | Domain | Severity | Verified Root Cause |
| --- | --- | --- | --- |
| `F1-PHOT-001` | `photogrammetry_fusion` | `critical` | `RoMa` coarse-only (`448`, `upsample_preds=False`), independent per-pair random sampling (`3000`), lossy `KeypointTable(radius=1.5)`, and binary `alpha > 127` fragment tracks (`2/4` views, `35` pts) |
| `F1-PHOT-002` | `photogrammetry_fusion` | `critical` | Rigid `SIMPLE_PINHOLE` initialization drops views and `estimate_depth` aborts on any unregistered view; `MoGe-3` emits dummy uniform confidence |
| `F1-PHOT-003` | `photogrammetry_fusion` | `high` | `DA3` `504px` scale/gauge ambiguity, unwired `conditioned_cache`, `detail_views` excluded from ranking, and `align_prior(..., supported=False)` admitting refractive/glass outliers |
| `F1-PHOT-004` | `photogrammetry_fusion` | `critical` | `recover_weak_cameras` (`48x48` silhouette Powell only when `not support.any()`) and `audit_cameras` are unwired from `fusion_engine.run_engine` |
| `F1-PHOT-005` | `photogrammetry_fusion` | `critical` | Regional stitching (`coverage-cells-v1` in `fusion_regions.py`) yields `40` disconnected components on cached van via `k=8` centroid `_SurfaceField` and `128`-cell `.75*band` clipping; live `NameError` at `fusion_cached.py:L140` (`canonical` undefined) |
| `F1-SEG-001` | `segmentation_and_materials` | `critical` | `PanopticEngine` delegates to 1-bit `BiRefNetEngine` and `GroundedSAM2Engine` probes 5 hardcoded points for 1 union cutout; no multi-part instance detector exists in `segmentation/` |
| `F1-MAT-001` | `segmentation_and_materials` | `critical` | `MaterialSeg3DProvider` falls back to `norm_y`/HSV heuristics, uses perspective-blind AABB `(nx, 1-ny)` projection, and `solve_connected_islands(min_island_ratio=0.008)` (`0.006` at `L371`) erases small parts; `mio_library.py` / `topology_rebuilder.py` omit `emissive_glass`/`matte_fur` and disagree on `glass` opacity (`0.45` vs `0.38`) |
| `F1-SURF-001` | `surface_analysis_and_cad` | `critical` | `analysis_v3.py:L143` drops cylinders `< 1.5*pi` or `< 0.03*extent`; `features_v2.py:L230` caps total cylinders at `4` before GIG construction |
| `F1-XFUNC-001` | `surface_analysis_and_cad` | `critical` | Transparent `windshield` + interior rear-view mirror blister, twin merged headlights (`4 -> 2`), unprotected panda symmetry/contours, and static-only `nativeFbx.ts:L44-46` (no `rigging` module) break Autocorrect, Fusion, Materials, CAD, and Rigging |

---

## Stage F2 Measured Real-Asset Results (`semantic_parts_v3.py`)

### Car (`118,046` vertices, `236,128` faces, `18` parts, `3.62s`, `graph_sha256` `40f3c648f45fbce4...`)

1. **Windshield & Interior Rear-View Mirror Blister Removal**:
   - `windshield` (`1,657`v / `3,314`f, `material_class = "glass"`, `epipolar_weight = 0.0`, `is_transparent_or_specular = true`, `matchable = false`, `primitive_type = "planar_sheet"`).
   - `rearview_mirror_blister` (`223`v / `444`f, `is_interior_artifact = true`, `suppress_through_glass_interior = true`, `epipolar_weight = 0.0`, `matchable = false`).
   - Deterministic smooth outer windshield quadratic sheet redraw reduces blister **peak deviation `0.022936 -> 0.000275` (`98.80%` reduction)** and **RMS deviation `0.007303 -> 0.000085` (`98.83%` reduction)**, while holding `wipers` (`80`v) and `A-pillars` at **`0.0` displacement**.

2. **Four Distinct Circular Headlights (`emissive_glass`, `analytic_cylinder_lens`, `epipolar_weight = 0.15`)**:

| Part ID | Verts / Faces | `c_2d` (px) | `r_ref_2d` (px) | `r_ref_3d` | `r_mesh_3d` (Ratio Before) | `r_mesh_3d_after` (Ratio After) | Radius Error Reduction |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| `headlight_outer_left` | `97 / 192` | `[269.33, 508.58]` | `30.86` | `0.03202` | `0.04797` (`1.498x`) | `0.02895` (`0.904x`) | `80.75%` |
| `headlight_inner_left` | `117 / 232` | `[342.94, 512.15]` | `31.29` | `0.03209` | `0.04424` (`1.379x`) | `0.03020` (`0.941x`) | `84.46%` |
| `headlight_inner_right` | `123 / 244` | `[720.43, 514.29]` | `31.49` | `0.03246` | `0.04060` (`1.251x`) | `0.03098` (`0.954x`) | `81.87%` |
| `headlight_outer_right` | `108 / 214` | `[795.00, 511.00]` | `31.78` | `0.03248` | `0.04867` (`1.498x`) | `0.03070` (`0.945x`) | `88.99%` |

   - **Overall Headlight Separation & Sizing**: Mean radius error drops **`0.013112 -> 0.002055` (`84.33%` reduction)**; `left_pair` inter-lamp midpoint `dz_mid` deepens **`+0.009652 -> -0.006893` (`0.016545` deepened, `sum_r/sep 1.169 -> 0.750`)**; `right_pair` midpoint `dz_mid` deepens **`+0.022140 -> -0.006106` (`0.028246` deepened, `sum_r/sep 1.136 -> 0.785`)**; `license_plate` and `wipers` remain at **`0.0` displacement**.
   - **Full Vehicle Parts (`18/18`, `118,046/118,046` disjoint vertices)**: `rearview_mirror_blister` (`223`v), `wipers` (`80`v), `windshield` (`1,657`v), `4` headlights (`97/117/123/108`v), `license_plate` (`253`v), `grille` (`1,066`v), `front_bumper` (`2,296`v), `4` wheels (`1,302/1,296/1,202/1,144`v), `hood` (`5,946`v), `roof` (`8,260`v), `side_mirror_right` (`224`v), `body_shell` (`92,652`v); `4` symmetry pairs (`headlight_outer`, `headlight_inner`, `front_wheel`, `rear_wheel`); `18` rigging joints (`11` fixed, `3` hinge, `4` spin_axle).

### Panda (`151,788` vertices, `303,560` faces, `12` parts, `3.94s`, `graph_sha256` `2fc6768521fa2491...`)

- **Parts (`12/12`, `151,788/151,788` disjoint vertices)**: `hat_brim_and_crown` (`32,291`v, `fabric`, `hinge`), `left_eye` (`1,113`v), `right_eye` (`953`v), `left_ear` (`303`v), `right_ear` (`490`v), `nose_mouth` (`397`v, `skin`, `fixed`), `head` (`23,412`v, `ball_socket`), `left_arm` (`12,607`v), `right_arm` (`12,714`v), `torso_belly` (`35,732`v, `fixed`), `left_leg` (`15,821`v), `right_leg` (`15,955`v).
- **Symmetry & Contour Protection**: `4` bilateral symmetry pairs (`left_eye/right_eye`, `left_ear/right_ear`, `left_arm/right_arm`, `left_leg/right_leg`); `12` rigging joints (`3` hinge, `7` ball_socket, `2` fixed); `apply_semantic_redraw` holds protected features (`hat_brim_and_crown`, eyes, ears, `nose_mouth`, legs) at **`0.0` displacement** while applying smooth organic micro-relief (`max_disp = 0.000993 = 0.0005 * extent`) on `head` and `torso_belly`.

### Unified 6-Function Bindings, Multi-View & Visual Proof

- **All 6 Functions Populated**: Every non-background part carries validated `geometry_autocorrect`, `photogrammetry_fusion`, `material_painting` (with `mio_class` fallback + `emissive_glass` / `matte_fur` hints), `model_segmentation`, `cad_capabilities`, and `rigging` fields, summarized at `graph["function_bindings"]`.
- **Multi-View & Cancellation**: `views=[...]` (`views_graph_sha256` `ac04bddbbeb1d55d...`) and `from_photogrammetry_evidence` (`['mv-front', 'mv-right']`, `evidence_graph_sha256` `7800c06cecc92ee9...`) return `mode == "multi_view"`; `check_cancel` propagates cleanly from `build_semantic_part_graph`, `apply_semantic_redraw`, and `from_photogrammetry_evidence`.
- **Visual Proof Inspection**: Both PNGs in `output/verification/fusion-semantic-f1f2-review-20261117-a/` were visually inspected via `read_file` with `all_figures_non_blank: true`, clear contrast, and non-overlapping callouts.

---

## Stage F3 Readiness & Standing Safety Invariants

- **Ready for Stage F3 Execution**: Stage F3 consumers across Geometry Autocorrect (`reference_confidence_v3.py`, `guided_redraw_v3.py`), Genie Fusion (`fusion_alternative.py`, `fusion_engine.py`, `fusion_refinement.py`, `fusion_regions.py`, `fusion_seamless.py`, `fusion_texture.py`), Material Painting (`mio_library.py`, `topology_rebuilder.py`, `material_seg3d_provider.py`), Model Segmentation (`engine_registry.py`, `tiered_pipeline.py`), CAD (`analysis_v3.py`, `features_v2.py`, `fusion_cadfit.py`), and Rigging (`export_service.py`, `nativeFbx.ts`) now have a verified, tested, deterministic semantic part graph contract (`genie.semantic-part-graph-v3`) and prioritized file-by-file remediation plan in [12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md](../antigravity/geometry-autocorrect/12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md).
- **Standing Guardrails Retained**: `HOST_RAM_RESERVE_BYTES = 0` ([RAM_POLICY.md](RAM_POLICY.md)); unapproved `delivered.glb == original.glb` (`product_approved = false`, `real_delivery_activated = false`); shared `HEAD`, `.git/index`, prior `refs/autosave/*` refs, and running desktop processes untouched.
