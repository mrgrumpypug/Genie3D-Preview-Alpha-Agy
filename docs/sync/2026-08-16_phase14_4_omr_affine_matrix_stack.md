# Obsidian / NotebookLM Sync: LDraw Affine Matrix Stack Correction & OMR Mass Ingestion

- **Timestamp:** 2026-08-16
- **Phase:** Phase 14.4
- **Active Modules:** 
  - [`scripts/LDraw_Parser_and_Connectivity_Logic.py`](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py)
  - [`src/backend/generative_assembly/ldraw_parser.py`](file:///c:/BrickGenius/src/backend/generative_assembly/ldraw_parser.py)
  - [`scripts/fetch_omr_dataset.py`](file:///c:/BrickGenius/scripts/fetch_omr_dataset.py)
  - [`scripts/batch_ingest_ldr.py`](file:///c:/BrickGenius/scripts/batch_ingest_ldr.py)

---

## 1. Problem Statement & Root Cause
Deep hierarchical Multi-Part Documents (`.mpd`), such as `6608_tractor.mpd` and `classic_starfighter.mpd`, suffered from translational drift and sheared sub-assemblies (wings, roofs, and cabins floating into space). This was caused by ad-hoc matrix transformations, early axis flips, and incorrect matrix multiplication order ($Local \times Parent$ instead of $Parent \times Local$) during recursive depth traversal. Additionally, the Knowledge Graph was limited in scale due to a placeholder fetcher.

---

## 2. Mathematical & Architectural Decisions

### 2.1 Native 4x4 Affine Matrix Stack
The Type 1 line parameters (`1 <color> x y z a b c d e f g h i <file>`) are extracted into standard row-major $4 \times 4$ Affine Matrices:
$$
M_{\text{local}} = \begin{bmatrix}
a & b & c & tx \\
d & e & f & ty \\
g & h & i & tz \\
0 & 0 & 0 & 1
\end{bmatrix}
$$

### 2.2 Strict Row-Major $Local \times Parent$ Multiplication
During recursive traversal of in-memory virtual MPD sub-files (`0 FILE`), world matrices in row-major memory format are computed strictly as:
$$
M_{\text{world}} = M_{\text{local}} \cdot M_{\text{parent}}
$$
This prevents parent translation offsets from drifting along local child rotational axes during deep recursive traversal. All operations run in native LDraw coordinates on CPU RAM via `np.dot`.

### 2.3 Terminal WebGL Similarity Transformation
Coordinate inversions and metric conversions are strictly isolated to the final instance buffer serialization:
- Rotation: $R_{\text{webgl}} = M_{\text{flip}} R_{\text{ldr}} M_{\text{flip}}$ where $M_{\text{flip}} = \text{diag}(1, -1, -1)$.
- Translation: $\vec{T}_{\text{webgl}} = 0.004 \times [tx, -ty, -tz]$.
- WebGL instance matrix is transposed to Column-Major order (`.T.flatten().tolist()`).

---

## 3. Dataset Mass Fetching & Ingestion Results
- Implemented `force_feed_omr_archive()` in `scripts/fetch_omr_dataset.py` to retrieve and decompress the official LDraw library archives into `datasets/omr_models`.
- Enhanced `scripts/batch_ingest_ldr.py` with deep recursive `os.walk` discovery and memory reclamation (`gc.collect()`, `torch.cuda.empty_cache()`).
- Restarted `uvicorn ui.api_server:app --reload` on port 8000.

### Knowledge Graph Stats (`brickgenius_graph.db`):
- **Models Ingested:** 14 (`6075_yellow_castle.mpd`, `6601_ice_cream_cart.mpd`, `6608_tractor.mpd`, `6824_space_dart.mpd`, `6929_starfleet_voyager.mpd`, `885_space_buggy.mpd`, `8860_car_chassis.mpd`, `classic_starfighter.mpd`, `house_facade.ldr`, `space_cruiser.ldr`, `speedster.mpd`, `car.ldr`, `pyramid.ldr`, `mock_vehicle.ldr`)
- **Total Brick Instances:** 284
- **Total SNOT Bricks Identified:** 68
- **SNOT Spatial Edges Mapped:** 1,195
- **Cached Part Bounds:** 29
- **GPU VRAM Consumption:** 0.00 GB (100% CPU-bound RAM preservation)

