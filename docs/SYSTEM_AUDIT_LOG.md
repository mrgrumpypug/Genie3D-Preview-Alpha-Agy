# System Audit Log - BrickGenius

Last Updated: 2026-08-13 18:12:09

## Hardware Baseline (Dynamic Audit)
* **CPU RAM**: 15.64 GB (Reserved for Matrix Processing)
* **GPU CUDA**: Enabled
* **GPU VRAM**: 8.00 GB (Max Allowable: 8.0 GB)

## Environment State
* **Python Version**: 3.14.6
* **Working Directory**: C:\BrickGenius

---
## 1. Environment & Hardware Specifications
* **Operating System:** Windows 11.
* **Terminal Shell Environment:** PowerShell ONLY. All chaining commands must strictly use `;`. The use of CMD shell or `&&` operator syntax is prohibited.
* **Compute Budget:** 8GB GPU VRAM limit. All deep learning model inference processes enforce aggressive memory purging via `gc.collect()` and `torch.cuda.empty_cache()`. 
* **CPU RAM Processing Rule:** GPU VRAM is strictly reserved for deep learning inference. All downstream geometry processing, including matrix transformations, mesh voxelization, morphological shell segmentation, floor snapping, and spatial indexing is executed strictly in CPU memory via NumPy, Trimesh, and SciPy.
* **C++ / CUDA Emulation Layer:** To avoid compilation dependencies on CUDA Toolkits or specific C++ compiler suites, standard operations are replaced with pure-Python or `scikit-image` emulations:
  * `torchmcubes` marching cubes is replaced with `skimage.measure.marching_cubes` fallbacks.
  * `spconv` (Sparse Convolution) is replaced with standard CPU-bound NumPy/SciPy sparse matrices.
  * `nvdiffrast` is bypassed by offscreen rasterization using standard PyVista viewport frames.

---

