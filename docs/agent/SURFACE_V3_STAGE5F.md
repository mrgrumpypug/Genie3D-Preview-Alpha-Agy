# Surface v3 Stage5f — source-guided cage repair

Status: implementation and frozen experiment complete; broad qualification fails. One analytic control qualifies as a source-mapped mesh, car structure remains valid, panda coverage and the second analytic seam fail. Unrestricted editable-cage, real-shape and product approval remain false.

## Implementation and evidence boundary

The previous Stage5e failures remain intact. Its analytic corner cages had exactly unobserved control columns: three corners of one control face collapsed to the ridge origin. Its three failing upper panda supports had no missing columns; their approximation exceeded the unchanged movement limit. These require different repairs.

[Authoring](../../genie3d_api/surfaces/authored_subdivision_v3.py) retains the original centered, column-scaled solve on every observed control. Only exactly zero observation columns receive a source-affine continuation. The affine map fits the source positions against the native stencil's initial cage coordinates. It uses neither clean truth nor the correction target. Initial native-stencil observations must stay bit-exact. This is a new authoring recipe, not a claim that the original regularizer is unchanged. Native tangent projection may activate these controls and must pass full replay and validation.

[Refined atlas](../../genie3d_api/surfaces/refined_atlas_v3.py) wraps the unchanged typed Stage5e atlas with a versioned recipe, source-planning evidence and per-child authoring receipts. Receipts bind source, graph, target, mapping, profiles, control surface, null columns, priors and initial sample hashes. Restore and qualification reconstruct the source prior using a fresh native stencil before the original projection/atlas replay. Format validation alone does not authorize geometry delivery.

Panda planning starts from the original nine overlapping supports. Source-to-itself approximation pressure uses the original target-RMS, target-max and movement limits. The worst inadequate support splits along its longest physical source-coordinate axis; each child extends ten percent of the parent width across the midpoint. Both children together cover the parent. Deterministic refinement stops at adequate source fits or sixteen leaves, the existing atlas format limit. Failed leaves remain explicit. Car and both analytic controls retain their nine original supports to isolate the continuation repair. Planning never reads the correction target or clean truth.

Existing representation, projection, atlas, intent and organic kernels and profiles remain unchanged. Development tests exposed scipy's sparse absolute-value helper canonicalizing native duplicate stencil entries; checking a copy preserves the exact native summation order. The strict exactness check remains in place.

## Frozen protocol

[Authoring profile](SURFACE_V3_STAGE5F_PROFILE.json), [owned task](tasks/2026-11-12-surface-v3-stage5f.md). Declaration98bb345192f384341dfe527ffb49e12f5c8f5694; implementation2f9a6271853bbddcba68876324f831fad07917be before measurement. The exact four Stage5e source meshes, upstream targets, global permissions, graph, cameras, protected detail and complete scoring cohorts are retained. These are development regressions, not fresh held-outs.

Acceptance remains at least95%eligible coverage, movement at most0.001extent, overlap disagreement and ownership-seam displacement jumps at most0.0005extent. Representation target-RMS0.0001extent/target-max0.0005extent, bounded native projection, at least50%analytic core truth-RMS reduction, collar nonregression and all original detail/reference/sample checks remain unchanged. All uncovered/source-fixed vertices remain in the scoring cohorts. Full-parent canonical/Float32 native defects, topology/cavity signs, motion orientation, contact clearance, native persistence, exact locks/indices and GLB export gate qualification. Real objects retain original asset bytes until real-shape quality is established independently.

No app/model/restart, inference or user-project mutation. Host-RAM telemetry is passive; reservation zero, no guessed admission or quality cutoff. Actual allocation failures propagate normally.

## Results and verification

All201regression tests pass257.185s, including9new authoring/refinement tests. The freeze completed237.871313s with peak sampled worker-tree RSS349229056bytes, minimum available RAM137789440bytes, zero reservation and zero telemetry errors. All measured outcomes below retain the frozen settings and every failed case.

