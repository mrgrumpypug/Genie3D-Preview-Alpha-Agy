# Surface v3 Stage 5e — connected source-atlas experiment

Implementation and fixed-profile experiment completed, 12 November 2026. **The car hood atlas passes structural qualification with 100% coverage. Broad atlas qualification fails: panda coverage is 74.06%, and the two analytic regressions reach 94.75%/94.10%, below the unchanged 95% gate.** All four deliveries retain exact original GLB bytes. No real-shape or product approval is claimed. [Task](tasks/2026-11-12-surface-v3-stage5e.md), [profile](SURFACE_V3_STAGE5E_PROFILE.json), [previous real-chart experiment](SURFACE_V3_STAGE5D.md), [proposal](SURFACE_V3_AUTOCORRECT_PROPOSAL.md).

## New representation and scope

`genie3d_api/surfaces/atlas_v3.py` introduces a separate `genie.connected-source-atlas:1` envelope. One source-bound global annotation/GIG/physical collar authorizes movement. Local annotations are subordinate sampling masks, with complete outside-support protection and matching source/GIG/settings. They cannot expand global permission or reinterpret a global pin. The previous Stage 5c assembly contract and all earlier organic/representation/fidelity kernels remain unchanged.

Each local field is a typed projected-SubD representation. Construction and persistence use the actual native evaluator and existing bounded projection. Canonical chart-ID order fixes summation order. Overlapping raw native fields blend through normalized local physical weights, followed by the global physical collar; the already weighted upstream target is unweighted for fitting so the representation applies that global collar once. A local physical collar may sample a globally zero-weight boundary point because regional edge scales differ, but final global zero-weight points always remain exactly at source. Explicit annotation/GIG locks remain exact within each child too.

The envelope retains all nine declared chart outcomes, including abstentions, and the original ordered parent mesh. No triangles are welded, replaced or removed. The resulting shared-vertex triangle mesh has C0 attachment; derivative continuity and a pure whole-object SubD conversion are not established. GIG v1 remains preserve-only, and manual region annotations are not automatic semantic recognition.

The source-only planner uses a fixed 3×3 grid, cell-midpoint centers and 0.30 normalized half-width. An admissible mean source normal supplies a stable chart direction; a source-face-normal hemisphere linear program is the fallback. Existing strict injectivity checks still reject folded/overlapping projections. During unit development, LP-only direction selection tilted a nearly planar chart and produced a degenerate cage. The mean-normal preference fixed that source-frame issue before the frozen benchmark; no measured case, source support or gate was subsequently tuned.

The fixed gates require at least 95% coverage of all current global eligible vertices, movement at most 0.001 object extent, overlap-field disagreement at most 0.0005 extent, and ownership/coverage-boundary source-edge displacement jump at most 0.0005 extent. Uncovered vertices stay at source and remain in coverage/quality denominators. These geometry and format limits are unrelated to RAM admission.

## Frozen evidence

Declaration `c509df77bde51b6a0640d688a0d96a4bd25ecee6` and implementation `a5daa3e823b57cb2084fc8b7f5dec9b90cef722f` precede measurement. Fixture `output/verification/surface-v3-stage5e-fixture-20261112-a/fixture.json`, SHA256 `a5768be4f3bcf6b90dbe996df273fc04a52ce224dc4ae91c4018aeb1467b0024`, binds source/GIG/annotations, targets, profiles, source-only supports/frames, code and input audits. All 36 source charts pass injectivity; all 8 fresh canonical/Float32 input native audits pass.

The original panda uses exactly the previous 8345 eligible weights and 6418 core/1927 collar cohorts. Its unchanged source-only target reproduces hash `a4e3d8eb626eff70a261324f694c92fe81cba083babf00a5292fc070c9ba1386`. Car reuses the Stage 5d broad hood permissions/target. Analytic `a-dev-73129` and `b-held-429293` reuse existing Stage 4c inputs, targets and fixed family scoring cohorts. They are regressions, **not fresh held-outs**; B's historical name does not change that. Its source-dependent physical permissions contain 3388 vertices, while scoring still includes all original 1738 core/1680 collar vertices.

Original assets, earlier failures and all benchmark cohorts remain intact. No code, fit/projection setting, support, source, target or acceptance threshold changes after freeze.

## Results