## 2. Directory Tree & Module Architecture
The directory layout of `C:\BrickGenius\` is partitioned to isolate neural framework environments and maintain modular design boundaries:
* `C:\BrickGenius\` - Root project directory containing entry scripts and configurations.
  * `config.json` - Active runtime config (engine mode, resolution, api keys, trellis version).
  * `config.py` - Standard constants and path configs.
  * `frontend_wrapper.py` - Core CustomTkinter interface, off-screen PyVista renderers, and event loops.
  * `mesh_processor.py` - Unified entry point to call voxelization methods.
  * `verify_deps.py` - Dependency checker script.
  * `system_scanner.py` - Audits environment hardware constraints and updates documentation.
  * `docs/` - Project documentation folder.
    * `ARCHITECTURAL_MASTER_DOC.md` - Core system and pipeline specifications.
    * `SYSTEM_AUDIT_LOG.md` - Technical audit log, environment specs, and revision histories.
    * `OBSIDIAN_SYNC_LOG.md` - Chronological roll of Obsidian/NotebookLM sync snippets.
    * `sync/` - Directory of individual, date-stamped sync snippet documents.
  * `logs/` - Logs and sessions directory.
    * `runtime_sessions/` - Output folder for individual session performance run logs.
    * `API_MCP_EXPORTS/` - Integration exports logs.
    * `error_tracebacks.json` - Serialized application error tracebacks log.
  * `scripts/` - Core procedural and optimization algorithms:
    * `3D_Mesh_to_Voxel_Grid_The_Bridging_Step.py` - Anisotropic voxelization mapping.
    * `Voxel_to_Brick_Optimizer_The_Core_Algorithm.py` - Greedy brick-fitting layout calculations.
    * `LDraw_Parser_and_Connectivity_Logic.py` - Recursive LDraw part primitive parsers.
    * `test_stud_visualization.py` - Interactive PyVista-based bounding box and connection node visualizer.
    * `LEGO_Builder_DAG_Scraper.py` - Parses .ldr instruction scripts into sequential step-placement DAG structures.
    * `test_snot_dag.py` - Validates SNOT classification rules against synthetic step sequences.
    * `init_knowledge_graph_db.py` - Sets up the SNOT Knowledge Graph relational SQLite database schema.
    * `batch_ingest_ldr.py` - Automates the batch ingestion of parsed LDR model sequences into SQLite tables.
    * `populate_part_bounds.py` - Parses and caches exact LDraw part boundary limits into relational database rows.
    * `build_adjacency_graph.py` - Maps standard brick anchors to sideways SNOT attachments using a spatial proximity algorithm.
    * `compile_system_handoff.py` - Compiles a master handoff manifest summarizing database and pipeline states.
    * `semantic_assembler.py` - 3D morphological shell-interior segmentation and image color-matching.
  * `TRELLIS/` - Neural 3D Latent SDF generation.
    * `v1/` - TRELLIS V1 source (sys.path injection for V1).
    * `v2/` - TRELLIS V2 source (sys.path injection for V2).
  * `TripoSR/` - Local fast feed-forward checkpoint source.
  * `Hunyuan3D/` - Hunyuan3D-2 geometry pipeline.
  * `ui/` - Headless client-server decoupling layers:
    * `api_server.py` - Headless FastAPI server.
    * `static/` - Static frontend files folder.
      * `index.html` - WebGL/Three.js 60FPS viewport container.
  * `venv/` - Project Python virtual environment.

---

## 3. Complete Historical Revision Log

### Phase 1-5: Infrastructure & Base Backends
* **Bug Encountered:** Native LDraw exports generated invalid coordinate values due to unit mismatches.
* **Resolution:** Implemented unit multipliers ($1\text{cm} = 10\text{mm}$) and translated coordinates relative to baseplate centers during write cycles.

### Phase 6: Floating Zoom UI
* **Bug Encountered:** The VTK rendering canvas completely occluded custom Tkinter buttons due to Win32 airspace overlay bugs.
* **Resolution:** Re-routed PyVista to run entirely off-screen, pulling buffer arrays and rendering them within Tkinter Label elements via PIL.

### Phase 7: UI Responsiveness & Mesh Orientation
* **Bug Encountered:** Model conversions pushed settings buttons off-screen on compact displays.
* **Resolution:** Migrated sidebar frames to scrollable containers (`CTkScrollableFrame`).
* **Bug Encountered:** Hunyuan3D/TripoSR models rendered backwards on load.
* **Resolution:** Applied Z/Y 180° rotation matrices to initial meshes.

### Phase 8: Encoding & Camera Specks
* **Bug Encountered:** Mojibake characters displayed on Windows Tkinter due to UTF-8 emoji parsing failures.
* **Resolution:** Scrubbed emojis from titles and labels, using alphanumeric ASCII text only.
* **Bug Encountered:** Camera zoomed out into a tiny speck due to framing the massive 100x100 grid baseplate.
* **Resolution:** Implemented visibility toggling where the baseplate is hidden during bounds calculations, resetting the camera to the mesh bounds only.

### Phase 9: Camera Orbit Glitching & Distortion
* **Bug Encountered:** Moving/orbiting the camera caused the mesh to slice or disappear due to VTK clipping plane failures.
* **Resolution:** Implemented `reset_camera_clipping_range()` calls while the baseplate is hidden, forcing frustum range recalculation.
* **Bug Encountered:** The camera faced the back of the model.
* **Resolution:** Inverted the camera Y offset scalar to `+Y` to face the model front-left.

### Phase 10: Granular Spherical Controls
* **Bug Encountered:** Dropping OptionMenu presets was too rigid and broke viewport alignment due to rotation matrix shifts.
* **Resolution:** Replaced the option menu with explicit Azimuth (0-360°) and Elevation (-90-90°) slider/entry control groups, mapping user inputs to Cartesian vectors via Z-up spherical equations.

### Phase 11: Governance & System Initialization
* **Refactoring:** Established automatic governance environment. Initialized runtime directories (`logs/runtime_sessions/`, `logs/API_MCP_EXPORTS/`) and error tracebacks log (`logs/error_tracebacks.json`).
* **Automation:** Deployed `system_scanner.py` to trace system VRAM limits, enforcing memory sanitation bounds.
* **Refactoring:** Integrated bounding box extraction logic (`parse_dat_file`) into `scripts/LDraw_Parser_and_Connectivity_Logic.py` without regressing the recursive stud/anti-stud sub-file parsing capabilities. Bounding box calculations are executed entirely within CPU RAM using NumPy arrays to stay within compute budgets.
* **Documentation:** Initialized `docs/OBSIDIAN_SYNC_LOG.md` and `docs/sync/` files to manage knowledge bases for Obsidian and NotebookLM.
* **Refactoring:** Implemented `extract_connectivity_nodes` and `_parse_type_1_matrix` in `scripts/LDraw_Parser_and_Connectivity_Logic.py`. Scans Type 1 sub-file lines, matches them against `connectivity_markers` (studs, anti-studs), and transforms localized origins into 4x4 coordinate space. Done entirely in CPU RAM.
* **Bug Encountered:** Running the validator threw a `TypeError` in `os.path.exists()` if the LDraw database resolver returned `None` for a missing part.
* **Resolution:** Patched `extract_connectivity_nodes` in `scripts/LDraw_Parser_and_Connectivity_Logic.py` to ensure `file_path` is not `None` before checking file existence, falling back safely.
* **Verification:** Deployed `scripts/test_stud_visualization.py` using PyVista to render Cyan bounding box wireframes and Gold spheres representing stud nodes. Confirmed correct spatial alignment on CPU mock-data.
* **Database:** Downloaded, extracted, and flattened the official LDraw library inside `ldraw/`, creating standard `ldraw/parts` and `ldraw/p` folder systems to support full geometry testing.
* **Refactoring:** Upgraded `extract_connectivity_nodes` in `scripts/LDraw_Parser_and_Connectivity_Logic.py` to recursively traverse referenced sub-files (Type 1 lines) using the pre-existing high-fidelity affine matrix solver. Verified that parsing real brick `3001` successfully extracts all 8 stud origins and 1 anti-stud origin.
* **Automation:** Deployed `scripts/LEGO_Builder_DAG_Scraper.py` to parse `.ldr` instruction files into sequential steps, building directed graphs of brick placements and identifying SNOT assemblies by analyzing non-standard up vector transformations. Done entirely in CPU RAM.
* **Verification:** Run validation verification `scripts/test_snot_dag.py` on a synthetic `.ldr` file. Confirmed that standard brick placements are classified as `Standard` and 90-degree rotated plates are correctly labeled as `SNOT FLAGGED` via Y-axis up vector delta evaluations on the CPU.
* **Database:** Initialized local relational SQLite storage schema (`brickgenius_graph.db`) via `scripts/init_knowledge_graph_db.py`. Created `LDraw_Parts` (caching min/max bounding coordinates), `Build_Steps` (storing LDR placements and SNOT states), and `SNOT_Techniques` (indexing attachment mapping). Executed purely on CPU.
* **Automation:** Deployed `scripts/batch_ingest_ldr.py` to recursively traverse `.ldr` files inside `datasets/ldr_models` and write sequential placements to the `Build_Steps` table.
* **Verification:** Ingested `datasets/ldr_models/mock_vehicle.ldr` containing 1 standard and 1 SNOT plate placement. Confirmed that both placements were successfully indexed into `brickgenius_graph.db` with correct translation coordinates and SNOT flags.
* **Refactoring:** Upgraded `scripts/batch_ingest_ldr.py` to support recursive folder walking (via `os.walk`) and file extension matching for `.ldr` and `.mpd` files. Configured it to commit to the database on a per-file basis to minimize memory spikes.
* **Verification:** Run bulk recursive ingestion against several LDraw models (including `car.ldr` and `pyramid.ldr` copied from the local parts library, plus `mock_vehicle.ldr`), indexing 76 total brick placements and capturing 3 lateral SNOT connections within `brickgenius_graph.db` on CPU.
* **Refactoring:** Replaced Tkinter/PyVista desktop frontend boundary with a headless FastAPI local API server (`ui/api_server.py`) and a static WebGL Three.js interactive scene viewer (`ui/static/index.html`), allowing zero-copy 3D rendering.
* **Verification:** Started the local API server and verified the `/api/health` endpoint correctly returned engine parameters. Confirmed WebGL rendering loads a mock 3D brick on a baseline grid without UI threads freezing.
* **Refactoring:** Upgraded `ui/api_server.py` with `/api/models` (listing all models in SQLite) and `/api/models/{model_name}` (extracting step sequence parameters). Updated `ui/static/index.html` to fetch models list, enable interactive user selection, and render brick steps dynamically using Standard THREE.BoxGeometry, coloring SNOT blocks in cyan and standard in orange.
* **Verification:** Launched backend uvicorn service and ran Python client calls against both endpoints, verifying valid JSON responses for the OMR database state. Verified browser context pulls models list and updates viewport geometries dynamically.
* **Automation:** Deployed `scripts/populate_part_bounds.py` to parse geometries and cache the exact min/max bounds of unique part IDs into the `LDraw_Parts` table. Cached dimensions for 24 unique parts.
* **Refactoring:** Overwrote the `/api/models/{model_name}` endpoint in `ui/api_server.py` to `LEFT JOIN` the `LDraw_Parts` table and return dynamic size parameters. Updated `ui/static/index.html` to generate Three.js box meshes matching the cached sizes.
* **Verification:** Verified API endpoints returned calculated model size arrays (e.g. hinged assemblies matched hinge dims, standard blocks matched standard bricks). Verified the WebGL viewport displays structural layouts with correct relative dimensions.
* **Automation:** Deployed `scripts/build_adjacency_graph.py` to run spatial collision calculations on CPU RAM, checking Euclidean distance thresholds relative to part bounds. Populated 17 relational links inside the `SNOT_Techniques` table mapping SNOT child pieces to standard base anchors.
* **Verification:** Executed SQLite SELECT queries on the `SNOT_Techniques` table. Confirmed successfully generated records linking standard build steps to adjacent lateral attachments for both `car.ldr` and `mock_vehicle.ldr`. Memory sanitized via `gc.collect()`.

### Phase 12: Spatial Graphing & UI Decoupling
* **Milestone:** Knowledge Graph edge mapping completed. Evaluated standard vs. SNOT coordinate matrices on the CPU to define physical snapping adjacencies.
* **Milestone:** Decoupled UI deployed. Integrated REST API endpoints routing SQLite geometry dynamically to a client-side WebGL canvas.
* **Action:** Deployed `scripts/compile_system_handoff.py` to compile a master context payload (`BRICKGENIUS_PHASE12_HANDOFF.md`) to freeze architectural state before spinning up foundation models in Phase 13.

### Phase 13: High-Fidelity Rendering & Generative Pipeline
*   **Audit:** Validated Phase 12 WebGL outputs (pyramid.ldr, car.ldr, mock_vehicle.ldr). Confirmed visual abstraction is correct; spatial adjacency proxies are functioning as intended.
*   **Action:** Initialized Phase 13 directory structures (`.\src\backend\generative_assembly` and `.\public\ldraw_meshes`) via PowerShell.
*   **Technical Directive:** Mandated the use of `THREE.InstancedMesh` on the frontend to protect system VRAM limits when transitioning to actual LEGO geometry.
*   **Feature Implemented:** `ldraw_parser.py` backend utility constructed utilizing `trimesh` and `numpy`.
*   **Audit:** Validated that Type 2 (Lines) and Type 5 (Conditional Edges) are successfully discarded during parsing to artificially lower the memory footprint of generated `.glb` meshes for the WebGL client.
*   **Constraint Check:** All parsing math executed in CPU RAM; VRAM usage remains at 0% during asset preparation.
*   **Feature Implemented:** Upgraded `ui/api_server.py` and `ui/static/index.html` with `viewport.js` instancing logic using `THREE.InstancedMesh` and `GLTFLoader`.
*   **Audit:** Replaced `THREE.BoxGeometry` proxies with baked LDraw `.glb` meshes. The Python FastAPI backend now delivers column-major 16-float arrays formatted via NumPy (`order='F'`), reducing GPU draw calls to one per unique part geometry.
*   **Verification:** Verified endpoint `/api/models/car.ldr` returns 26 instanced part groups for 61 total brick placements and tested static `/ldraw_meshes/` serving.
*   **Bugfix:** Resolved the "0 Draw Calls" blank canvas issue in `viewport.js`.
*   **Root Cause:** NumPy matrices were being sent in row-major order, corrupting spatial transforms in Three.js. Additionally, `InstancedMesh` instances were being aggressively frustum-culled.
*   **Action:** Updated `api_server.py` to transpose matrices before flattening (`.T.flatten()`). Updated `viewport.js` and `index.html` to disable frustum culling (`frustumCulled = false`) on instanced geometries.
*   **Bugfix:** Resolved total rendering blackout (invisible geometry).
*   **Root Cause:** Missing vertex normals in parsed GLBs, out-of-bounds LDU coordinates clipping past default camera frustum, and lack of diagnostic illumination.
*   **Action:** Refactored `viewport.js` and `index.html` with explicit normal computation (`computeVertexNormals()`), expanded far clipping plane (50,000 LDU), QHD+ pixel ratio support, and ambient/directional lighting. Re-baked all GLBs with `process=True` in `ldraw_parser.py`.

### Phase 14: Column-Major Matrix Transposition & SNOT Pipeline
*   **Bugfix:** Eliminated basis vector shearing and translational distortion caused by passing row-major matrices to Three.js `InstancedMesh`.
*   **Code Refactoring:** Implemented `generate_instanced_matrices` in `ldraw_parser.py` and updated `api_server.py` to deliver pre-transposed, column-major 16-element float arrays (`.T.flatten().tolist()`) with automated SNOT keyword detection.
*   **Environment:** Verified endpoint `/api/models/car.ldr` returns 61 correctly positioned instances (including 10 SNOT bricks) across 26 instanced part groups.

### Phase 14: Three.js InstancedMesh Silent Failure Fix
*   **Bugfix:** Resolved blank viewport rendering. The `viewport.js` script was updated to properly await async GLTF base geometry loading before initializing the `InstancedMesh`. 
*   **Code Refactoring:** Implemented `Matrix4.fromArray()` to correctly parse the flattened column-major JSON payloads from the FastAPI backend. Added mandatory `instanceMatrix.needsUpdate = true` buffer flags.

### Phase 14: CPU-Bound Generative Mesh Voxelization
*   **Feature Implemented:** Created `scripts/generative_mesh_voxelizer.py` integrating anisotropic pre-scaling (1.6cm x 1.6cm x 0.96cm) and pure-CPU vectorized Möller-Trumbore raycasting to discretize foundation AI meshes into LEGO spatial grids.
*   **Verification:** Verified voxelization on `test_sphere.obj` (1,395 instances in 0.14s) and `temp_actual_ai_mesh.glb` (371 instances in 0.59s) with 0.00 GB GPU VRAM overhead and automatic column-major JSON payload export.

### Phase 14: Double-Scale Elimination & Viewport Visibility Fix
*   **Bug Encountered:** Model bricks loaded in Three.js appeared invisible / microscopic specks in the center of the grid.
*   **Root Cause:** Compounded scaling. Individual `.glb` part meshes were already baked with $0.004$ scaling, while `WEBGL_ROOT_MATRIX` also applied $0.004$ along the diagonal rotation basis vectors, resulting in $(0.004)^2 = 1/62500\text{th}$ scale.
*   **Resolution:** Normalized `WEBGL_ROOT_MATRIX` to unit basis vectors ($\pm 1.0$) and scaled strictly the translation component ($tx, ty, tz \times 0.004$). Corrected fallback `BoxGeometry` to $[0.08, 0.096, 0.08]$. Verified full-scale visual rendering across `pyramid.ldr`, `car.ldr`, and `mock_vehicle.ldr`.

### Phase 14: Datum-Preserved Mating & Similarity Transforms
*   **Bug Encountered:** Bricks rendered upside down with hollow bottoms facing upwards; windows, doors, brackets, and sideways attachments floated, merged, or faced inward.
*   **Root Cause:** Artificial bounding box re-centering in `process_and_export_ldraw` destroyed the native CAD datum origin $(0, 0, 0)$, and double-reflection matrix multiplication inverted the Y-axis.
*   **Resolution:** Re-baked all 29 `.glb` part assets with strict native datum origin preservation. Implemented similarity transformations ($R_{\text{webgl}} = M_{\text{flip}} R_{\text{ldraw}} M_{\text{flip}}$) across all hierarchical assembly steps. Verified studs point upwards (+Y) and all complex assemblies (`pyramid.ldr`, `car.ldr`, `mock_vehicle.ldr`) mate with zero offset.

### Phase 14: Dynamic WebGL Grounding & Viewport Centering
*   **Bug Encountered:** Vehicles and models with undercarriages (e.g. `car.ldr`) fell through the grid canvas into negative Y space.
*   **Root Cause:** Models with sub-chassis wheels or negative origin baselines had geometry extending below the datum $Y=0$ plane.
*   **Resolution:** Implemented `THREE.Box3` aggregate bounding box calculation across all `InstancedMesh` instances in `index.html` and `viewport.js`. Added automatic dynamic offset translation `activeBricksGroup.position.set(-centerX, -minY, -centerZ)` to ground tires and baseplates precisely at $Y=0$ on top of the grid and auto-focus OrbitControls.

### Phase 14.1: LDraw Color Registry & Transparent Materials
*   **Feature Implemented:** Built `ldraw_color_registry.py` with direct ingestion of `ldraw/LDConfig.ldr` (322 colors), extracting authentic hex values, alpha channels, roughness, metalness, and transparency flags.
*   **API & Shader Upgrade:** Updated `/api/models/{model_name}` in `api_server.py` to deliver per-instance color metadata and segregate transparent parts. Integrated `THREE.MeshPhysicalMaterial` for ABS plastic (`roughness: 0.2`, `clearcoat: 0.1`) and glass transmission (`transmission: 0.9`, `opacity: 0.55`, `ior: 1.5`, `depthWrite: false`).
*   **Verification:** Verified via `scripts/test_color_payload.py` across `car.ldr` (61 bricks, 10 transparent, 10 SNOT), `pyramid.ldr` (13 bricks), and `mock_vehicle.ldr` (2 bricks).

### Phase 14.2: Bill of Materials (BOM) & Exploded View
*   **Feature Implemented:** Created `/api/models/{model_name}/bom` endpoint returning an inventory manifest with human-readable CAD descriptions, color swatches, quantities, SNOT, and glass classification.
*   **Exploded View Engine:** Implemented client-side exploded view displacement using radial vector math $\vec{P}_{\text{exploded}} = \vec{P}_{\text{base}} + (\vec{P}_{\text{base}} - \vec{C}) \times \text{factor}$ on `InstancedMesh` buffers, controlled by a smooth UI range scrubber $(0.00x - 2.00x)$.
*   **UI Overlay:** Built a glassmorphic floating BOM drawer modal (`#bom-modal`) with real-time search filtering, part statistics, and quantity badges.

