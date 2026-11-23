# What worked, what failed and what the evidence means

This is a selective chronology of engineering findings. Historical results remain valid within their original scope; older next-step recommendations are superseded by the current Stage5k plan. Test counts are stage snapshots and must not be added together as independent tests.

## Before v3: useful machinery, insufficient interpretation

Surface v1/v2 established reconstruction, native surface evaluation, wireframes, editing/persistence infrastructure and strong synthetic proofs. They did not establish reliable arbitrary-object correction. Real failures included lost facial detail, retained unwanted lumps, changed topology, joins and intersections.

The important conclusion is that higher cage density or a lower source-fitting residual does not determine which details are intentional. Reuse the backends, but place evidence/permission and independent quality decisions above them.

The [original architecture audit](../../agent/SURFACE_V3_AUTOCORRECT_PROPOSAL.md) documents the reuse decision and historical evidence.

## RAM repair before continuing

An initial Stage1 measured run stopped at an inherited 2 GiB free-RAM guard. Filip explicitly rejected the policy and asked for an audit, durable rules and runtime fixes. The [audit](../../agent/RAM_GUARD_AUDIT_2026-11-11.md) and [runtime report](../../agent/RAM_RUNTIME_FIX_2026-11-11.md) cover reviewed surface, model-preflight, worker, batch, material, Fusion and diagnostic paths.

The fixes removed guessed host-RAM admission/wait/abort/quality behavior, retained passive telemetry and actual allocation-failure cleanup, and preserved GPU-specific constraints. The report records 156 checks, five geometry checks in the existing qualified runtime, 50 additional checks and a frontend build. These are historical repair evidence, not a fresh test run for this handoff.

Do not turn later slow computation or high RAM use into permission to restore a guard. Stage5j completed with zero reserve and a minimum reported available RAM of 108,351,488 bytes. That is an observed run, not a universal performance guarantee.

## Stage1: analysis without changing the source

[Stage1](../../agent/SURFACE_V3_STAGE1.md) implemented immutable-source geometric evidence, correspondence and protection. On the saved panda, 142,505 vertices remained unknown; on the car, 101,531 remained unknown. These are conservative unknowns, not semantic recognition failures to hide.

What worked: source-ordered hashes, explicit ambiguity rejection, connected primitive supports, boundary/sharp and local risk evidence, inspectable reports.

What remains: more robust recognition scales, broader primitives, ridge/valley and symmetry reasoning, calibrated uncertainty and semantic assistance. No automatic eye/mouth/hat understanding was claimed.

## Stage2: durable intent, separate from permission

[Stage2](../../agent/SURFACE_V3_STAGE2.md) persisted the GIG and hashed supports/evidence against independently supplied original geometry. Reopening cannot quietly bind old anchors to reordered or changed geometry.

Lesson: durable evidence is useful even when correction is rejected. A graph hypothesis must not implicitly authorize a solver to move protected geometry.

## Stage3: bounded mechanical feasibility

[Stage3](../../agent/SURFACE_V3_STAGE3.md) qualified six dense, low-noise cylinder-band cases, including four preregistered transformed held-outs. Core RMS recovery was approximately 78.2–78.7%; exact exterior/connectivity and full-mesh/path checks passed.

The two original coarse/noisier cases preserved because hard constraints and erosion left no core. The dense family was a separately declared feasibility experiment; it did not repair the original benchmark.

Lesson: sampling, detector scale and protection interact. Do not remove hard pins or reclassify the denser input as success on the coarse source.

## Stage4, 4b and 4c: organic correction and invalid-source traps

[Stage4](../../agent/SURFACE_V3_STAGE4.md) and [Stage4b](../../agent/SURFACE_V3_STAGE4B.md) explored protected, annotation-assisted organic correction. Combined real/panda acceptance remained unearned. Some noisy panda positive inputs were themselves invalid; held-out panda seeds 1103 and 2909 were retained as invalid-source rejection controls.

[Stage4c](../../agent/SURFACE_V3_STAGE4C.md) qualified six new analytic organic controls from two families using the unchanged constrained source-only solver, including four held-outs. Truth/noise and transforms were preregistered. Clean positions and shape labels stayed in evaluation. Source and truth validity were checked before correction.

Lessons:

- A solver cannot be fairly evaluated as a positive correction experiment on a silently invalid input.
- Input validity, solver outcome and final quality are separate records.
- Evaluate the original frozen core/collar cohorts, including points later pinned, uncovered or abstained.
- Returning close to a synthetic pre-noise panda mesh is not proof that the underlying real generated panda is semantically correct.

## Stage5: representation fidelity initially failed

[Stage5](../../agent/SURFACE_V3_STAGE5.md) implemented the local source-bound native representation, locks, replay, persistence, audits and evaluator checks. Structural infrastructure passed, but quality was **0/6**: core recovery about 34.36–46.72% missed the unchanged 50% control gate. Original sources were retained.

Lesson: a valid, serializable representation can still lose enough correction to fail the product purpose. Do not promote it based on infrastructure tests.

## Stage5b: explicit-chart fidelity worked

[Stage5b](../../agent/SURFACE_V3_STAGE5B.md) added bounded native-derivative projection/fidelity work. All eight explicit-chart cases qualified, including two fresh cases, with about 79.75–88.55% core recovery and 34.42–40.60% collar recovery.

Lesson: source/native mapping and fit fidelity can be improved without giving a fitter clean truth or weakening protection. This remained a local-chart result, not arbitrary real-body coverage.

