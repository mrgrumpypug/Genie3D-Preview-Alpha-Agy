# Geometry Autocorrect — Surface v3 audit and implementation proposal

**Current follow-up:** [Surface v3 Stage5k-R sliver-safe baseline & reference-guided artist redraw](SURFACE_V3_STAGE5KR.md) resolves [Stage5k](SURFACE_V3_STAGE5K.md)'s `panda-body` sliver failure (`47.716° -> 4.2630°`, core cotangent `+36.77% -> -1.09%`, `8/8` `SliverSafeEditSession` bounded edits) via Candidate (a) `sliver_safe_baseline` and adds Candidate (b) `reference_artist_redraw` (`reference_confidence_v3.py` + `guided_redraw_v3.py`, `host_ram_reserve_bytes == 0`, Stage1–5j/5k modules untouched): `7x–20x` larger fairing movement (`1.7278e-03` panda / `1.2168e-03` car), max dihedral `3.3900°` / `0.6869°`, car quad `-39.91%`, cot `-12.07%`, exact `path_clearance_v3`, visibly straightened Zebra reflection bands, `673` independent fields (`0` discrepancies), `4` inspected review PNGs, `33/33` `delivered.glb == original.glb`, classifying both candidates as `review_required_no_independent_3d_truth` (`user_approval_state = "pending_user_review"`, `product_approved = false`). Earlier dated recommendations below are historical.

**12 November 2026 update:** [RAM_POLICY.md](RAM_POLICY.md) supersedes all fixed-RAM-reserve instructions here; audited cutoffs are [removed and verified](RAM_RUNTIME_FIX_2026-11-11.md). [Stage1 analysis](SURFACE_V3_STAGE1.md), [Stage2 GIG](SURFACE_V3_STAGE2.md) and [Stage3 bounded local proof](SURFACE_V3_STAGE3.md) are implemented. Six dense/low-noise cylinder cases qualify; original coarse cases preserve under hard locks. [Stage4](SURFACE_V3_STAGE4.md)/[Stage4b](SURFACE_V3_STAGE4B.md) add protected organic proposals; [Stage4c](SURFACE_V3_STAGE4C.md) now qualifies6/6new analytic organic controls with the unchanged solver, including4fresh held-outs. Panda outcomes/real-body quality remain unapproved. Next isolated feature-guided representation; product gates remain unchanged. Historical reserve descriptions and proposed interfaces below are not production acceptance.

Date: 9 November 2026, Europe/Prague. Owner: Codex /root.
Status: **design only; no v3 implementation or reconstruction acceptance claimed**.
[Task and verification](tasks/2026-11-09-surface-v3-audit-design.md).

## Recommendation

Combine geometric recognition, constrained correction and conservative detail protection **above the existing geometry representations**. The Geometric Intent Graph (GIG) should describe evidence and decisions; it should not become another surface evaluator.

Build the first proof by recognizing a noisy cylindrical region on the existing flange-and-boss fixture, correcting only an interior band, and retaining its attachment, surrounding triangles and protected geometry. Use a topology-preserving vertex update for this proof. Reuse SubD and analytic/NURBS evaluation when their representation is actually needed, after selective correction has earned acceptance.

This separates three questions that the current pipeline partly mixes: what structure is supported, what change is allowed, and how the result is represented. Better fitting alone cannot answer the first two. Preservation is a valid successful decision; a rejected proposal must never become the active geometry.

## Evidence and limits of this audit

**Verified in current source:** v1 routes, jobs, documents, reconstruction and editor; v2 analysis, primitive proposals, layout adapter, fitting, evaluator and validators; project capability boundary; relevant tests. Concrete entry points are linked below. The working tree contains substantial pre-existing changes and untracked surface code, so this describes this checkout, not a clean published release.