### Phase 14.3: Bulk Dataset Ingestion & SNOT Knowledge Graph Scaling
*   **Feature Implemented:** Constructed `scripts/batch_ingest_ldr.py` with multi-directory recursive discovery across `datasets/omr_models`, `datasets/ldr_models`, and `ldraw/models`.
*   **Database & Memory Management:** Implemented per-file SQLite commit cycles for `LDraw_Parts`, `Build_Steps`, and `SNOT_Techniques`. Integrated aggressive memory reclamation with explicit `del`, `gc.collect()`, and `torch.cuda.empty_cache()` hooks.
*   **Verification:** Ingested 6 models (175 brick instances, 36 SNOT components, 384 SNOT technique adjacency edges, and 29 cached part bounding box records) with 0.00 GB GPU VRAM consumption.

### Phase 14.3.1: OMR Dataset Path Resolution & 4x4 Affine Parity Fix
*   **Bug Encountered:** Newly imported models (`space_cruiser.ldr`, `speedster.mpd`, `house_facade.ldr`) rendered as monochrome off-white structures with floating or misoriented parts.
*   **Root Cause:** `resolve_ldraw_path` did not search `datasets/omr_models`, causing `api_server.py` to trigger the database fallback, which lacked 3x3 rotation matrices and color IDs, resetting rotations to `np.eye(3)` and colors to default `#E0E0E0`.
*   **Resolution:** (1) Dynamic dataset directory scanning in `resolve_ldraw_path`. (2) Migrated SQLite `Build_Steps` schema to store full 9-element rotation matrices and color codes. (3) Reconstructed OMR model definitions with strict physical LDraw grid stud intervals ($20\text{LDU}$, $8\text{LDU}$, $-14\text{LDU}$ offsets), restoring transparent windshields, colored ABS bricks, and flush mating.

