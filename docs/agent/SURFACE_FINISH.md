# Editable Surface finish

**11 November 2026:** [RAM_POLICY.md](RAM_POLICY.md) supersedes fixed-reserve preservation instructions. The audited 2 GiB runtime checks are removed; [runtime verification](RAM_RUNTIME_FIX_2026-11-11.md). Source-scoped recognition is now implemented separately in [Surface v3 Stage1](SURFACE_V3_STAGE1.md); existing finishing quality gates remain.

Implemented experimental alternative to legacy CADFit, available in single-image, Fusion and batch generation settings. Default off; enabling either finisher disables the other. Strength/detail settings are persisted. Readiness checks native workers and Python dependencies before admission. Arbitrary mathematically perfect reconstruction and complex-car acceptance are not established.

November7 user correction: the intended result is feature-driven geometric reconstruction with a coherent **surface wireframe**, not a dense off-surface pole net reproducing noise. The [revised v2 plan](SURFACE_VECTOR_REBUILD_PLAN.md) now has an experimental connected quad/SubD evaluator, reconstruction modules and standalone wireframe/editing proofs. Both noise seeds pass the RMS gate, but dimension and real-object topology gates fail; v2 is not integrated into generation. [Implementation evidence](tasks/2026-11-07-surface-v2-implementation.md). This document describes existing experimental v1 behavior, whose two fresh object proposals both failed acceptance.

## Editing and persistence

Open **Surface** in the model viewport. Shaded geometry displays sparse patch boundaries; select a patch to expose its control net. Select points, curves or surfaces; Shift adds controls. NURBS control poles may lie outside the evaluated surface and differ from triangle vertices.

Tools: numeric/gizmo move/rotate/scale, working axes/planes, grid and control/feature-centre snapping, origin-plane symmetry, pins, distance/angle measurement, unit calibration, exact knot insertion and bounded planar constraints. Whole-model recognized spheres/cylinders have radius controls; explicitly convert before arbitrary pole edits. Original CADCraft LM solves planar constraints with at most256controls and transactional conflict rejection.

One committed gesture is one history step. Independent sessions can reopen older saved versions. Worker arrays/two display densities are bounded and discarded on close; dragging evaluates affected patches, release returns to full density. Keep version adds editable history; Close offers Keep/Discard/Continue. Sculpt/erase/legacy geometry orientation require an explicit sculptable mesh copy.

Automatic finishing preserves an original mesh version. Rebuilt/edited versions link to it so strength/detail rebuilds reuse original geometry after save/reopen. Standalone imported surfaces use their session source. Version1 `genie_surface` GLB metadata stores document/patch IDs, shared controls, knots/degrees, rational weights, winding, features, pins, settings and calibration. Native `.genie3d` mesh assets preserve controls without sculpt history; Save checks `surface_controls:1`. Native GLB preserves canonical controls/geometry; mesh formats and native FBX bake calibrated dimensions when transforms apply. Direct viewport STL/OBJ use millimetres; uncalibrated `model` units have no physical-size claim.

Committed control operations currently return a newly evaluated geometry GLB; existing appearance may need rebuilding through Materials, including after a control-only change. UV seam duplication retains controls only when positions stay equivalent. Single/batch paint-application failures retain accepted editable geometry and report the appearance error.

## Reuse and builds

Truck supplies the native rational evaluator, independently compared with Python/SciPy and Three NURBSSurface. Original quadfit/libgeom/Eigen sample-grid fitting solves four interior poles per bicubic patch with twelve shared/fixed boundary poles. Official Instant Meshes uses pinned archive/executable SHA256 and deterministic single-thread layout; its binary does not embed a source revision. Blender QuadriFlow is a development fallback. Original ArtCraft/CADCraft LM is copied unchanged with a small bounded3D plane adapter; the2D studio/database/snapping engine is not imported wholesale.

Pinned source inspection: [reuse plan](SURFACE_RECONSTRUCTION_PLAN.md). Source inventories: `output/experiments/surface-sources-v1`; CADCraft notices: `tools/surface-kernel/third-party/cadcraft`. Deferred rights questions: [licensing register](../licensing/README.md).

With Rust/MSVC/CMake installed, run from repository root using fresh stage names:

```powershell
python -m scripts.diagnostics.provision_surface_sources --instant-binary
python -m scripts.distribution.build_surfaces --stage output/verification/surface-runtime-NEW-ID
python -m scripts.distribution.stage --output distribution/stage-NEW-ID --surface-runtime output/verification/surface-runtime-NEW-ID
```

