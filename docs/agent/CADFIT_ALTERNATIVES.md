# CADFit alternative: reconstruct the intended surface

Research/proposal, 2026-11-06. Owner: Codex. [Task](tasks/2026-11-06-cadfit-alternatives.md). No replacement engine implemented or benchmarked.

Follow-up: [Surface finish implementation/reuse plan](SURFACE_RECONSTRUCTION_PLAN.md) incorporates the user's shaded editable control-wireframe requirement, precision tools, generation-settings toggle and source-inspected ArtCraft/CADCraft, Truck, Instant Meshes and quadfit reuse. It supersedes the earlier entry-point and custom-stack assumptions.

## Interpretation and recommendation

The user describes a whole-model surface finishing engine: infer geometric structure, replace imperfect geometry with controlled mathematical surfaces, and regenerate the model. This is surface reverse engineering with geometric regularization. Every surface participates, including freeform areas; primitive detection alone is insufficient.

Recommend a hybrid analytic + freeform reconstruction engine. Use exact planes/cylinders/spheres where supported, fitted spline surfaces elsewhere, and a shared feature-curve network to join them. Build a new surface representation and tessellate it for the viewport. Keep that representation alongside the mesh so a mathematically circular cylinder does not become defined solely by its polygon approximation. This architecture is a proposal, not a capability supplied by one existing library.

Interpret “removes material” primarily as changing geometric volume: bumps can move inward and dents can be rebuilt outward. A subtraction-only mode would be a separate constraint requiring trustworthy inside/outside classification; it cannot generally repair a dent. If “material” means textures/PBR, surface reconstruction should first run in neutral clay, then transfer or regenerate appearance after geometry acceptance. Old UVs cannot simply be attached to different topology.

“Mathematically perfect” needs an operational definition: exact analytic forms where justified, bounded fitting error, controlled continuity, no invalid intersections, and repeatable output. It cannot establish the original designer's intent or recover unobserved shape with certainty. Numeric kernels use tolerances; viewport triangles approximate the underlying surface.

## What current CADFit actually does

Current source inspected: [adapter](../../genie3d_api/fusion_cadfit.py), [finishing gate](../../genie3d_api/cadfit_finish.py). It exports the whole mesh to STL and runs upstream sketch/extrusion/revolve reconstruction with one iteration and fillet/chamfer disabled. It requires an already watertight oriented volume. It does not implement a whole-surface analytic/freeform patch network with continuity and curvature objectives.

The [October23 audit](tasks/2026-10-23-cadfit-audit.md) recorded an input rejected before dispatch for four nonmanifold edges, a historical full-car timeout, and a successful simple-ring result. Those experiments were not rerun here. They support separate conclusions: admission can prevent any work, and the represented shape family does not cover the requested finishing behavior.

The present gate measures surface displacement, volume, bounds and topology; photo paths also demand photographic improvement. It does not measure surface fairness or geometric regularity. A better bonnet can have the same silhouette and photo score. Conversely, lower fitting error alone can preserve reconstruction noise. A replacement needs a surface-quality objective plus non-regression constraints, not simply weaker tolerances.

## Alternatives and their role