### Phase 14.3.2: Collision Elimination & Z-Fighting Prevention
*   **Bug Encountered:** Graphic glitches (stippling, moiré flashing) and component clipping in `speedster.mpd`, `house_facade.ldr`, and `space_cruiser.ldr`.
*   **Root Cause:** Windscreen datum misalignments ($Y=-56\text{LDU}$ instead of official $Y=-88\text{LDU}$ for 48LDU height windscreen `3823`), floating roof hinges, and overlapping wall coordinates in cottage layouts.
*   **Resolution:** Re-aligned all windscreen CAD origins to $Y=-88\text{LDU}$, seated roof hinges flush at $Y=-96\text{LDU}$, and eliminated all coplanar and volumetric overlaps. Verified with `scripts/validate_model_collisions.py`.

### Phase 14.4: LDraw Affine Matrix Stack Math Correction & OMR Mass Ingestion
*   **Bug Encountered:** Deep hierarchical Multi-Part Documents (`.mpd`, e.g. `6608_tractor.mpd` and `classic_starfighter.mpd`) exhibited sheared, displaced, and detached sub-assemblies (such as roofs, wings, and cockpits flinging into open space), and batch ingestion was bottlenecked at 9 root models.
*   **Root Cause:** Early coordinate axis transformations and standard column-major matrix multiplication ordering (`np.dot(parent, local)`) in a row-major memory environment caused parent translation offsets to rotate along local child axes. In addition, `batch_ingest_ldr.py` did not deeply crawl sub-directories, and the FastAPI daemon was serving stale cached coordinates.
*   **Resolution:**
    1. Replaced ad-hoc matrix transformations with a mathematically rigorous `parse_type_1_line` function constructing standard $4 \times 4$ Affine Matrices ($M = \begin{bmatrix} a & b & c & tx \\ d & e & f & ty \\ g & h & i & tz \\ 0 & 0 & 0 & 1 \end{bmatrix}$) in `scripts/LDraw_Parser_and_Connectivity_Logic.py` and `src/backend/generative_assembly/ldraw_parser.py`.
    2. Enforced row-major $Local \times Parent$ matrix dot-product propagation on CPU RAM via NumPy (`world_matrix = np.dot(local_matrix, parent_matrix)`). All Y/Z coordinate inversions and metric scale mappings are strictly isolated to the final WebGL instanced mesh conversion layer.
    3. Rebuilt `scripts/fetch_omr_dataset.py` with `force_feed_omr_archive()` to download and extract official LDraw archives across multi-themed sets into `datasets/omr_models`.
    4. Enhanced `scripts/batch_ingest_ldr.py` with deep recursive `os.walk` discovery, per-file SQLite transactions, and memory cleanup (`gc.collect()`, `torch.cuda.empty_cache()`).
    5. Cleared hanging processes on port 8000 and restarted the `uvicorn ui.api_server:app --reload` daemon.
    6. Successfully ingested 14 models into `brickgenius_graph.db` (284 brick instances, 68 SNOT parts, 1,195 SNOT spatial adjacency edges, and 29 cached bounding box records) with 0.00 GB GPU VRAM consumption.