- **Panda body: rejected.** Six of nine fields fit.6180 of 8345 eligible vertices are covered (74.0563%);2165 remain unsupported. Three upper-row fields exceed the existing movement envelope during base fitting. Source mapping now succeeds, resolving the previous single-chart fold, but representation fidelity remains insufficient. The partial diagnostic keeps global locks and all inner-shell positions exact. It is rejected before whole-atlas native/reference qualification; no partial output is promoted.
- **Car hood: structural pass; real quality unapproved.** All nine fields fit, all 2307 eligible vertices are covered, and 1428 have overlapping field support. Maximum motion is 0.0000633229734 model units, maximum overlap disagreement 0.0000325195267 and maximum boundary-edge displacement jump 0.0000552207727. Native persistence/replay, canonical/Float32 full-parent audits, unchanged 118046 vertices/236128 triangles/onecomponent/Euler −18, component orientation, fans, motion orientation and swept nonincident clearance pass. Locked/exported vertices and triangle indices are exact, unowned reference depths remain exact, and silhouette IoU stays 0.9578233971. This covers the existing hood region, about 1.95% of the entire source vertex count, not the whole car.
- **Analytic A: rejected.** Eight fields fit;3554 of 3751 eligible vertices are covered (94.7481%), with 197 unsupported. The corner `chart-0-0` produces a degenerate control face. Coverage fails the fixed 95% gate even though the shortfall is small. Full original 2739 core/1012 collar diagnostic cohorts show 70.2892%/34.9731% RMS error reduction after Float32 reconstruction, including every uncovered/source-fixed point. These are rejected partial-diagnostic scores, not qualification or delivered improvement.
- **Analytic B: rejected.** Eight fields fit;3188 of 3388 eligible vertices are covered (94.0968%), with 200 unsupported. The same corner fails with a degenerate control face. All original 1738 core/1680 collar diagnostic vertices remain scored; partial-diagnostic reductions are 64.4639%/32.4048%. It also rejects before full aggregate/detail/reference qualification. Neither analytic regression qualifies despite exceeding the separate 50% core error criterion.

Every `delivered.glb` is a byte-exact original. The real references supply preservation evidence, not complete independent 3D truth. No app model, project, API capability or default is activated. The three failed atlases do not receive unrun aggregate checks labelled as passing.

Three measured contract negatives reject for their specific reasons: missing chart coverage, support escaping global permission, and stale source binding. Each retains exact original bytes. Unit tests additionally reject opposed overlapping fields even when their mean movement cancels, corrupted native correspondence and other invalid envelopes.

## Verified causes and next repair

The five failed fits are reproduced independently from saved native basis payloads and the frozen linear systems. All 15 axis solves converge with LSMR stop 2; increasing iteration limits does not address these observed causes.

For the three panda upper patches, there are **no zero basis columns and no degenerate control faces**. Their fitted baked movements are 0.0027513268,0.0020193591 and 0.0042358426, exceeding the 0.0019869356 bound. The upstream target moves the same supports by at most 0.0002437090,0.0002023405 and 0.0002360334 respectively. The representation introduces excess shape deviation; it is not a request for greater correction authority. Smaller or feature-aligned supports and better source fidelity are needed. Do not loosen the movement gate or crop the scoring region.

For both analytic corner patches, controls 71/79/80 have exactly zero basis support at every fitting observation. The centered zero-ridge prior collapses these three controls onto the same regularization origin. Control face 63, with vertices 70/79/80/71, then has exactly zero area. The original triangular input meshes remain valid; this defect belongs to the fitted cage. A source-derived continuation/prior for unobserved controls is a concrete next candidate. It changes authoring/regularization and must be versioned and tested, including the subsequent projection trajectory; it is not an already verified fix or an excuse to remove the cage validity check.

Diagnosis: `output/verification/surface-v3-stage5e-20261112-checkpoint/failure-diagnosis.json`. The diagnostic changes no source, target, threshold, fit or delivered artifact. These two failure mechanisms require separate repairs.

## Tests, replay and review

Twelve new tests cover global locks and an interior fixed vertex, overlapping native fields, order-independent save/load/replay, source/graph/version/mask/settings corruption, missing outcomes/coverage, bounded native correspondence tampering, opposed overlaps, full native rejection, cancellation, actual allocation failures and invalid source chart directions. A native replay with available RAM mocked to zero succeeds. The full 192-test suite passes in 169.536 seconds.

There are 12 new passing native audits:8 input freeze audits and 4 full car aggregate audits. Four endpoint-cage comparisons at two grid scales use actual TypeScript-in-Node/native/Python evaluation; precise position differences are zero. They are representative arithmetic checks on the car atlas's canonical first/last cages, not interactive browser/editor qualification or a claim that all local cages ran those grid checks.

Independent verification reconstructs all 31 successful local fields directly from native worker positions, verifies every child result hash and global permission mask, and rebuilds all four normalized atlas hashes without calling atlas fitting, replay or blending. It confirms exact global locks, car export/replay, all original deliveries, unchanged source/GIG/code/assets, unchanged broad panda cohorts and exact panda inner-shell coordinates. Both rejected analytic diagnostics are scored on their complete original cohorts. Evidence: `output/verification/surface-v3-stage5e-20261112-checkpoint/independent-evidence.json`.

Freeze takes 140.158459 seconds, peak sampled process-tree RSS799109120 bytes, minimum available host RAM189435904 bytes (about 181 MiB), reserve 0 and no telemetry errors. The final run takes 534.576616 seconds, RSS803741696 bytes (about 766.5 MiB), minimum available 1040850944 bytes, reserve 0. One telemetry sampling error is counted; it does not affect admission or results. There is no arbitrary available-RAM cutoff, wait, abort or quality reduction.

