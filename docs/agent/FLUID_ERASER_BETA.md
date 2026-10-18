# Fluid eraser beta

Implemented 2026-09-13 as the first delivery of [the proposal](ERASER_PROPOSAL.md). This is an opt-in Method A beta, not completion of the longer volumetric/soft-edge roadmap.

## Use and compare

Open View > Developer Tools > Genie3D Eraser Lab, select Method A and enable **Fluid beta**. Existing A/B/C choices remain. Turn Fluid beta off for Legacy; B/C always use their legacy implementation. Changing the engine or tool cancels an unfinished beta stroke and restores its starting mesh. Export an important edited model before reloading the application; history is in memory.

- **Keep brush size on screen** is on within the beta: the same screen diameter reaches near and distant surfaces. Turn it off for a constant world-space radius. The toolbar and lab share size state.
- The translucent sphere and projected footprint use the picked object's topology. Targeting stays on a snapshot of the surface taken at stroke start; it does not chase the cavity being generated. Misses and abrupt surface changes split the path.
- **Depth** sets initial penetration (default 65% of radius). **Hold still to deepen** is separately toggleable and off by default. Holding starts after 450 ms, moves the tool away from the camera, and stops at two additional radii. Moving more than three screen pixels restarts the hold. This is timed dwell, not tablet pressure sensing.
- Fluid quality defaults to 32 sphere segments, independently of Legacy's existing segment selector. Options are 16/24/32/48/64. This improves the sphere approximation; it does not implement soft Boolean blends at cut rims.
- One completed drag is one undo. Escape, pointer cancellation, focus loss, camera navigation and tool/engine changes restore an unfinished beta stroke. Undo/Redo and export are blocked while a stroke is pending. Keyboard Undo/Redo works outside editable controls.

## Implementation

Targeting/flow update (2026-09-15): a left press on empty canvas arms the brush and first contact starts the mesh transaction. No-hit gestures create no undo entry. Center-ray hits retain priority; on a miss, a BVH triangle search finds the closest projected surface inside 85% of the brush radius, capped at 24 CSS pixels. This can acquire subpixel remnants without a ray fan skipping them. A confirming front-side ray chooses visible geometry. Acquisition never crosses viewport/UI boundaries; the projected contact outline follows the acquired point. World-size fallback acquisition estimates pixel radius at the collider bounds center.

While a cut is finishing, up to 512 subsequent pointer events are buffered and replayed in order against the newly committed geometry, retaining one history entry per completed gesture. Buffered hold duration is not replayed. Overflow, Escape, focus loss, camera navigation and engine/tool cancellation discard pending input and restore the unfinished transaction; already committed strokes remain undoable. Each drag still locks one mesh and its starting surface: automatic multi-mesh strokes and globally smoothed magnetic tracking remain future work.

Cursor polish (2026-09-15): a subtle screen-space ring stays visible over empty viewport space as well as the model. Screen-size mode uses the same diameter as the toolbar; world-size mode uses an approximate camera-distance projection. The topology-projected outline still indicates actual surface contact. Only the canvas hides the native cursor; UI controls retain normal cursors. Capture-phase tracking keeps the ring moving during consumed stroke events, screen hit-testing excludes UI even during pointer capture, and viewport exit/focus loss clears it.

`FluidEraser.tsx` owns beta pointer capture, BVH picking copies, the projected outline, the pre-stroke geometry/material snapshot and session revision guards. The selected hit mesh is the operation target. Geometry is baked into world space for cutting and transformed back, including winding correction for reflected transforms. Picking copies rebuild after a mesh replacement, positional attribute version change or object transform change.

`FluidWorkerClient.ts`, `FluidStrokeQueue.ts`, `eraser.worker.ts` and `FluidManifoldKernel.ts` isolate WASM initialization and Boolean evaluation. A unit sphere is reused; up to six swept tools are united for one evaluated subtraction. Full mesh packets are transferred rather than shared with history. At most 512 raw samples wait in the queue; overflow or a 30-second worker request timeout fails visibly and restores the stroke. Cancellation terminates the worker; a subsequent stroke creates a new one. Finalize drains accepted input and stale results cannot replace restored geometry.

