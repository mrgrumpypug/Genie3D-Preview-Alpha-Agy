# Surface v3 Stage5i — bounded cage edits with retained detail

Status: implementation and frozen experiment complete within the measured scope; remaining qualification is listed below.

## What changed

A separate typed single-edit proposal wraps the unchanged Stage5h rest-fixed parent. Identity, bounded world translation/rotation and one control-handle displacement retain source-relative detail using actual native positions and tangent derivatives. Detail rotates with the local native frame, while global physical collars preserve source/feature locks. The original correction is anchored exactly at rest; proposals that require damping or leave the registered frame/control domain reject. The Stage5h rest-fixed format remains separate.

A scoped Session freshly verifies the parent/source kernel/native bases once, checks its exact dependencies at each operation and releases owned data on close. It has no global cache or free-RAM admission/eviction rule. Its source mesh audits are computed once and explicitly reused; every edited candidate gets new canonical and Float32 native audits. Persistence requires source-bound typed replay and caller-supplied parent/revision tokens. This is an offline implementation, not interactive editor acceptance.

## Frozen experiment

Same four retained source cases, original global permissions/cohorts and prior failures; these are not fresh shape/noise heldouts. Twelve registered edits plus four exact-rest controls. Translation magnitude .0001 of object extent along normalized [1,-.5,.25]; rotation .0001 rad about normalized [1,2,-1] at source centroid; one source-only influence-selected interior handle in chart-1-1 displaced .00005 of object extent along the source chart normal. Profile v1 limits controls to .0005 of object extent, tangent strain to 1%, frame rotation to .01 rad and requires a full undamped edit. Analytic truth is explicitly deformed before scoring; rigid cases also have independent closed-form oracles. All original cohorts, including uncovered/source-fixed members, remain scored.

Declaration checkpoint `8b362169e6132a60f39d7fde2c630466ae48f06f`; implementation checkpoint `02822bd4c124579e54b3c2b7a0ec98d9fc27a3e3` precedes fixture `50f10c08e2430d87bdefc2f0a753f16bfeef3b4e8aeb97474dd06c2b8040dda1`. No target-led selection or postfreeze tuning. Independent source-plan verification passes, all 156 retained Stage5h case files byte-identical (including 148 earlier inputs).

## Results

Bounded native cage/detail transport implemented and measured: 9/12 edited proposals pass complete structural/protection/export gates; 6/6 analytic edits qualify. Four identity controls are exact; all four persisted handles reopen in fresh Sessions. 233 tests, 32 new full-mesh native audits, 24 numeric evaluator comparisons and 11 specific measured negatives pass. Original real assets retained; real quality/unrestricted editing/editor/product approval remain false. Conservative swept-clearance abstentions are retained; next investigate/certify those paths without weakening gates, then fresh/real/editor qualification and Stage6. No app/model restart or arbitrary host-RAM admission.

- **panda-body**: translate: PRESERVE SOURCE (753 inconclusive swept pairs); rotate: PRESERVE SOURCE (99 inconclusive swept pairs); handle: PASS.
- **car-hood**: translate: PRESERVE SOURCE (15 inconclusive swept pairs); rotate: PASS; handle: PASS.
- **a-dev-73129**: translate: PASS; core 66.842433%, collar 33.710704% RMS recovery; rotate: PASS; core 66.842620%, collar 33.710818% RMS recovery; handle: PASS; core 66.842136%, collar 33.710811% RMS recovery.
- **b-held-429293**: translate: PASS; core 57.970660%, collar 28.305826% RMS recovery; rotate: PASS; core 57.970959%, collar 28.305338% RMS recovery; handle: PASS; core 57.970718%, collar 28.305644% RMS recovery.

The conservative path failures are insufficient certification, not detected endpoint intersections. Every canonical/Float32 endpoint native audit, protected-detail/reference check, topology/component-sign/orientation check and independent edit oracle is reported separately. No edit/profile/gate was changed after freeze. All rejected edits and real cases deliver exact originals. Quality is measured against the clean analytic mesh transported by the declared contract, computed independently; rigid edits also have closed-form oracles. This tests retained denoising fidelity under that contract, not independent physical truth for unrestricted deformation. All original cohorts and uncovered/fixed members remain.

Full 233 regressions PASS 744.014 s; 12 new focused tests PASS 44.983 s. Independent reconstruction verifies 144 author native fields and replay bytes, fixed-topology stencils/controls/derivatives, exact final geometry hashes, actual exported Float32 coordinates/locks, rigid closed-form oracles, fresh-session handle persistence and full analytic cohorts. The checked fields include unchanged C0 copies: 76 new edited native fields, 68 reused unchanged fields; this is not 144 fresh cage evaluations. 32 new full-mesh native audits are 8 source and 24 candidate; 16 additional source-audit references reuse those 8 exact source audits. Four identity controls reuse exact Stage5h parent endpoint evidence rather than claiming new full-mesh audits.

Source edit-plan freeze reuses verified Stage5h source bases and is not fresh source-fitting time: 16.963272 s, peak sampled RSS 361549824 B/minimum available 2541314048 B/reserve 0/errors 0. Measured run 2606.228999 s; passive resources {"available_ram_reserve_bytes": 0, "minimum_available_ram_bytes": 350527488, "peak_sampled_tree_rss_bytes": 1324843008, "seconds": 2605.490887699998, "telemetry_errors": 0}. Timings include concurrent regression work and repeated offline verification; no interactive latency or comparative speed claim.

