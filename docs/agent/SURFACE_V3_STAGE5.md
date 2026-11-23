# Surface v3 Stage 5 — Local source-bound representation

**Follow-up:** [Stage5b fidelity/current outline](SURFACE_V3_STAGE5B.md) now qualifies8explicit-chart controls, including2fresh cases, with79.75–88.55%core recovery. Its Stage5c recommendation supersedes the historical next step here; the original0/6Stage5 results below remain unchanged evidence.

Experiment delivered on 12 November 2026. **Representation infrastructure passes; shape-quality qualification is 0/6. Stage 5 remains open for quality, and Stage 6 must not be promoted.** [Owned task](tasks/2026-11-12-surface-v3-stage5.md), [architecture proposal](SURFACE_V3_AUTOCORRECT_PROPOSAL.md), [Stage4c baseline](SURFACE_V3_STAGE4C.md).

## What is implemented

`genie3d_api/surfaces/representation_v3.py` connects GIG protection and the existing pinned OpenSubdiv evaluator to an **offline, local source-relative surface representation**. It fits a caller-supplied experimental target. It does not interpret a graph's preserve decisions as correction permission.

The existing `rebuild_v2.fit` does not enforce GIG hard pins. Passing the graph to that inverse fitter would not establish preservation. This adapter therefore reuses the v2 native basis/evaluator with a separate constrained assembly contract; existing v2 source/defaults remain unchanged. ReQuad's whole-object layout is not invoked.

The representation comprises the immutable ordered source mesh, source/frame/units binding, graph digest, annotation and permission profile, explicit checked source chart, an 81-control Catmull–Clark surface, fixed source blend weights and target/result digests. The canonical JSON envelope has its own schema/version, `genie.source-relative-subdivision:1`; GIG v1 and old surface metadata retain their meanings.

For each permitted source vertex, the adapter evaluates its mapped fitted point and applies `source + weight * (fitted - source)`. Every other vertex stays exactly at source. The permission planner independently reconstructs the allowed support, eroded attachment boundary, transition collar, hard graph preservation/fixed-position constraints, rejected-region locks and annotation protection. An incompatible hard target rejects. No triangle indices or neighbor positions change. Protected interior points also have zero weight, independent of the fitted surface.

This is **C0 source attachment with retained triangle geometry**, not an exact analytic join, derivative-continuity guarantee, pure SubD conversion, automatically inferred layout or new editing capability. The original source is required for replay. The fitted cage boundary is not the assembly seam. An unused control-cell ring keeps mapped samples away from the evaluator's rounded open boundary.

Charts are explicit caller inputs, not semantics from fixture labels in the engine. Binding and mapping are reproducible from source coordinates; duplicate projections, singular/folded charts and positive-area projected triangle overlaps reject, including separate sheets with distinct projected vertices. This intentionally cannot represent arbitrary wraps, overhangs or whole mechanical assemblies.

The sparse fit uses centered coordinates and right-column scaling of the complete least-squares system, including the ridge rows. It retains the declared target, regularization, tolerances and iteration bound. It does not change settings based on host-memory telemetry. Save/load checks strict canonical JSON, unknown fields/versions, source/graph/frame identity, exact mapping/weights/topology and supported evaluator metadata. Replay reruns the native evaluator and verifies the exact canonical assembly hash. These hashes detect changed content; they do not grant geometric or product approval to arbitrary controls.

## Frozen experiment and retained numerical failure

[Profile v1](SURFACE_V3_STAGE5_PROFILE.json) was declared before benchmark measurements: eight cells per axis, ridge1e-8, solver tolerance1e-12/600iterations, maximum motion0.001extent, target RMS0.0001extent/max0.0005extent, frozen-core truth recovery at least50percent and collar nonregression. Fixed source constraints, native canonical/Float32 whole-assembly validity, linear path orientation/clearance, detail/reference preservation, representation roundtrip and independent two-scale triangle sampling are mandatory.

The six inputs and targets are the previously qualified Stage4c cases, including its transformed/second-family cases. **All six are Stage5 regressions, not fresh Stage5 held-outs.** No clean truth is supplied to the engine. The diagnostic verifies frozen source assets and prior target qualification receipts/hashes before fitting, then binds exact code/profile/inputs in a protocol.