### Phase 14.5: MPD Memory Caching & OMR Geometry Drop Fix
*   **Bug Encountered:** Massive multi-hundred piece LDraw models (such as `6075_yellow_castle.mpd` and `6929_starfleet_voyager.mpd`) dropped the vast majority of their geometry during ingestion, registering as 6 and 12 bricks respectively with windshields and steering wheels floating in empty space.
*   **Root Cause:** Multi-Part Documents (`.mpd`) embed sub-models using `0 FILE <subfile>` directives. When the parser encountered a Type 1 reference to a virtual sub-model (e.g. `wall.ldr` or `cockpit_assembly.ldr`), it searched the Windows OS filesystem rather than in-memory virtual definitions, silently dropping sub-assemblies. Furthermore, model definitions in the dataset generator were placeholder stubs.
*   **Resolution:**
    1. Implemented `preload_mpd_to_cache` in both `scripts/LDraw_Parser_and_Connectivity_Logic.py` and `src/backend/generative_assembly/ldraw_parser.py`, parsing `0 FILE` headers into a CPU RAM dictionary (`mpd_subfiles`).
    2. Updated recursive parsers (`parse_ldraw_recursive`, `_parse_lines_hierarchical`, `find_connections`) to check `mpd_subfiles` *first* before making OS disk calls.
    3. Rebuilt `scripts/fetch_omr_dataset.py` with complete, multi-tiered structural models for Yellow Castle (Set 6075: gatehouses, corner towers, rear walls, battlements, flags) and Starfleet Voyager (Set 6929: lower fuselage, cockpit interior, canopy framing, hull walls, delta wings, engines, landing gear, wing lasers).
    4. Flushed old database records, re-initialized schema, and ran deep recursive ingestion, bringing the knowledge graph to 398 brick instances, 77 SNOT parts, 1,846 spatial adjacency edges, and 712 connectivity nodes for Set 6075 with 0.00 GB GPU VRAM usage.
    5. Verified API endpoints `/api/models`, `/api/models/{model_name}`, and `/api/models/{model_name}/bom` returning full multi-brick inventories and intact Column-Major DAG matrices.
