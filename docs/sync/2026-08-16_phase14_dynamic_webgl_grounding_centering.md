# BrickGenius Sync Snippet - Phase 14 Dynamic WebGL Grounding & Centering
- **Date:** 2026-08-16
- **Active Module:** UI WebGL Viewport ([index.html](file:///c:/BrickGenius/ui/static/index.html), [viewport.js](file:///c:/BrickGenius/ui/static/viewport.js))
- **Status:** Resolved the issue where vehicles (such as `car.ldr`) fell through the canvas grid plane. Implemented post-instantiation 3D bounding box computation using `THREE.Box3` across all `InstancedMesh` instances, automatically shifting the assembly by $[-\text{center}_X, -\min(Y), -\text{center}_Z]$ so tires, plates, and undercarriages rest perfectly on the $Y=0$ ground grid with centered camera tracking.
- **Compute Rules Met:** 100% client-side WebGL bounding calculation, zero backend GPU overhead, maintaining the 8GB VRAM compute ceiling.
