# BrickGenius Sync Snippet - SNOT Spatial Adjacency Relationship Mapping

- **Date:** 2026-08-13
- **Active Module:** [build_adjacency_graph.py](file:///c:/BrickGenius/scripts/build_adjacency_graph.py)
- **Status:** Deployed spatial adjacency check algorithm running entirely on CPU memory. Calculated Euclidean distances between standard and SNOT-flagged parts, mapping overlapping bounding limits to record 17 lateral anchor-snapping dependencies inside the `SNOT_Techniques` table.
- **Compute Rules Met:** Euclidean threshold collision checks run on CPU. Database writes run row-by-row on CPU RAM, followed by `gc.collect()` to guarantee clean memory boundaries.
