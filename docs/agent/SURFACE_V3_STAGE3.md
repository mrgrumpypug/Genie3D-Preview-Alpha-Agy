# Surface v3 — Stage 3 local proof and updated project outline

Updated: 12 November 2026, Europe/Prague. Owner: Codex /root. [Task](tasks/2026-11-12-surface-v3-stage3.md), [frozen profile](SURFACE_V3_STAGE3_PROFILE.json), [Stage2 graph](SURFACE_V3_STAGE2.md), [original proposal](SURFACE_V3_AUTOCORRECT_PROPOSAL.md).

Subsequent work and current outline: [Stage4 protected organic experiment](SURFACE_V3_STAGE4.md). Stage3 results and recommendations below describe this earlier milestone.

## Outcome and scope

Stage 3's bounded local proof passes on six eligible dense, low-noise synthetic cases, including all four preregistered held-out rotations/scales. Known-truth RMS error in the corrected core falls **78.2–78.7%**. Every canonical protected/exterior position and ordered triangle remains unchanged. Source/Float32 full-mesh audits and conservative clearance checks pass. The two original coarse/noisier cases preserve their geometry because hard protection leaves no eroded core.

This demonstrates an independently qualified local cylinder-band correction. It does not fix the original coarse benchmark, correct a panda/car, establish automatic semantic intent or replace production Surface finishing. No input or preservation threshold was relaxed to obtain a pass.

Implementation: [candidate/qualification service](../../genie3d_api/surfaces/autocorrect.py), [behavior tests](../../tests/test_surface_autocorrect.py), [experiment driver](../../scripts/diagnostics/surface_v3_autocorrect_verify.py), [matched-view/common-domain review](../../scripts/diagnostics/surface_v3_autocorrect_review.py).

## Frozen experiment

Profile and task were checkpointed at `e2c766e7c189124abcfc197cf02db62d9c79feac` before Stage3 candidate/truth measurements. Its content remains unchanged. The two explicitly separate families are:

- **Original:** existing attached-boss mesh,2,434vertices/4,864triangles, original normal-noise sigma0.006times extent. Development seeds43and20261107. Both preserve; neither is scored as a successful correction.
- **Dense, low-noise control:** the same clean fixture with two general triangle subdivisions,38,914vertices/77,824triangles, normal-noise sigma0.0006times extent. Subdivision retains the original polygonal shape; it does not magically become exact analytic truth. Two development seeds plus held-out17/913/54191/903001. Held-out rigid rotations23/-51/71/137degrees and scales0.1/10/1/0.5 were fixed in advance.

The denser control is a sampling/noise feasibility experiment, not a relabelled success on the original input. The original graph's main cylinder has959supported vertices but only81unlocked ones; erosion leaves no core. Insufficient small-radius neighborhoods in the coarse mesh contribute to conservative Stage1 risk flags. Those flags and all hard constraints remain enforced. Adapting recognition scale without losing real details remains a separate future analysis task.

The profile uses the existing synthetic50percent noise-reduction/1percent dimension gates only for this controlled proof, with a0.5degree axis-error bound, a measured Float32 roundtrip floor for collar non-regression, exact canonical exterior/connectivity preservation and full assembly checks. These are not universal thresholds for arbitrary scanned objects. Clean arrays, fixture dimensions, generator ring IDs and truth labels never enter candidate generation; truth is available only to the independent evaluation layer.

## Implemented correction and contracts

1. Validate source/GIG identity and all hashed supports. Select an explicitly requested cylinder or deterministically choose the longest supported axial domain. Honor explicit rejection of the selected region.
2. Refit axis/center/radius on original support using robust least squares. Check conditioning, angular coverage, clean-source abstention and competing taper/elliptical variation. No neural/model inference is involved.
3. Derive an interior domain from source support/axial margins, excluding every hard protected/pinned vertex. Physical edge-length distances drive erosion and the transition collar. If a sufficient core does not survive, preserve.
4. Project only eligible radial coordinates, retaining axial positions. Smooth collar weights reach zero before the fixed exterior. Reject excessive movement rather than clamp it into a false success. This is constrained triangle geometry; the collar is not an exact analytic cylinder.
5. Reproduce the complete proposal from independently bound source/graph/profile before qualification. Altered geometry, connectivity or receipt identity rejects. The service never modifies source or GIGv1.
6. Require closed connected oriented volume, unchanged Euler/connectivity, single-cycle manifold vertex fans, no face-normal reversal and exact canonical exterior. Independently audit canonical source, Float32 source and Float32 candidate with the existing native VCG/coplanar-overlap/foldover/degeneracy path.
7. Check nonincident triangle clearance using source triangle distance minus both triangles' maximum motion. Swept bounding boxes select possible pairs; a nonpositive/inconclusive bound rejects. This is conservative floating-point evidence for the canonical linear motion, not exact solid certification. Incident contacts also rely on fan/orientation and full endpoint audits; Float32 endpoints are audited independently.
8. Independently evaluate known-truth error in the same core, collar, attachment and exterior domains, radius/axis error and radial spread. Require the frozen truth/dimension/collar gates and actual GLB Float32 exterior/connectivity equality before the diagnostic's experimental `correct` decision.

Receipts use separate `genie.geometry-correction`, `genie.geometry-correction-validation` and `genie.geometry-correction-decision` schema/version1 envelopes, bound to source, parent GIG ID/revision/hash, frozen profile and candidate/output hashes. GIGv1 remains preserve-only. `review-candidate` is structural qualification, not final truth acceptance. `correct` in the offline decision is experimental only, with `production_approved:false`; it is not an app command or deployment capability. The old graph reader rejects these new envelopes.

## Final evidence

Final run: `output/verification/surface-v3-stage3-20261112-final-a/`.

