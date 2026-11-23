# Surface v3 Stage 4b — constrained organic correction

12 November 2026. Offline research follow-up to the [Stage 4 experiment](SURFACE_V3_STAGE4.md). [Owned task](tasks/2026-11-12-surface-v3-stage4b.md), [final profile](SURFACE_V3_STAGE4B_PROFILE.json).

Subsequent scoped results/current outline: [Stage4c valid-source organic qualification](SURFACE_V3_STAGE4C.md). The panda outcomes and recommendations below remain the historical boundary of this experiment.

## Outcome

**Stage 4b implementation/evaluation is delivered; full Stage 4 qualification remains open.** The original panda now passes structural checks, all five proposals pass canonical/Float32 orientation checks, and the first organic noise control qualifies at **50.39% recovery**. Overall **1/4 controls qualify; 0/2 fresh held-outs qualify**. The other valid development case reaches 48.40%, below the unchanged 50% gate. Both held-out noisy inputs are themselves invalid and remain rejected. No real-panda body-quality or production approval is claimed.

## What changed

The old paired fairing step could change source-relative triangle orientation and bias body geometry. The new opt-in solver fits overlapping local polynomial surface charts from the input mesh alone. It combines their supported predictions before applying the original physical attachment collar and exact hard pins. The selected method is `quadratic-mls-consensus`; the legacy profile without a solver keeps its previous behavior.

Each chart uses up to 96 nearest vertices from the same connected component within 0.025 of model extent. PCA supplies a local frame; weighted height regression retains curvature rather than pulling toward a plane. Two robust fitting passes reduce the influence of outliers. Support, conditioning, local covariance, prediction residual and source-derived regional residual checks leave uncertain fits unchanged. The selected controls are a 3-sigma prediction criterion and a maximum local residual scale of 1.5 times the region median. These are geometric model-confidence rules, not memory admission or independent quality acceptance. No clean reference positions, fixture labels or noise amplitude are supplied to the engine.

Canonical and Float32 linear triangle paths are checked before the proposal proceeds. Local backtracking reduces motion around failing faces, followed by exact rollback if necessary; a bounded failure preserves the entire source. Every local contact rollback is followed by another orientation constraint check. This keeps hard pins exact and prevents a final unchecked step. Qualification still independently reproduces the proposal and runs whole-assembly native/topology/contact/orientation checks. A projected-area sign check is a conservative orientation requirement; a negative projection alone is not proof of physical zero-area collapse.

The general engine has no panda/anatomy labels. Source, GIG and annotations remain immutable. Candidate, validation and diagnostic decisions remain experimental; no app/API/editor/default-path activation, model inference or restart occurs. Host-RAM telemetry is nonblocking and reserve is zero. Actual allocation failures and cancellation propagate without replacing the source.

## Frozen experiment and selection

The initial follow-up protocol was saved at `a53b7caf5d38b58dead7fa07b5660bdb995af407` before candidate measurements. Development seeds remain 43 and 20261107. Fresh held-out seeds **1103 and 2909** were declared there; the previously observed 17/913 cases are not fresh held-outs. Invalid sources remain failures and are not discarded or reseeded.

The source, graph, annotations, camera/reference, views, protected depth arrays, body mask and original scoring cohorts match the earlier fixture. There are **6,418 fixed core and 1,927 fixed collar vertices**, including every newly pinned or abstained vertex in evaluation. Noise amplitude/domain, at least 50% core RMS reduction, collar non-regression beyond measured Float32 rounding, exact exterior/connectivity/detail and native/contact/reference requirements are unchanged.

Development experiments are retained under `output/verification/surface-v3-stage4b-probe-20261112-a` through `-f`:

- Initial quadratic fit, profile v4: 42.149% / 41.430% core recovery; the second collar regresses. Orientation is safe.
- Robust local fit, v5: 43.424% / 42.374%; collars improve, but rare model-bias outliers remain. Checkpoint `54afea9823adafc34d366ccb51b0ef0b15337770` retains this implementation/profile.
- Larger neighborhood and regional prediction cap, v6: 35.694% / 34.274%; worse, retained as a negative result at `99e8ceb2933a40950dabfd208dd92f3b1d895516`.
- Regional residual adequacy, v7: 47.943% / 45.771%; collars improve. Large errors concentrate near a body seam, where a poor local model should abstain.
- Cubic fit, v8: 42.961% / 41.452%; worse than the smaller quadratic model.
- Overlapping quadratic consensus, **selected v9**: **50.394% / 48.398%**; collar recovery **17.424% / 17.209%**, safe orientation. This is the best on both development seeds, but the second core remains below the required target.