Limits: a single parent revision 0 -> proposal 1, fixed topology, supported bounded operations only, no chaining/general cage editing/compression/new denoiser/fresh-heldout claim. Canonical swept contact and canonical/Float32 endpoint/orientation/movement/seam evidence remain distinct; no continuous Float32 or interactive animation contact claim. Native audits provide floating-point finite-mesh evidence, not exact limit-surface solid certification. The numeric comparisons execute the existing TypeScript coarse-cage evaluator in Node at grids 4/7 on the registered rotated endpoint cages and changed handles; they do not implement or qualify a complete client hybrid/editor. Native and source-kernel parent replay is fresh per Session; cache reuse is exact-dependency/lifetime scoped. Actual allocation/cancellation errors propagate; no host-RAM threshold.

[Final measured report](../../output/verification/surface-v3-stage5i-final-20261113-a/report.json), [frozen fixture](../../output/verification/surface-v3-stage5i-fixture-20261113-a/fixture.json), [independent reconstruction](../../output/verification/surface-v3-stage5i-20261113-checkpoint/independent-final.json), [independent source plans](../../output/verification/surface-v3-stage5i-20261113-checkpoint/independent-source.json), [unchanged gate proof](../../output/verification/surface-v3-stage5i-20261113-checkpoint/gate-equivalence.json).

[Edit gates and numerical errors](../../output/verification/surface-v3-stage5i-review-20261113-b/bounded-edit-verification.png), [deformed-truth analytic quality](../../output/verification/surface-v3-stage5i-review-20261113-b/controlled-deformed-quality.png), [panda displacement maps](../../output/verification/surface-v3-stage5i-review-20261113-b/panda-bounded-edit-map.png). All three figures inspected.

## Updated project outline and remaining stages

0. Host-RAM policy and audited guard removal: implemented. Telemetry is passive; OS virtual memory and actual allocations determine success.
1. Immutable-source analysis, evidence and overlays: implemented foundation; broader recognition remains incremental.
2. Source-bound geometry intent graph, constraints and evidence persistence: implemented foundation; graph evidence does not itself authorize geometry changes.
3. Controlled mechanical correction: measured cylinder capability; broad mechanical recognition/editing remains outside this proof.
4. Organic correction: qualified measured analytic families; independent real-shape quality remains open.
5. Native source-bound representation: local charts, mixed separate-shell assembly, connected atlas, source-prior stabilization and rest-fixed dense detail implemented. Stage5i adds a separate bounded single-edit/detail transport capability. Dense detail is retained, not compressed; no unrestricted CAD or arbitrary cage-edit claim.
6. Product integration remains pending: capability-gated jobs/API/editor, geometry history and Keep/Discard, source/GIG persistence, save/reopen/export/old-project compatibility, appearance, cancellation/actual OOM and generation/Fusion/batch compatibility.

Remaining qualification before relevant Stage6 promotion:

- Stage5j: investigate the retained conservative swept-clearance failures; independently certify same-time source-to-proposal paths or preserve source, without loosening geometry gates. Then freeze fresh shape/pose/noise controls for the final hybrid/edit contract; score deformed truth and retain every failure/cohort.
- Stage5k: independent real panda/car body/detail/reference quality and acceptance; preserve real originals until that evidence authorizes promotion.
- Stage5l: actual interactive editor/client hybrid reconstruction, bounded-edit UX, revision/cancellation/undo and persistence/export acceptance.

Recommended next: Stage5j swept-clearance qualification follow-up for the retained edit abstentions. Preserve the existing conservative bound and add independently checked, synchronized-time certification only for inconclusive pairs; include true intermediate-contact and near-tangent rejection controls. Freeze that method before rerunning retained edits, then proceed to fresh-case qualification. Do not drop pairs, enlarge movement/seam tolerances or damp requested edits to obtain acceptance. Keep real quality and product approval false until their own gates pass. No app/model restart, inference, project activation or RAM cutoff is included in this offline stage.

[Implementation](../../genie3d_api/surfaces/edited_detail_v3.py), [diagnostic](../../scripts/diagnostics/surface_v3_edited_detail_verify.py), [tests](../../tests/test_surface_edited_detail.py), [profile](SURFACE_V3_STAGE5I_PROFILE.json), [task](tasks/2026-11-13-surface-v3-stage5i.md).


## Delivery checks

233 tests, 3 source AST/whitespace checks, frozen code/profile/assets, 388 local documentation links and all 3 reviewed figures pass. All 8 real deliveries and every rejected proposal preserve exact original bytes. The initial chart with an incorrect legend is retained in review-a; corrected review-b uses the same measurements. Source geometry gates remain AST-identical to Stage5h except explicit scoped source-audit reuse.

Context check exits 1 for 262 existing/intentional source fingerprints (260 inherited plus the 2 new source/test paths) and the stale generated source index only; no other errors and no broad refresh of unrelated work. Native/quality checks above are separate from this documentation-index result. The final Guardian exact-file receipt is written to output/verification/surface-v3-stage5i-20261113-checkpoint/final-checkpoint.json; shared HEAD/index remain untouched.
