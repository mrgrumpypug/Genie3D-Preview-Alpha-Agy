# Surface finish: generation toggle, editable controls and upstream reuse

Historical v1 plan, updated 2026-11-06. Owner: Codex. **Architectural direction superseded by the [November7 feature reconstruction and surface wireframe plan](SURFACE_VECTOR_REBUILD_PLAN.md)** after both real-object fits failed and the user clarified the representation. An experimental v1 implementation exists: see [actual behavior/evidence/limitations](SURFACE_FINISH.md) and [implementation task](tasks/2026-11-06-surface-implementation.md). The [research task](tasks/2026-11-06-surface-reuse-plan.md) and source audit below remain historical evidence, not proof of real-object quality. V2 is proposed, not implemented.

## Product contract

The primary entry point is **Surface finish**, a switch in **3D Generation Settings**, beside the existing finishing options. Description: **Rebuild clean surfaces with editable controls.** Use the same option and value in single-image, Fusion and batch generation. Do not require a separate tool launch to finish newly generated geometry.

When enabled, the pipeline is:

`Generate / assemble geometry -> preserve original -> reconstruct editable surfaces -> validate -> generate requested materials -> finished model`

- Default off, following the existing Remember my 3D options behavior. A small disclosure exposes Finish strength and Detail preservation; conservative defaults, no additional wizard before generation.
- Result opens in the existing viewport. **Edit surface** enables shaded geometry with sparse editable controls. Selecting a recognized feature exposes relevant dimensions; a full triangle wireframe remains an inspection option.
- Keep both original and reconstructed model versions. Valid complete reconstruction can become the generation result automatically. A rejected or partial proposal retains the original as the result and exposes its report/proposal for inspection; base generation success does not conceal finishing failure.
- Secondary action **Rebuild surface** supports existing/imported models and later adjustment of strength/protected regions. This uses the same engine and document, not a second implementation.
- New settings `surface_finish` and versioned `surface_finish_options` are separate from legacy `cadfit`. Do not reinterpret old saved flags. Enabling either finishing engine disables the other in the UI; backend rejects requests enabling both rather than running them in sequence.
- Runtime readiness gates availability with a concrete reason. Do not add an apparently functional switch that only changes shading, remeshes without fitting, or silently passes the original through.

Confirmed user choices: manufactured **and** organic shapes; adjustable correction with preview; shape-editing essentials plus recognized geometric precision; editable `.genie3d` first and existing mesh exports. Sketch/extrusion authoring, general booleans, arbitrary editable fillets, STEP interchange and animation-ready quad export are outside v1.

## Source audit: what can actually be reused

Primary GitHub files were read through the GitHub connector, including implementation, not just search snippets. Commit identifiers below are the revisions returned by source search and used for targeted reads. No dependency was downloaded, compiled, executed or added to Genie in this pass.

### ArtCraft / CADCraft — precision interaction and bounded constraints

