# BrickGenius Sync Snippet - Exact Part Boundaries Caching & Dynamic Viewport Scaling

- **Date:** 2026-08-13
- **Active Module:** [populate_part_bounds.py](file:///c:/BrickGenius/scripts/populate_part_bounds.py), [api_server.py](file:///c:/BrickGenius/ui/api_server.py), and [index.html](file:///c:/BrickGenius/ui/static/index.html)
- **Status:** Created a caching script to store exact 3D bounding box dimensions of unique parts in `LDraw_Parts`. Updated the `/api/models/{model_name}` API query to `LEFT JOIN` these bounds, returning computed size parameters. Refactored the Three.js frontend to dynamically scale Three.BoxGeometry meshes to correct proportions.
- **Compute Rules Met:** Matrix differences and database queries execute on CPU; WebGL scaling transformations run natively on GPU.