**Fresh verification:** six existing test modules passed, **53 tests in 30.681 seconds**:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_relief_diagnostic
```

These include bounded native geometry tests. They establish the existing regression baseline, not the proposed v3 capability. No app restart, generation inference, fresh whole-object reconstruction, new browser proof or physical-device test was performed.

**Saved numerical evidence inspected, not regenerated:**

- The later [dimensions-c report](../../output/verification/surface-v2-gates-20261107-192349/dimensions-c/report.json) passes both existing synthetic cases: height errors 0.4324% and 0.2182%, against the existing 1% fixture gate. This supersedes the earlier failed dimensions report; v2 should not be described as still failing that particular final gate.
- The corresponding [validity-d report](../../output/verification/surface-v2-gates-20261107-192349/validity-d/report.json) records four synthetic Float32 tessellations without detected intersection/fold/degeneracy defects. This is finite tessellation evidence.
- The saved panda [Hermite inspection report](../../output/verification/surface-v2-detail-20261107-a/dense-hermite-a-inspection/report.json) remains rejected with 50 intersecting faces. Its [relief measurements](../../output/verification/surface-v2-detail-20261107-a/dense-hermite-a-inspection/relief.json) retain 73.70%/73.17% of source-aligned left/right eye response. These are fixed-camera preservation measurements, not semantic accuracy or denoising scores.
- The saved [car replay report](../../output/verification/surface-v2-detail-20261107-a/final-replay/car/report.json) rejects a layout with 12 boundary edges and Euler -10 versus the closed source's -18. Its `source_unchanged` field is true. Source hashes were not independently recomputed in this audit.
- The [paired review](../../output/verification/surface-v2-detail-20261107-a/review-e/review.html) is the recorded visual review entry point; visual approval is not claimed here. Earlier rejected and superseded artifacts remain evidence, not production candidates.

## A. Verified dependency map and reuse matrix

Current production-path dependency direction:

```text
SurfaceEditor/client -> surfaces/routes.py -> jobs.py --+
generation finishing hooks ----------------------------+-> finish.py
  -> isolated_worker -> reconstruction.py
  -> analytic_document OR Instant Meshes/quadfit -> v1 document
  -> Truck evaluation comparison + geometry gates
  -> accepted GLB or original retained
  -> v1 editor / GLB metadata / existing project save
```

Current experimental v2 dependency direction:

```text
diagnostics -> rebuild_components/rebuild
  -> proxy_v2.make_proxy -> features_v2.recover_target
  -> curve_sharp_edges -> quad_layout_v2.layout
  -> attach_features -> sparse fit
  -> subdivision.build_basis -> native OpenSubdiv stencils
  -> Python or browser evaluation -> full tessellation audit
  -> diagnostic document/GLB/report (not automatic acceptance)
