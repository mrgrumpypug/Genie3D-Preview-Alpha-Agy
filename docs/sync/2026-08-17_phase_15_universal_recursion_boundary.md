# Obsidian & NotebookLM Master Sync Log - BrickGenius

## [2026-08-17] Phase 15 Universal DAG Recursion Boundary & GLB Baker Fix
- **Document Reference:** [[2026-08-17_phase_15_universal_recursion_boundary]]
- **Active Module:** [LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py), [ldraw_parser.py](file:///c:/BrickGenius/src/backend/generative_assembly/ldraw_parser.py), [bake_missing_glbs.py](file:///c:/BrickGenius/scripts/bake_missing_glbs.py)
- **Status:** Resolved the "Microscopic Primitive Explosion" WebGL rendering bug (floating stud clouds). Enforced strict path-based recursion boundary stopping at `/parts/` and `/p/` directories for DAG extraction into SQLite. Corrected the GLB Baker's affine matrix composition to standard row-major `world_matrix = np.dot(parent_matrix, local_matrix)` and ensured deep recursive concatenation across all structural primitives (`box5.dat`, `cyl1.dat`, `stud.dat`). Cleared corrupted mesh cache and re-baked all 32 macroscopic `.glb` geometries with exact physical dimensions.
- **Compute Rules Met:** Maintained 8GB VRAM ceiling and CPU-only NumPy matrix math authority.
