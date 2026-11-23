# Surface v3 Stage 5b — Representation fidelity

**Follow-up:** [Stage5c mixed assembly/current outline](SURFACE_V3_STAGE5C.md) now qualifies all 3 mixed arrangements and rejects all 7 negatives with source retained. Stage5d original panda/car real-mesh qualification is next; the Stage5b local fidelity results below remain unchanged.

Completed scoped experiment, 12 November 2026. **All eight cases qualify, including both fresh held-outs.** Core error reduction is 79.75–88.55%, above the unchanged 50% requirement, with exact protected detail and source locks. This qualifies the tested local fitting method; broader Stage5 and product acceptance remain open. [Owned task](tasks/2026-11-12-surface-v3-stage5b.md), [Stage5 failed-quality baseline](SURFACE_V3_STAGE5.md), [proposal](SURFACE_V3_AUTOCORRECT_PROPOSAL.md).

## Change and scope

Stage5's local surface fit used the noisy source XY projection as fixed surface parameters. Even when the fitted surface is geometrically close to the clean surface, evaluation at those parameters can retain a tangential component of the input's normal noise. Stage5b tests a different correspondence: bounded projection of each permitted source point onto the fitted surface using the native evaluator's position and tangent derivatives.

The new `genie3d_api/surfaces/fidelity_v3.py` first calls the unchanged Stage5 fit, then performs five local Gauss–Newton parameter updates. Each update solves the two-dimensional tangent least-squares problem against the **source point**, not the clean truth. It rejects singular tangents, parameter displacement beyond the declared 0.1-cell bound, departure from the interior chart domain, nonconvergence, excessive physical movement or excessive deviation from the upstream qualified target. It never clips a failed displacement into apparent success. Source-derived parameters and fitted geometry are the only geometric inputs; truth, noise labels and fixture family names do not enter the engine.

The output still uses the original fixed source weights and triangle indices. Exact zero weights preserve the GIG hard locks/rejected supports, annotation protection, exterior and attachment boundary. The transition collar remains source-bound. No control-point pinning is substituted for preservation of evaluated source positions. This is local, stationary projection within a bounded chart; it does not prove global closest points, derivative-continuous seams or a whole-object pure SubD reconstruction.

The separately versioned `genie.projected-source-subdivision:1` envelope nests the complete, unchanged v1 representation, a strict projection profile, refined native face parameters and the final result digest. Save/load validates source/graph/frame, permissions/weights, versions/keys, native parameter ranges and displacement bounds. Restore reruns all native projection steps, verifies the nested v1 result, compares every refined parameter exactly and checks the final canonical assembly digest. Changed controls or altered saved correspondences cannot replay under stale hashes. The canonical source is still required. GIGv1 remains preserve-only; no product editing or archive capability is implied.

Stage5's v1 code, prior failed runs, organic engine, generator, acceptance thresholds and target artifacts remain unchanged. There is no host-RAM reserve/admission/wait/quality cutoff; actual allocation failures and cancellation propagate without publishing a project result.

## Selection and fresh controls

[Projection profile v1](SURFACE_V3_STAGE5B_PROFILE.json) and both fresh seeds/transforms were declared in the task at checkpoint `19ed0e870b2568c0452e6c6e4031295b302e282a`, before construction. Development used only `a-dev-73129` and `a-dev-94321`; the other four old cases are retained regressions and were not used to choose projection settings.

With the initially declared settings, the development core RMS recovery was 84.9298% and 84.9234%; collars improved 39.3085% and 37.6583%. Maximum parameter movement was about 0.0028 cells, within the declared 0.1 bound. There was no alternative-method search or profile tuning. These were preliminary development scores, not native/detail/reference qualification or held-out success.

Selected source checkpoint `c967ae02e94e2e0057ec593f36e864ab9d36afac` and selection manifest SHA256 `c0c08a8703a25c4605833b77deaad93a2a21a7b6716437616e8ed0d90c7faef3` were saved before any fresh geometry was generated or old held-out projection result was examined. The manifest binds the exact source and both profiles. The fresh [fixture profile](SURFACE_V3_STAGE5B_FRESH_PROFILE.json) preserves the existing analytic geometry/protected details/noise amplitude and declares:

- Family A, seed651373, rotation[9,-21,16]degrees, scale0.9, translation[0.18,-0.11,0.27].
- Family B, seed762401, rotation[-13,19,-28]degrees, scale1.2, translation[-0.23,0.16,-0.12].