Final run: `output/verification/surface-v3-stage5e-final-20261112-a/report.json`.

- [Atlas support, uncovered points, movement and matched geometry](../../output/verification/surface-v3-stage5e-review-20261112-b/atlas-coverage-and-geometry.png).
- [Complete-cohort analytic diagnostic scores](../../output/verification/surface-v3-stage5e-review-20261112-b/controlled-quality.png).
- [Car matched original/proposal/support views](../../output/verification/surface-v3-stage5e-final-20261112-a/car-hood/matched-views.png).

Review metadata binds figures to native reconstructions, envelopes, case reports and the frozen run. Original review-a is retained; review-b marks uncovered eligible points explicitly. Motion magnitude and untextured smoothness do not establish real-shape accuracy.

## Updated outline and remaining stages

0. **Audit/design — complete.** Source retention, evidence boundaries and the host-RAM policy established.
1. **Immutable-source analysis — foundation complete.** Source maps, hypotheses, risks and uncertainty; wider recognition remains incremental.
2. **GIG — foundation complete.** Versioned source/evidence/protection/persistence; preserve-only graph decisions do not authorize correction.
3. **Mechanical correction — qualified controlled scope.** Dense low-noise cylinder cases pass; unsupported cases retain source.
4. **Organic correction — qualified controlled family.** Independent real-object quality remains open.
5. **Feature-guided representation — local fidelity and mixed separate-shell controls qualified; original local charts and a connected hood atlas structurally verified.** Stage 5e broad atlas qualification fails on coverage. C0 source-preserving composition works within the car hood scope; general connected coverage is not ready.
6. **Product integration — pending.** Capability-gated jobs/API/editor; source/GIG/geometry history, Keep/Discard, save/reopen/export/old projects, appearance updates, cancellation/actual allocation failures and existing generation/Fusion/batch compatibility. Promotion must follow qualification of the actual scope.

**Recommended next step: Stage 5f, bounded cage-fidelity repairs.** Version a source-derived prior/continuation for unobserved controls and a source/feature-guided refinement of the three failing panda upper supports. Keep this fixed-grid run and every failed case as baselines. Freeze the revised method before rerunning these exact inputs/cohorts and before fresh analytic cases; retain 95% coverage, movement, quality, topology/contact, source locks and native persistence gates. Rejected or source-fixed vertices must stay in the original cohort scores. After that, finish independent real-shape and interactive editor/browser acceptance, then Stage 6 integration. Raising movement tolerances, removing a bad corner or reducing the benchmark region is not the recommended repair.

Reproduce in fresh directories:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_atlas tests.test_surface_real_diagnostic tests.test_surface_assembly tests.test_surface_fidelity tests.test_surface_representation tests.test_surface_organic_family tests.test_surface_organic tests.test_surface_autocorrect tests.test_surface_intent tests.test_surface_v3_analysis tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_relief_diagnostic tests.test_ram_policy
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_atlas_verify.py freeze --output output/verification/surface-v3-stage5e-fixture-NEW
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_atlas_verify.py run --fixture output/verification/surface-v3-stage5e-fixture-NEW --output output/verification/surface-v3-stage5e-NEW
```

Delivery checks pass: 3 source ASTs, 344 local document links, 6 new-file whitespace checks, frozen code/assets/review/diagnosis bindings, unchanged original bytes and 3 reviewed figures. Context check exits 1 for 252 broad existing/intentional source-fingerprint differences (250 baseline plus the atlas module/test) and stale generated inventory, with no other errors. No broad fingerprint refresh is performed over unrelated work.

The Guardian recovery receipt is recorded in the task and `output/verification/surface-v3-stage5e-20261112-checkpoint/final-checkpoint.json`. Named ref: `refs/autosave/surface-v3-stage5e-20261112`. Shared HEAD/index and unrelated working changes are preserved. No app/model was restarted; no task-owned worker remains.


## Follow-up — Stage5f

[Stage5f report and updated outline](SURFACE_V3_STAGE5F.md): Source-guided exact-zero-column repair/native authoring replay and source-only adaptive supports delivered.201tests pass. Car100%coverage remains structurally valid; analyticA99.84%coverage qualifies source-mapped mesh(78.42%core recovery). Panda79.41%coverage fails95%; analyticB99.47%coverage fails unchanged seam limit.36native fields/all4hashes independently verified,8new+8reused native audits/8numeric evaluator comparisons/6specific negatives pass. Weak nonzero columns retain extreme extrapolated cage controls; unrestricted editable cages, real quality and product approval remain false. Next5g source-prior stabilization/fit capacity/seam repair, then fresh/real/editor qualification and Stage6. The Stage5e failed cases, code, frozen assets, source cohorts and thresholds remain intact.