These probes evaluate canonical proposals against the generated-mesh reference and do not claim native qualification or substitute for the final exported-GLB measurements. Final source/profile were frozen at **`8e198565eb806e66b754deedcab9dc51e3848ee7` before either fresh held-out measurement**. No solver/profile/gate tuning follows that evaluation. Profile canonical SHA256 is `a917891b2958f58a04f72a5e18bf136cfea6fad82fbe66e52e60eddd3698a8ad`.

The final fixture is `output/verification/surface-v3-stage4b-fixture-20261112-a/`, manifest SHA256 `f02d4c868c615cf90817301f808c204e8d6dd0b1f94c6497fd167265ff898c27`; the final run is `output/verification/surface-v3-stage4b-final-20261112-a/`. The original panda GLB remains byte-identical, SHA256 `8cd0f4c9c634b9361d500e7eacf1c2a3ec88d85ff6a866919568dfc6e53fb026`. The legacy original-panda receipt replays exactly using its diagnostic source-copy flow. A preliminary direct-base comparison differed in last-bit normal-cache calculations; the correct original diagnostic setup resolved it without changing the legacy algorithm.

## Final measurements and verification

**131 focused tests pass in 65.701 s:** 21 organic, 16 local-correction and 94 existing graph/analysis/surface/RAM checks. Six additional organic tests exercise opt-in fit recovery and deterministic replay with hard pins, canonical/Float32 orientation, local backtracking around an anchored mid-path collapse case, Float32-unrepresentable source abstention, nearby-component isolation, insufficient support preservation, strict solver configuration and actual fit allocation failure. The zero-reported-RAM control covers both legacy and new solvers.

Final run completes in **514.888 s** with these results:

- Original panda: structurally qualified, all protected detail/reference checks exact; still `review-unqualified` for real-body quality. Maximum proposed motion 0.000243709 model units, 11 contact-frozen vertices; no orientation backtracking required. All four native audits pass.
- Development 43: **qualified control**, 50.393872% core recovery and 17.423861% collar recovery on actual exported/reloaded Float32 geometry. Structural, native, orientation, contact, exact exterior/detail and fixed-reference gates pass.
- Development 20261107: structurally qualified, but **rejected control** at 48.398046% core recovery, below 50%. Collar recovery 17.209212%; no preservation or structural failure.
- Fresh held-out 1103: **rejected control**, 48.826843% numerical core recovery and 16.633014% collar recovery. Canonical/Float32 orientation, protected detail and reference checks pass, but the noisy source and candidate each contain four self-intersecting faces in both native precision audits. This remains an invalid-input rejection, not qualified valid-source recovery. No repair, exclusion or replacement seed is used.
- Fresh held-out 2909: **rejected control**, 46.737721% numerical core recovery and 16.225354% collar recovery. Canonical/Float32 orientation and protection/reference checks pass, but both source and candidate again contain four self-intersecting faces in each precision audit. It also misses 50%; the invalid input is retained as a failure.

All **20 native audits** execute: 12 pass (original and both development cases), 8 fail (source/source-Float32/candidate/candidate-Float32 for both held-outs). Four components / Euler 8 and ordered connectivity remain unchanged. Canonical nonincident path checks cover 73,692 pairs, including 2,684 sufficient swept-axis proofs. Contact rollback fixes 11 original vertices and one per held-out case. Canonical/Float32 orientation minima remain positive in every proposal; the independent native source audits still correctly reject the invalid held-outs. Orientation constraints alone cannot certify or repair source validity.

All source/GIG/annotation identities remain intact. Exported exterior/locked coordinates and faces are exact against the measured source roundtrip. Every 48×48 left-eye/right-eye/nose-mouth/hat-band depth array remains exactly equal and its source-aligned relief response is 1.0. Whole-reference IoU remains 0.9668232693 and interior body-mask IoU 1.0. These are preservation checks, not independent body-accuracy improvement.

The hard-pin diagnostic independently finds 922–956 fixed core vertices retaining 17.33–20.00% of injected-noise energy. Even an ideal correction elsewhere could reduce fixed-core RMS by at most 55.28–58.37% under these locks. That explains the narrow margin around the 50% gate; it does not authorize removing locks, excluding vertices or lowering acceptance. The engine never receives the clean positions used for this evaluation-only bound. Evidence: `output/verification/surface-v3-stage4b-20261112-checkpoint/pin-ceilings.json`.