```

| Existing component and concrete source | Decision | Dependencies and v3 treatment |
| --- | --- | --- |
| [v1 finish wrapper](../../genie3d_api/surfaces/finish.py), `finish_mesh` | Reuse unchanged for v1 | Immutable original, isolated rebuild, acceptance/fallback and Fusion photographic comparison remain intact. Add a separate opt-in strategy only after qualification. |
| [Jobs](../../genie3d_api/surfaces/jobs.py), `SurfaceJob`, `submit` | Extend later | Shares generation hardware lock, model release, cancellation and final output. Generalize strategy dispatch while retaining one admission/ownership path. No independent v3 job scheduler. |
| [Routes](../../genie3d_api/surfaces/routes.py), `inspect`, `reconstruct`, `revise` | Extend later | Currently imports v1 document/evaluator directly. Explicit representation dispatch is required; do not feed a GIG or SubD document into v1 validation. |
| [v1 document](../../genie3d_api/surfaces/document.py), `validate`, `apply_edit`, `load_mesh` | Reuse unchanged for v1 | `genie_surface`, version 1, patch controls, rational weights, pins and calibration. Existing loader recognizes this metadata; it is not a general hybrid document loader. |
| [Truck worker](../../tools/surface-kernel/src/main.rs), [quadfit adapter](../../tools/surface-fit/main.cpp), [v1 reconstruction](../../genie3d_api/surfaces/reconstruction.py) | Reuse | Whole-component analytic recognition and exact rational construction are useful optional backends. Do not equate whole-cylinder construction with local trimmed-cylinder assembly. |
| [CADCraft precision adapter](../../tools/surface-kernel/src/bin/precision.rs) | Reuse within its bounds | At most 256 controls; point-to-plane residuals and pinned-control conflict handling. It is not a general cylinder/symmetry/continuity solver. No solver rewrite justified. |
| [Analysis proxy](../../genie3d_api/surfaces/proxy_v2.py), `make_proxy` | Extend | Requested 40,000-face topology-preserving QEM proxy plus sampled deviation reports. No persistent exhaustive proxy-to-source mapping; add correspondence and scale provenance outside the legacy path. |
| [Primitive proposals](../../genie3d_api/surfaces/features_v2.py), `plane_candidates`, `cylinder_candidates` | Extend | Seeded geometry-only proposals already available. Add connected support, spatial held-out checks, uncertainty and competing hypotheses. Current `confidence` values are descriptive strings. |
| Same file, `recover_target` | Refactor narrowly when implementation begins | Currently detects, resolves some plane/cylinder overlap, projects points, makes circular intersections and returns a changed target. Extract pure analysis from application of corrections; keep a legacy wrapper with regression parity. |
| Same file, `quadratic_target`, `orientation_safe_target` | Reuse with explicit eligibility | Robust local quadratics and bounded backtracking exist. A quadratic residual is not proof that relief is noise. The local orientation check alone excludes neither distant collisions nor detail loss. |
| [ReQuad adapter](../../genie3d_api/surfaces/quad_layout_v2.py), [field adapter](../../genie3d_api/surfaces/field_v2.py) | Extend after proof | Supports source triangle/local-edge `.sharp` inputs, transferred 4ROSY directions, topology receipts, bounds and worker termination. No verified arbitrary hard curve, pin or thin-gap guarantee. |
| [Rebuild/fitting](../../genie3d_api/surfaces/rebuild_v2.py), `attach_features`, `fit` | Extend | Sparse inverse fitting, circular crease samples, source anchors, differential and optional normal rows exist. `attach_features` removes primitive support arrays; persist authoritative support in GIG rather than relying on the evaluator document. |
| [Oriented association](../../genie3d_api/surfaces/correspondence_v2.py), [detail anchors](../../genie3d_api/surfaces/detail_v2.py) | Extend | Useful normal/side-aware proximity and source anchors. Nearby surfaces with similar orientation still require component/sheet/domain restrictions; current heuristics are not certified correspondence. |
| [SubD document/native interface](../../genie3d_api/surfaces/subdivision.py), [OpenSubdiv worker](../../tools/surface-rebuild/main.cpp) | Reuse unchanged initially | Version 2 Catmull–Clark schema and pinned basis/derivatives remain representation services. GIG identity/revision must not alter basis topology cache keys. |
| [Browser evaluator](../../genie3d-app/src/features/surfaces/subdivision/evaluate.ts), [worker](../../genie3d-app/src/features/surfaces/subdivision/worker.ts) | Reuse | Applies the same native-derived sparse stencils and checks representation/topology. It neither recognizes intent nor validates assembled solids. |
| [Validity](../../genie3d_api/surfaces/validity_v2.py), [collision rollback](../../genie3d_api/surfaces/collision_v2.py) | Extend | Reuse finite-coordinate/topology, VCG, coplanar overlap, foldover and transactional checks. Add region distortion, shell-gap, curve and acceptance aggregation. `no_detected_defects` alone is not an overall acceptance flag. |
| [SurfaceEditor](../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx), [portability](../../genie3d-app/src/features/surfaces/portability.ts), [types](../../genie3d-app/src/features/surfaces/types.ts) | Extend later | Current integrated editor/GLB discovery is v1. Add source-based overlays first; do not silently convert a mixed result into editable NURBS/SubD. |
| [Project service](../../genie3d_api/project_service.py), [store save guard](../../genie3d-app/src/store/useProjectStore.ts) | Extend at persistence milestone | Existing `surface_controls:1` capability and atomic archive writer can be reused. New graph/representation capability gates and embedded asset handling are needed. |
| [Assessment](../../scripts/diagnostics/surface_v2_assess.py), [relief diagnostic](../../scripts/diagnostics/surface_v2_relief_verify.py), existing surface tests | Reuse and extend | Preserve matched cameras, source hashes, failed outputs and independent checks. Panda ROI constants stay in fixture diagnostics, never in the general recognizer. |

**Replace:** the proposed v3 decision policy, which should choose an allowed local action before layout/fitting; do not replace the functioning v1/v2 implementations. **Retire:** nothing in the initial milestone. No full hybrid B-rep, new geometry kernel, model dependency or monolithic finishing pipeline is justified by this audit.

### Verified resource envelope

`subdivision.py` and `main.cpp` enforce 20,000 controls, 20,000 base faces, 300,000 evaluation samples, 8 million stencil entries; Python rejects basis files above 256 MiB. Native refinement has a 4 million vertex limit. `validity_v2.audit_mesh` caps audit meshes at 500,000 triangles. Worker paths enforce a 2 GiB available-RAM reserve. These are per-stage safeguards, not a total-RSS guarantee: some native cardinality checks occur after allocation.

There is also a narrower interface: `quad_layout_v2.layout` accepts requested densities only from 32 to 8,000, although its downstream document capacity is larger. The dense QuadriFlow diagnostic is separate. The 20,000-face document cap must not be advertised as a supported general layout request.

First proof: CPU only, one owned worker, no mandatory GPU allocation. Bound analysis neighborhoods, candidate counts, correspondence batches and artifact sizes before allocation; estimate sparse-work cost, check reserve during stages, retain resource receipts even on rejection, and release stage-owned arrays/processes before the next stage. Performance at the proposed v3 scales remains unmeasured.

## B. Minimal integration design

### Data and service boundaries

Shared modules under `genie3d_api/surfaces/`, updated after Stage2:

- `intent.py` (implemented Stage2): strict GIG schema/validation, source identity, revision/evidence/protection and bounded graph-only JSON persistence; preserve/reject decisions only, no evaluator imports.
- `analysis_v3.py` (implemented Stage1): immutable-source correspondence, scale descriptors, connected geometric supports and detector adapters. Reuses existing NumPy/SciPy/trimesh work, not `recover_target` as a mutating analysis call. `intent.from_analysis` converts its evidence into a graph.
- `autocorrect.py` (implemented Stage3 proof): build a bounded cylinder-interior proposal under hard graph protection, reproduce it before independent assembly validation and emit separate versioned receipts. Independent synthetic truth gates complete the diagnostic decision; no source/default-path application. Representation backends remain existing services.
- `organic_v3.py` (implemented Stage4/4b experiments): strict source-bound manual region annotations, legacy fairing and opt-in component-local polynomial consensus, robust fit confidence, replay, exact hard pins, canonical/Float32 local orientation constraints, bounded contact rollback, sufficient swept separation and full four-shell native audits. Independent frozen-cohort improvement/detail/reference gates remain separate; see current report for qualified versus unqualified cases. No automatic anatomy or app integration claim.

Analysis, graph, local mechanical proof and organic experiment services have independent CPU diagnostics/regressions within their documented qualification boundaries. The conceptual interfaces below still describe the staged integration target, not an already integrated API. Do not add generation routes or a second end-to-end product pipeline in the proof.

Minimal conceptual interfaces:

```python
analyze(source_ref, analysis_config, artifact_store, check_cancel) -> IntentGraph
propose(source_ref, graph, selection, budget, check_cancel) -> CorrectionCandidate
validate_candidate(source_ref, graph, candidate, profile, check_cancel) -> DecisionReport
```

All array-heavy inputs are worker-local handles or bounded artifacts, not JSON mesh copies. `source_ref` includes source bytes SHA256, ordered geometry SHA256, primitive/component identity, local-to-document transform and unit calibration. Store the original bytes and loaded ordered arrays separately; exporting/reloading GLB must not be assumed to preserve indexing. Reject stale/mismatched references before fitting or edits.

### GIG schema version 1, independent of Surface v3 product version

The first schema needs these records:

| Record | Required fields and rules |
| --- | --- |
| Graph | `schema: genie.geometry-intent`, `version:1`, `id`, monotonic `revision`, immutable source identity/frame, analysis config/hash, artifact manifest, regions, features, relationships, constraints, decisions. No mandatory reconstruction output. |
| Source support | Ordered source face/vertex IDs scoped to source primitive; sampled positions use source triangle ID plus barycentric coordinates. Large sorted supports/maps live in bounded hashed artifacts; a sample map is not an exhaustive region map. |
| Region | Stable ID, source support, boundary loops, neighbors, extent, candidate feature IDs, preservation policy and proposed strategy. Unknown/unclassified regions are explicitly preserved. |
| Feature | ID, geometric kind, parameters/frame/units, source support, scale, detector/version/seed, residual/coverage evidence, competing hypotheses and uncertainty. No semantic label required. |
| Relationship | Typed adjacency/shared boundary/parallel/coaxial/etc., endpoint IDs, measured residual and inferred/confirmed status. Storing a relationship does not activate a solver constraint. |
| Constraint | Target IDs, residual definition and units, tolerance provenance, hard/soft status, priority and author/provenance. Reject dangling references and incompatible hard constraints. |
| Decision | Per-region `correct`, `preserve` or `reject`, reasons, chosen hypothesis, permitted movement, validation profile/hash, output artifact identity and graph/source revision. Job completion is separate. |

IDs persist through save/reopen and a graph revision. Deterministic detector output should use stable ordering for identical source/configuration. Stability across remeshing or changed detector support is **not** promised; use explicit supersedes/mapping records rather than reusing an unrelated ID.

Initially, uncertainty stores measured evidence, fit conditioning and parameter sensitivity/intervals, with `calibrated_probability:null`. An optional heuristic score must be labeled as such, never displayed as a calibrated percentage. Report sensitivity across spatial holdouts, support erosion and analysis scales; neighboring triangles are correlated, so alternating vertex indices do not constitute independent validation. Calibration needs a labeled development set and separate held-out evaluation before probabilities can drive automatic acceptance.

Protection takes precedence over inferred geometry. Hard immutability, fixed attachment boundaries, shell separation and user locks cannot be traded away by a lower fitting residual. Conflicting hard requirements yield preserve/reject with a conflict list. Soft geometric terms are scale-normalized and limited to eligible regions; unresolved competing hypotheses remain preserved.

### Multiscale recognition and overlays

Keep full-resolution geometry authoritative. Use the existing 40k proxy for broad proposals, then re-estimate every chosen support on the original. Add intermediate/full-resolution local neighborhoods measured in source units and relative feature scale, bounded by mesh connectivity and sheet/component identity. Multiple edge-ring counts alone do not provide a consistent physical-scale analysis on nonuniform triangles.

Lift detections using triangle/barycentric correspondence plus normal, connected-domain and ambiguity checks. Nearest-point distance alone can jump across the panda hat. Unmapped or multiply plausible evidence becomes protected/unknown. Detect narrow gaps and boundary/detail risk on original geometry even when absent from the proxy.

First overlay displays detected supports, candidate axes/circles, boundary curves, ambiguous mappings and preserved regions on the unmodified source. Every selected item exposes detector evidence and policy. No hidden smoothing target is presented as measured evidence.

### Reconstruction and continuity

Initial strategies: `preserve-source` and `analytic-constrained-mesh`. Later, reuse v1 rational surfaces or v2 SubD documents for qualified regions. Residual displacement is deferred until correspondence, direction, boundaries and collision behavior are demonstrated; it cannot safely restore eyes already destroyed by an unsuitable base/layout by assumption.

For a later SubD fit, eliminate fixed controls or impose actual equality constraints for hard pins; merely increasing weights is not hard protection. Freeze every stencil control influencing a protected surface sample, or use boundary equations that are independently verified. Combine source, feature, dimensional and continuity terms only where their meaning and units are defined. Crease sharpness is a representation decision, not evidence that a detected curve is an intentional crease.

No initial cutting, trimming or welding of mixed patches. First proof retains shared source vertex IDs and triangles, so attachment is explicit C0 connectivity. A later shared-boundary contract must specify orientation, ownership, samples and requested C0/G1 behavior. Reject or roll back the entire affected assembly when fallback cannot satisfy that contract; do not splice back an old region without revalidating seams and global contacts. Euler/component agreement alone cannot prove geometric validity or unchanged holes.

### Persistence, API and editing changes, sequenced later

1. **Proof:** bounded `intent.json` plus hashed support/decision artifacts in a new diagnostic directory. Round-trip graph persistence works even if every region is preserved or a candidate is rejected.
2. **Project integration:** retain the existing `.genie3d` archive and atomic writer; add graph and support assets explicitly. Proposed reader capabilities: `geometry_intent:1`, and separately `surface_subdivision:1` when SubD editing is actually integrated. Existing `surface_controls:1` continues to mean the existing v1 contract. Define archive asset validation and size bounds before enabling save.
3. **Portable GLB:** a small bounded `genie_geometry_intent` envelope may embed self-contained graph data. Larger maps belong in the project archive; a plain GLB export must clearly report absent editable graph data or require an explicit baked export. Never emit unresolved local paths as if they were portable references. Existing v1/v2 metadata keys keep their meanings.
4. **API:** add explicit opt-in analysis/proposal operations through the same job infrastructure, with capabilities for analysis versus correction versus editing. Dispatch geometry documents by representation/version; preserve v1 defaults. Use graph and geometry base revisions for edits and invalidate/revalidate derived evidence after manual changes.
5. **UI:** source overlays first; later decision review, feature parameters, constraints and existing history/Keep/Discard semantics. Preserved triangles remain mesh-editable; do not promise parametric handles for them. Existing viewport/sculpt/export behavior needs explicit adapters and regression checks before promotion.

## C. Prioritized geometric detector proposal

All expected gains below are **untested v3 hypotheses**. Existing detectors have synthetic coverage; none supplies general semantic intent.

| Priority and detector | Existing basis / proposed addition | Expected use and principal failure modes |
| --- | --- | --- |
| P0: boundaries, connectivity, sharp-edge chains | Mesh edges/face adjacency already used by layout, topology and feature code. Add persistent source loops and scale-aware dihedral chains. | Strong preservation anchors. Tessellation noise and irregular normals create false edges; shallow eye relief may have no sharp edge. Open boundaries require a new permissive analysis path because current proxy/layout qualification expects closed meshes. |
| P0: connected planes | Adapt `plane_candidates`: seeded point/normal proposals, robust SVD refit and quadratic model comparison already exist. | Broad mechanical surfaces. Global support can join disconnected coplanar panels; curved shallow strips can look planar. Split supports geodesically and compare on spatial holdouts. |
| P0: cylinders and supported circles | Adapt `cylinder_candidates`; reuse circle-plane intersections in `recover_target`. Add domain masks, support stability and axis/radius uncertainty. | First correction fixture. Existing wide-coverage/global-fraction requirements miss small features; cones, tori, partial arcs and noisy normals can mislead. Fit local connected regions and compare plausible alternatives before correction. Derived cap circles are not general observed-curve detection. |
| P0: protected detail/gap risk | Reuse local residuals, normal bands, oriented correspondence and diagnostic relief methodology; add original-resolution multiscale persistence and opposing-sheet tests. | Conservative protection of thin rims, ridges and relief. High-frequency structure can be either noise or detail; protect ambiguity. No eye/mouth recognition claim. Initial fixture/manual annotations provide a labeled control. |
| P1: curvature ridge/valley chains | Build on local quadric frames, but estimate shape-operator variation at several physical radii and trace persistent extrema on original support. | Smooth contours absent from sharp-edge chains. Noise/nonuniform sampling causes unstable directions; umbilics and fine relief require abstention. Test clean analytic and perturbed freeform controls first. |
| P1: bilateral/coaxial symmetry | Reuse NumPy/SciPy least-squares and spatial queries for candidate plane/axis proposals and restricted correspondence. Existing v1 origin-axis edit symmetry is not symmetry detection. | Suggest relationships, initially as soft hypotheses. Partial meshes, real asymmetry and repeated parts create false matches; symmetry never authorizes deleting asymmetry. |
| Later: spheres, general arcs, semantic parts | Whole-component v1 sphere recognition is reusable; local/general-curve extraction needs support/domain work. Semantic recognition is optional future research. | Avoid expanding the first proof into universal recognition, model training or wheel/face-specific rules. |

ReQuad already accepts triangle-edge guides and imported field directions. Test guide survival and source correspondence explicitly before relying on them; soft relief contours cannot be faithfully represented by marking every nearest triangle edge sharp. The existing Blender diagnostic exposes coarse sharp/boundary options, not a demonstrated arbitrary GIG-constraint interface. Keep both as optional layout backends; no replacement is currently justified.

Robust bounded fitting can use the already present SciPy implementation; its documented robust losses reduce outlier influence but do not infer intent ([SciPy primary reference](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html)). OpenSubdiv remains the evaluation backend, consistent with Pixar's stated scope ([Pixar library description](https://www.pixar.com/technology-libraries)). These references support library scope only; they do not validate Genie v3 behavior or the installed dependency version.

## D. First proof specification: attached cylindrical boss

**Question:** can geometry-only recognition authorize an improvement to one supported region while hard preservation prevents damage elsewhere?

**Fixture:** reuse `boss()` in [surface_v2_features_verify.py](../../scripts/diagnostics/surface_v2_features_verify.py): one closed connected flange/annular plane/cylindrical boss/cap, boss radius 0.45 and total height 1.2 in fixture model units. Existing generator uses 64 angular samples and normal noise sigma `0.006 * extent`. These are benchmark definitions, not inferred physical dimensions. Freeze its ordered noisy/clean arrays and hashes before comparing methods.

**Recognition:** run existing plane/cylinder proposals through the pure-analysis adapter; find connected source support and re-estimate axis/radius. Do not pass clean dimensions, generator ring IDs or evaluation labels into recognition. Derive the candidate barrel domain and attachment neighborhood from detected support/boundaries. Inspector must show evidence, uncertainty, competing models and the correction region before any vertex moves.

**Allowed correction:** select an interior cylindrical band eroded away from attachment/cap boundaries. Keep source triangle indices and every exterior/protected vertex exactly unchanged in canonical arrays. Project interior radial positions to the inferred cylinder while retaining axial positions. A bounded transition collar reaches zero displacement at fixed boundary vertices; record it as constrained mesh geometry, not an exact analytic cylinder. If erosion leaves insufficient support, preserve. No remeshing, hole filling, global fairing or new NURBS/SubD representation is needed for this first experiment.

**Comparison arms:** exact same frozen source for (a) unchanged source, (b) current `recover_target`, (c) existing v2 full rebuild where it completes, and (d) proposed selective correction. Retain rejected baseline outputs as rejected; a failed v2 rebuild is not a score of zero. Compare common measurement domains and record which arms alter exterior geometry. Use seeds 43 and 20261107 for continuity with existing evidence, then additional preregistered held-out seeds/rotations/scales. Keep clean truth accessible only to evaluation.

**Measurements and admission:**

- Compute known-truth 3D error, inferred radius/axis error, radial residual and cross-section circularity separately for corrected band, transition collar, attachment and exterior. A perfect residual to the fitted cylinder alone cannot demonstrate a correct radius or axis.
- Require improvement over noisy source on the targeted property without a collar/neighbor regression beyond a **predeclared** tolerance profile. Report comparison with both v2 baselines; do not claim superiority if the evidence only shows safer exterior preservation.
- Require exact unchanged canonical exterior/protected positions and identical source face connectivity. Reload exported Float32 GLB and measure serialization error separately against a pre-measured round-trip floor; avoid a false claim of byte-identical GLB export.
- Retain closure, winding, connected components, boundary loops and Euler; check degeneracy, vertex fans, full Float32 assembly intersections/coplanar overlap/foldovers and protected shell gaps. Original defects make the first fixture ineligible rather than silently repaired.
- On fitted/mixed representations later, validate more than one tessellation scale; finite sampled validation remains explicitly scoped. The initial output is the actual triangle mesh, whose full triangle audit still uses floating-point predicates.
- Record time, sampled worker-tree RSS, available-RAM minimum, workload counts, source/config/code hashes, graph revision and every decision reason. Reproduce decision and ordered geometry within declared numeric reproducibility tolerances; serialized GLB byte equality is not assumed.

**Tolerance policy:** keep the existing 1% rendered-dimension and 50% known-noise reduction gates for the existing v2 synthetic regression, without turning them into universal v3 acceptance thresholds. Establish new region/collar/detection tolerances from frozen baseline distributions, known noise/sampling scale and round-trip error; freeze the profile before held-out runs. Until that profile exists, emit measurements with `accepted:false` rather than inventing a successful threshold after observing results. Exact exterior/connectivity preservation and rejection immutability are structural requirements, not guessed quality percentages.

**Required negative controls:** cone/tapered and elliptical barrels, incomplete short arcs, nearby disconnected or opposing sheets, protected relief added to the barrel, incompatible pins/constraints, stale source/graph references, insufficient resources and cancellation. Competing/ambiguous geometry must preserve; unsafe proposals must reject with source arrays/hash unchanged. An already clean cylinder should preserve rather than make a numerically unnecessary edit. Test transition-collar contacts explicitly.

**Artifacts:** immutable source and test-only truth; GIG/supports/config; feature overlay; original/baseline/candidate GLBs; per-region metrics and tolerance provenance; decision/validation/resource reports; matched views and difference visualization. One bounded diagnostic orchestrates reusable services; no per-fixture engine logic.

**Exit:** recognition and graph persistence are independently inspectable, one bounded correction passes the frozen criteria, negative controls exercise preserve/reject, and all existing regressions pass. This demonstrates local autocorrection only. It does not establish a corrected wheel, a rebuilt panda or integrated editable Surface v3.

## E. Migration, regression and blockers

| Milestone | Small coherent change | Required evidence / stop condition |
| --- | --- | --- |
| 0 — Audit | This proposal; preserve current v1/v2 baselines | Source-grounded boundaries, fresh existing test receipt, known failures retained. Complete as documentation only. |
| 1 — Analysis-only recognition | Extract pure detector adapters without changing legacy defaults; build source maps and overlays | Source arrays unchanged, deterministic proposals, ambiguous mappings visible, support/scale/negative controls. Legacy `recover_target` equivalence on fixed inputs. |
| 2 — Minimal GIG | Schema, evidence/uncertainty and source-scoped supports, graph-only round-trip | Reject invalid IDs/transforms/barycentrics, oversized/corrupt artifacts, unsupported versions and stale hashes; preserve source references across save/reopen. No reconstruction required. |
| 3 — Local proof | Attached-boss constrained-mesh correction and aggregate decision validator | Frozen regional gates, comparison arms, collar/assembly validity, exact exterior and preserve/reject tests. Stop if only fitted residual improves. |
| 4 — Protected organic experiment | Panda annotations as explicit fixture control; body-region corrections only | Reuse fixed ROI depth/relief and matched cameras; protect eyes/nose/mouth/hat original geometry, check contacts across all shells. Body improvement must be demonstrated independently of detail retention. Separate automatic versus annotated evidence. |
| 5 — Feature-guided representation | Add GIG adapter to selected v2 fit/layout, test seam contracts | Guide survival, hard protection, full assembly validity, local rollback versus safe whole-assembly rejection, native/browser agreement. Do not promote whole-object fits based only on graph existence. |
| 6 — Product integration | Capability-gated project assets, routes/editor, then existing generation/Fusion/batch hooks | Graph+geometry edits/undo/Keep/Discard/save/reopen/export, old projects, old-reader refusal, appearance recalculation, job cancellation/resources and source fallback. Default remains legacy until qualified. |

Planned tests should cover behavior, not mirror helper code: detector false positives/abstention and transform/scale invariance; source-map ambiguity; strict graph round-trip/version/reference validation; constraint conflicts; source immutability; region improvement with unchanged neighbors; rejection/cancellation/OOM; partial versus assembly rollback; analytic and SubD backend contracts; project/GLB export semantics. Keep `test_surface_document`, `test_surface_finish`, `test_surface_routes`, `test_surface_subdivision`, `test_surface_v2_geometry` and `test_surface_relief_diagnostic` as baseline. Add targeted meaningful tests with each milestone; do not run heavyweight inference to check documentation.

Explicit blockers and unresolved questions:

1. **Recognition is not intent.** Without semantic or external evidence, geometry alone can underdetermine whether an irregularity is damage or design. Initial policy must preserve ambiguity and permit inspectable manual protection.
2. **No calibrated confidence dataset/profile exists in the inspected path.** Spatial holdout/model comparisons and a frozen acceptance profile must precede automatic correction claims.
3. **Durable full-resolution support maps are missing.** Sampled proxy distances and transient vertex supports cannot substitute for source-scoped, sheet-aware graph references.
4. **Open/thin geometry and mixed joins exceed the current closed-layout assumptions.** Analysis can become permissive; reconstruction must remain bounded until boundary/continuity/separation contracts are proven.
5. **Integrated v2 persistence/editor capability is incomplete.** Version 2 evaluator documents and small editing proofs do not imply the main v1 API/project path can store/edit arbitrary hybrids. This is a later explicit dependency, not a reason to redesign the app during the first proof.
6. **Materials and representation edits interact.** Existing committed surface edits can regenerate geometry/GLBs and stale appearance. Product integration must preserve valid maps or explicitly regenerate them through the existing material path.
7. **Resource caps are not measured v3 capacity.** Full-resolution multiscale work needs allocation estimates, bounded support maps and failure receipts on the 16 GB machine; no new neural models or reserve reduction.

**Next implementation action:** [Stage5c results/current outline](SURFACE_V3_STAGE5C.md) qualify typed mechanical/organic closed-component assembly on 3 arrangements and 7 source-preserving negatives, with exact parent maps/global protection/native replay and aggregate collision rejection. Continue Stage5d on original panda/car sources and references: real component/chart/protected-region binding, independent body/detail/reference quality, connected/multi-chart handling where needed and actual browser/editor acceptance before relevant Stage6 integration. Preserve earlier failures and originals; these assembly controls are not fresh denoising held-outs or real-object/automatic-intent approval. Host-RAM policy remains unchanged.
