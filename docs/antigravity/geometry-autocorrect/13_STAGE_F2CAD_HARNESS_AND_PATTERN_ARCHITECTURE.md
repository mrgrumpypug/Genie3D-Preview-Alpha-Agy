# Stage F2-CAD: Declarative CAD & Hybrid-Mesh Remodeling Harness and 7th Function Pattern Unfolding Architecture

- **Date:** 2026-11-17
- **Role / Scope:** Stage F2-CAD Scope A (Backend-First Architecture & Frozen Contract Specification) in `C:\Genie3D_TREE3_TEST`
- **Workspace Baseline:** `main` at `95886d34963308a02ea9a70dd15aa0dedfef06c7` (shared `.git/index` SHA-256 `4066b1d9f7f7bef0eaadda9d176f4ea969ada152b730d8de289e07c9115af35a`; prior Stage F1–F2 autosave `refs/autosave/fusion-semantic-f1f2-20261117` -> `b6dd351daa5a57869ff4689f9a2537271c3dbb63`)
- **Protocol & Policy Bindings:**
  - Frozen Stage F2-CAD profile: [SURFACE_V3_STAGE_F2CAD_PROFILE.json](../../agent/SURFACE_V3_STAGE_F2CAD_PROFILE.json)
  - Task declaration & disjoint ownership: [2026-11-17-cad-harness-f2cad.md](../../agent/tasks/2026-11-17-cad-harness-f2cad.md)
  - Checkpoint starting state: [starting-state.json](../../../output/verification/cad-harness-f2cad-20261117-checkpoint/starting-state.json)
  - Standing Host-RAM policy: [RAM_POLICY.md](../../agent/RAM_POLICY.md) (`HOST_RAM_RESERVE_BYTES = 0`; zero arbitrary host-RAM guards or `psutil` checks)
  - Upstream Stage F1–F2 foundation: [12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md](12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md), [SURFACE_V3_STAGE_F1F2.md](../../agent/SURFACE_V3_STAGE_F1F2.md), [semantic_parts_v3.py](../../../genie3d_api/surfaces/semantic_parts_v3.py)

