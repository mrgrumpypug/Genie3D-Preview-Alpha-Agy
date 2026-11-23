# Surface v3 Stage 4 — protected organic experiment

12 November 2026. Offline, annotation-assisted research; no production integration.

Subsequent work and current outline: [Stage4b constrained organic follow-up](SURFACE_V3_STAGE4B.md). Results and recommendations below remain the record of this earlier failed experiment.

**Outcome: implementation and experiment delivered; Stage 4 acceptance remains open.** The final original-panda proposal is preserved rather than applied: source-relative triangle orientations fail despite passing endpoint native defect audits. The final development controls also miss the frozen 50% recovery target. Preservation is demonstrated; reliable organic improvement is not yet qualified.

## Scope and frozen contract

This stage adds a general source-bound organic-region candidate service, strict annotations, replayable receipts and independent whole-assembly validation. Fixture labels and panda camera/ROI knowledge live only in diagnostics. The source and preserve-only GIGv1 remain immutable. No host-RAM admission threshold or reserve is used; memory readings are telemetry.

The saved panda has151,788 vertices,303,560 triangles and four closed components, Euler 8. Baseline native audit passes without detected intersections, overlaps, foldovers or degeneracy. Geometry SHA256 `70be2d00e09be3cd59a8cdf1a084ad2d7d0e9f3d55e12c386206f7954709a63c`; original GLB SHA256 `8cd0f4c9c634b9361d500e7eacf1c2a3ec88d85ff6a866919568dfc6e53fb026`.

[Profile v3](SURFACE_V3_STAGE4_PROFILE.json) and fixture `output/verification/surface-v3-stage4-fixture-20261112-a/` were frozen before any real candidate measurement. Manifest SHA256 `b1276db2da651e43eb159bc5cb9472f220eaa29e8ebe6fad8c403c2af1f52b19`; profile canonical SHA256 `35d731f2e3cf68decb01d8a4e8aed6eb0983185179b577b0b308278324d82b8d`. Explicit torso permissions leave6,418 fixed core IDs and1,927 collar IDs. Complete head/hat/limbs, outer source, Stage1/GIG risk regions and hard pins remain protected. The annotation preview was inspected; this is manual diagnostic assistance, not automatic anatomy recognition.

Two pre-candidate amendments are retained: v1→v2 injects noise in both core and collar so collar non-regression is meaningful; v2→v3 binds `input.png`, the image actually matched by the saved camera, rather than `generator-input.png`. No acceptance threshold changed. Prior checkpoints 77c827b1 / 2cb4f003 remain recoverable; final pre-candidate profile checkpoint 5c92e010401c122b11720425864ef01222e186eb. Final algorithm frozen before held-outs at 87693438c8538576662261979a3391c78debc3e8.

Acceptance requires at least50% RMS reduction against the clean generated-mesh reference on the same6,418core vertices; collar non-regression beyond the measured Float32 serialization floor; exact protected/exterior/connectivity; four native audits per proposal; whole-assembly topology/contact checks; and fixed original-camera reference non-regression. Known normal noise sigma is 0.0001 of model extent. Development seeds 43 / 20261107 and held-out seeds 17 / 913 were declared in the profile.

Original generated geometry supplies truth only for recovery of deliberately added noise. It is not ground truth for the photographed figurine. A smoother residual, exact details or unchanged silhouette cannot approve the original body proposal.

## Implementation

`organic_v3.py` validates ordered source/GIG/annotation identity and all hard constraints, computes physical-distance erosion and an attachment collar, and proposes eight normal-only paired fairing iterations with lambda 0.5 / mu -0.53. Maximum motion0.001 extent and minimum 64 core vertices are geometric experiment constraints. Unsupported/conflicting annotations, stale data, contradictory hard position targets and replay alterations reject. Source, graph, annotations and profile are not modified.

Interior graph pins remain fixed without becoming a new outer ROI boundary. Every inconclusive nonincident contact pair triggers local rollback of its moving vertices, bounded to five checks. The default Stage3 clearance behavior remains unchanged; organic callers opt into pair reporting and a stronger sufficient proof: any positive separating axis between the triangles' endpoint convex hulls proves separation for their entire linear trajectories. The axis bank may fail conservatively; an unresolved pair cannot qualify. An analytic quadratic signed-area minimum also detects triangle collapse during motion, even if endpoint normals agree.