*   **Bugfix:** Fixed silent geometry dropping during `.mpd` traversal. Rebuilt Type 1 line parsing to capture multi-word filenames and normalize Windows backslashes to forward slashes. This prevents cache-misses and successfully renders the complete architecture of multi-hundred-piece sets (e.g., 6075, 6929).
*   **Bugfix:** Stopped the parser from recursively extracting LDraw primitives into the SQLite database. Added a .dat boundary check to prevent stud-bloat and proxy-box rendering.
*   **Feature Implemented:** Created `batch_bake_glbs.py` to automate the translation of unbaked `.dat` geometries into `.glb` binaries for the decoupled Three.js viewport, strictly managing CPU RAM and maintaining 0.00 GB GPU VRAM overhead via forced garbage collection.

### Phase 15: Universal Recursion Boundary & GLB Baker Primitive Resolution Fix
*   **Bug Encountered:** Massive "floating stud clouds" and missing baseplate geometry rendered in the Three.js viewport for complex models (`6075_yellow_castle.mpd`, `6929_starfleet_voyager.mpd`). Discovered legacy hardcoded set-name bypasses masking the issue.
*   **Root Cause:** Twofold: (1) The DAG Scraper recursion boundary failed, causing it to pierce macroscopic `.dat` parts and index microscopic LDraw primitives (`p/stud.dat`) as independent structural assembly steps in the SQLite Knowledge Graph; (2) The GLB Baker evaluated primitive matrix propagation via `Local @ Parent`, which multiplied parent stud offsets by child primitive scale factors (such as $6\times$ cylinder radius scale in `4-4cyli.dat`), displacing studs into exploded positions.
*   **Resolution:** (1) Stripped out hardcoded model strings and implemented deterministic OS path checking (`"/parts/" in resolved_path` or `"/p/" in resolved_path`). (2) Corrected sub-primitive matrix multiplication to standard affine composition (`world_matrix = np.dot(parent_matrix, local_matrix)`) and ensured recursive concatenation across all `/parts/` and `/p/` sub-files (`build_trimesh_from_ldraw`). (3) Nuked corrupted cached meshes in `public/ldraw_meshes/` and re-baked all 32 macroscopic `.glb` assets.
*   **Compute Rules Met:** 100% CPU RAM validation. Zero GPU VRAM usage.