Raw sampling uses radius/8 spacing and keeps the last endpoint. Before submitting a queued chunk, the path is simplified once with a center-plus-radius error bound of 1% of the smallest brush radius in that segment. Endpoints, significant bends, radius changes and miss boundaries survive. Simplified output is not simplified again, preventing accumulated tolerance. This reduces redundant Boolean work; it is an explicit subpixel-scale approximation, not an exact replay of every input event.

Beta conversion preserves primary UV coordinates and source material runs; new cut faces use a neutral interior material. Normals are recomputed. Undo/redo snapshots retain the full BufferGeometry attributes, groups and material references. History is per selected mesh and retains the original plus latest snapshot; other snapshots are limited to 32 steps and approximately 128 MiB per mesh. The two retained snapshots can themselves exceed that target. There is no persisted project journal yet.

Viewport texture and wireframe switches now change display state without reloading the GLB. Export uses a geometry/material snapshot, restoring original texture maps and excluding the beta brush overlays. Topology-dependent smoothing adjacency is rebuilt after commit/restore. The Rust mesh bridge receives positions and indices together.

Legacy algorithms remain available. Their controller now serializes init/strokes/finalization, restores failures, reinitializes from the current mesh between strokes and uses separate renderer geometry ownership. Method A's hull call now matches the installed API's array signature and temporary WASM tools are disposed explicitly. Legacy outputs without material runs get a default draw group so switching from a beta material array does not hide the mesh. Legacy B/C do not gain new UV or material preservation guarantees.

Diagnostics now distinguish unchecked/checking/checked/empty/inconclusive states and label the measurement **Last compute**, not end-to-end latency. The positional edge checker reports invalid faces and faces collapsed at its seam tolerance; it does not certify every vertex link or self-intersection. The worker separately requires Manifold's successful solid status. The UI no longer presents zero-count initialization as a valid 2-manifold.

## Verification

- Focused tests: `node --test tests/fluid-eraser.test.mjs` from `genie3d-app/` (Node 24 used here), also available as `npm run test:eraser`.
- Synthetic kernel benchmark: `node tests/fluid-eraser.bench.mjs` / `npm run bench:eraser`.
- Browser fixture: run Vite on an unused port, then open `/tests/fluid-preview.html`. This imports the real viewport, creates a textured sphere and second mesh, and exposes worker and hold/cancel checks. It does not start the backend or access private models. The hold/cancel check uses synthetic timing events with a pointer-capture stub; native capture/drag is checked separately.
- Production frontend: `npm run build`; lint: `npm run lint`. See the task record for final outcomes.

During browser checks, a native drag carved a continuous channel in a textured 24,320-triangle sphere. One Undo restored the original texture and geometry; Redo restored the cut. Texture and wireframe toggles retained the edited triangle count. Worker smoke and stationary hold/Escape checks passed. Integration testing found and fixed the temporary material-array disappearance and stale disabled Undo button.

Measured CPU kernel workload on this host (32 segments, ten batches, six un-simplified samples per batch):

| Input triangles | Initialization | Median batch | Maximum batch | Process RSS after run |
| --- | --- | --- | --- | --- |
| 48,768 | 169.0 ms | 130.3 ms | 194.6 ms | 135.5 MiB |
| 195,840 | 424.7 ms | 383.9 ms | 430.7 ms | 267.5 MiB |

These are synthetic Node/WASM measurements, not a browser p95 or total memory guarantee. The benchmark deliberately bypasses input simplification. Browser worker batches also varied (examples after batching: 52.9, 71.2 and 118.1 ms). Dense-mesh visible updates still miss the proposal's 100 ms target; moving work off the UI thread and simplifying queued paths does not make Boolean work free. Do not call this 60 FPS sculpting or claim the original performance acceptance gates are met.

## Remaining work

The separate [Smooth brush repair plan](SMOOTH_BRUSH_PLAN.md) documents the current in-place, event-dependent averaging and proposes constrained polishing with shape regression tests. It is not implemented in this eraser change.

Measure pointer-to-preview and full stroke-to-commit latency on representative generated meshes, including a 1M-triangle case. Check packaged Tauri/WebView behavior and the user's actual mesh; this delivery built the frontend, not a new desktop executable. Add reliable stroke recording/reset/replay, durable project recovery, broader material/custom-attribute handling and deeper topology checks. Soft rims and a genuine B2 volumetric engine remain separate future work. Retain the beta flag while comparing feel and detail preservation.