Qualification reproduces the full candidate and receipt, requires exact exterior/faces, closed oriented manifold fans, unchanged component count/Euler, no endpoint reversal and no canonical path collapse, native source/source-Float32/candidate/candidate-Float32 audits and all-shell nonincident clearance. Floating-point bounds and incident fan/orientation/endpoint checks are not exact solid certification. Actual exported/reloaded GLB geometry is independently checked. Separate version 1 organic candidate/validation/decision envelopes bind source, graph, annotation, profile, candidate and output identities. Structural `review-candidate` never implies quality or production approval.

Frozen48 × 48 rays separately measure left eye, right eye, nose/mouth and hat-band depth, plus source-aligned high-pass relief. Original camera/image are reused without fitting. Whole silhouette IoU 0.9668232693 and interior body-mask IoU 1.0 are preservation measures; the interior mask cannot establish improved body accuracy. All truth metrics retain the original IDs, including hard-pinned and contact-rolled-back vertices.

## Development evidence

Development-a (`surface-v3-stage4-development-20261112-a`) finishes in 160.500 s: original 441 inconclusive pairs; first control 4.16% recovery and 42 inconclusive pairs; second insufficient eligible core. Neither control qualifies.

Development-b (`surface-v3-stage4-development-20261112-b`) finishes in 296.070 s: original structural pass after 522 additional contact-frozen vertices; controls 19.006% / 17.949% fixed-core recovery and 2,036 / 2,131 contact-frozen vertices, below50%. All protected depth/relief samples and reference silhouettes remain exact. These are retained negative experiments, not successes.

The final safety refinement reduces unnecessary rollback by proving swept separation rather than weakening the contact requirement. No acceptance gate, scoring cohort or hard risk protection was relaxed after seeing these results. No final-algorithm tuning follows held-out measurement.

## Final evidence

Final run: `output/verification/surface-v3-stage4-final-20261112-a/`, completed in 376.397 s. **0/4 controls qualify**, including 0/2 held-out cases. Final code remains the pre-held-out checkpoint; no algorithm or gate was adjusted after these results.

- Original panda: preserve. Protected coordinates, ordered connectivity, all four detail depth arrays/relief responses and reference silhouettes remain exact. Four endpoint native audits pass, but source-relative triangle normals reverse and the minimum signed projected area along the canonical path is negative. This is an orientation rejection; a negative projection alone is not proof of an actual zero-area geometric collapse. Maximum proposed movement is 0.001415945 model units. The unapproved proposal is stored only for inspection and was never applied to the original.
- Development 43: fixed-core RMS 0.000198236→0.000162043, **18.2577%** recovery; collar recovery 11.5309%. Rejected for insufficient improvement and orientation.
- Development 20261107: fixed-core RMS 0.000197189→0.000169914, **13.8321%** recovery; collar recovery 7.5308%. Rejected for insufficient improvement and orientation.
- Held-out 17: proposal exceeds the frozen movement limit, so input geometry is preserved with zero moved vertices. Measured core change is approximately 0% (-0.0000513% from export rounding); collar change is approximately 0%. No native candidate audits are claimed for this abstention.
- Held-out 913: fixed-core RMS 0.000195547→0.000167954, **14.1107%** numerical recovery; collar recovery 8.0833%. Rejected for insufficient improvement, orientation and native source/candidate audit failure. Injected noise creates four self-intersecting source faces, retained in the candidate. This is an invalid-input rejection, not evidence of qualified valid-source recovery; no source repair was performed.

Every case uses the same 6,418 core / 1,927 collar IDs, including newly pinned vertices. All head/hat/limb/exterior coordinates and faces remain exact relative to source serialization; all four 48×48protected depth arrays are exactly equal and source-aligned relief responses are 1.0. Source arrays, original GLB bytes and GIG remain unchanged. Non-regressing silhouette scores do not demonstrate independent real-body improvement.

Of 16 executed canonical/Float32 native audits, **12 pass and four fail**. Original and both development cases have no detected intersections, overlaps, foldovers or degeneracy. Held-out 913's source/source-Float32/candidate/candidate-Float32 each report four self-intersecting faces; qualification correctly rejects. Four closed shells / Euler 8 are retained throughout. Nonincident motion separation checks 62,662 pairs; 4,789 pairs use the sufficient swept-axis proof, with zero added contact rollback in this final run. These checks do not override failed source audits, source-relative orientation or quality gates. The scalar bound may be negative because a separate positive fixed-axis separator supplies the stronger proof; unresolved pairs are still rejected. A path-clearance check cannot repair an already invalid source.

