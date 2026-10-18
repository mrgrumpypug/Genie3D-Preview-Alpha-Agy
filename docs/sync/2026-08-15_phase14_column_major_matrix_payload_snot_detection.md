# BrickGenius Sync Snippet - Phase 14 Column-Major Matrix Payload & SNOT Detection

* **Date:** 2026-08-15
* **Active Module:** Backend Spatial Parser ([ldraw_parser.py](file:///c:/BrickGenius/src/backend/generative_assembly/ldraw_parser.py)), API Server ([api_server.py](file:///c:/BrickGenius/ui/api_server.py))
* **Status:** Resolved matrix shearing, skewing, and basis vector distortion by explicitly transposing NumPy row-major arrays to column-major order (`.T.flatten().tolist()`) prior to JSON serialization. Added heuristic SNOT detection and tagging during hierarchical model traversal.
* **Compute Rules Met:** All matrix propagation, coordinate conversion, transposition, and SNOT classification remain strictly localized to CPU RAM. The 8GB VRAM cap is completely preserved.