Repository: [storytold/cadcraft](https://github.com/storytold/cadcraft). Inspected source revision `a655cee0c1399ca1629675605074897e2cb6850e`.

- [snap.rs](https://github.com/storytold/cadcraft/blob/a655cee0c1399ca1629675605074897e2cb6850e/crates/engine/src/snap.rs): endpoint/midpoint/center/intersection/perpendicular/tangent/nearest snap modes, deferred curve snaps and hit metadata. The inspected coordinate and drawing types are 2D; reuse within explicit working planes, with Genie-owned world/screen transforms and 3D picking.
- [constraints/lib.rs](https://github.com/storytold/cadcraft/blob/a655cee0c1399ca1629675605074897e2cb6850e/crates/constraints/src/lib.rs): constrained entities become residual equations; solve connected components, preserve user-edited geometry, report conflicts/redundancy, avoid writing failed solutions. Adapt the transactional behavior and bounded local constraints, not the entire drawing database.
- [constraints/lm.rs](https://github.com/storytold/cadcraft/blob/a655cee0c1399ca1629675605074897e2cb6850e/crates/constraints/src/lm.rs): weighted minimum-movement damped Gauss-Newton, finite-difference Jacobian, dense linear solve, `MAX_ROWS=800`. Suitable for a bounded local precision-tool experiment; not a sparse global million-triangle surface optimizer.
- [geom/lib.rs](https://github.com/storytold/cadcraft/blob/a655cee0c1399ca1629675605074897e2cb6850e/crates/geom/src/lib.rs): curve primitives, intersections, spline fitting exports and tolerance-controlled arc tessellation. Selectively adapt useful curve/working-plane helpers with their tests.
- Current [workspace manifest](https://github.com/storytold/cadcraft/blob/main/Cargo.toml) declares MIT OR Apache-2.0, Rust1.95/edition2024, an egui application and many suite/fork dependencies. Genie's current Tauri manifest declares Rust1.77.2; wholesale workspace import would widen toolchain/dependency scope. Extract a small attributed compatibility module instead of bringing in their app renderer, PDF/DWG stack or UI framework.

The roadmap is visibly stale relative to inspected snapping/solver code. Do not repeat its completion percentages or AI-hour estimates as engineering evidence. Inspected modules establish reusable precision logic, not automatic 3D reconstruction or a ready-made Genie editor.

### Truck — reusable Rust NURBS/control geometry

Repository: [ricosjp/truck](https://github.com/ricosjp/truck), inspected revision `55548a27de0af3e87cceeb677b809aa110a87028`.

- [NURBS surface implementation](https://github.com/ricosjp/truck/blob/55548a27de0af3e87cceeb677b809aa110a87028/truck-geometry/src/nurbs/nurbssurface.rs) exposes knot vectors, surface degrees, mutable control points, control-net rows/columns and transformations. This directly matches editable surface controls.
- [truck-geometry manifest](https://github.com/ricosjp/truck/blob/55548a27de0af3e87cceeb677b809aa110a87028/truck-geometry/Cargo.toml) identifies a separately consumable Apache-2.0 geometry crate with geometry-trait/base dependencies. The workspace also includes topology, tessellation, modeling, STEP and JS crates.
- Select `truck-geometry`/required base traits for the native/WASM surface-evaluation adapter. Avoid adopting its entire renderer or Boolean engine. Evaluate the same knots, weights and control positions in native/WASM builds; compare against the fitting reference before relying on it.
- Truck represents/evaluates geometry; the inspected code does not infer patch layouts or reconstruct a noisy arbitrary mesh into a joined surface document.

### Instant Meshes — deterministic candidate topology/field layout

Repository: [wjakob/instant-meshes](https://github.com/wjakob/instant-meshes), inspected revision `7b3160864a2e1025af498c84cfed91cbfb613698`.

- [batch.cpp](https://github.com/wjakob/instant-meshes/blob/7b3160864a2e1025af498c84cfed91cbfb613698/src/batch.cpp) and [main.cpp](https://github.com/wjakob/instant-meshes/blob/7b3160864a2e1025af498c84cfed91cbfb613698/src/main.cpp) expose batch processing, boundary alignment, crease angle, target density, pure-quad/quad-dominant outputs and a deterministic flag.
- Reuse its headless path on bounded fitting proxies as the initial freeform patch-layout candidate generator. Record explicit density, crease/boundary settings and deterministic mode; the source otherwise derives a default count from input vertex count, which is not our desired detail policy.
- A quad mesh is not yet a spline surface network. Check manifoldness, folds, preserved features and small openings; turn extraordinary vertices and feature boundaries into chart boundaries before producing fitting inputs. Do not call every resulting quad a separate CAD face or claim field alignment discovers semantic anatomy.
- `--deterministic` is an upstream implementation option, not proof of cross-platform or full-pipeline reproducibility; repeat the experiment.

### quadfit — existing connected B-spline fitting code

Repository: [salvipeter/quadfit](https://github.com/salvipeter/quadfit), inspected revision `a886dacb1b56d46b6d949418d012b0689d8498ec`.

- [quadfit.hh](https://github.com/salvipeter/quadfit/blob/a886dacb1b56d46b6d949418d012b0689d8498ec/quadfit.hh) exposes `readPWGB`, `update` and `fit`; internal data includes four boundaries per patch, samples, normals and adjacency. [README](https://github.com/salvipeter/quadfit/blob/a886dacb1b56d46b6d949418d012b0689d8498ec/README.md) documents surface/control-net mesh output and QDS surfaces.
- [bspline-fit.cc](https://github.com/salvipeter/quadfit/blob/a886dacb1b56d46b6d949418d012b0689d8498ec/bspline-fit.cc) contains constrained least-squares fitting, fixed/tangent/normal movement constraints and deviation/smoothness terms. Reuse these routines through a bounded worker adapter before inventing replacement mathematics.
- [new.md](https://github.com/salvipeter/quadfit/blob/a886dacb1b56d46b6d949418d012b0689d8498ec/new.md) explicitly distinguishes cubic exact-C0/approximate-G1 behavior from a higher-degree mode with exact outer-boundary G1 and approximate internal G1. Therefore the earlier all-bicubic/exact-smooth-join assumption must be replaced by measured continuity criteria. The document must store degrees, not assume every surface is cubic.
- [Makefile](https://github.com/salvipeter/quadfit/blob/a886dacb1b56d46b6d949418d012b0689d8498ec/Makefile) depends on Eigen, libgeom, jet-wrapper/CGAL, bezier-extractions, bspline-connect, OpenMP and GMP, with Unix-specific paths. Windows build adaptation and transitive revision pinning are necessary.
- The fitting code uses dense allocations in inspected routines. Bound sample/control counts, validate finite/nonempty inputs, cap connected solve sizes and measure actual memory. Do not hand it the entire dense car as one solve.
- quadfit requires a curve/patch network and samples already prepared. It is the first fitter to qualify, not an end-to-end mesh reconstruction engine. Degree/knot conventions, boundary orientation and shared-control conversions must be verified at adapter boundaries.

### Other candidates and why they are secondary

- [CADmium](https://github.com/CADmium-Co/CADmium): GitHub metadata marks it archived; README says inactive. Its Rust/Truck + WASM + Three.js + Tauri design is an unusually relevant integration reference. Inspect architecture patterns; do not adopt the complete inactive application. README declares Elastic License2.0; notice recorded for deferred review.
- [Fidget](https://github.com/mkeeter/fidget): CPU implicit-field evaluation/JIT and dual-contouring infrastructure, per its README. Useful only for a later implicit-repair experiment; does not produce the requested spline control network. Do not change the chosen representation just because it is Rust.
- [QuadriFlow](https://github.com/hjwdzh/QuadriFlow): alternative layout comparator; inspected main source exposes `-seed`. A seed alone is not a determinism guarantee. Keep behind the same layout interface if Instant Meshes fails representative topology fixtures.
- [Tri2NURBS](https://github.com/weiwongg/tri2nurbs): README/search evidence describes eigenfunctions -> Morse-Smale quadrangulation -> multipatch NURBS. Source search did not return the fitting symbol; algorithm/source qualification incomplete. Reference only.
- [NURBSFit](https://github.com/lizOnly/nurbsfit): published repository description combines GoCoPP, NURBSDiff and PyTorch3D with patch merging. Heavy dependencies and gradient fitting make it a secondary research comparison rather than the initial low-resource deterministic implementation. Not source-qualified here.
- [Point2CAD](https://github.com/prs-eth/point2cad) remains a useful segmented-surface/topology reference from the prior investigation. Do not introduce trained segmentation/GPU fitting as a hidden requirement.

No closed-source binary reverse engineering is necessary for this initial approach: inspect, reuse or adapt public implementations and retain attribution/revisions. Preserve notices and defer unresolved distribution review as required by [the local licensing instruction](../licensing/README.md); no rights clearance is claimed.

## Revised architecture: reuse first, keep adapters narrow

Use the current React/Three viewport and FastAPI/isolated-worker lifecycle. Do not replace Genie with a Rust CAD application or port every component to Rust.

1. **Genie-owned orchestration and feature evidence:** retain immutable original/source transforms, diagnose topology, identify analytic regions and preserved features, create jobs/reports, manage memory/cancellation and saved project versions. Reuse CGAL analytic region detection where appropriate.
2. **Existing headless layout stage:** Instant Meshes provides freeform field/layout candidates. Genie converts these into explicit shared curve/patch adjacency and uniformly sampled fitting inputs, rejecting bad layouts. This conversion and handling irregular junctions is a principal remaining engineering task.
3. **Existing fitting stage:** adapt quadfit in an isolated C++ worker, fitting bounded chart groups and validating continuity. Reuse the already present OCCT CAD runtime for analytic geometry, intersection/trimming/validation work where needed; do not build a replacement CAD kernel.
4. **Neutral surface-document adapter:** persist degrees, knot vectors, rational weights, control points, analytic parameters, shared-boundary IDs, trimming and source/unit transforms. Convert library representations explicitly; library memory objects are not the project format.
5. **Reusable evaluation/precision layer:** qualify Truck for native/WASM evaluation and control manipulation, and small attributed CADCraft-derived working-plane precision routines. Heavy authoritative fitting remains outside the renderer. Local preview uses sparse control data; no full mesh roundtrip on every pointer move.
6. **Genie editor and lifecycle:** implement selection/gizmos, constraints, original/rebuilt preview, immutable revisions, save/load and existing exports around the surface document. This is integration/product work rather than new CAD mathematics.

Avoid maintaining two competing authoritative geometries. The surface document is authoritative; each library adapter consumes/produces it and the GLB is a validated tessellation. Shared edges are sampled once for adjacent patches. Browser preview is provisional until authoritative validation on release.

Runtime policy remains local, bounded and CPU-first; keep existing 2GiB free-RAM reserve and 600s reconstruction deadline initially. Release generation models before admitting heavy surface work. No memory guard relaxation or overlap with heavy inference. Determinism includes input ordering, chart IDs, solver/thread settings, library pins and result comparison, not only a seed.

## Editor, data and pipeline implementation contract

- **Settings:** add a shared surface-finishing control through existing `useGenerationSettings` and single/Fusion controls, then batch serialization. Preserve Remember behavior and request options per generated model. Keep mutually exclusive legacy/new engine behavior identical across paths.
- **Jobs:** add `/surfaces` readiness, reconstruction, document and revision-edit operations; reuse status/cancel/download behavior. Persist requested/started/completed/partial/rejected plus reasons in single/Fusion/batch job results. A completed worker is not sufficient for accepted finishing.
- **Representation/history:** `SurfaceDocument`, `SurfaceEdit(baseRevision, entityIds, operation)`, and `SurfaceReport` are shared types. One accepted gesture/numeric operation is one history step; discard stale responses and reject conflicting constraints without mutating the accepted revision.
- **Controls:** points/curves/surfaces, numeric move/rotate/scale, axis/working-plane constraints, snapping, measurements and unit calibration, explicit symmetry, pins, local influence, curve/control refinement and recognized plane/circle/cylinder/sphere dimensions. No dimensional claims for uncalibrated model units.
- **Display:** shaded + sparse controls by default in surface editing; distinguish actual control handles from surface guides and dense triangle inspection. Patches may have different degree/density. Automatic organic controls are not promised as rigging-ready edge loops.
- **Automatic versus intentional changes:** fitting has source-deviation/detail limits; deliberate user editing may exceed them while preserving geometric validity and explicit constraints. Incompatible analytic edits require explicit conversion to freeform. Existing sculpt/erase acts on a separate mesh copy.
- **Persistence:** extend optional per-mesh project assets with surface document and baked GLB, add format capability checking to normal Save and Save As, retain editable controls even when history is excluded. Existing projects load unchanged; old apps cannot be assumed to preserve new editing data when resaving.
- **Materials:** fit before texture generation; preserve original appearance with the original version. New UVs/materials target the accepted tessellation. Geometry edits invalidate prior texture correspondence; regenerate/reproject using existing material workflows rather than attaching old UVs. Material failure does not discard successful geometry.
- **Availability:** ship a capability-gated experimental toggle with the actual worker; no UI-only success milestone. Preserve old CADFit for comparison until real qualification, not as a hidden automatic fallback.

## Ordered implementation and acceptance gates

### A. Reuse qualification before product integration

Pin source plus transitive revisions/notices into an isolated experiment directory. Build only the required headless/native/WASM components. Do not update the main application Rust toolchain to satisfy an entire upstream studio. Make small documented compatibility changes where necessary.

1. Load a rational circle/cylinder and a freeform patch through the surface document into Truck; edit a control, evaluate derivatives/geometry, serialize/reload, and compare native/WASM/reference outputs. Verify homogeneous coordinates, knot multiplicity and orientation explicitly.
2. Feed a known two/multi-patch fixture directly to quadfit; capture fitting residuals, positional/tangent mismatch, control-net output, repeated result agreement and peak memory. Test protected boundaries and deliberate creases. Exact G1/G2 is not assumed.
3. Run deterministic Instant Meshes twice on the same noisy analytic/freeform fixtures. Convert output to patch inputs and test the complete original -> layout -> fitted document -> tessellation chain. This gate exposes the real layout-to-fit integration gap.
4. Qualify extracted precision routines on known working-plane snaps, numeric input and conflicting constraints. Test adapters in 3D camera/coordinate frames; do not pass 3D problems to 2D residual equations.

If a chosen component fails, retain the failed evidence and repair its bounded adapter or use the named comparator behind the same interface. Do not silently substitute plain smoothing/quad remeshing and declare surface reconstruction complete.

### B. Complete one real generation path

Wire the surface stage and real generation toggle end-to-end through single-image generation with original/rebuilt versions, material order, readiness, explicit failure and cancellation. Repeat the same shared contract through Fusion and batch before release.

### C. Editing, persistence and existing exports

Add shaded control editing and precision tools, authoritative validation on release, undo/redo, document/session isolation, project save/reopen and mesh export. Demonstrate one-point and one-radius edit surviving save/reopen without refitting. Ensure failed/cancelled edits retain the last valid result.

### D. Hard and organic qualification

Use a noisy mixed plane/cylinder/freeform fixture with crease/recess, an organic model with fine features, the saved car and the formerly nonmanifold input. Preserve source assets. Acceptance includes whole-surface coverage, intended holes/components, silhouette/detail non-regression, no new intersections/cracks, improved curvature/regularity and measured continuity. Inspect clay, reflection lines and deviation maps from multiple angles.

Record runtime/peak RAM, worker cleanup, repeated output agreement, solver failures and unavailable-runtime behavior. Target responsive bounded editing previews (30FPS/under100ms visible feedback), measuring on this machine rather than claiming universal performance. No real-car, organic, compiler or runtime check has been performed by this source-audit task.

## Validation of this proposal update

Read-only upstream code audit and current settings/pipeline inspection complete. Upstream evidence separates source-confirmed components from README-only candidates. `python scripts/agent_context.py check` exits1 for existing broad source-fingerprint drift and stale generated index, with no local-link/entry-budget errors reported; no broad refresh. This document is an implementation plan, not a report that Surface finish is already available in the application.