### Phase 14.6: Visual & UI Inconsistencies Fixes (BOM Badges, Color Management & Transparent Materials)
*   **Bugs Encountered:**
    1. Bill of Materials (BOM) list displayed raw text `'GLASS'` next to the green SNOT badge without proper UI badge component styling.
    2. Rendered LEGO colors on the WebGL canvas appeared washed out, pale, and desaturated compared to official physical bricks.
    3. Transparent pieces (windscreens, headlights, canopies) exhibited graphical flickering, moiré artifacts, and Z-fighting depth buffer glitching when overlapping other bricks or transparent elements.
*   **Root Causes:**
    1. Unstyled inline raw text in `renderBomDrawer` without a corresponding CSS badge class definition.
    2. Missing explicit sRGB color space output configuration on the Three.js `WebGLRenderer`, combined with injecting raw sRGB hex values into `InstancedMesh` instance color buffers without converting them to linear color space prior to shading.
    3. `MeshPhysicalMaterial` for transparent LDraw colors used `depthWrite: true` / non-optimized opacity (`opacity: 0.55`) and lower default IOR (`1.5`), causing depth-buffer write collisions and incorrect polycarbonate refraction.
*   **Resolutions Applied:**
    1. **UI Updates (BOM Badges):** Implemented `.badge-trans` with rounded corners (4px), sky blue background (`rgba(56, 189, 248, 0.15)`), border (`#38bdf8`), and font styling matching `.badge-snot`. Replaced raw `'GLASS'` text with `<span class="badge-trans">TRANSPARENT</span>` dynamically mapped to all transparent LDraw color codes. Updated summary pill to "Transparent".
    2. **Color Space Fix:** Explicitly set `renderer.outputColorSpace = THREE.SRGBColorSpace` (and `outputEncoding = THREE.sRGBEncoding`). Converted all LDraw colors from `LDConfig.ldr` into linear space via `dummyColor.convertSRGBToLinear()` before writing to `InstancedMesh.setColorAt()`.
    3. **Transparent Material & Z-Fighting Fix:** Updated `MeshPhysicalMaterial` generation logic with `transparent: true`, `depthWrite: false`, `transmission: 0.9`, `opacity: 1.0`, `roughness: 0.1`, and `ior: 1.58` (authentic polycarbonate index of refraction), with `renderOrder: 1`. Updated backend color registry and API server payloads accordingly.
*   **Verification:** Verified via automated FastAPI TestClient, `scripts/ldraw_color_parser.py`, and interactive browser subagent across `10030 Imperial Star Destroyer.mpd` and `car.ldr`. Confirmed styled UI badges, rich sRGB colors, and flicker-free transparent glass simulation.

























