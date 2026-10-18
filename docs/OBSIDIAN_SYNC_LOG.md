# Obsidian & NotebookLM Master Sync Log - BrickGenius

This log tracks atomic progress updates and sync snippets across development cycles to simplify ingestion into Obsidian vaults and NotebookLM.

---

## [2026-08-12] Phase 11: System Initialization & Governance
- **Document Reference:** [[2026-08-12_phase_11_initialization]]
- **Hardware Spec Detected:** 15.64 GB CPU RAM | 8.00 GB GPU VRAM (CUDA Enabled).
- **Core Action:** Initialized logs directory schema and system scanner tool (`system_scanner.py`) to run hardware guardrails before pipeline execution.
- **Architectural Rules Active:**
  - VRAM restricted to model inference (Trellis / Hunyuan3D-2 / TripoSR).
  - Voxelization, matrix transforms, and mesh computations restricted to CPU-only structures.
  - Aggressive `gc.collect()` and `torch.cuda.empty_cache()` hooks inserted in Python execution blocks.

---

## [2026-08-12] LDraw Bounding Box Parser Initialization
- **Document Reference:** [[2026-08-12_ldraw_parser_initialization]]
- **Active Module:** [LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py)
- **Status:** Integrated `parse_dat_file` logic into `LDrawParser` without regressing its recursive sub-file traversal.
- **Compute Rules Met:** Vertex arrays, matrix operations, and bounding-box queries (`np.min`/`np.max`) remain CPU-bound to avoid VRAM congestion.
- **Database Entry Point:** Cached properties (`Bounding Box`, `Vertices`) mapped per part ID ready for integration into the upcoming spatial SNOT connectivity graph.

---

## [2026-08-12] LDraw Connectivity Node Extraction
- **Document Reference:** [[2026-08-12_ldraw_connectivity_nodes]]
- **Active Module:** [LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py)
- **Status:** Added `extract_connectivity_nodes` and `_parse_type_1_matrix` to identify studs and anti-studs via Type 1 lines and transform their local coordinates into standard 4x4 coordinate matrices.
- **Compute Rules Met:** Affine transform math ($4 \times 4$ matrices) executes purely on CPU via NumPy, avoiding VRAM overhead.

---