| Approach | What sources establish | Fit to this request / limitations |
| --- | --- | --- |
| CGAL + Open CASCADE + an application-owned joint fitting solver | CGAL supplies deterministic region growing and primitive detection; its plane regularizer enforces selected relationships. OCCT supplies constrained plate construction and spline approximation. | Recommended engineering direction. We must implement feature discovery, freeform patch layout, model selection, joint constraints, intersections, trimming and validation. These libraries are ingredients, not an automatic scan-to-perfect-CAD engine. |
| Geomagic Wrap; QUICKSURFACE; PolyWorks Modeler | Vendor documentation describes automatic freeform/NURBS surfacing; QUICKSURFACE also describes hybrid analytic/freeform modeling, and PolyWorks provides curve-controlled patch construction and accuracy/smoothness controls. | Closest existing product category and useful comparison baseline. Vendor claims do not prove performance on our generated car, deterministic output, unattended operation, or an embeddable SDK. Automatic wrapping may reproduce defects unless regularization/design-intent tools are used. No purchase or installation recommended without an exact-input trial. |
| Point2CAD | Author paper/project describes segmented point clusters, analytic/neural freeform surface fits, extension/intersection and topology recovery. Repository separates segmentation from reconstruction and has native/PyMesh dependencies. | Strong architectural reference and research comparator. It is not a turnkey deterministic engine for arbitrary generated meshes. Neural fitting, segmentation quality, kernel-valid output and Windows packaging require qualification. ABC benchmark results are not full-car evidence. |
| RFEPS | Author implementation denoises point clouds, estimates feature zones, augments edge points, and reconstructs a polygonal surface using restricted power diagrams. Windows build instructions exist. | Useful feature-preserving whole-mesh reconstruction comparator, especially for hard edges. Does not supply exact analytic primitives or a globally smooth NURBS surface network. Repeatability and car-scale resource use unmeasured. |
| Screened Poisson / implicit reconstruction | Reconstructs surfaces from oriented samples with positional constraints; authors document noise fitting and visually worse results despite lower RMS error. | Useful baseline or explicitly labeled repair proposal. On its own it has no design-intent constraints making wheels circular or panels correctly curved, and is insufficient for the requested finish. |

Primary sources:

- [CGAL shape detection](https://doc.cgal.org/latest/Shape_detection/index.html): explicitly distinguishes deterministic region growing from randomized Efficient RANSAC. Region growing currently provides planes/spheres/cylinders on 3D points and planes on meshes; RANSAC also supports cones/tori. Do not claim all five primitives come from the deterministic stock region grower.
- [CGAL regularization](https://doc.cgal.org/latest/Shape_regularization/index.html): plane parallelism, orthogonality, coplanarity and axis symmetry. Shared radii/coaxiality for other primitives require additional solver work.
- [OCCT constrained surface construction](https://dev.opencascade.org/doc/refman/html/class_geom_plate___build_plate_surface.html) and [spline approximation](https://occt3d.com/dev/doc/refman/html/class_geom_plate___make_approx.html): point/curve constraints and approximation tolerances. Approximation can fail to meet requested criteria; patchwise success does not guarantee a valid global shell.
- [Geomagic Wrap](https://nexus.hexagon.com/home/product/geomagic-wrap/), [QUICKSURFACE](https://www.quicksurface.com/), [PolyWorks Modeler](https://www.polyworks.com/en-us/products/polyworks-modeler): product capability statements, not independently measured results.
- [Point2CAD paper](https://openaccess.thecvf.com/content/CVPR2024/html/Liu_Point2CAD_Reverse_Engineering_CAD_Models_from_3D_Point_Clouds_CVPR_2024_paper.html), [author project](https://www.obukhov.ai/point2cad.html), [implementation](https://github.com/prs-eth/point2cad).
- [RFEPS author project](https://ruixu.me/html/RFEPS/index.html), [implementation](https://github.com/Xrvitd/RFEPS). Repository licensing/commercial-use notices are unresolved packaging considerations, not a reason to block research.
- [Screened Poisson paper](https://www.cs.jhu.edu/~misha/MyPapers/ToG13.pdf), particularly its over-fitting discussion.

Exa research returned 33 result slots across seven successful searches (four themes: surface reverse engineering, deterministic building blocks, reconstruction baselines, learned methods), with targeted primary-page fetches. These include duplicates, not 33 independent endorsements. Secondary lists were used only for discovery. One initial schema failure returned no sources; one OCCT URL failed and the official alternate succeeded.

## Proposed whole-model engine

1. **Create immutable source evidence.** Preserve original geometry and appearance; normalize a working copy and retain the transform. Diagnose nonmanifold edges, intersections, open boundaries and components. Surface analysis should accept usable samples without demanding a valid closed solid first. Quarantine ambiguous areas; never silently weld nearby separate parts or close intended openings.
2. **Analyze the entire surface at several scales.** Estimate robust normals/curvature, feature curves, connected surface regions and possible symmetry. Sample by area and curvature while protecting small features so triangle density does not determine importance. A coarse proxy supports fitting; final checks use the original detail.
3. **Build a shared curve/patch graph.** Separate true creases, part boundaries, smooth seams and holes. Fit feature curves before final patch construction, and share their definitions between neighbors. Every area receives an analytic or freeform reconstruction candidate; unresolved areas are explicitly reported. A result retaining unresolved source regions is partial, not complete whole-surface reconstruction.
4. **Select and fit surface families.** Compare plane/cylinder/sphere fits with freeform alternatives using residuals, normal agreement, complexity and sufficient support. Penalize needless control points. A small patch of a curved bonnet must not become a plane merely because its local residual is low. Add cones/tori/blends only when supported. Use adaptive B-spline patches for freeform/organic regions.
5. **Solve surface relationships jointly.** Optimize data fit, feature-curve fidelity and curvature variation subject to per-region displacement budgets. Enforce supported symmetry/coaxiality/shared dimensions; do not assume every object is symmetric. At smooth joins request shared position (G0), tangent direction (G1), and compatible curvature (G2) where appropriate. Preserve real creases instead of enforcing G2 everywhere. Independent fits followed by sewing alone will not deliver this.
6. **Rebuild topology and output.** Intersect/trim adjacent surfaces, construct consistent shared edges, handle junctions, validate shell/solid as appropriate, then tessellate with controlled chord/normal error. Preserve intended openings and separate components. Do not confuse converting every triangle into a STEP face with reconstructing a clean surface.
7. **Validate and expose the result.** Measure surface fairness and primitive/relationship error as well as displacement, silhouettes, protected features, seams, intersections and topology. Show before/after in clay and a deviation overlay. Preserve original/rebuilt variants and persist completed/partial/rejected with reasons. Transfer/rebuild materials only on the accepted geometry.

Proposed objective, schematically: robust distance to evidence + normal disagreement + curvature-variation penalty + feature-curve error + model-complexity penalty, subject to continuity and supported geometric relationships. These terms require dimensionally normalized weights. Uniformly minimizing curvature would flatten intentional shapes; fit the intended curvature field and suppress unsupported variation instead.

Determinism requires stable input ordering, sampling, initialization, tie-breaking, solver budgets, threading and dependency versions. Prefer deterministic region growing. A fixed RANSAC/neural seed is not a complete cross-platform reproducibility contract. First promise same-environment repeatability; measure cross-platform geometric tolerance separately.

## Smallest convincing experiment

Build a separate CPU experiment before changing production CADFit. First fit a known plane/cylinder meeting a curved freeform patch with an intentional crease and a small protected recess. This tests the central difficulty: incompatible surface families and joins, not just another successful ring. Rebuild the whole fixture, rather than polish one isolated region.

Then compare against current CADFit, constrained mesh fairing and screened Poisson on: a noisy analytic part with known truth, a smooth organic shape, and an immutable copy of the saved car. The previously rejected topology should be a dedicated case. The car trial is mandatory before claiming the alternative solves the user's actual problem.

Acceptance evidence must include:

- Same-environment repeated output agreement; solver termination and unresolved-region coverage.
- Primitive radius/axis/planarity errors and freeform curvature behavior against synthetic truth.
- Smooth-seam position/normal/curvature mismatch, sharp-edge retention, and no newly introduced self-intersections.
- Bidirectional point-to-triangle deviation and dense feature checks; samples alone are not a worst-case distance guarantee.
- Preserved silhouette, openings, component relationships, small details and scale; photographic support non-regression where available.
- Multiple-angle clay, zebra/reflection-line and deviation views; no texture hiding geometric defects.
- Runtime and peak RAM on this machine, bounded worker lifecycle and unchanged production reserves. No speed or memory estimate is yet measured.

Architecture decision: make the fitted surface network the authoritative geometry of the new finishing experiment, with tessellation as its output. That is a larger representation change than fixing the CADFit wrapper; implementation should be scoped separately. Research is complete; production integration and success on the actual car remain unproven.
