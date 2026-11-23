# Surface v3 Stage 4c — valid-source organic qualification

**Follow-up:** [Stage5 representation result/current outline](SURFACE_V3_STAGE5.md) is now delivered: infrastructure/structure pass, quality0/6. Its Stage5b fidelity recommendation supersedes this report's historical next-step recommendation; Stage4c results and panda limits below remain unchanged.

12 November 2026. [Owned task](tasks/2026-11-12-surface-v3-stage4c.md), [preregistered profile](SURFACE_V3_STAGE4C_PROFILE.json), [preceding panda experiment](SURFACE_V3_STAGE4B.md).

## Outcome

**Stage4c passes within the declared controlled-truth family: 6/6 positive cases, including 4/4 fresh held-outs, qualify.** Core RMS error falls 57.97–66.88%; every collar improves and all protected details stay exact. Both retained invalid panda inputs reject before proposal. The solver and its settings are byte-unchanged; no tuning follows measurement. This is a scoped organic proof, not retroactive panda qualification or real-body quality approval.

## Frozen scope and method

The protocol/seeds were saved at **`f1183f255422a8f766b253501dc4044a3c04236c` before constructing any inputs or measuring correction**. Diagnostic implementation was saved at **`0ef9f412123eca3ef7450262b904c29d272e68a8` before the full source freeze**. No engine or solver-parameter changes are made in this stage. The profile binds exact bytes of `organic_v3.py`, `autocorrect.py`, `analysis_v3.py` and `intent.py`; selection/solver settings equal Stage4b profilev9.

The new family consists of smooth radially warped ellipsoids with explicitly protected raised medallion and crest details. Unit-icosphere subdivision 6 gives **40,962 vertices / 81,920 triangles** per mesh, with one closed shell / Euler 2. Shape A axes are 0.75/1.1/0.85 and shape B axes 1.0/0.9/0.7; sinusoidal radial warp and Gaussian raised-detail parameters are fixed in the profile. This is a simpler, more uniform triangulation than the generated panda. Known analytic geometry supplies actual clean truth for these controls; it is not a photographed-object ground truth or automatic anatomy recognition.

An explicit front-body permission region excludes both detail caps and all initial hard analysis risks. Each shape's source IDs, physically eroded core/transition collar and injection support are frozen before correction. All later noisy-input hard pins, fit abstentions and contact rollbacks remain in those same scoring cohorts. No candidate-dependent vertex selection is permitted.

Noise is independent seeded normal displacement with sigma 0.0001 times local truth extent, only on the frozen core+collar. Rigid transforms/uniform scales are applied afterward. The six declared cases are:

- Shape A development seeds 73129 / 94321, identity frame.
- Shape A held-out 207071, Y rotation 27 degrees, scale 0.7, translation (0.31,-0.2,0.1).
- Shape A held-out 318211, Euler (12,-18,23) degrees, scale 1.35, translation (-0.4,0.2,-0.3).
- ShapeB held-out 429293, Y rotation -31 degrees, scale 1.1, translation (0.2,0.1,0.25).
- ShapeB held-out 540361, Euler (18,24,-11) degrees, scale 0.85, translation (-0.15,-0.24,0.3).

The solver receives only source geometry, source-bound graph/protection and a minimal engine profile containing the unchanged selection/solver settings. Clean positions, generator formula/shape labels, noise parameters, truth reference and reference frames remain inside the independent evaluator. No generation/model/app/API/editor path is activated; host RAM has zero reserve and telemetry never controls work.

## Input validity and acceptance

Every declared clean truth and noisy input is independently audited in canonical and Float32 precision **before any correction proposal**. Starting geometry must be closed/oriented and have no detected native intersections/overlap/foldover/degeneracy. An invalid positive input remains an explicit failed case and prevents family qualification; it is never silently filtered or reseeded.