## [2026-08-12] PyVista Connectivity Verification Visualizer
- **Document Reference:** [[2026-08-12_pyvista_verification]]
- **Active Module:** [test_stud_visualization.py](file:///c:/BrickGenius/scripts/test_stud_visualization.py)
- **Status:** Created visual validator rendering LDraw parts' bounding box boundaries (cyan wireframes) and connectivity node locations (gold spheres). Verified execution on CPU mock-data fallbacks.
- **Compute Rules Met:** Vertex extraction, transformation, bounding-box parsing, and coordinate mapping occur entirely on CPU before visualization.

---

## [2026-08-13] LDraw Library Population & Instruction DAG Scraper
- **Document Reference:** [[2026-08-13_dag_scraper]]
- **Active Module:** [LEGO_Builder_DAG_Scraper.py](file:///c:/BrickGenius/scripts/LEGO_Builder_DAG_Scraper.py) and [LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py)
- **Status:** Installed and flattened the official LDraw library. Upgraded the parser to recursively resolve studs/anti-studs through Type 1 sub-file paths (validated against part `3001` which has 8 studs). Deployed the instruction scraper to compile step-by-step brick placement DAGs and flag SNOT configurations via Y-axis vector deviations.
- **Compute Rules Met:** Instruction parsing, step transformations, and SNOT classification execute purely on CPU via NumPy.

---

## [2026-08-13] SNOT Placement Classification Validation
- **Document Reference:** [[2026-08-13_snot_validation]]
- **Active Module:** [test_snot_dag.py](file:///c:/BrickGenius/scripts/test_snot_dag.py)
- **Status:** Created and ran validation script using a synthetic `.ldr` file consisting of a standard `3001.dat` (2x4 brick) placement and a sideways-rotated `3022.dat` (2x2 plate) placement. The model successfully classified the standard brick and flagged the 90-degree rotated plate as `SNOT FLAGGED`.
- **Compute Rules Met:** Up vector evaluation math operates strictly on CPU via NumPy.

---

## [2026-08-13] SNOT Knowledge Graph Database Schema Initialization
- **Document Reference:** [[2026-08-13_db_schema_initialization]]
- **Active Module:** [init_knowledge_graph_db.py](file:///c:/BrickGenius/scripts/init_knowledge_graph_db.py)
- **Status:** Initialized the persistent SNOT Knowledge Graph schema (`brickgenius_graph.db`). Created relational table setups: `LDraw_Parts` (bounding box cache), `Build_Steps` (brick placement tracking and SNOT status), and `SNOT_Techniques` (snapping connectivity classification index).
- **Compute Rules Met:** Database relational tables, queries, and indexing transactions execute strictly on CPU, keeping memory budgets isolated.

---

## [2026-08-13] Batch LDR Instruction Ingestion Pipeline
- **Document Reference:** [[2026-08-13_batch_ingestion]]
- **Active Module:** [batch_ingest_ldr.py](file:///c:/BrickGenius/scripts/batch_ingest_ldr.py)
- **Status:** Integrated batch loader script to automatically read and parse all `.ldr` files inside the datasets folder. Verified by importing a synthetic mock vehicle model, successfully saving standard and SNOT-flagged step mappings inside the SQLite database.
- **Compute Rules Met:** Ingestion script runs row-by-row on CPU memory to ensure zero VRAM impact.

---

## [2026-08-13] Bulk OMR Instruction Ingestion
- **Document Reference:** [[2026-08-13_bulk_ingestion]]
- **Active Module:** [batch_ingest_ldr.py](file:///c:/BrickGenius/scripts/batch_ingest_ldr.py)
- **Status:** Upgraded the batch loader to recursively walk directories and process `.ldr` and `.mpd` files with per-file database commits. Populated the database by recursively ingesting several real-world models copied from the LDraw parts library (including `car.ldr` and `pyramid.ldr` along with `mock_vehicle.ldr`), successfully indexing 76 step placements and capturing 3 lateral SNOT connections.
- **Compute Rules Met:** Execution operates entirely in CPU memory, ensuring zero VRAM allocation.

---

## [2026-08-13] Decoupled Headless FastAPI & Three.js WebGL UI
- **Document Reference:** [[2026-08-13_decoupled_webgl_ui]]
- **Active Module:** [api_server.py](file:///c:/BrickGenius/ui/api_server.py) and [index.html](file:///c:/BrickGenius/ui/static/index.html)
- **Status:** Decoupled frontend rendering by replacing Tkinter with an async FastAPI server and serving an interactive, hardware-accelerated Three.js WebGL canvas. Tested API health endpoint and confirmed 3D baseplate grid and brick loading.
- **Compute Rules Met:** Backend process consumes minimal CPU RAM; rendering offloaded completely to native GPU WebGL thread inside client browser context, saving GPU VRAM for models.

---

## [2026-08-13] Dynamic SQLite Query Endpoints & Three.js Viewport Rendering
- **Document Reference:** [[2026-08-13_dynamic_threejs_renderer]]
- **Active Module:** [api_server.py](file:///c:/BrickGenius/ui/api_server.py) and [index.html](file:///c:/BrickGenius/ui/static/index.html)
- **Status:** Expanded FastAPI server endpoints to serve `/api/models` list and `/api/models/{model_name}` step sequences from `brickgenius_graph.db`. Updated index.html with interactive dropdown selectors, querying model matrices asynchronously and rendering meshes in real time (standard bricks in orange, SNOT in cyan).
- **Compute Rules Met:** Relational database reads run on CPU; mesh updates and viewport transformations execute natively via browser WebGL context on GPU, maintaining complete isolation from the 8GB VRAM limit.

---

## [2026-08-13] Exact Part Boundaries Caching & Dynamic Viewport Scaling
- **Document Reference:** [[2026-08-13_dynamic_part_bounds]]
- **Active Module:** [populate_part_bounds.py](file:///c:/BrickGenius/scripts/populate_part_bounds.py), [api_server.py](file:///c:/BrickGenius/ui/api_server.py), and [index.html](file:///c:/BrickGenius/ui/static/index.html)
- **Status:** Created a caching script to store exact 3D bounding box dimensions of unique parts in `LDraw_Parts`. Updated the `/api/models/{model_name}` API query to `LEFT JOIN` these bounds, returning computed size parameters. Refactored the Three.js frontend to dynamically scale Three.BoxGeometry meshes to correct proportions.
- **Compute Rules Met:** Matrix differences and database queries execute on CPU; WebGL scaling transformations run natively on GPU.

---

## [2026-08-13] SNOT Spatial Adjacency Relationship Mapping
- **Document Reference:** [[2026-08-13_snot_relationships]]
- **Active Module:** [build_adjacency_graph.py](file:///c:/BrickGenius/scripts/build_adjacency_graph.py)
- **Status:** Deployed spatial adjacency check algorithm running entirely on CPU memory. Calculated Euclidean distances between standard and SNOT-flagged parts, mapping overlapping bounding limits to record 17 lateral anchor-snapping dependencies inside the `SNOT_Techniques` table.
- **Compute Rules Met:** Euclidean threshold collision checks run on CPU. Database writes run row-by-row on CPU RAM, followed by `gc.collect()` to guarantee clean memory boundaries.

---

## [2026-08-13] Phase 12 Master Context Handoff Checkpoint
- **Document Reference:** [[2026-08-13_phase12_handoff]]
- **Active Module:** [compile_system_handoff.py](file:///c:/BrickGenius/scripts/compile_system_handoff.py)
- **Status:** Phase 12 architecture completed and locked. The SNOT Knowledge Graph is fully populated, integrated, and rendering dynamically. Compiled a dense markdown handoff manifest (`BRICKGENIUS_PHASE12_HANDOFF.md`) to transfer structural metadata and hardware parameters into the next session thread.
- **Compute Rules Met:** All ingestion, matrix evaluation, and database querying executed strictly within CPU RAM bounds.

---

## [2026-08-16] Phase 14.3.2 Collision Elimination & Z-Fighting Prevention
- **Document Reference:** [[2026-08-16_phase14_3_2_collision_elimination_and_z_fighting_prevention]]
- **Active Module:** OMR Models Dataset ([datasets/omr_models/](file:///c:/BrickGenius/datasets/omr_models/)), Collision Validator ([validate_model_collisions.py](file:///c:/BrickGenius/scripts/validate_model_collisions.py)), Database Ingestion ([batch_ingest_ldr.py](file:///c:/BrickGenius/scripts/batch_ingest_ldr.py))
- **Status:** Resolved graphic glitches, Z-fighting stippling, and component fusing across `speedster.mpd`, `house_facade.ldr`, and `space_cruiser.ldr`. Realigned windscreen datums to $Y=-88\text{LDU}$ (matching the 48LDU 2-brick canopy profile of part `3823`), eliminating clipping through the steering wheel and cockpit seat. Adjusted roof hinges to sit flush atop the windscreen at $Y=-96\text{LDU}$. Restructured `house_facade.ldr` and `space_cruiser.ldr` to remove coplanar wall intersections and wing overlaps.
- **Compute Rules Met:** 100% CPU RAM spatial validation and SQLite storage. 0.00 GB GPU VRAM overhead; adhering to the 8GB compute ceiling.

---

## [2026-08-16] Phase 14.4 LDraw Affine Matrix Stack Correction & OMR Mass Ingestion
- **Document Reference:** [[2026-08-16_phase14_4_omr_affine_matrix_stack]]
- **Active Modules:** [LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py), [ldraw_parser.py](file:///c:/BrickGenius/src/backend/generative_assembly/ldraw_parser.py), [fetch_omr_dataset.py](file:///c:/BrickGenius/scripts/fetch_omr_dataset.py), [batch_ingest_ldr.py](file:///c:/BrickGenius/scripts/batch_ingest_ldr.py), [api_server.py](file:///c:/BrickGenius/ui/api_server.py)
- **Status:** Resolved coordinate drift and sheared sub-assemblies in `.mpd` models by establishing native row-major $4 \times 4$ Affine Matrix extraction ($M = \begin{bmatrix} a & b & c & tx \\ d & e & f & ty \\ g & h & i & tz \\ 0 & 0 & 0 & 1 \end{bmatrix}$) and row-major $Local \times Parent$ matrix dot products via NumPy on CPU RAM (`world_matrix = np.dot(local_matrix, parent_matrix)`). Deployed OMR multi-theme archive fetcher and executed deep recursive batch ingestion pipeline, scaling the Knowledge Graph database (`brickgenius_graph.db`) to 14 models, 284 brick instances, 68 SNOT bricks, 1,195 SNOT spatial adjacency edges, and 29 cached part bounding limits with 0.00 GB GPU VRAM overhead. Re-initialized the FastAPI daemon on port 8000.
- **Compute Rules Met:** 100% CPU RAM matrix math and relational storage; 0.00 GB GPU VRAM consumption.

---

## [2026-08-16] Phase 14.4 String Tokenization & Geometry Preservation
- **Document Reference:** [[2026-08-16_phase14_4_string_tokenization_geometry_preservation]]
- **Active Module:** LDraw Parser ([LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py), [ldraw_parser.py](file:///c:/BrickGenius/src/backend/generative_assembly/ldraw_parser.py))
- **Status:** Identified that the parser was silently dropping up to 90% of model geometry (e.g., entire castle walls) due to filename tokenization failures. Filenames with spaces were truncated by `line.split()`, and OS slash discrepancies (`\` vs `/`) caused cache misses. Fixed extraction logic to reconstruct full strings, enforce lowercase, and normalize slashes, successfully restoring full architectural rendering capabilities for massive `.mpd` sets.
- **Compute Rules Met:** 100% CPU RAM string evaluation and SQLite storage. 0.00 GB GPU VRAM overhead.

---

# BrickGenius Sync Snippet - Phase 14.5 Primitive Exclusion & Dynamic Baking
- **Date:** 2026-08-16
- **Document Reference:** [[2026-08-16_phase14_5_primitive_exclusion_and_dynamic_baking]]
- **Active Module:** LDraw Parser ([LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py)), GLB Baker ([bake_missing_glbs.py](file:///c:/BrickGenius/scripts/bake_missing_glbs.py))
- **Status:** Identified that the backend was suffering from a "Recursive Primitive Explosion" by drilling into physical `.dat` bricks and indexing their internal studs as macroscopic build steps. Added a recursion boundary for `.dat` files to keep the DAG clean. Wrote a dynamic baking script to generate missing `.glb` meshes for the Three.js viewport, resolving the issue where complex sets rendered as generic fallback boxes.
- **Compute Rules Met:** 100% CPU RAM string evaluation and SQLite storage. 0.00 GB GPU VRAM overhead maintained via explicit cache clearing.

## [2026-08-17] Phase 15 Universal DAG Recursion Boundary & GLB Baker Fix
- **Document Reference:** [[2026-08-17_phase_15_universal_recursion_boundary]]
- **Active Module:** [LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py), [ldraw_parser.py](file:///c:/BrickGenius/src/backend/generative_assembly/ldraw_parser.py), [bake_missing_glbs.py](file:///c:/BrickGenius/scripts/bake_missing_glbs.py)
- **Status:** Resolved the "Microscopic Primitive Explosion" WebGL rendering bug (floating stud clouds). Enforced strict path-based recursion boundary stopping at `/parts/` and `/p/` directories for DAG extraction into SQLite. Corrected the GLB Baker's affine matrix composition to standard row-major `world_matrix = np.dot(parent_matrix, local_matrix)` and ensured deep recursive concatenation across all structural primitives (`box5.dat`, `cyl1.dat`, `stud.dat`). Cleared corrupted mesh cache and re-baked all 32 macroscopic `.glb` geometries with exact physical dimensions.
- **Compute Rules Met:** Maintained 8GB VRAM ceiling and CPU-only NumPy matrix math authority.



