- Panda:9of16charts fit;6627of8345eligible vertices covered79.412822%, versus6180/8345(74.056321%) previously.447more vertices covered;1718uncovered remain in the denominator. Seven failures exactly match the source-only inadequate leaves: four target-approximation errors and three movement-envelope errors. Partial output satisfies lock, overlap, seam and movement limits but misses95%coverage; full aggregate/quality/reference/replay/export qualification is not run after that rejection. The exact original is delivered.
- Car hood:9of9charts,2307/2307eligible vertices covered100%. Full native/replay/topology/contact/locks/export/reference checks pass. Result hashde4841800d6d7a1b3292851c3dbf7e5abfe1aab1980282940e694ff45bc8aa81 is exactly the Stage5e geometry. Real-shape improvement is still unapproved; exact original asset delivered.
- Analytic A, a-dev-73129:9of9charts fit,3745/3751covered99.840043%,6uncovered retained. Source-mapped mesh passes full structure, protection, reference, export, native replay and unchanged truth/sample gates. Core error reduction78.417703%, collar37.383902%, on all2739core/1012collar vertices. Qualified controlled mesh delivered within the experiment. This does not qualify an unrestricted editable cage.
- Analytic B, b-held-429293:9of9charts fit,3370/3388covered99.468713%,18uncovered retained. The repaired corner passes native projection/local gates, but the aggregate seam jump0.0010907152253487762 exceeds the unchanged0.0010214088255101855bound by6.785373%. Worst edge[35049,35052] lies between chart-1-0 and chart-0-0, with both endpoints strongly supported; this is not simply an uncovered endpoint. Coverage/movement/overlap/locks pass, seam fails. Full-parent/native replay/quality/reference/export gates after this rejection are unrun. Exact original delivered. Independently reconstructed Float32-rounded partial diagnostic scores76.032267%core/33.738504%collar recovery on all1738core/1680collar vertices do not override rejection or establish export/quality qualification.

Both old analytic degenerate face63 failures are repaired. However, continuation of exact-zero columns leaves **weak but nonzero columns unchanged**, including extreme extrapolated controls. The measured corner-cage extents are53.091216 for A versus source2.214929, and2137.029831 for B versus source2.042818. A control70 has observation-column norm2.36555e-6; B control0 has1.34407e-8. Independent comparison proves these observed controls remain exactly the original solve, so the null-column continuation did not create those values. The current contract validates the source-mapped triangular result, not the entire surface outside that mapped domain. These cages are not ready to expose as generally editable surfaces. Source-based stabilization of weak observations is a required follow-up; adding only exact-zero priors is insufficient.

Fixture: [manifest](../../output/verification/surface-v3-stage5f-fixture-20261112-a/fixture.json), SHA2560b3e8331d4ff6879aedbf3d454ced360d6104fabe03fb3b9464b994ad51ce0ce. The fixture reuses8earlier valid-input native audit records; they are not8new audits. The final run took648.696629s, peak sampled worker-tree RSS814088192bytes, minimum available RAM275660800bytes, reservation0. One telemetry sampling error was nonblocking; no allocator/native geometry failure was attributed to RAM. Tests and diagnostic work overlapped parts of execution, so timing/RAM figures describe these runs, not an isolated performance comparison.

Verification completed:

-201tests pass;8new full-parent native audits pass(car/A, canonical and Float32 source/candidate), plus8reused valid-input audits. Panda/B stop before aggregate audits; no unrun gate is called passing.
-8representative native/Python/actual TypeScript-in-Node evaluator comparisons pass at grids4and7(car/A endpoint cages); numeric differences zero. This is not interactive browser qualification.
-36native child fields and all4aggregate geometry hashes independently reconstructed from saved C++ positions without atlas fit/restore/blend. Original solve, observed controls, null-column source priors and initial sample exactness independently recomputed for all36children.
-All source/GIG/profile/code/assets, exact prior target/cohort bytes, whole planned-support union, original permissions, native replay/export for the2completed cases and all delivery choices independently verified. Panda6418core/1927collar and54inner-shell vertices remain exact; no failed/source-fixed point is removed from scoring.
-6specific measured negatives pass: coverage, global-permission escape, stale source, stale authoring target binding, tampered affine-prior evidence and changed initial-sample hash; every negative delivers the original bytes.
-3review figures inspected, including a separate weak-control extrapolation plot so source-mesh rendering cannot hide unsupported cage behavior.

[Final run](../../output/verification/surface-v3-stage5f-final-20261112-a/report.json), SHA256f91fdac3212f96c718e1ff68be1af30a1dbacc3b16495ca5c10e25247ca985bc.
[Independent evidence](../../output/verification/surface-v3-stage5f-20261112-checkpoint/independent-evidence.json), [failure diagnosis](../../output/verification/surface-v3-stage5f-20261112-checkpoint/failure-diagnosis.json), [authoring negatives](../../output/verification/surface-v3-stage5f-20261112-checkpoint/authoring-negatives.json).
[Coverage/geometry](../../output/verification/surface-v3-stage5f-review-20261112-a/atlas-coverage-and-geometry.png), [complete-cohort quality](../../output/verification/surface-v3-stage5f-review-20261112-a/controlled-quality.png), [weak-control extrapolation](../../output/verification/surface-v3-stage5f-review-20261112-a/weak-control-extrapolation.png).