## Stage5c: mixed assembly worked within a closed-component scope

[Stage5c](../../agent/SURFACE_V3_STAGE5C.md) qualified all three mixed arrangements and all seven rejection controls. Mechanical recovery was about 78.20–78.74%, organic recovery 84.02–84.93%. Full assembly checks found a candidate-contact failure with 28 intersecting faces per precision, which correctly preserved the source.

Lesson: independently valid pieces can create invalid contact after assembly. Full-assembly validation is mandatory. Separate closed components do not prove a general joined/trimmed hybrid representation.

## Stage5d: original-source charts exposed projection limits

[Stage5d](../../agent/SURFACE_V3_STAGE5D.md) qualified three of four declared original panda/car charts structurally. A broad panda chart rejected two reversed projected triangles. Original GLBs remained delivered.

Lesson: low fit residual does not establish an injective source chart. Preserve original shell structure and all components; broad chart coverage needs a real mapping contract.

## Stage5e: coverage failed despite local fits

[Stage5e](../../agent/SURFACE_V3_STAGE5E.md) introduced the connected atlas and global permissions. The car hood reached 100% coverage and structural validity. Panda coverage was 74.06%; analytic A/B reached 94.75%/94.10%, below the unchanged 95% gate. Unsupported cage controls could collapse a face.

Lesson: chart coverage, unsupported basis columns, movement, overlap and seams must be measured together. Do not silently remove failed patches or reduce the eligible denominator.

## Stage5f: zero-column repair helped but was insufficient

[Stage5f](../../agent/SURFACE_V3_STAGE5F.md) added source-guided repair, native authoring replay and source-only support work. Car structure stayed valid; analytic A qualified with roughly 78.42% core recovery. Panda reached 79.41% coverage, and analytic B failed the seam limit. Weak nonzero columns still allowed extreme extrapolated controls.

Lesson: repairing exactly zero columns does not stabilize nearly unsupported directions. Cage behavior needs stronger source-relative priors and independent derivative/transport checks.

## Stage5g: source priors and actual Float32 feasibility

[Stage5g](../../agent/SURFACE_V3_STAGE5G.md) stabilized source-affine-prior fitting and checked both canonical and actual exported Float32 movement/seam constraints. Both analytic controls qualified, with about 78.51%/75.19% core recovery. Car had 100% coverage. Panda coverage regressed to 74.06%, below the earlier 79.41%.

The first rounding failure and source snapshots were preserved. Float64 feasibility did not imply Float32 feasibility.

Lesson: a stabilizing change can make another dimension worse. Preserve that regression and all cohorts. Do not publish only the successful control family.

## Stage5h: source-native base plus retained detail

[Stage5h](../../agent/SURFACE_V3_STAGE5H.md) changed representation: source-only native bases plus source-anchored dense residual/detail. Panda coverage reached 99.87% with structural/protection/export/replay checks passing.

This resolves a representation problem by retaining detail, not by proving compressed editable CAD or independently better real shape. The rest-fixed parent remains a distinct format. Stage5h recorded 221 passing tests and independent native/source-fit checks.

Lesson: do not demand that a coarse cage alone encode all source detail. Retain a source anchor and keep the base/detail roles explicit.

## Stage5i: bounded edits, honest path abstentions

[Stage5i](../../agent/SURFACE_V3_STAGE5I.md) added identity/translation/rotation/handle operations with corotational native-frame transport, explicit Session ownership and parent/revision tokens. Six analytic edits qualified; four identity controls and all four fresh-session saved handles were exact. Recorded regression count: 233.

Only 9/12 edited proposals passed all structural gates. Panda translation had 753 inconclusive swept pairs, panda rotation 99 and car translation 15. Endpoint native/protection/orientation checks passed; the conservative path test remained uncertain.

Lesson: an inconclusive swept-hull bound is not proof that the candidate collides. Keep it rejected until stronger same-time evidence exists; do not lower the margin or drop pairs.

## Stage5j: stronger proof, unchanged candidates

[Stage5j](../../agent/SURFACE_V3_STAGE5J.md) preserved the legacy tests and added exact rational co-moving dyadic witnesses only for their inconclusive frontier. All 12 retained edited proposals now pass structural/protection/export checks. The 1,734 retained precision-pair witnesses independently verify.

Two preregistered fresh shape/pose/noise cases qualify six edits and two identities. Core recovery is approximately 61.40% and 63.02%; collar recovery 32.88% and 28.14%. All original cohorts, including uncovered vertices, remain scored. Both saved handles reopen exactly in fresh Sessions.

The final independent proof covers 60 precision paths, 1,741 certified frontier pairs and 1,745 witnesses. Eleven unresolved pairs belong to rejected standalone negatives. Recorded tests are 247 plus four, not one 251-test run.

Two diagnostic expectation errors were preserved: a stationary near pair had no moving frontier, and a nominally safe gap collapsed in Float32 at height one. Raw control registration was 6/8; a documented amendment corrected the interpretation and added two preregistered moving controls, producing 10/10. A NumPy-bool report serialization failure and a later verification-helper filename failure are also retained; their metadata/output fixes did not tune geometry or gates.

Lesson: preserve experimental mistakes as well as engine failures. Correct labels and serialization without rewriting the measured history.

## What to carry forward

Keep source anchors, independent replay, full original scoring cohorts, exact hard locks, actual Float32 checks, full-assembly validation and explicit rejection. Investigate evidence-supported correction quality next. Do not spend another stage improving an already-passing toy score while leaving real-object quality unmeasured.