> [!IMPORTANT]
> **Scope A (Backend-First) Boundary:** All architecture contracts, DSL commands, metrics, and runtime inventories in this document cite only directly observed repository files, verified runtime packages, and planned Stage F2-CAD contracts frozen in [SURFACE_V3_STAGE_F2CAD_PROFILE.json](../../agent/SURFACE_V3_STAGE_F2CAD_PROFILE.json). Interactive frontend workbench & viewport gizmo integration in `genie3d-app` is explicitly deferred to **Stage F2-CAD-UI** (see [Section 6](#6-deferred-full-stack-frontend-viewport-cad-workbench-stage-f2-cad-ui)).

---

## 1. Executive Summary

Stage F2 ([semantic_parts_v3.py](../../../genie3d_api/surfaces/semantic_parts_v3.py)) solved semantic 2D+3D part attribution (`18` parts on `car`, `12` parts on `panda`), through-glass rear-view mirror blister isolation, and all 6 upstream app-function bindings (`genie.semantic-part-graph-v3`). However, inspecting Stage F2's `car` headlight output exposed a structural limitation of vertex-only mesh displacement: pushing coarse `97–123`-vertex diagonal triangles along `fwd_vec` without **pocket excavation** or **concentric loop-aligned remodeling** leaves `27.5%` of the bloated `1.05*R..1.60*R` outer annulus untouched and pinches `68–76` diagonal triangles across each circular rim, producing a *"pressed stamp in soft clay"* appearance.

Stage F2-CAD resolves this cleanly on the backend (`Scope A`) across three pillars:

1. **Declarative CAD & Hybrid-Mesh Remodeling Harness (`genie.cad-harness-v1` / `genie.cad-recipe-v1`):** Compiles calibrated 2D/3D reference sketches from `semantic_parts_v3` + `MaterialCamera` into deterministic JSON CAD command recipes (`workplane.define`, `sketch.*`, `solid.excavate_pocket`, `solid.revolve_headlight_assembly`, `solid.fit_sheet_patch`, `mesh.boolean_stitch_remodel`), excavating bloated fascia overhangs (`>= 80%` outer bulge reduction), stitching crisp concentric loop-aligned headlight bezel/lens assemblies (`circularity_rms_error < 1e-4`, `>= 90%` mean radius error reduction, deepened L/R inter-lamp saddle valleys, zero non-manifold/inverted fascia seam faces), and planing through-glass windshield mirror blisters (`>= 98%` peak/RMS reduction, `0.0` drift on wipers/A-pillars/license plate).
2. **OpenCascade (`OCP`/`CadQuery`) + `Manifold3D` Subprocess B-Rep & `.step` Bridge:** Translates the exact same `genie.cad-recipe-v1` commands into valid `CadQuery`/`OCP` B-Rep solids, `Manifold3D` watertight CSG verification, and `.step` export via the isolated experiment runtime (`output/experiments/cadfit-runtime/Scripts/python.exe`).
3. **7th Application Function — `pattern_unfolding` (`genie.pattern-unfolding-v1`):** Adds backward-compatible 2D developable pattern unfolding across three modes (`clo_garment`, `plushify_plushie`, `pepakura_papercraft`) in `genie3d_api/cad/cad_harness_v1.py` and extends `semantic_parts_v3.py` via `ALL_APP_FUNCTION_KEYS` (`7` functions) while preserving the existing 6-key `APP_FUNCTION_KEYS` contract unchanged.

---

## 2. Open-Source CAD, AI-Harness & Existing Genie3D CADFit Benchmark Survey

### 2.1 Open-Source CAD & AI-Control Architectures Evaluated

| Project / Stack | Core Kernel & Language | Declarative / AI-Harness Pattern | Directly Verified Workspace Status & Role in Stage F2-CAD |
| :--- | :--- | :--- | :--- |
| **`storytold/cadcraft`** | Pure Rust 2D/3D CAD (`cadcraft`, `cadcraft-cli`) with DWG/DXF support | Every UI tool maps to a unified command structure exposed via `cadcraft-cli`, an authenticated loopback JSON-line control bus (`--control PORT` + session token), and a stdio MCP server (`command_line`, `script`, `execute`, `list_commands`, `inspect_drawing`, `query_entities`) | Historical bounded LM planar constraint adapter (`a655cee0`, `MAX_ROWS=800`, 256 controls) already audited in [SURFACE_RECONSTRUCTION_PLAN.md](../../agent/SURFACE_RECONSTRUCTION_PLAN.md#L26-L36) and [SURFACE_FINISH.md](../../agent/SURFACE_FINISH.md#L13). Stage F2-CAD adopts CADCraft's **JSON command bus + explicit command catalog** pattern (`genie.cad-recipe-v1`) without importing its egui/2D database stack |
| **`KittyCAD/KCL`** (`KittyCAD/modeling-app` / Zoo Design Studio) | Rust/WASM + Electron/TypeScript client with cloud GPU geometry engine | **Bidirectional Code <-> GUI** parametric modeling built on plain-text `.kcl` scripts; GUI actions emit KCL code and code edits regenerate 3D B-Rep geometry, powering conversational AI (`Zookeeper`) | Directly informs `genie.cad-recipe-v1`'s replayable, hash-verified JSON command recipe (`workplanes -> sketches -> solids -> operations -> recipe_sha256`) so backend edits and future `Stage F2-CAD-UI` gizmos share one source of truth |
| **`xiangechen/chili3d`** | TypeScript + Three.js viewport + Emscripten-compiled **OpenCascade (`OCCT`) WASM** | Browser-native CAD workbench supporting ordered parametric feature lists, 2D constraint sketching, workplane/edge/face snapping, Booleans, revolve/loft/sweep, and STEP/IGES/BREP I/O | Primary reference for deferred **Stage F2-CAD-UI** frontend workbench controls (`genie3d-app` already runs `three ^0.185.1`, `@react-three/fiber ^9.7.0`, `@react-three/drei ^10.7.8`, `three-mesh-bvh 0.8.3` in [package.json](../../../genie3d-app/package.json#L15-L34)) |
| **`OCP` / `CadQuery` / `Build123d`** | C++ OpenCascade Technology (`OCCT`) wrapped via Python `OCP` bindings | Code-CAD parametric B-Rep construction (`CadQuery` fluent workplanes vs `build123d` context managers) with exact analytical surfaces, fillets, shells, and `.step`/`.brep` export | **Installed in `cadfit-runtime`:** `cadquery 2.6.1` and `cadquery-ocp 7.8.1.1.post1` (`OCP 7.8.1.1`) verified in `output/experiments/cadfit-runtime/Scripts/python.exe` (`build123d` not installed in either environment). Accessed cleanly via subprocess bridge `verify_recipe_with_ocp_runtime` |
| **`elalish/manifold`** (`manifold3d` / `manifold-3d`) | Modern C++ / Python / WASM guaranteed-manifold CSG library | Fast parallel Boolean CSG (`Union`, `Difference`, `Intersection`), cross-sections, extrusions, and slices guaranteeing watertight manifold output on valid manifold solids | **Installed in BOTH Python & Frontend:** `manifold3d 3.4.1` verified in `cadfit-runtime` (alongside `trimesh 4.11.5`, `shapely 2.2.0`, `scipy 1.17.1`, `numpy 2.4.6`) and `manifold-3d ^3.5.3` already powering [ManifoldCSGEngine.ts](../../../genie3d-app/src/features/sculpting/engines/ManifoldCSGEngine.ts#L7-L60) |

### 2.2 Audit of Existing Genie3D CADFit Modules (`cadfit_finish.py` & `fusion_cadfit.py`)

Direct inspection of [cadfit_finish.py](../../../genie3d_api/cadfit_finish.py#L9-L98), [fusion_cadfit.py](../../../genie3d_api/fusion_cadfit.py#L12-L213), and [UPSTREAM.json](../../../output/experiments/cadfit-source/UPSTREAM.json) clarifies why the existing `CADFit` wrapper cannot perform semantic local CAD remodeling:

1. **Whole-Mesh Black-Box Post-Filter ([cadfit_finish.py](../../../genie3d_api/cadfit_finish.py#L9-L98)):**
   - `finish_mesh()` (`L47-L98`) checks `output/experiments/cadfit-source/UPSTREAM.json` and `output/experiments/cadfit-runtime/Scripts/python.exe` (`L62-L65`), rejects any non-watertight or non-volume mesh (`L66-L67`), and dispatches `run_isolated('genie3d_api.fusion_cadfit:fit_mesh', ...)` with `timeout_s=600` (`L71-L74`). *(Note: `cadfit_finish.py:L49` imports `psutil`; Stage F2-CAD modules under `genie3d_api/cad/` must strictly avoid `psutil` per [RAM_POLICY.md](../../agent/RAM_POLICY.md).)*
   - `validate_fit()` (`L9-L44`) acts solely as a conservative whole-mesh rejection gate: identical component count (`L19`), identical `euler_number` (`L21`), bounding-box delta `<= 0.005 * scale` (`L26`), volume change `<= 2%` (`L28-L30`), and bidirectional sampled point-to-triangle distance `p95 <= 0.002` and `max <= 0.005` (`L40-L42`). It measures neither circularity nor feature sharpness nor semantic part separation.
2. **Mesh-Only Greedy STL Rebuilder ([fusion_cadfit.py](../../../genie3d_api/fusion_cadfit.py#L12-L213)):**
   - `fit_mesh()` (`L114-L213`) exports the entire mesh as `input.stl` (`L140`), applies Windows compatibility patches (`_compatible_source`, `L12-L67` — guarding missing `SIGALRM`, fixing `ent.discrete(planar.vertices)`, clamping `extract_planar_contours.py` default `--num-workers` from `30` to `1`, quoting Windows paths), and runs upstream `ghadinehme/CADFit` (`rev 227a7acdc6972c646859d7e12da279e6e4ae2789`) via `run_pipeline.process_single_stl(..., max_iterations=1, keep_history=True, filter_sketches=False, apply_fillet_chamfer=False)` (`L176-L177`) over a `30000`-face proxy STL (`L148`).
   - Because upstream CADFit is mesh-only (`filter_sketches=False`), it has **zero** 2D reference image (`input.png` + `MaterialCamera`), **zero** semantic part graph awareness (cannot distinguish headlight glass from bloated fascia or interior mirror blisters from windshield glass), and **zero** ability to insert loop-aligned revolved bezels cleanly into a freeform vehicle mesh.
   - **Windows `OCP`/`libexpat` Isolation Lesson:** Both [run_pipeline.py](../../../output/experiments/cadfit-source/run_pipeline.py#L25-L29) and [fusion_cadfit.py](../../../genie3d_api/fusion_cadfit.py#L157) document that `OCP`/`cadquery` bundles a `libexpat` DLL that conflicts with Python's `xml.parsers.expat` if imported before `matplotlib`/`expat`. Moreover, `.venv` (`trimesh 5.0.0`, `scipy 1.18.0`, `numpy 2.4.4`, `cv2 5.0.0`, `xatlas 0.0.11`) intentionally omits `OCP`, `cadquery`, and `manifold3d`. Keeping `cad_harness_v1.py` pure `.venv` Python while isolating B-Rep + `.step` + `Manifold3D` verification inside `verify_recipe_with_ocp_runtime` (spawning `cadfit-runtime/Scripts/python.exe`) keeps Genie3D's core environment lean, fast, and crash-free.

---

## 3. Root-Cause Diagnosis: Why Stage F2 Headlight Redraw Looked Like a "Pressed Stamp in Soft Clay"

Direct inspection of [semantic_parts_v3.py](../../../genie3d_api/surfaces/semantic_parts_v3.py#L703-L965) and direct geometric measurement on the frozen `car` asset (`118,046` vertices, `236,128` faces, `extent = 1.985877`) in [semantic-parts-report.json](../../../output/verification/fusion-semantic-f1f2-20261117-checkpoint/semantic-parts-report.json) establish **two compounding geometric causes** for the clay-stamp visual artifact:

1. **No Excavation of the `1.50x` Bloated Two-Blob Outer Fascia Overhang:**
   - In `original.glb`, the four circular headlight lenses have calibrated reference radii `r_ref_3d = 0.03202..0.03248`, whereas the 3D mesh protrudes across bloated diameters **`1.498x`** (`headlight_outer_left`: `0.04797`), **`1.379x`** (`headlight_inner_left`: `0.04424`), **`1.251x`** (`headlight_inner_right`: `0.04060`), and **`1.498x`** (`headlight_outer_right`: `0.04867`), merging each left/right pair (`sum_r / sep = 1.169` left, `1.136` right).
   - Stage F2's `_detect_4_headlights()` (`L861-L906`) attenuates vertical mask `wy` to `0.0` at `|up - y_med| = 1.05..1.35 * r_med` (`L861-L862`) and radial influence `env` to `0.0` across `r = 1.15..1.50 * R` (`L878`).
   - Direct measurement across the `1.05 * R .. 1.60 * R` outer annulus (`593` front-facing vertices around the 4 lamps) shows **`163 / 593` (`27.5%`) vertices received `0.0` displacement (`< 1e-6`)** and median displacement across the annulus was only `0.00264` (`0.00133 * extent`). Consequently, the outer bloated 2-blob doughnut collar remained raised around the stamped circles.
2. **Coarse Unaligned Diagonal Triangles Pinched Across a Steep Radial Groove:**
   - Each headlight footprint in `original.glb` is tessellated by an unstructured diagonal triangle soup of only **`97` (`192`f), `117` (`232`f), `123` (`244`f), and `108` (`214`f)** vertices/faces.
   - Directly measuring face rings shows **`68`, `76`, `75`, and `70` coarse diagonal triangles** straddling the exact `r = r_ref_3d` circle across the four lamps.
   - `_detect_4_headlights()` (`L881-L906`) displaces existing vertices purely along `fwd_vec` (`disp = dfwd[:, None] * fwd_vec`) against a sharp radial Gaussian bezel groove (`bezel = -bezel_d * exp(-((r - 1.08*R)/(0.09*R))^2)` at `L883`, groove width `0.09 * R ~= 0.0029`) without re-triangulating or inserting circular edge loops. Coarse diagonal edges spanning across `r = 1.08 * R` pinch into sawtooth facets — looking like a circular die pressed into soft clay rather than a clean machined CAD bezel.

### How Stage F2-CAD Replaces Clay Stamping with True Loop-Aligned CAD Remodeling

| Mechanism | Stage F2 (`semantic_parts_v3.py`) | Stage F2-CAD (`cad_harness_v1.py` Target Contract) |
| :--- | :--- | :--- |
| **Outer Overhang (`1.05*R..1.60*R` + saddles)** | Vertex fade to zero (`27.5%` unmoved in annulus) | `solid.excavate_pocket`: clears bloated fascia annulus + L/R inter-lamp saddles back to a C1-collared smooth pocket floor (`outer_overhang_bulge_reduction >= 0.80`) |
| **Headlight Geometry & Topology** | In-place `fwd_vec` displacement on `97–123` coarse irregular vertices (`68–76` circle-crossing triangles) | `solid.revolve_headlight_assembly`: constructs 4 parametric revolved CAD assemblies (`>= 48` circumferential segments x `8+` radial profile rings: weld ring -> filleted bezel wall -> bezel crest -> inner throat -> cavity ring -> convex lens dome -> apex) with `circularity_rms_error < 1e-4` & `mean_radius_error_reduction >= 0.90` |
| **Mesh Integration** | No face removal or loop alignment | `mesh.boolean_stitch_remodel`: removes overlapping coarse fascia faces inside each pocket footprint, bridges weld rings via constrained 2D workplane triangulation (`non_manifold_edge_count == 0`, `inverted_face_count == 0` in remodeled fascia patch) |
| **Cross-Kernel CAD Truth** | None (mesh displacement only) | `verify_recipe_with_ocp_runtime`: executes the exact `genie.cad-recipe-v1` recipe in `cadfit-runtime` (`CadQuery 2.6.1` / `OCP 7.8.1.1` + `Manifold3D 3.4.1`) + `.step` export |

---

## 4. `genie.cad-harness-v1` & `genie.cad-recipe-v1` Backend Architecture

### 4.1 Module Layout & Public Contract (`genie3d_api/cad/`)

- **Package:** `genie3d_api/cad/__init__.py` & `genie3d_api/cad/cad_harness_v1.py`
- **Schema Constants & RAM Policy:**
  - `SCHEMA = "genie.cad-harness-v1"`
  - `RECIPE_SCHEMA = "genie.cad-recipe-v1"`
  - `PATTERN_SCHEMA = "genie.pattern-unfolding-v1"`
  - `HOST_RAM_RESERVE_BYTES = 0` (zero `psutil`, `virtual_memory`, `swap_memory`, `avail_ram`, or `available_ram` anywhere in `genie3d_api/cad/`)
- **Invariants:** Deterministic outputs (`recipe_sha256`, `remodel_sha256`, `pattern_sha256`); strict `check_cancel: Callable[[], None] = lambda: None` propagation; never mutates input `trimesh.Trimesh` objects or on-disk `original.glb` files.
- **Required Entrypoints:**
  - `CADHarness` (declarative session/bus orchestrator wrapping recipe compilation, execution, and optional OCP verification)
  - `compile_cad_recipe(mesh, graph, rgba=None, camera=None, *, check_cancel=lambda: None) -> dict`
  - `execute_cad_recipe(mesh, recipe, *, check_cancel=lambda: None) -> dict` (returns `remodeled_mesh`, `remodel_sha256`, `metrics`, `diagnostics`)
  - `verify_recipe_with_ocp_runtime(recipe, *, step_out_path=None, runtime_python=None, check_cancel=lambda: None) -> dict` (bridges to `output/experiments/cadfit-runtime/Scripts/python.exe` for `CadQuery`/`OCP` B-Rep validation, `Manifold3D` CSG watertightness check, and optional `.step` export)
  - `build_pattern_unfolding(mesh, graph, *, mode="auto", seam_allowance_m=0.005, check_cancel=lambda: None) -> dict`

### 4.2 Declarative `genie.cad-recipe-v1` Command DSL

Each compiled recipe is a JSON-native graph (`schema = "genie.cad-recipe-v1"`, `workplanes`, `sketches`, `solids`, `operations`, `commands`, `recipe_sha256`) supporting the following 10 declarative commands:

```mermaid
flowchart LR
    SPG["genie.semantic-part-graph-v3 + MaterialCamera"] --> WP["workplane.define"]
    WP --> SK["sketch.trace_reference / circle / concentric_ring / stadium / offset_polygon"]
    SK --> EXC["solid.excavate_pocket (clear 1.05..1.60R bulge + saddles)"]
    SK --> REV["4x solid.revolve_headlight_assembly (loop-aligned bezel + lens)"]
    SK --> SH["solid.fit_sheet_patch (windshield mirror-blister removal)"]
    EXC --> ST["mesh.boolean_stitch_remodel (constrained workplane stitch)"]
    REV --> ST
    SH --> ST
    ST --> MESH["remodeled_mesh (valid manifold fascia patch)"]
    SK --> OCP["verify_recipe_with_ocp_runtime (CadQuery/OCP B-Rep + Manifold3D + .step)"]
```

| Command | Declarative Payload Role | Target Effect on `car` / General Solids |
| :--- | :--- | :--- |
| `workplane.define` | Defines local orthonormal frame (`origin`, unit `normal`, `u_axis`, `v_axis`, optional `camera` binding) | Establishes front-fascia datum plane & sloped windshield datum plane from `semantic_parts_v3` canonical axes |
| `sketch.trace_reference` | Projects 2D contours from `rgba` + `MaterialCamera` + `semantic_parts_v3` onto workplane | Traces enclosing fascia/grille recess boundary, 4 calibrated headlight circles (`c_2d`, `r_ref_3d`), and windshield glass quad |
| `sketch.circle` | Single parametric circle `(center_uv, radius)` | Base lens aperture & weld-ring boundary curves |
| `sketch.concentric_ring` | Concentric annular profile `(center_uv, inner_radius, outer_radius, segments)` | Defines bezel crest, throat, and outer housing ring curves |
| `sketch.stadium` | Rounded rectangle / stadium slot `(center_uv, width, height, corner_radius)` | Defines enclosing fascia pocket / grille opening contour |
| `sketch.offset_polygon` | Outward/inward 2D contour offset `(polygon_uv, offset_m)` | Generates C1 fascia pocket collar boundary and 2D pattern seam allowances |
| `solid.excavate_pocket` | Clears bloated excess volume inside traced pocket polygon outside `1.00..1.05 * R` lens openings (`1.05..1.60 * R` annulus + inter-lamp saddle regions) | Eliminates the `1.50x` two-blob overhang down to a smooth recessed backing plane with C1 hood/bumper transition (`outer_overhang_bulge_reduction >= 0.80`) |
| `solid.revolve_headlight_assembly` | Revolves a multi-segment radial profile (`weld_ring -> outer_fillet -> bezel_crest -> inner_throat -> dark_cavity -> convex_lens_dome -> apex`) around optical axis at `r_ref_3d` with `>= 48` circumferential segments | Emits 4 exact loop-aligned assemblies tagged with `part_id`, `sub_element` (`bezel_ring`, `housing_throat`, `lens_dome`), and `material_class` (`metal`, `plastic`, `emissive_glass`) |
| `solid.fit_sheet_patch` | Evaluates smooth polynomial/bilinear sheet target over clean glass samples excluding `is_interior_artifact` | Flattens `rearview_mirror_blister` onto smooth outer windshield glass (`>= 98%` peak/RMS reduction, `0.0` drift on wipers & A-pillars) |
| `mesh.boolean_stitch_remodel` | Excises coarse fascia triangles overlapping footprint, stitches outer weld rings via constrained 2D workplane Delaunay/ring bridging, and unifies outward normals | Produces watertight-consistent fascia patch (`non_manifold_edge_count == 0`, `inverted_face_count == 0`, `circularity_rms_error < 1e-4`) |

### 4.3 Backward-Compatible Extension of `semantic_parts_v3.py`

To preserve 100% compatibility with existing Stage F2 callers and [test_semantic_parts_v3.py](../../../tests/test_semantic_parts_v3.py):
- Keep `APP_FUNCTION_KEYS` (`6` keys at [semantic_parts_v3.py#L48-L55](../../../genie3d_api/surfaces/semantic_parts_v3.py#L48-L55)) completely unchanged.
- Define `ALL_APP_FUNCTION_KEYS = APP_FUNCTION_KEYS + ("pattern_unfolding",)`.
- Populate `part["pattern_unfolding"]` on every non-background part in `build_semantic_part_graph` (`recommended_mode`, `seam_loop_vertex_count`, `developability_score`, `dart_count_hint`, `seam_allowance_m`) and summarize under `graph["function_bindings"]["pattern_unfolding"]`, keeping `validate_semantic_part_graph` and existing `graph_sha256` invariants internally consistent.
- Add `remodel_with_cad_harness(mesh, graph, rgba=None, camera=None, *, check_cancel=lambda: None)` delegating cleanly to `genie3d_api.cad.cad_harness_v1`.

---

## 5. 7th Application Function: `pattern_unfolding` (`genie.pattern-unfolding-v1`)

`build_pattern_unfolding(mesh, graph, *, mode="auto", seam_allowance_m=0.005, check_cancel=lambda: None)` extracts 2D fabrication / tailoring / papercraft patterns directly from `genie.semantic-part-graph-v3` part topology and returns a deterministic JSON-native payload (`schema = "genie.pattern-unfolding-v1"`, `mode`, `panels`, `summary_metrics`, `pattern_sha256`):

| Mode | Target Domain & Source Parts | Geometric Unfolding & Relief Algorithm | Required Per-Panel Outputs |
| :--- | :--- | :--- | :--- |
| **`clo_garment`** | Fabric / garment assemblies (e.g., `panda` `hat_brim_and_crown` split geometrically into circular crown disc + annular brim ring) | Isometric / conformal local UV flattening with geodesic boundary extraction and positive boundary offset | `outline_2d`, `seam_allowance_2d` (`+seam_allowance_m`), `grainline_2d` arrow, `mean_area_distortion`, `max_stretch` |
| **`plushify_plushie`** | Organic stuffed parts (`panda` `head`, `torso_belly`, `left_ear`, `right_ear`, `left_arm`, `right_arm`, `left_leg`, `right_leg`) | Splits high-Gaussian-curvature closed pieces along bilateral symmetry planes and relief dart cuts (`dart_wedges`) so closed 3D volumes flatten cleanly without self-overlap | `outline_2d`, `seam_allowance_2d`, `alignment_notches_2d` along shared seams, `dart_wedges`, `fur_direction_2d` arrows |
| **`pepakura_papercraft`** | Hard-surface panels (`car` `hood`, `windshield`, `roof`, `front_bumper`, `grille`, etc.) | BFS/MST connected developable triangle strip unfolding minimizing hinge overlap | `outline_2d`, `fold_edges` (each classified `mountain` vs `valley` with exact `dihedral_angle_deg`), alternating trapezoidal `glue_tabs_2d` |

When `mode="auto"`, `build_pattern_unfolding` selects `pepakura_papercraft` for `vehicle_hard_surface` graphs and runs plushie/garment dispatch (`plushify_plushie` + garment sub-panels where fabric exists) on `organic_character` graphs, while explicit `mode` overrides allow testing any single mode deterministically.

---

## 6. Deferred Full-Stack Frontend Viewport CAD Workbench (`Stage F2-CAD-UI`)

> [!NOTE]
> **Explicit Scope A Deferral (`Stage F2-CAD-UI`):** Per Filip's Scope A (backend-first) directive, full-stack interactive frontend UI integration inside `genie3d-app` is **intentionally deferred** to a dedicated subsequent frontend milestone (`Stage F2-CAD-UI`) and is **not** modified during Stage F2-CAD.

Specifically deferred to `Stage F2-CAD-UI`:
1. **Interactive CAD Workbench UI & Gizmos (`genie3d-app`):** Adding interactive CAD workplane creation, 2D reference-traced sketch overlays, circle/ring/stadium dimension editing, and recipe-history inspection panels alongside [SurfaceEditor.tsx](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx), [Viewport3D.tsx](../../../genie3d-app/src/components/Viewport3D.tsx), and [ManifoldCSGEngine.ts](../../../genie3d-app/src/features/sculpting/engines/ManifoldCSGEngine.ts) (drawing on `xiangechen/chili3d` Three.js + OCCT WASM and `storytold/cadcraft` / `KittyCAD/KCL` bidirectional Code <-> GUI patterns, as audited in [11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md](11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md)).
2. **Pattern Unfolding 2D Sheet Viewer / SVG-DXF Export UI:** Interactive 2D cut-and-fold / garment / plushie panel inspector consuming `genie.pattern-unfolding-v1` JSON.
3. **Backend Readiness Guarantee in Stage F2-CAD:** `genie.cad-recipe-v1` and `genie.pattern-unfolding-v1` remain 100% pure JSON-native, deterministic, hash-addressed command & panel buses (`commands`, `workplanes`, `sketches`, `solids`, `operations`, `panels`) decoupled from backend Python objects, so `Stage F2-CAD-UI` can stream commands directly from Three.js gizmos without changing the Stage F2-CAD kernel contract.

---

## 7. Quantitative Acceptance Gates (`SURFACE_V3_STAGE_F2CAD_PROFILE.json`)

| Target Asset / Check | Metric / Contract | Frozen Stage F2-CAD Gate |
| :--- | :--- | :--- |
| **Car — Fascia Overhang** | `outer_overhang_bulge_reduction` across `1.05*R..1.60*R` + saddles | `>= 0.80` (`80%` reduction) |
| **Car — 4 Headlight Loops** | `circularity_rms_error` on loop-aligned revolved bezel/lens rings | `< 1e-4` |
| **Car — Headlight Sizing & Valleys** | `mean_radius_error_reduction` + deepened L/R inter-lamp saddle valleys | `>= 0.90` (`90%` reduction) + deepened valleys |
| **Car — Fascia Stitch Validity** | Remodeled fascia seam `non_manifold_edge_count`, `inverted_face_count`, finite mesh | `== 0`, `== 0`, finite & valid |
| **Car — Windshield Mirror Blister** | `rearview_mirror_blister` peak & RMS reduction vs smooth glass sheet | `>= 0.98` (`98%` reduction) |
| **Car — Protected Rigid Parts** | `wipers`, `A-pillars`, `license_plate` max displacement | `== 0.0` (exact) |
| **Car — `OCP`/`Manifold3D` `.step`** | `verify_recipe_with_ocp_runtime` (when `cadfit-runtime` present) | Valid B-Rep, watertight CSG, `.step` exported |
| **Panda & Car — `pattern_unfolding`** | `clo_garment`, `plushify_plushie`, `pepakura_papercraft` | All `3` modes verified (`18` car & `12` panda parts populated) |
| **Policy & Source Integrity** | `HOST_RAM_RESERVE_BYTES`, AST `psutil`/RAM checks, `original.glb` / `delivered.glb` | `0` reserve, `0` AST hits, byte-exact unmodified |