The first frozen implementation `a18c846032937c78fb19119511fdc37dedc7c7a3` and protocol `7d017e9fc3a7531f705e24c617bf43ffad52424acc865b41f854f2731c801303` rejected all6cases at solver nonconvergence, before any candidate quality/native qualification. Source was retained. The run remains at `output/verification/surface-v3-stage5-final-20261112-a/`:19.691887seconds,253898752bytes sampled treeRSS, zero reserve. It is not a passing experiment.

A source/target-only numerical postmortem of the first system found column norms0.00039172255..5.80628625; LSMR hit stop7/600iterations. Right scaling of that **same** system converged stop2/185iterations; the reported condition estimate fell929.83→11.24. No truth/body quality score was inspected to select this repair, and no target, regularizer, acceptance gate or profile parameter was changed. The failed run and postmortem are retained. This is an explicit implementation repair after a failed freeze, not an unchanged-first-run success claim.

Repaired source `7da9b36a9b351fc070532a58178845963814e0e8` and protocol `1fc26ef3187c462ebdca11c8cb22899570aca91cad75e0c7a8b13f4fce0c708c` were frozen before geometry/quality evaluation. The final run is `output/verification/surface-v3-stage5-final-20261112-b/`. No subsequent fitting/quality tuning is permitted in this experiment.

## Measured result

All six repaired fits converge and pass exact canonical save/load/native replay, hard locks/exterior/connectivity, canonical and Float32 assembly topology/fans/orientation/contact, protected first-hit depth and synthetic reference silhouette checks. All **24 native mesh audits pass**. All **12 two-scale native/Python/TypeScript comparisons pass**, with maximum native-to-Python and precise TypeScript-to-Python position differences both zero. Float32 buffers pass the separately declared rounding bound.

Nevertheless, none reaches the unchanged 50% frozen-core RMS recovery gate:

- a-dev-73129: core 35.61%, collar 25.70% improvement.
- a-dev-94321: core 35.86%, collar 25.23% improvement.
- a-held-207071: core 35.84%, collar 25.01% improvement.
- a-held-318211: core 34.36%, collar 24.23% improvement.
- b-held-429293: core 45.32%, collar 28.18% improvement.
- b-held-540361: core 46.72%, collar 28.48% improvement.

All target-approximation bounds and both independent triangle-sampling checks pass. Local target RMS is 0.00005504–0.00007080 of object extent, within the declared 0.0001 bound, but that is insufficient to retain the earlier Stage4c quality. The fitted representation introduces approximation error relative to the qualified triangle targets, whose core recovery was 57.97–66.88%. Lower source error and exact details therefore do not justify approving this representation. **All six decisions preserve the source; prior Stage4c mesh artifacts remain untouched.** No failed case was excluded and no quality parameter was tuned after measurement.

Final run: 225.438147 seconds, 612,376,576 bytes (584.0 MiB) peak sampled process-tree RSS, zero reserved host RAM. Minimum available-memory telemetry was 1,733,722,112 bytes, below the historical 2 GiB guard; it did not block or alter the run. Telemetry sampling is not an allocation limit.

**153 focused regressions pass in 75.455 seconds**, including the 12 new representation tests. Independent delivery verification reconstructs every assembly directly from the saved native worker positions, reproduces the exact result hash, verifies source/graph/protocol/target/envelope/NPZ/GLB bindings and exact locked exports, and recomputes every frozen core/collar score. Evidence: `output/verification/surface-v3-stage5-20261112-checkpoint/final-evidence.json`. Final run report SHA256: `f64f251026309f3ce34684ca7ff9558d8614eee4d2b2b7e6e20706598cd3a892`.

Four review figures in `output/verification/surface-v3-stage5-review-20261112-b/` were inspected: six-case Stage4c/Stage5 recovery comparison, matched four-way views for families A/B, and a common-core error histogram. Overview geometry/details appear preserved; the quantitative chart/histogram exposes the lost improvement. Review metadata binds the figures to the final run and candidate GLBs.

## Verification contract

