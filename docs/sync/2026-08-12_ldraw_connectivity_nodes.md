# BrickGenius Sync Snippet - LDraw Connectivity Node Extraction

- **Date:** 2026-08-12
- **Active Module:** [LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py)
- **Status:** Added `extract_connectivity_nodes` and `_parse_type_1_matrix` to identify studs and anti-studs via Type 1 lines and transform their local coordinates into standard 4x4 coordinate matrices.
- **Compute Rules Met:** Affine transform math ($4 \times 4$ matrices) executes purely on CPU via NumPy, avoiding VRAM overhead.