Every fresh truth/noisy source is audited in canonical and Float32 form **before** correction. Historical invalid panda sources1103/2909 remain no-proposal negatives. No reseeding, invalid-positive exclusion, relaxed protection or changed quality gate is allowed. The unchanged organic engine must first qualify each fresh target independently; an upstream failure remains a failed control rather than authorizing a representation fit.

## Final results

Final protocol SHA256 `aff8720f3ba63e7a91560a08c53d8fb6f891aed5843d6c3d647f5d5a9e6e4fb0` binds all eight inputs/qualified upstream targets and the already-selected source/profiles. No engine, parameter or quality-gate change followed that freeze. The two fresh cases use new noise seeds/transforms on the same two analytic families; they do not demonstrate an unseen shape family or generated-mesh generalization.

- a-dev-73129: core 84.93%, collar 39.31% error reduction.
- a-dev-94321: core 84.92%, collar 37.66% error reduction.
- a-held-207071: core 88.55%, collar 40.60% error reduction.
- a-held-318211: core 85.64%, collar 38.70% error reduction.
- b-held-429293: core 79.75%, collar 35.08% error reduction.
- b-held-540361: core 83.78%, collar 36.02% error reduction.
- **Fresh** a-fresh-651373: core 84.02%, collar 37.60% error reduction.
- **Fresh** b-fresh-762401: core 84.78%, collar 34.42% error reduction.

All eight pass the exact canonical/native save/load replay, protected/exterior/triangle-index preservation, source/graph immutability, topology/fans/volume, canonical and Float32 orientation trajectories, all-shell clearance, target-approximation and independent two-scale triangle sampling, fixed protected first-hit depth and reference silhouette gates. No failed case was excluded or reseeded. Historical invalid panda sources remain rejected before fitting, for both fixture sets.

All **32 final native assembly audits pass**. Fresh fixture/upstream qualification contributes another16positive native passes and4expected invalid-panda input failures:52new audits total,48positive passes/4expected negative failures. The **16 two-scale actual TypeScript-in-Node/native/Python comparisons pass**; precise position differences are zero. This does not qualify an interactive browser workflow. Maximum refined parameter displacement is0.003739cells against0.1allowed; final tangent stationarity is at most2.55e-16of object extent against1e-6required.

**161 regressions pass in86.660seconds**, including8new fidelity tests. Fresh source freeze takes109.425948seconds/782127104bytes peak sampled treeRSS; fresh unchanged-organic target qualification takes66.081360seconds/447832064bytes. Final eight-case fitting takes357.475741seconds/621740032bytes (592.9MiB). All resource receipts reserve **zero host RAM**; available-memory telemetry never controls admission or quality.

Independent verification reconstructs all eight canonical assemblies directly from the saved native worker positions and reproduces every exact result hash. It checks source/graph/protocol/target/envelope/NPZ/GLB bindings, exact locked exports and independently recomputed frozen core/collar scores. For all six old cases, the nested fixed-parameter result hashes match the original failed Stage5 results exactly: the new correspondence step supplies the improvement, without silently replacing the base fitter. Evidence: `output/verification/surface-v3-stage5b-20261112-checkpoint/final-evidence.json`.

Final outputs: `output/verification/surface-v3-stage5b-final-20261112-a/`; report SHA256 `93f59ec8ea65791659a12d83285b63ce659b8fe3de70eea7425b6cad145dd28f`. Fresh fixture/targets are in `surface-v3-stage5b-fresh-fixture-20261112-a` and `surface-v3-stage5b-fresh-targets-20261112-a` under the same verification root. Four inspected figures in `surface-v3-stage5b-review-20261112-a` compare all8recovery scores, matched truth/source/target/fixed/projected views for a development and fresh case, and a common-core error histogram. Overview differences are subtle; quantitative correspondence/depth checks carry the quality claim. Review metadata binds figures to the run/candidate hashes.

## Acceptance and verification

All six prior Stage5 failures and both fresh controls must pass the same 50% frozen-core RMS recovery gate, collar nonregression, exact protected/exterior/connectivity and save/load/native replay, canonical/Float32 whole-assembly topology/fan/volume audits, continuous linear triangle path orientation, conservative all-shell clearance, fixed protected first-hit depth and synthetic reference silhouette checks. All pins/abstentions remain in the frozen cohorts. Target RMS/max error and maximum movement keep the Stage5 thresholds.