Sampled process-tree RSS peaks at 1,450,635,264 bytes (about 1,383.4 MiB); minimum observed available host RAM 2,502,258,688 bytes. Reserved host RAM is zero. No memory snapshot changes admission, quality or experiment decisions. This measures CPU geometry work, not whole-app/model capacity.

Matched frozen-camera models, displacement and fixed-cohort error plots are retained under `output/verification/surface-v3-stage4-review-20261112-a/` and visually inspected. The body proposal has visible small surface speckles; there is no visual-quality pass. The histogram shows many reduced individual errors but also larger outliers, consistent with modest RMS recovery. Stored rejected `candidate.glb` files are diagnostic proposals, not accepted output or source replacements.

**Regression evidence:** 125 focused tests pass in 63.406 s: 15 organic tests, 16 local-correction tests and 94 existing graph/analysis/surface/RAM checks. Organic controls cover source/graph immutability, deterministic replay, strict annotation schema/source/version/index validation, hard locks/rejects/conflicting pins, interior pin eligibility, movement abstention, zero reported host RAM, cancellation and actual allocation failure, receipt/geometry tampering, failed native audits, graph-reader refusal and a mid-path collapse negative control. The new clearance test verifies a sufficient swept separator and keeps opposing-sheet collision rejection.

Final independent checks pass: six source ASTs, 309 local maintained-document links, new-file whitespace, unchanged original GLB bytes, frozen fixture/profile, current experiment code hashes, all five decision/output hashes and review/run identity. Context check exits1 for242 broad existing/intentional fingerprint differences and a stale generated source index only; no other errors and no broad refresh. Source/docs are preserved at `refs/autosave/surface-v3-stage4-20261112`; exact receipt `output/verification/surface-v3-stage4-20261112-checkpoint/final-checkpoint.json`. Shared HEAD/index and unrelated work are retained. Experiment delivery is complete; its acceptance criteria remain unmet.

Reproduce with fresh output folders; preserve the existing frozen fixture:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_organic tests.test_surface_autocorrect tests.test_surface_intent tests.test_surface_v3_analysis tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_relief_diagnostic tests.test_ram_policy
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_organic_verify run --fixture output/verification/surface-v3-stage4-fixture-20261112-a --output output/verification/surface-v3-stage4-NEW
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_organic_review --fixture output/verification/surface-v3-stage4-fixture-20261112-a --run output/verification/surface-v3-stage4-NEW --output output/verification/surface-v3-stage4-review-NEW
```

## Updated outline and next step

0. Audit/design — complete; reuse and failure boundaries documented.
1. Immutable-source analysis — complete foundation; broader recognition remains incremental.
2. Durable GIG — complete foundation; strict source identity, evidence/support/protection and graph-only persistence.
3. Local mechanical proof — qualified only for the disclosed dense/low-noise cylinder family; coarse cases preserve.
4. Protected organic experiment — implementation/evaluation delivered; **qualification open** after 0/4 control passes and original-panda orientation rejection. Constraint-aware proposal improvement and independent real-body evidence remain required.
5. Feature-guided representation — graph-guided layout/fitting with hard protection, shared seams, valid assemblies and safe fallback; mixed analytic/SubD representation remains pending.
6. Product integration — capability-gated jobs/API/editor, source/graph/geometry history, Keep/Discard, project save/reopen/export and generation/Fusion/batch compatibility. Defaults advance only after qualification.

Recommended next action: finish Stage 4 with an orientation-constrained organic solver and independent body-quality evidence before advancing to Stage 5. Prevent unsafe motion during proposal construction, retain all hard pins, preserve the fixed scoring cohort, and investigate fairing bias against the known added-noise reference. Keep this failed run and profile immutable; any revised experiment must declare its changes and fresh held-out controls before measurement. A passing noise-control family would still require independent real-body evidence before approving the original panda. Do not remove hard protection, raise movement limits or lower the 50% gate merely to obtain a pass.

No app/model launch, runtime restart or frontend/native build is needed for this offline backend stage.