- Canonical JSON save/load plus fresh native source-map evaluation must reproduce exact vertices/hash. Canonical and exported Float32 fixed vertices, source connectivity and graph/source identity remain exact.
- Full source/candidate canonical and Float32 native mesh audits, closed component/Euler/volume/fan checks, analytic signed-area minima over each linear triangle trajectory and conservative all-shell clearance apply to the actual baked assembly.
- The actual existing TypeScript evaluator runs in Node against native bases at two regular-grid scales, resolutions4and7:1600and4096samples per fitted cage. This verifies evaluator arithmetic and Float32 buffers, **not an interactive browser/editor workflow**. Native worker positions, Python sparse evaluation and TypeScript precise positions must agree; normals must be finite/nonzero.
- Independent fixed-seed area-weighted samples at2048and8192points on changed source triangles compare actual exported triangle geometry against paired truth/target at matched barycentric coordinates. Finite samples do not prove unsampled limit-surface validity; output geometry is the fixed triangle assembly. Per-vertex target maximum also bounds corresponding barycentric displacement on each triangle.
- The pre-existing frozen core/collar IDs retain all hard pins and abstentions in their score. Exported core needs at least50percent RMS recovery; collar error cannot regress beyond source serialization floor. Frozen protected first-hit depth arrays and reference silhouettes remain mandatory.
- Failures preserve the source. Offline attempts/representations stay review artifacts and never replace a project mesh. Actual allocation errors and cancellation propagate; no guessed host-RAM reserve/admission test exists.

Twelve targeted tests cover real native replay, exact source locks/topology, an explicit interior graph pin and conflicting target, stale source/graph/frame/version, corrupt mappings/weights/cage metadata, changed-control result hashes, folded/overlapping sheets, transactional failure/cancellation, actual allocation failure, strict JSON and zero available RAM. The earlier unscaled implementation passed152regressions but failed all benchmark solves; test success alone was correctly insufficient.

## Updated outline and remaining work

0. Audit/design — complete.
1. Immutable-source geometric analysis — foundation complete; broader automatic recognition remains incremental.
2. Durable GIG — preserve-only source/evidence/support/protection foundation complete.
3. Mechanical correction — scoped dense/low-noise cylinder proof qualified; coarse cases preserve.
4. Organic correction — controlled valid-source analytic family qualified. Panda structural/protection evidence remains; independent real-body improvement and broader/nonuniform mesh generalization remain unapproved.
5. Feature-guided representation — local source-bound adapter and offline persistence implemented and structurally qualified, but **0/6 quality qualification**. Stage 5b must improve approximation fidelity before expansion. Mixed analytic/SubD layout, mechanical fitting, automatic charts, continuity beyond C0, real-object qualification and actual browser/editor workflow remain open.
6. Product integration — pending: explicit capabilities/jobs/API, decision review and edits, history/Keep/Discard, project save/reopen/export, material lifecycle and generation/Fusion/batch compatibility, followed by real-object acceptance. Preserve originals on every rejection/failure.

**Recommended next step: Stage 5b, local representation fidelity.** Investigate smaller or adaptive charts and source-corresponded derivative/residual constraints that retain the qualified mesh's improvement. These are proposals, not proven fixes. Use development cases to select the method, retain every current failed regression, freeze parameters and declare fresh Stage5 held-outs before final qualification. Keep the same source/protection/topology/detail/contact and 50% quality gates. Do not skip to Stage6 or use a structurally valid cage as evidence of body accuracy. Real-panda quality and nonuniform generated-mesh generalization still require independent acceptance before their product paths can be enabled.

Reproduce using fresh output directories:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_representation tests.test_surface_organic_family tests.test_surface_organic tests.test_surface_autocorrect tests.test_surface_intent tests.test_surface_v3_analysis tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_relief_diagnostic tests.test_ram_policy
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_representation_verify.py freeze --fixture output/verification/surface-v3-stage4c-fixture-20261112-a --targets output/verification/surface-v3-stage4c-final-20261112-a --output output/verification/surface-v3-stage5-protocol-NEW
.\venv\Scripts\python.exe scripts/diagnostics/surface_v3_representation_verify.py run --protocol output/verification/surface-v3-stage5-protocol-NEW/protocol.json --output output/verification/surface-v3-stage5-NEW
```

No app/model/restart, production route/editor/project mutation or host-RAM guard was introduced. Documentation/context checks and final named checkpoint are recorded in the task and external checkpoint receipt; source fingerprints must not be broadly refreshed over unrelated work.

Final delivery checks pass: three source ASTs, 341 local document links, six new-file whitespace checks, original panda GLB immutability and review/run/candidate bindings. Context check exits 1 for 245 broad existing/intentional source fingerprints and a stale generated inventory only; no other errors and no broad refresh. Named recovery ref: `refs/autosave/surface-v3-stage5-20261112`; exact final commit and unchanged shared HEAD/index receipt: `output/verification/surface-v3-stage5-20261112-checkpoint/final-checkpoint.json`. The shared working tree and unrelated changes are retained. No task-owned process remains.
