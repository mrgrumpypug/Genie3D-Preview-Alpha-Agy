# BrickGenius Sync Snippet - Phase 14.5 Primitive Exclusion & Dynamic Baking
- **Date:** 2026-08-16
- **Active Module:** LDraw Parser ([LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py)), GLB Baker ([bake_missing_glbs.py](file:///c:/BrickGenius/scripts/bake_missing_glbs.py))
- **Status:** Identified that the backend was suffering from a "Recursive Primitive Explosion" by drilling into physical `.dat` bricks and indexing their internal studs as macroscopic build steps. Added a recursion boundary for `.dat` files to keep the DAG clean. Wrote a dynamic baking script to generate missing `.glb` meshes for the Three.js viewport, resolving the issue where complex sets rendered as generic fallback boxes.
- **Compute Rules Met:** 100% CPU RAM string evaluation and SQLite storage. 0.00 GB GPU VRAM overhead maintained via explicit cache clearing.