At two independent triangle sampling counts, 2048 and 8192, matched barycentric positions on changed assembly triangles compare exported geometry to truth/target. The actual existing TypeScript evaluator runs in Node at native grid resolutions4/7, checking1600/4096positions per cage against native/Python values and Float32 rounding bounds. This is numerical evaluator evidence, not an interactive browser/editor acceptance test. Triangle audits and finite sampling are scoped floating-point checks; they do not certify an unsampled exact solid or arbitrary limit surface.

Eight new tests exercise an oblique plane with known normal noise (projected correspondence must beat fixed parameters), exact locks/connectivity, native save/load replay, altered bounded parameters, changed nested controls/result hashes, stale/unsupported formats and bindings, singular tangents, displacement-bound rejection, cancellation, actual OOM and zero available-memory telemetry. A passing suite alone is insufficient to qualify the eight benchmark cases.

## Updated outline and next step

0. Audit/design — complete.
1. Immutable-source analysis — foundational geometric evidence/source mapping complete; broader recognition remains incremental.
2. Durable GIG — source/evidence/support/protection and preserve-only persistence foundation complete.
3. Mechanical correction — scoped dense/low-noise cylinder proof qualified; coarse cases preserve.
4. Organic correction — controlled valid-source analytic family qualified; independent real-panda accuracy and nonuniform-mesh generalization remain open.
5. Feature-guided representation — infrastructure and local source-bound fidelity now qualify on8explicit-chart analytic controls, including2fresh cases. The old failed baseline remains recorded. Mixed/mechanical layouts, multi-chart joins, continuity beyond C0, automatic charts, real-object fitting and actual browser/editor workflow remain open.
6. Product integration — explicit capabilities/jobs/API, decision review/edit/history/Keep/Discard, project save/reopen/export and material/generation/Fusion/batch compatibility remain pending, followed by real-object acceptance.

**Recommended next step: Stage5c, mixed-region assembly.** Combine one qualified mechanical correction and one organic fitted region with explicit disjoint source support, fixed protected/attachment borders and a whole-assembly validator. Test overlapping permissions, conflicting constraints, near-contact rejection, persistence replay and safe whole-assembly fallback. Then qualify chart/protection and independent body accuracy on original panda/car meshes before promoting their product paths. Continuity beyond C0 and automatic chart discovery are separate work, not implied by this local result.

Passing these explicit-chart analytic controls cannot approve real-panda quality, automatic intent/chart recognition or product integration. Stage6 remains pending. No existing production gate is weakened by this offline experiment.

Reproduce into fresh directories:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_fidelity tests.test_surface_representation tests.test_surface_organic_family tests.test_surface_organic tests.test_surface_autocorrect tests.test_surface_intent tests.test_surface_v3_analysis tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_relief_diagnostic tests.test_ram_policy
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_organic_family_verify.py freeze --profile docs/agent/SURFACE_V3_STAGE5B_FRESH_PROFILE.json --output output/verification/surface-v3-stage5b-fresh-fixture-NEW
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_organic_family_verify.py run --fixture output/verification/surface-v3-stage5b-fresh-fixture-NEW --output output/verification/surface-v3-stage5b-fresh-targets-NEW
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_fidelity_verify.py freeze --fixture output/verification/surface-v3-stage4c-fixture-20261112-a --targets output/verification/surface-v3-stage4c-final-20261112-a --fresh-fixture output/verification/surface-v3-stage5b-fresh-fixture-NEW --fresh-targets output/verification/surface-v3-stage5b-fresh-targets-NEW --output output/verification/surface-v3-stage5b-protocol-NEW
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_fidelity_verify.py run --protocol output/verification/surface-v3-stage5b-protocol-NEW/protocol.json --output output/verification/surface-v3-stage5b-NEW
```

No app/model/restart/project mutation or arbitrary host-RAM guard occurred. Final maintained-document/context checks and the named recovery checkpoint are recorded in the task and external receipt; unrelated working-tree/index contents are retained.

Final delivery checks pass for three source ASTs,347local maintained-document links,seven new-file whitespace checks, original panda GLB bytes and all selected-source/profile/review/run/candidate bindings. Context check exits1for247broad existing/intentional source-fingerprint differences and stale generated inventory only; no other errors and no broad refresh. Named recovery ref: `refs/autosave/surface-v3-stage5b-20261112`; exact final commit and unchanged shared HEAD/index receipt: `output/verification/surface-v3-stage5b-20261112-checkpoint/final-checkpoint.json`. No task-owned process remains.
