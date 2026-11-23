# Surface v3 — Stage 1 result and current project outline

Updated: 11 November 2026. Owner: Codex /root. [Task](tasks/2026-11-11-surface-v3-stage1.md), [architecture proposal](SURFACE_V3_AUTOCORRECT_PROPOSAL.md), [RAM fixes completed first](RAM_RUNTIME_FIX_2026-11-11.md).

Follow-on: [Stage2 durable GIG is now complete](SURFACE_V3_STAGE2.md). Its report contains the current outline and Stage3 recommendation; the Stage1 results and original next-step rationale below remain historical evidence.

## Outcome

Stage 1's analysis foundation is implemented and verified: geometric hypotheses, source correspondence and protection evidence can be inspected without changing the source. The output is preserve-only recognition evidence. It does not yet correct geometry, infer semantic intent, persist a general Geometry Intent Graph (GIG), or replace the existing Surface finish.

The project combines existing primitive detection, local differential evidence, explicit uncertainty/protection and later constrained corrections. The GIG will connect those services independently of the final triangle, analytic or SubD representation. Existing v1 generation/editor/persistence and v2 evaluators remain reusable backends; their prior quality failures remain open.

## Implemented boundary

- Pure plane/cylinder proposal adapters reuse the existing v2 detectors without calling `recover_target`. Connected full-source supports, full-source parameter refits, residuals and tolerance evidence are retained. Cylinder axis refinement remains an explicit uncertainty.
- Ordered source geometry hashes, original vertex/face IDs and exact face/barycentric anchors distinguish evidence from reconstructed geometry. The optional source mapper rejects distant or ambiguous sheet/fan correspondence rather than inventing references.
- Source boundary/sharp-dihedral chains, nonmanifold flags, bounded multiscale PCA/normal evidence and nearby opposing-sheet risk create inspectable protection evidence. Unknown and overlapping hypotheses remain explicit and preserved.
- No semantic feature names or calibrated confidence probabilities are claimed. General ridge/valley extraction, symmetry and broader primitive families remain follow-on work; derived cylinder circles are geometric guides, not recovered design curves.
- Independent input/sample/index/cardinality limits and cancellation remain. Host RAM is never an admission or abort threshold; actual allocation failure remains a real failure.

Implementation: [analysis service](../../genie3d_api/surfaces/analysis_v3.py), [behavior tests](../../tests/test_surface_v3_analysis.py), [CPU diagnostic](../../scripts/diagnostics/surface_v3_analysis_verify.py), [offline viewer builder](../../scripts/diagnostics/surface_v3_analysis_review.mjs).

## Fresh evidence

Final artifact directory: `output/verification/surface-v3-stage1-real-20261111-b/`.

- Noisy attached-boss fixture: 2,434 vertices / 4,864 triangles; 4 plane and 2 cylinder hypotheses; 3 derived circle guides. Exterior and all other geometry remain unchanged.
- Organic negative control: 2,562 vertices / 5,120 triangles; no primitive hypotheses; all vertices remain unknown. This is useful abstention, not a failed reconstruction.
- Saved panda original: 151,788 vertices / 303,560 triangles; 1 plane hypothesis, no cylinder; 142,505 unknown vertices remain preserved. There is no automatic eye/mouth/hat understanding.
- Saved car original: 118,046 vertices / 236,128 triangles; 17 plane hypotheses, no cylinder; 101,531 unknown vertices remain preserved. A visible wheel is not claimed to be a detected cylinder.

Every case retains identical ordered source arrays/hash. Both real input GLB byte hashes are unchanged. All reports say `accepted:false` / preserve because no correction is proposed. Protected, unknown and overlapping sets are evidence categories that can overlap; their counts are not segmentation accuracy.

Analysis completed in 8.843 seconds, with sampled process RSS peak 437,317,632 bytes (about 417 MiB). Minimum observed system availability was 5,106,778,112 bytes; this is telemetry only, with zero host-RAM reserve. These measurements cover the owned CPU analysis process, including serialization, and exclude later preview/viewer generation, model inference and whole-app capacity claims.

`report.html` is a self-contained original-triangle viewer with support/risk/curve overlays and evidence inspection. `preview.png` and each case's preview render all original triangles. Camera conventions affect display only. CPU previews were visually inspected; viewer bundling/syntax passed, but browser interactions and native application acceptance were not exercised.

`provenance.json` records source/config identities and final service/diagnostic/asset hashes; its scope explicitly separates the later preview change from the unchanged analysis service used for the run. Post-preview artifact regression passed independently (1 test, 1.837 s). Final context audit reports 236 broad existing/intentional source-fingerprint differences and a stale generated inventory; document links and entry-size checks pass. Inventory was not broadly refreshed.

The 15 Stage 1 tests passed within the final 156-test runtime/surface suite. They cover deterministic output, legacy parity, exact source preservation, connected supports, scale/translation, organic abstention, nearby-sheet/fan ambiguity, real zero-reported-RAM behavior, cancellation, invalid inputs and serialized overlay/source identity. The complete RAM repair validation totals 211 focused checks plus a successful frontend build; see its separate report.

Reproduce analysis in a fresh directory:

```powershell
.\venv\Scripts\python.exe -m scripts.diagnostics.surface_v3_analysis_verify --fixtures --input output/verification/surface-image-benchmark-20261107-a/panda/surface/original.glb --input-label panda --input output/verification/surface-image-benchmark-20261107-a/car/surface/original.glb --input-label car --output output/verification/surface-v3-stage1-NEW --timeout 240
node scripts/diagnostics/surface_v3_analysis_review.mjs output/verification/surface-v3-stage1-NEW
```

Saved source meshes are local prerequisites. No inference, app launch or user-asset overwrite occurs.

## Remaining stages and recommendation

0. **Audit/design — complete.** Source-grounded reuse, known failures and bounded experiment design are recorded in the proposal.
1. **Analysis foundation — complete within the boundary above.** Hypotheses, supports, protection, source maps and original-mesh overlays are available; broader recognition remains incremental.
2. **Minimal GIG — recommended next.** Version the graph, regions/features/relationships, source identity, evidence, uncertainty and protection. Prove graph-only save/reopen and rejection of stale hashes, invalid references, corrupt/oversized artifacts and unsupported versions before correction consumes it.
3. **Local autocorrection proof.** Correct only a supported interior band of the attached cylinder, with a fixed transition collar and exact unchanged exterior/connectivity. Freeze baseline/tolerance profiles before held-out runs. Compare unchanged source and existing v2 methods; validate full assembly and reject unsafe or unproven improvement.
4. **Protected organic experiment.** Use explicit panda fixture annotations as an experimental control. Demonstrate body improvement separately while preserving eye/nose/mouth/hat geometry and shell contacts; distinguish annotated from automatic evidence.
5. **Feature-guided representation.** Connect the GIG to selected existing fit/layout services, then prove guide survival, seams, protection and assembly validity. Introduce mixed analytic/SubD representation only where evidence justifies it.
6. **Product integration.** Capability-gated jobs/API/editor, graph and geometry history, Keep/Discard, project save/reopen, exports, appearance updates, and existing generation/Fusion/batch hooks. Preserve old-project compatibility and original-source fallback; promote defaults only after qualification.

The next coherent task is Stage 2, not a whole-object rebuild: turn today's source-scoped evidence into a strict durable contract. Stage 3 then has stable constraints to consume and a reproducible basis for rejection. No Stage 2 implementation is included in Stage 1.
