# Surface v3 — Stage 2 results and updated project outline

Updated: 11 November 2026. Owner: Codex /root. [Owned task](tasks/2026-11-11-surface-v3-stage2.md), [Stage1 evidence](SURFACE_V3_STAGE1.md), [architecture proposal](SURFACE_V3_AUTOCORRECT_PROPOSAL.md), [standing RAM policy](RAM_POLICY.md).

Follow-on: [Stage3 bounded local proof](SURFACE_V3_STAGE3.md) is now complete within its explicit eligibility boundary. That report contains the current outline/Stage4 recommendation; Stage2 results and original next-step rationale below remain historical evidence.

## Result

Stage 2 is complete within the graph-only boundary: the Geometry Intent Graph (GIG) now durably stores source-scoped geometric hypotheses, evidence, relationships, protection constraints and preserve/reject decisions. Every graph is validated against independently supplied original geometry as part of conversion, saving and reopening. No geometry correction, new detector or application integration is included.

The implemented project now has two reusable foundations: immutable-source analysis and a durable intent/evidence contract. Constrained correction, representation fitting and product workflows can follow without making a triangle layout the authority for intent. Existing Surface v1/v2 remain unchanged.

Implementation: [intent service](../../genie3d_api/surfaces/intent.py), [behavior tests](../../tests/test_surface_intent.py), [standalone graph diagnostic](../../scripts/diagnostics/surface_v3_intent_verify.py).

## Persisted contract

`genie.geometry-intent`, schema version1, is independent of the Surface v3 product name. A bundle contains canonical `intent.json` plus content-addressed `artifacts/<sha256>.json`. It stores no source triangle coordinates as a substitute for the authoritative mesh. Callers must independently supply the original ordered mesh, byte identity where applicable, frame and calibration.

- **Identity and revision:** stable deterministic graph/record IDs for identical source/configuration; monotonic revision checks on writes. Source identity includes ordered geometry SHA256, optional original-byte SHA256, vertex/face counts, explicit primitive ID, affine local-to-document transform and model/calibrated units. Changed indexing, winding, frame or calibration cannot silently reopen against the old binding.
- **Supports and correspondence:** hashed sorted unique vertex/face supports and source-face/barycentric anchors. All faces must stay inside their vertex support; anchors must address valid source triangles. Vertex anchors must match the exact triangle corner. Genuine interior barycentric anchors are representable. The present converter binds one already-loaded ordered mesh primitive, including a merged GLB; it does not reconstruct original GLB primitive IDs.
- **Regions and features:** complete preserved source, explicit unknown/protected regions, and feature regions with source extents, hypotheses, parameters, evidence and uncalibrated uncertainty. Source boundary loops are validated if supplied. Conversion leaves per-region boundary/neighborhood knowledge explicitly unknown rather than inventing it; Stage1 edge-chain evidence remains in the hashed analysis artifact.
- **Relationships:** inferred derivation and measured support overlap. Counts are stored separately from geometric residuals; no unmeasured geometric residual is invented. Parallel/coaxial/semantic relationships and solver activation are not supplied by this stage.
- **Protection and decisions:** hard source-preservation and explicit position constraints, with author, priority, exact tolerance provenance and conflict detection. Analysis risk protection cannot disappear. Unknown regions remain preserved. Every region needs a source/revision-bound preserve or reject decision, zero permitted movement and no output geometry. No calibrated confidence probability or correction approval can be inserted into version1.
- **Evidence/provenance:** full Stage1 evidence, analysis service version/configuration/config hash, source identity and support/manifest hashes survive reopening. The diagnostic separately records conversion-code hashes. These prove identity and structural consistency, not the truth of every detector hypothesis or calibrated statistical confidence.

The reader rejects unsupported versions/fields, duplicate JSON keys or IDs, noncanonical/corrupt/missing artifacts, unsafe paths/symlinks, stale references, bad transforms/units, invalid support indices/barycentrics, dangling links, incompatible hard constraints, dropped preservation and stale decisions. Finite byte/index/cardinality bounds define the artifact format: graph8MiB, individual artifact32MiB, total artifacts128MiB,512artifacts,4096records per collection and8million support entries. These are independent of available host RAM; no free-RAM threshold exists.

## Writes and ownership

Support files are immutable and hashed. The graph is the commit point: files are flushed and replaced atomically only after validation and support writes. Cancellation, simulated disk replacement failure and actual allocation-error propagation leave the previous graph readable and source untouched. Uncommitted content-addressed supports can remain after an interrupted write; automatic garbage collection is not part of this stage.

The filesystem API requires one writer. Its expected-revision check rejects stale updates and skipped/backward revisions; it is not a cross-process lock or a project-history implementation. Identical same-revision writes are idempotent. Application job serialization, undo/history and archive integration belong to Stage6. Old readers must reject a later schema that authorizes correction; Stage3 must extend/version that decision contract rather than silently reinterpret preserve-only version1.

## Validation and real-source evidence