- **6/6 eligible dense cases qualify:**2development plus4held-out. Core truth-error reduction78.199–78.742percent; maximum inferred radius error0.07954percent; maximum axis error0.005983degrees.
- **2/2 original coarse cases preserve:** no eligible core; original geometry is delivered unchanged. No claimed coarse-input denoising or relaxed protection.
- Every accepted core has7,807–8,484vertices. The source indices used for measurement are identical before/after; collar, attachment and exterior are measured separately. Accepted collars do not regress beyond the measured serialization floor.
- Canonical protected/exterior coordinates and ordered faces remain exact. Exported exterior equals the original's measured Float32 roundtrip, not the original Float64 bytes. Actual exported/reloaded ordered geometry is verified rather than assumed.
- All18native source/source-Float32/candidate-Float32 audits for qualified cases pass without detected defects; manifold/volume/topology/orientation gates pass. Clearance checks test104,706nonincident pairs in total without an inconclusive pair.
- Process-tree sampled RSS peak762,904,576bytes (about727.6MiB), elapsed369.420seconds including legacy workers, minimum available host RAM1,966,170,112bytes. Reserve is zero; RAM readings are telemetry only. This is CPU geometry/diagnostic capacity, not inference or whole-app qualification.

Every case retains source/truth NPZ and GLB, graph/assets, candidate/decision receipts, candidate GLB, per-region truth metrics and retained validation/legacy artifacts. `proof-preview.png` plots truth error and displacement. The separate review directory contains common-domain comparison metrics and matched original/candidate/displacement views; visual inspection is recorded in the task. No browser/native UI acceptance was run.

**Legacy comparisons:** `recover_target` runs on the identical source for both seeds/families. On the original cases, the first full v2 rebuild hits its120second owned-worker deadline; the second completes as an unqualified proposal. Both remain unqualified. The timeout is not assigned a zero quality score. A finite closest-triangle comparison on identical clean-source vertex samples is provided for available meshes, separately from the correspondence-based core truth gates. This does not prove general superiority over v2; exact exterior preservation and scoped core improvement are the demonstrated advantages.

For context, dense seed43's finite whole-source closest-surface RMS is0.000903original,0.000789local candidate and0.000459legacy `recover_target`, in fixture model units. The legacy proposal changes the exterior; the local candidate leaves it exact. The completed full v2 proposal on original seed20261107 measures0.000736against0.007913original on those common samples, while remaining unqualified. Thus the78percent figure describes the selected core's correspondence error, not whole-object error reduction or a claim that all legacy geometry is worse. Sparse one-sided surface samples alone do not establish detail/topology/appearance acceptance.

**Tests:**109focused checks PASS57.678s:15new correction/control tests plus94existing graph/analysis/surface/RAM tests. Controls cover clean/unknown abstention, tapered/elliptical/partial support, coarse protection, explicit rejection/whole-source locks, annotated relief, conflicting pins, stale source/receipts, altered geometry/connectivity, zero-reported RAM, insufficient geometric core, cancellation, actual allocation-failure propagation, opposing-sheet path contact, native-audit failure and old-reader refusal. A preliminary14-test run and development artifact were superseded; they are not counted twice.

Reproduce in fresh output directories:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_autocorrect tests.test_surface_intent tests.test_surface_v3_analysis tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_relief_diagnostic tests.test_ram_policy
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_autocorrect_verify --output output/verification/surface-v3-stage3-NEW
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_autocorrect_review --run output/verification/surface-v3-stage3-NEW --output output/verification/surface-v3-stage3-review-NEW
```

No arbitrary host-RAM guard, app restart, user-file overwrite, new model, frontend/native build or production integration was introduced. Existing source/fitting/default paths remain unchanged.

Final58owned-document links/whitespace and source AST checks pass. Main experiment, review-code/run identity and every saved decision/output hash match. Context audit exits1 for240broad existing/intentional source-fingerprint differences and stale generated inventory only; no link/entry-size/other errors and no broad refresh. Final named source/docs checkpoint: `refs/autosave/surface-v3-stage3-20261112`; receipt at `output/verification/surface-v3-stage3-20261112-checkpoint/final-checkpoint.json`. Shared HEAD/index and unrelated work are retained.

## Updated outline and recommended next step

0. **Audit/design — complete.** Reuse and known-failure boundaries recorded.
1. **Immutable-source analysis foundation — complete.** Inspectable evidence/support/protection; broader recognition remains incremental.
2. **Durable GIG foundation — complete.** Strict source identity, graph/evidence/support/protection and graph-only persistence.
3. **Bounded local proof — complete within the eligibility boundary above.** Source-only constrained candidate, independent assembly/truth acceptance, frozen held-out evidence and preserve/reject controls. Coarse/noisy eligibility and general automatic intent remain open; no product promotion.
4. **Protected organic experiment — recommended next.** Freeze panda source/cameras and manually annotated protection/ROI controls. Preserve eye/nose/mouth/hat and all shell contacts. Demonstrate body-region improvement separately using fixed matched reference/relief measurements; distinguish annotation-assisted from automatic behavior. No full-body rewrite justified by the cylinder result.
5. **Feature-guided representation.** Integrate graph guidance with selected fitting/layout backends and prove hard protection, seams, assembly validity and safe fallback before broader mixed analytic/SubD fitting.
6. **Product integration.** Capability-gated jobs/API/editor, source/graph/geometry history, Keep/Discard, project save/reopen/export, appearance updates, generation/Fusion/batch and backward compatibility. Defaults stay qualified legacy until each path passes.

Recommended next action: create the Stage4 frozen panda protection/measurement fixture before modifying organic geometry. Keep coarse-mesh analysis-scale improvement as a separately tested dependency; do not relax existing hard locks to obtain either a mechanical or organic pass.