Sampled process-tree RSS peaks at 1,267,212,288 bytes (1,208.5 MiB); minimum observed available RAM 2,332,921,856 bytes, host reserve 0. Memory snapshots never control admission, waiting, quality or decisions. This is the measured CPU experiment, not whole-app/model performance qualification.

All four matched review figures under `output/verification/surface-v3-stage4b-review-20261112-a/` are visually inspected. Control 43 shows reduced body noise; original matched views retain facial/hat/limb details without the prior visible speckling. This is visual support for the scoped control and preservation, not proof that the original figurine body is more accurate. Independent checks verify the unchanged original GLB, frozen source/cohorts/profile, current code hashes, all five graphs/receipts/decisions/output hashes, recomputed core/collar metrics and review/run identity. Final source AST, maintained-document links/whitespace, context and checkpoint evidence are recorded below.

The generated source is truth only for recovery of deliberately added noise. It is not ground truth for the photographed figurine. Even a structurally valid original-panda proposal with preserved details remains independently unapproved for real-body accuracy. Stored rejected or unapproved candidate GLBs are diagnostic artifacts, never source replacements.

Final verification passes: three edited source ASTs, 308 local maintained-document links, edited/new-file whitespace, original GLB bytes, frozen fixture/cohorts/profile, current code hashes, all five saved graphs/receipts/decisions/export hashes, independently reconstructed hard-lock/export equality, recomputed core/collar metrics and review/run identity. Context check exits 1 for 242 broad existing/intentional source-fingerprint differences and stale generated inventory only; no other errors and no broad refresh. Evidence is saved under `output/verification/surface-v3-stage4b-20261112-checkpoint/`. Final source/docs ref is `refs/autosave/surface-v3-stage4b-20261112`; exact receipt is `final-checkpoint.json` in that folder. Shared HEAD/index and unrelated work are retained. No task-owned process remains.

Reproduce in fresh output folders:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_organic tests.test_surface_autocorrect tests.test_surface_intent tests.test_surface_v3_analysis tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_relief_diagnostic tests.test_ram_policy
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_organic_verify freeze --profile docs/agent/SURFACE_V3_STAGE4B_PROFILE.json --output output/verification/surface-v3-stage4b-fixture-NEW
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_organic_verify run --fixture output/verification/surface-v3-stage4b-fixture-NEW --output output/verification/surface-v3-stage4b-NEW
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_organic_review --fixture output/verification/surface-v3-stage4b-fixture-NEW --run output/verification/surface-v3-stage4b-NEW --output output/verification/surface-v3-stage4b-review-NEW
```

## Updated project outline

0. Audit/design — complete; source reuse and failure boundaries documented.
1. Immutable-source analysis — foundation complete; broader recognition remains incremental.
2. Durable GIG — foundation complete; strict source identity, evidence/support/protection and graph-only persistence.
3. Local mechanical correction — qualified within the disclosed dense/low-noise cylinder family; coarse cases preserve.
4. Protected organic correction — exact protection and constrained proposal/evaluation implemented; original structural failure resolved and one control qualifies. Full quality/generalization acceptance remains open: the second valid control misses 50%, both fresh held-outs have invalid noisy inputs, and independent real-body evidence is absent.
5. Feature-guided representation — graph-guided layout/fitting, hard protection, shared seams, valid assemblies and fallback. Pending.
6. Product integration — capability-gated jobs/API/editor, source/graph/geometry history, Keep/Discard, save/reopen/export and generation/Fusion/batch compatibility. Pending.

**Recommended next step: Stage 4c valid-source organic qualification before Stage 5.** Preregister a controlled organic truth family with geometry-valid inputs and fresh held-outs before further solver tuning. Keep the existing invalid panda perturbations as explicit negative controls with their outcomes intact; do not silently filter or reseed them. If a different perturbation construction or synthetic truth family is needed, disclose it as a new family rather than retroactively claiming this run passed. Keep the fixed 50%/collar/protection gates for comparable cases. Address the remaining fit bias/variance under existing hard pins, and obtain independent real-body evidence before approving the original panda. Feature-guided representation and product integration remain subsequent stages.

No failed control, preserved detail or lower residual alone authorizes production promotion. The completed follow-up delivers a safer solver, a first scoped organic control pass and a measured boundary; it does not deliver general whole-object autocorrection.
