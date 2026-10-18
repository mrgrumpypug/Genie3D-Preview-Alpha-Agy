# Fluid watertight eraser — implementation proposal

2026-09-13. Status: proposed, not implemented. Evidence: frontend source inspection and public primary references; no runtime profiling or hands-on Womp session. The supplied blueprint is reference material, not authorization to execute its embedded installation and implementation prompts.

Update: the [first Fluid beta](FLUID_ERASER_BETA.md) now implements part of this roadmap. The original audit below describes the pre-implementation baseline; consult the beta record for current behavior, measured limitations and unfinished work.

## Recommendation

Build a shared, predictable brush interaction layer, initially backed by the existing Manifold engine in a worker. Keep every A/B/C engine choice and add an independent Legacy / Fluid beta toggle. Then develop a genuine volumetric engine as a separate experiment for soft, clay-like subtraction. Promote changes only after visual comparison on the same input and strokes.

[Womp](https://womp.com/) describes SDF/CSG blending and carving and freehand strokes that become solids. This supports the desired interaction direction; it does not establish Womp's private implementation or performance on our generated meshes. Borrow immediate feedback, clear brush placement and simple controls. Do not assume that converting an imported textured triangle mesh to a volume is lossless.

## What the current source establishes

| Finding | Evidence and consequence |
| --- | --- |
| A already uses swept cuts | `ManifoldCSGEngine.applyStroke` creates a hull between endpoint spheres. Adding capsules alone is not the missing solution. Low sphere segments can still produce faceted cuts; smooth normals do not change silhouette geometry. |
| Geometry work runs on the UI thread | A calls WASM difference, converts the full result and recomputes normals in the pointer processing path. An async declaration does not move this synchronous work to a worker. Likely source of stalls; magnitude is unmeasured. |
| Stroke lifecycle has no shared ordering barrier | Controller initialization is fire-and-forget; viewport does not await down/move; engine switch disposes immediately; pointer-up does not explicitly drain pending work. These are lifecycle risks, especially once workers are added, not a claim that every synchronous difference currently races. |
| Picking can change depth unexpectedly | Viewport raycasts the changing geometry, falls back to an intersection even when no front candidate passes, and forwards points to one controller. A connects accepted points without a surface discontinuity guard. Risk: connecting across gaps or jumping to a newly exposed surface. |
| Cursor is approximate | Viewport draws a CSS circle using camera distance rather than actual hit depth. It does not preview the sphere's intersection with the surface. |
| Erase has no strength parameter | EraserStrokeParams has radius, points and normal; displayed brushStrength affects clay/smooth only. All three eraser engines ignore normal. |
| B is not a signed distance representation of the solid | `rasterizeMeshToSDF` marks neighborhoods around vertices negative. It does not compute triangle distances or classify the enclosed interior. Extraction places vertices at cell centers and traverses the full grid each update. Raising grid resolution cannot correct this representation. |
| C is an experimental approximation | All-outside vertex triangles are kept even if a sphere intersects their interior. Caps use one center for all collected segments, without separate ordered boundary loops; shared cut vertices are duplicated. No robust general watertight guarantee follows. |
| Diagnostics overstate certainty | Store starts with isManifold=true and zero counts. Indexed meshes are checked on load, but initial/stale state is not explicit. Validator counts undirected edges after position quantization, skips collapsed triangles and does not test vertex links, winding or self-intersections. |
| Undo and tool transitions need work | History stores positions/indices only, losing UVs on restore. Adjacency is built at load and not rebuilt after topology changes. Clay/smooth changes do not explicitly invalidate the cached Manifold solid. |
| Mesh ownership is ambiguous | Load traversal repeatedly replaces meshRef/controller; the last mesh wins while picking sees the scene. All engines scale radius using world-scale X only. Multi-mesh and nonuniform transforms need explicit handling. |

Source entry points: [viewport](../../genie3d-app/src/components/Viewport3D.tsx), [controller](../../genie3d-app/src/features/sculpting/core/EraserController.ts), [engines](../../genie3d-app/src/features/sculpting/engines/ManifoldCSGEngine.ts), [validator](../../genie3d-app/src/features/sculpting/utils/WatertightValidator.ts), [conversion](../../genie3d-app/src/features/sculpting/utils/ManifoldUtils.ts), [store](../../genie3d-app/src/store/useDevStore.ts).

The blueprint's strategy interface is useful and already largely present. Its assertion that a continuous field automatically produces a closed 2-manifold is too strong: extraction boundaries, singularities and ambiguous configurations still require handling and validation. Its sample volumetric initialization is insufficient. [Manifold documentation](https://manifoldcad.org/docs/html/) supports robust solid booleans and vertex properties; our conversion, input validity and material handling still need verification.

## Proposed user experience

- Select **3D Eraser**. Show a subtle translucent sphere and a crisp surface contact outline, positioned using the same transform and radius as the operation. Fade on a miss; do not suggest an editable surface where none exists. Keep overlays out of export and picking.
- Primary controls: **Size** and **Depth**. Depth controls how far the ball enters the surface, not an unexplained strength percentage. With outward world normal n and requested penetration d, center = hit + n * (radius - d). Start beta at d = radius to match the current centered ball; test a shallower preset. No depth changes based on pointer speed.
- Default to the selected object's visible surface. Hold the initial contact reference during a stroke so it does not chase the cavity it just creates. Use a stroke-start surface snapshot for targeting, subdivide curved paths, and break a path on a true miss or object/surface discontinuity. Reacquire on the next valid contact without connecting across the gap. Keep free volume/depth-lock experiments in the lab.
- One drag is one undo. Escape cancels that drag. Pointer cancellation, focus loss and tool change follow explicit commit/cancel rules. Orbit remains on right drag; camera movement ends the active sculpt stroke before changing its reference.
- Later add **Soft edge** only when a genuine implementation exists. Smooth cursor movement, round cut geometry, and rounded cut rims are separate requirements. Increasing sphere segments improves the ball approximation but does not create a soft blend at the rim.
- Preserve textures on untouched regions. Give newly exposed interior surfaces a deliberate neutral material initially; do not promise plausible hidden texture from the existing UV checkbox.

## Implementation slices

### 1. Safe, comparable beta foundation

Keep existing engines and settings. Add interactionMode = legacy | fluid-beta independently of activeMethod; leave legacy selected initially. Capture baseline geometry and versioned stroke records locally for a Reset and Replay comparison. Switching engines should replay from the same baseline, not compare A against an object already altered by B. Store engine parameters with the stroke; no automatic engine fallback.

Introduce mesh revisions and a session state machine: initializing, ready, stroking, draining, validating, error. Serialize engine work; freeze settings per stroke, drain before finalize and queue engine changes for a stroke boundary. Reject stale results using session and mesh revision IDs. Invalid operations restore the pre-stroke state without adding a successful undo entry. Represent empty output explicitly; no false VALID badge and no automatic rejection of intentionally erasing a whole object.

Create full geometry history covering attributes, indices, groups and material references with ownership/disposal rules and a memory budget. Restore textures on undo/redo. Rebuild topology-dependent caches after commits/restores and reinitialize the eraser after other tools modify the mesh. Route operations to the actual selected mesh; use full transforms for normals and spherical tools, with an explicit policy for nonuniform scale.

Change diagnostics to Not checked / Checking / Passed checks / Failed / Empty, tied to mesh revision. Separate boundary edges, non-manifold edges/vertices, orientation and degenerate faces; report self-intersection checks separately when implemented. Preserve known seam topology rather than relying on an arbitrary positional weld to certify solids. Never call an edge-only result a complete 2-manifold certification.

### 2. First perceptible improvement: Fluid beta + A

Add a stroke sampler and brush preview; use pointer capture and coalesced input where supported. Resample by distance with curvature-aware subdivision (initial tuning candidate: at most radius / 8), retain the final endpoint, and do not let event frequency dictate the cut. Batch a bounded run of swept tools instead of requiring a mesh rebuild for each input event.

Move Manifold ownership, booleans and geometry conversion into a dedicated worker with transferable array buffers. Separate immutable input snapshots from transferred output so history buffers are not detached. Bound queues and memory; preserve the spatial path while coalescing redundant points. Keep cursor rendering independent, publish mesh results at a capped cadence, and show pending work if the mesh lags. A worker keeps input responsive but does not guarantee fast geometry updates.

Use one authoritative stroke volume for preview and finalization. Start with exact incremental worker results plus immediate tool preview; approximate cut previews can be a later toggle with a measured error bound. Adaptive sphere tessellation should use an error tolerance and be frozen for a stroke, retaining the manual segment override in the lab. Benchmark before increasing default quality.

Candidate files: update controller/types, viewport, Manifold engine, conversion, store and diagnostics; add `core/StrokeSampler.ts`, `core/SculptSession.ts`, `workers/eraser.worker.ts`, `core/WorkerEraserClient.ts`, `components/BrushPreview.tsx`, and geometry history support. These names are proposed, not existing files or mandatory architecture.

### 3. True volumetric sculpting experiment

Preserve B as the legacy experiment and add a separately identifiable B2. Initialize distances from triangles with acceleration and a defined inside/outside classification. Invalid/open input requires an explicit repair experiment with visual comparison, not silent remeshing. Use padded domains, a tested extraction algorithm and topology checks; then optimize with dirty regions/chunks and consistent shared borders. Do not begin with a whole-object dense grid rebuild per pointer event.

Choose voxel spacing from the smallest requested feature and memory budget; measure detail lost on conversion before the first cut. Add swept subtraction and an explicitly bounded soft blend. Keep remeshing effects outside the brush measurable, preserve the source for rollback, and define surface/material projection plus an interior material. Soft blending may alter nearby thin features, so it stays opt-in until tested. B2 may eventually win on feel; that is a hypothesis, not a predetermined replacement for A. C remains selectable for diagnostics.

## Acceptance gates

Use deterministic public/synthetic fixtures: sphere, thin shell, sharp box, disconnected parts, UV-seamed textured mesh, open mesh and nonuniformly transformed multi-mesh scene. Add representative generated meshes only locally with user data kept out of shared packets.

1. Replay identical paths at slow/fast input rates: comparable removed volume and silhouette, no gaps or long bridges. Curved strokes and miss/re-entry must behave deliberately.
2. Delayed initialization, worker errors, rapid method switches, pointer-up/cancel, undo during pending work and export during a stroke must not install stale geometry. Export waits for a committed revision or explicitly exports the last committed revision.
3. Undo/redo restores geometry and UV/material appearance; erase -> smooth -> erase uses current geometry and rebuilt caches. Invalid candidate geometry rolls back; total erasure has a tested empty-state behavior.
4. Separate topology verification from visual polish. Check supported closed inputs, winding, degenerate faces, vertex links and self-intersections as distinct tests; reimport GLB/STL exports and inspect geometry. New interior material and UV seams need visual QA.
5. Proposed performance targets on this user's machine: p95 pointer-to-preview below 33 ms, p95 visible cut update below 100 ms, common-stroke release-to-commit below 250 ms. Measure at 50k, 200k and 1M triangles and record hardware, cold init, steady-state, queue delay and peak memory. These are targets, not measured promises; promote only the supported workload range.
6. User comparison: size/depth is understandable without explanation, narrow cleanup is controllable, fast drags do not surprise, and switching back reproduces the baseline experience. Human preference is a promotion gate alongside technical correctness.

## Immediate next task

Implement slice 1, then slice 2 as **Fluid beta + Method A**. Deliver an end-to-end visual comparison before starting B2. Read operations before launches, inspect current source and narrower instructions again, preserve a recoverable source baseline before edits, and run appropriate build/behavior tests. This proposal changes documentation only.
