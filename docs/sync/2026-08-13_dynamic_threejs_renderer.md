# BrickGenius Sync Snippet - Dynamic SQLite Query Endpoints & Three.js Viewport Rendering

- **Date:** 2026-08-13
- **Active Module:** [api_server.py](file:///c:/BrickGenius/ui/api_server.py) and [index.html](file:///c:/BrickGenius/ui/static/index.html)
- **Status:** Expanded FastAPI server endpoints to serve `/api/models` list and `/api/models/{model_name}` step sequences from `brickgenius_graph.db`. Updated index.html with interactive dropdown selectors, querying model matrices asynchronously and rendering meshes in real time (standard bricks in orange, SNOT in cyan).
- **Compute Rules Met:** Relational database reads run on CPU; mesh updates and viewport transformations execute natively via browser WebGL context on GPU, maintaining complete isolation from the 8GB VRAM limit.