Only four workers, inventories and original notices are packaged; no weights, Blender or CAD studio. Packaging verifies hashes; installed integrity is cached by file stamps. Installed resolution uses `payload/runtime/surfaces`; development uses qualified build/experiment paths. Python requires numpy/scipy/trimesh/rtree/psutil; requirements and sealed wheel inventory add rtree1.4.1. A complete installer rebuild remains separate from worker staging. Running app/API processes need normal startup to load the new build/source; diagnostics do not restart user work.

## Evidence and remaining work

November7 fresh production image qualification: **0/2 Surface proposals accepted**. Both40-step/256 Hunyuan2.1 generations succeeded with Surface finish enabled and textures/bas-relief off. Panda:303560triangles,578.325s total,1425proposed patches/12915controls; proposal merges4components into1 and introduces372boundary edges (Euler8→-3). Car:236128triangles,643.066s,1396patches/12565controls; closed proposal changes Euler-18→1. Independently sampled bidirectional p95 deviations are0.7458%/0.6529% of original extent; maxima7.0048%/3.5655%. Both fail current preservation criteria; exact original vertex/face arrays are retained in both delivered models. These failures qualify the rejection path, **not automatic finishing quality**.

Original fitted single-view outline IoUs are0.9668/0.9578; proposed IoUs fall to0.9457/0.9462 using the same cameras. These are optimized silhouettes, not absolute3D accuracy. Peak sampled API-tree RSS2.13/2.65GiB; minimum available RAM4.28/4.72GiB; systemVRAM1982/2084MiB (includes desktop, sampled not allocator peaks). Full original/proposal/delivered GLBs, source images, neutral clay/control-net/side/back views, interactive local report, source/binary hashes and per-point NPZ measurements: `output/verification/surface-image-benchmark-20261107-a/`. [Reproduction and task](tasks/2026-11-07-surface-image-benchmark.md). Generated car details remain rough; no ground-truth model or unseen-side accuracy established. Layout must preserve components/handles and boundaries before these cases can qualify; guards were not weakened.

Detailed evidence: [owned task](tasks/2026-11-06-surface-implementation.md). Native numerical errors are below7e-16; repeated fitter bytes and shared boundaries match. Organic ellipsoid:1586patches/14276controls, exactly repeated controls/layout bytes, normalized sampled p95 .000321/max .001377, volume change .000175. Position gap2.50e-16; tangent-plane median1.01°/p95 3.64°/max11.17°. Hard box:1984patches, p95 .0000232/max .001698, volume change .0000702. Cylinder:12exact rational patches with caps/radius edits. Intentional creases appear in tangent-angle reports.

Actual isolated API submission/status/download/hardware release, project roundtrip, browser point/surface picking, radius/history, gizmo movement, calibration/FBX, refinement, keep/reopen,390px layout, large forms and worker cleanup pass. Incremental/fresh evaluators are compared independently. The manufactured torus also passes2032patches with its central hole/Euler0 preserved. A two-patch lens regression verifies correct triangulation at valence-two corners in both authoritative and browser evaluators. Shared-edge tolerance is computed once, reducing measured tessellation of1912patches to1.57s; accepted organic/box/cylinder/torus fixtures revalidate unchanged quality gates after the fix.

Initial saved985314-triangle car ran370.86s and was rejected:4source nonmanifold edges/two degenerate shells and36open layout edges. Its additional artificial four-face triangulation edges were subsequently fixed. A separate latest607864-triangle canonical Fusion car (closed, Euler-4) ran266.99s; after the corner fix its proposal is closed/oriented, but layout Euler2 and component changes still fail the original preservation gate. Blender comparator also refused these car inputs. Originals/projects remain unchanged; no topology/detail guard weakened.

Acceptance retains conservative closed-volume, components, Euler, bounds, volume and bidirectional sampled-distance gates; Fusion adds photographic non-regression. Failed reports/proposals remain on disk and automatic UI retains the original. Shared boundaries are exact C0; freeform G1/G2 is measured, not enforced. Open surfaces, complex topology repair, trimming/intersections, global smooth-join solving, rigging-ready quad flow and STEP remain unqualified. Deliberate edits have finite/degeneracy/solid checks, but exhaustive self-intersection certification is not implemented. Fresh image-to-3D qualification above rejects both proposals; physical native interaction and a complete installer build remain separate checks.
