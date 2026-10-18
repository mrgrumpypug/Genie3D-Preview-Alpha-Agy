# BrickGenius Sync Snippet - Phase 14 Frontend Payload Integration
- **Date:** 2026-08-15
- **Active Module:** UI WebGL Viewport (`viewport.js`, `index.html`)
- **Status:** Fixed the blank canvas error caused by the shift to JSON matrix payloads. The frontend now correctly maps column-major arrays to Three.js matrices using `Matrix4.fromArray()` and manages the asynchronous loading of base brick geometries before `InstancedMesh` population with mandatory buffer update flags.
- **Compute Rules Met:** Zero VRAM overhead on the backend. The GPU workload is entirely isolated within the browser's WebGL context, preserving the 8GB hardware limit for generative tasks.