Final **19 graph tests PASS**,7.043s. Coverage includes deterministic conversion, exact graph/support roundtrip, an all-unknown open source, valid and invalid boundary loops, independent metadata ownership, stale source/indexing/byte/frame/calibration, schema/ID/reference failures, support/anchor/feature validation, uncertainty honesty, protection conflicts, artifact corruption/missing/path/symlink rejection, fixed format limits, zero-reported-RAM behavior, revision checks, early/late cancellation, atomic replacement failure and actual OOM propagation.

A combined suite **93 tests PASS**,90.111s:18earlier graph tests plus75existing Stage1, surface document/finish/routes/subdivision/v2/relief and RAM-policy checks. The final graph run adds the late-cancellation test and reruns all19. Thus **94 distinct checks passed**; overlaps are not counted twice. Python AST and scoped implementation whitespace checks pass. No frontend/native source changed, so no new frontend or native build was needed.

Final artifact directory: `output/verification/surface-v3-stage2-20261111-b/`. Each case contains its standalone `intent.json` and support/evidence artifacts:

- **Noisy boss:**12regions,9features (6primitive hypotheses plus3derived circles),11relationships,1protection constraint. Graph22,698bytes; artifacts1,077,694bytes.
- **Organic control:**3regions,0features,0relationships,1protection constraint. Graph4,407bytes; artifacts1,076,956bytes.
- **Panda original:**4regions,1feature,0relationships,1protection constraint. Graph6,327bytes; artifacts6,383,010bytes.
- **Car original:**20regions,17features,3relationships,1protection constraint. Graph34,109bytes; artifacts5,765,740bytes.

All four graphs reopen exactly equal, and stale-source/future-version checks reject. Every ordered source, Stage1 analysis/NPZ file and real original GLB retains its hash. Real GLBs are independently hashed and loaded to verify that their ordered geometry matches the Stage1 NPZ; stored receipts alone are not treated as proof of the original bytes.

Final run9.249seconds, sampled process RSS peak219,516,928bytes (about209MiB), minimum observed system availability832,385,024bytes (about794MiB). Host reservation is zero; the availability reading never controls the run. These are bounded CPU graph/source-validation measurements, not a model-generation or whole-app capacity claim. Earlier run-a remains a superseded receipt; run-b hashes match the final code.

Reproduce using a fresh output directory:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_surface_intent
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_intent_verify --analysis output/verification/surface-v3-stage1-real-20261111-b --source-glb panda=output/verification/surface-image-benchmark-20261107-a/panda/surface/original.glb --source-glb car=output/verification/surface-image-benchmark-20261107-a/car/surface/original.glb --output output/verification/surface-v3-stage2-NEW
```

No application restart, model inference, geometry output, project archive/GLB graph embedding, UI or browser acceptance is claimed. No production finisher behavior was changed.

Final owned-document link/whitespace checks pass (56links), as do Python AST and implementation whitespace checks. Project context check exits1 for238broad existing/intentional source-fingerprint differences and a stale generated inventory, with no link/entry-size/other errors. No broad inventory refresh was performed. Receipt directory: `output/verification/surface-v3-stage2-checkpoint-20261111/`. Source/docs are preserved under `refs/autosave/surface-v3-stage2-20261111`; shared HEAD/index and unrelated work remain unchanged.

## Updated outline and recommended next step

0. **Audit/design — complete.** Source-grounded reuse, known failures and bounded experiment plan.
1. **Immutable-source analysis foundation — complete.** Primitive/edge/risk evidence, source correspondence, preservation and overlays; broader recognition remains incremental.
2. **Durable GIG foundation — complete.** Strict versioned source/evidence/support/protection contract, graph-only persistence and failure handling.
3. **Bounded local correction — next.** Freeze source/truth/baseline arms and regional tolerances before held-out evaluation. Extend the strict decision contract for a separately validated candidate. Correct only an eligible attached-cylinder interior, retain a bounded fixed transition collar and exact exterior/connectivity, audit the full assembly and preserve/reject unproven changes. Do not infer permission from graph existence or a smaller fitted residual.
4. **Protected organic experiment.** Explicit panda annotations as an experimental control; demonstrate body improvement separately from preservation of eyes/nose/mouth/hat and shell contacts. Keep annotated versus automatic evidence distinct.
5. **Feature-guided representation.** Connect GIG constraints to selected existing fit/layout services; prove guide survival, hard protection, seams, assembly validity and safe rejection before broader analytic/SubD fitting.
6. **Product integration.** Capability-gated jobs/API/editor, graph/geometry history and Keep/Discard, project save/reopen and export, appearance updates, generation/Fusion/batch hooks and old-project compatibility. Qualify each path before default promotion.

**Recommended next action:** start Stage3 by freezing the attached-boss comparison fixtures and tolerance profile. Keep clean truth evaluation-only; use held-out seeds/rotations/scales and taper/partial-arc/near-sheet/protected-detail/conflicting-pin/cancellation negatives. Only then permit an interior-band correction through the versioned graph/candidate validator. This is a local proof before panda/car-wide reconstruction.