## Updated project outline and remaining stages

0. Audit/design and RAM-policy repair: complete for the audited scope.
1. Immutable-source analysis: foundation complete; recognition breadth remains incremental.
2. GIG: versioned source/evidence/protection/persistence foundation complete; preserve-only graph decisions do not authorize correction.
3. Mechanical correction: qualified for the measured controlled cylinder scope.
4. Organic correction: qualified for the measured analytic families; independent real-object quality remains open.
5. Feature-guided representation: local projected fidelity and mixed separate-shell controls qualify; original local charts and connected car hood pass structural checks. Stage5f repairs the exact-zero-column collapse, qualifies one analytic source-mapped mesh and improves panda coverage, while exposing a B seam failure and unstable weakly observed controls. Broad coverage and general editable cages remain unqualified. Attachment remains source-relative C0 triangular geometry, not derivative-continuous whole-object SubD.
6. Product integration: pending capability-gated jobs/API/editor, source/GIG/geometry history, Keep/Discard, save/reopen/export/old-project compatibility, appearance updates, cancellation/actual allocation failures and generation/Fusion/batch compatibility.

**Recommended next step — Stage5g: source-prior fitting and seam repair.** First stabilize weakly observed controls using an explicitly versioned source-based regularization recipe; this will intentionally change the observed fit objective, unlike this exact-zero-only repair. Select cage resolution or curvature-aligned supports from source-only approximation evidence for the panda. Reconcile transitions between the B native fields under the same global permissions, physical collars and seam limit. Retain both failed stages, every original cohort and all unchanged quality/geometry gates. Freeze the selected method before rerunning these exact cases and before fresh held-outs; do not merely add more tile splits or raise the seam/movement limits.

After that repair, remaining Stage5 work is frozen fresh analytic/transform/noise qualification, broader source/feature generalization, independent real panda/car shape assessment, bounded/editable representation and interactive editor/browser acceptance. Passing preservation or a smoother rendering does not establish real-shape improvement. Product promotion must follow qualification of the actual offered scope.


Reproduce in fresh output directories:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_refined_atlas tests.test_surface_atlas tests.test_surface_real_diagnostic tests.test_surface_assembly tests.test_surface_fidelity tests.test_surface_representation tests.test_surface_organic_family tests.test_surface_organic tests.test_surface_autocorrect tests.test_surface_intent tests.test_surface_v3_analysis tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_relief_diagnostic tests.test_ram_policy
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_refined_atlas_verify.py freeze --output output/verification/surface-v3-stage5f-fixture-NEW
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_refined_atlas_verify.py run --fixture output/verification/surface-v3-stage5f-fixture-NEW --output output/verification/surface-v3-stage5f-NEW
```

Delivery checks pass:4ASTs,373local document links,7new-file whitespace checks, frozen source/assets, semantic authoring-profile equality, review/evidence bindings, exact original bytes and direct old/new car arrays. Context check exits1for255existing/intentional source fingerprints and stale generated inventory only, with no other errors; no broad refresh over unrelated work. The final Guardian receipt is recorded in the task and output/verification/surface-v3-stage5f-20261112-checkpoint/final-checkpoint.json. Source checkpoints use refs/autosave/surface-v3-stage5f-20261112; shared HEAD/index and unrelated work remain intact. No app/model restart or user-project activation was performed.


## Follow-up — Stage5g

[Stage5g report and updated outline](SURFACE_V3_STAGE5G.md): Source-affine-prior fitting stabilizes weak controls; both retained analytic source-mapped meshes qualify(99.84/99.47%coverage,78.51/75.19%core recovery), car100%coverage passes structure. Version2 source-segment feasibility checks canonical and actual exported Float32 limits; first-run rounding failure/source snapshots retained. Panda74.06%coverage fails95%, below prior79.41%partial result; all cohorts/failures retained.211tests,12new+8reused native audits,12numeric evaluator comparisons and6specific negatives pass;33native fields/all4final hashes and90source choices independently verified. Real quality/unrestricted editing/product approval remain open. Next5h source-bound surface-plus-detail representation, then fresh/real/editor qualification and Stage6. This Stage5f result/code/cohorts remain retained unchanged.