The two earlier panda inputs 1103 / 2909 are retained by NPZ/ordered-geometry/historical-validation hashes. Their canonical/Float32 source audits are executed again. Expected rejection happens before calling the solver; this is a source-validity regression, not a claim of repairing those meshes or newly rerunning their full candidate pipeline.

Every positive correction still requires **at least 50% fixed-core truth RMS recovery**, collar non-regression beyond measured Float32 serialization error, exact canonical/serialized hard locks/exterior/connectivity, replayable candidate identity, canonical/Float32 native source/candidate audits, unchanged topology/fans, orientation paths and nonincident clearance. Protected detail uses fixed 48×48local-frame rays and source-aligned relief. Freeze verifies that every ray's first-hit face belongs entirely to protected geometry. Candidate/reference comparison uses the stored inverse frame, not a fitted alignment, and the same camera/synthetic-truth silhouette masks.

All six positive cases, all four held-outs and both negative rejections must pass for this family's scoped qualification. Smoothness or preserved detail alone cannot pass. Results on a new family do not retroactively qualify the generated-panda denoising cases.

## Evidence

**141 regressions pass in 73.289 s:** 131 previous checks plus 10 new benchmark checks. New coverage includes deterministic closed truth, protected detail-ray coverage, frame/order/scale roundtrip, solver payload separation, both-precision validity requirements, explicit invalid-positive retention/no solver call, frozen-asset tamper/path escape, malformed/duplicate/unsafe/lowered-gate profile rejection and real native valid/intersecting input audits. No solver tests or acceptance gates were weakened.

**All inputs were frozen and audited before correction.** The fixture at `output/verification/surface-v3-stage4c-fixture-20261112-a/` has manifest SHA256 `f9f2b329e423f89ddf653d1618e111f646bf9e553ce3d1ba904efc3ef2e57dec`; benchmark profile SHA256 `05223009328d6f532ca276ca761efbacae52c98dfe87ee1647513bb199836b6e`, minimal engine profile SHA256 `a53fa77f6f93bdfcf9149b4bba6b2fbabfc632f99c49b36849f814eb96c981f6`. Shape A freezes 2,739 core / 1,012 collar IDs; shape B 1,738 core / 1,680 collar IDs. No scored vertex is removed after seeing a proposal.

Final run: `output/verification/surface-v3-stage4c-final-20261112-a/`. Actual exported/reloaded Float32 correspondence metrics:

- Development 73129: core 66.8421%, collar 33.7109% recovery.
- Development 94321: core 65.0831%, collar 32.2525% recovery.
- Held-out 207071: core 66.8820%, collar 34.7633% recovery.
- Held-out 318211: core 65.2273%, collar 33.0003% recovery.
- Held-out 429293 (second shape): core 57.9707%, collar 28.3058% recovery.
- Held-out 540361 (second shape): core 62.8542%, collar 28.9052% recovery.

Every case passes the unchanged 50% core gate, collar gate, exact canonical/Float32 hard-lock/exterior/connectivity checks, source/GIG immutability, native topology/fan/orientation/contact checks and fixed-reference non-regression. Both 48×48 protected detail arrays are exactly equal in every case; source-aligned relief responses are 1.0. Whole and interior body-mask IoU are 1.0 against synthetic truth at the stored frame/camera. These reference scores establish preservation, not real-object accuracy.

**52 native audits are executed:**24 pre-correction positive truth/input audits and 24 qualification source/candidate audits pass. The four canonical/Float32 audits of the two intentionally retained panda negatives report their existing four self-intersecting faces and reject as required. They are expected negative outcomes, not positive passes. All positive meshes retain one closed component / Euler 2. Canonical nonincident path checks cover 2,934 pairs with no inconclusive pair or contact rollback; canonical/Float32 orientation gates pass. This is floating-point tessellation evidence, not exact continuous-surface solid certification.

Fixture construction/audits take 200.940 s and peak 798,502,912 bytes sampled process-tree RSS (761.5 MiB). Correction/evaluation takes 198.612 s and peaks 457,846,784 bytes (436.6 MiB). Host reserve is zero; resource telemetry has zero errors and never changes work. These numbers characterize this smaller controlled family, not the whole application or an optimization claim against the panda benchmark.

Review at `output/verification/surface-v3-stage4c-review-20261112-a/` retains six matched truth/input/candidate views, a six-case recovery chart and a fixed-core error histogram. Shape A development/transformed and both shape B held-out views, chart and histogram were inspected. The gross shape/raised detail remains intact; the small noise amplitude is difficult to assess at overview scale, so quantitative correspondence and depth checks carry the improvement/preservation evidence.

Independent verification confirms unchanged engine/settings and original panda GLB bytes; every frozen input/profile/cohort/frame/graph/annotation hash; canonical candidate NPZ and exported GLB/receipt/decision bindings; all hard locks/feature vertices/exterior coordinates; independently recomputed core/collar metrics; and review/run identity. Artifact evidence is retained under `output/verification/surface-v3-stage4c-20261112-checkpoint/`. Final source/document checks and checkpoint receipt are recorded there.

Final checks pass for two new source ASTs, 315 local maintained-document links and new-file whitespace. Context check exits 1 for 243 broad existing/intentional source-fingerprint differences and stale generated inventory only; no other errors and no broad refresh. Final source/docs ref is `refs/autosave/surface-v3-stage4c-20261112`; exact receipt `output/verification/surface-v3-stage4c-20261112-checkpoint/final-checkpoint.json`. Shared HEAD/index and unrelated work are retained. No task-owned process remains.

Reproduce into fresh directories:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_organic_family tests.test_surface_organic tests.test_surface_autocorrect tests.test_surface_intent tests.test_surface_v3_analysis tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_relief_diagnostic tests.test_ram_policy
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_organic_family_verify freeze --output output/verification/surface-v3-stage4c-fixture-NEW
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_organic_family_verify run --fixture output/verification/surface-v3-stage4c-fixture-NEW --output output/verification/surface-v3-stage4c-NEW
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_organic_family_verify review --fixture output/verification/surface-v3-stage4c-fixture-NEW --run output/verification/surface-v3-stage4c-NEW --output output/verification/surface-v3-stage4c-review-NEW
```

## Updated outline and next step

0. Audit/design — complete.
1. Immutable-source analysis — foundation complete; broader recognition remains incremental.
2. Durable GIG — foundation complete; source identity/evidence/support/protection and graph-only persistence.
3. Local mechanical proof — qualified for the disclosed dense/low-noise cylinder family; coarse cases preserve.
4. Organic proof — Stage4c qualifies this valid-source, annotation-assisted analytic family, including four fresh transformed/second-shape cases. Panda structural/protection evidence remains available; its previous 1/4 noise-control result and independently unapproved real-body quality are unchanged.
5. Feature-guided representation — offline graph-guided fitting/layout, shared boundaries, hard protection, assembly validity and fallback. Pending.
6. Product integration — capability-gated jobs/API/editor, history/Keep/Discard, save/reopen/export and generation/Fusion/batch compatibility. Pending.

**Recommended next step: Stage 5 offline feature-guided representation.** Use the qualified local mechanical and organic families to connect graph guidance with one selected existing fitting/layout backend. Start with a bounded patch, explicit source-to-representation mapping and exact fixed boundaries; require representation roundtrip, sampled-shape/error checks, native assembly validity and preserve/reject fallback before mixed analytic/SubD expansion. Keep this experiment independent of production jobs/API/editor.

Real-object body accuracy, nonuniform generated meshes, automatic intent recognition and broad generalization remain open acceptance work. The original panda must remain unapproved until independent evidence supports improvement; the Stage4c family cannot override the earlier failed controls. Those limitations carry into Stage5 and must be resolved before relevant product paths are promoted in Stage 6. No production gate is weakened by advancing an isolated representation prototype.
