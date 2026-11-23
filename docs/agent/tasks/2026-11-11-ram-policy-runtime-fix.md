# Runtime RAM policy consistency, followed by Surface v3 Stage 1

- Status: complete
- Owner: Codex /root
- Updated: 2026-11-11, Europe/Prague
- Goal: remove audited arbitrary host-RAM admission/wait/abort/quality decisions, validate consistency and write a report, then resume/finish Stage1 and deliver remaining stages, recommended next step and updated outline.
- Authorization: user explicitly requests runtime fixes based on the audit, followed by Stage1 continuation. This supersedes the earlier Stage1 pause and measured-run deferral once RAM consistency is verified.
- Scope: audited app-owned surface/CADFit, preflight, batch, material, Fusion and worker-pressure paths; relevant diagnostics/tests/docs. Preserve VRAM-specific constraints, actual allocation-error handling, ownership/unload, cancellation, source/data/geometry integrity and independent API/index/cardinality constraints. No unrelated cleanup, model inference, launchers or user-asset overwrite.
- Owned/shared files: audited runtime modules listed in RAM_GUARD_AUDIT_2026-11-11.md; affected tests/diagnostics; new runtime consistency regression/report; Stage1 task/source/viewer and narrow coordination/docs. Single writer; existing dirty main work retained.
- Baseline: main with extensive prior changes; refs/autosave/ram-policy-20261111 preserves prior policy and paused Stage1. Required overview packet fails 127690/24000 character limit; selective reads used. No unrelated current writer noted in latest shared entries.

## Checkpoints

- Re-read MANDATORY, global RAM skill, project instructions, current state/index, audit/task and Stage1 records. Plan: remove physical/commit snapshot policy gates directly, keep telemetry and compatibility interfaces as needed; no new guessed reservation.
- Pre-change source checkpoint e08e4045f1a9165f0622db19217be3d2d8ad8fc0 at refs/autosave/ram-runtime-before-20261111. Removed audited runtime/diagnostic thresholds and further scan findings; independent cell/shape/stencil/GPU/cancellation/actual allocation-error behavior retained.
- Runtime consistency report written at docs/agent/RAM_RUNTIME_FIX_2026-11-11.md before Stage1 resumption. Final 156 main-runtime checks PASS60.349s, 5 qualified-geometry checks PASS0.285s, 50 additional Fusion/material contracts PASS28.534s; frontend build PASS. Initial NPZ open-handle defect fixed and missing manifold dependency handled using existing qualified runtime; failed initial run not counted as passing. No model inference.

## Validation

211 focused checks PASS across main and qualified runtimes; cross-path zero-reported-RAM behavior, preserved GPU admission, source on actual OOM, native evaluator/audit, OS1455 worker cleanup and cancellation covered. Source control-flow/keyword review classified remaining RAM reads as telemetry/cleanup, no host-RAM policy cutoff found in reviewed scope.

Managed API activation complete: verified workspace parent chain, IDLE twice, no active API child workers; terminated only redirector33500. Existing native desktop4248 retained and supervisor restarted API under36396/20452. Receipt output/verification/ram-policy-audit-20261111-a/backend-refresh.json; later read-only health returns ok. No launcher, desktop shutdown or model inference.

Fresh Stage1 fixture/organic/panda/car analysis completed8.843s,417MiB sampled analysis RSS, zero reserve. Every ordered source unchanged and both real GLB byte hashes unchanged. Viewer built and full-triangle CPU previews inspected; browser/native interactions unrun. Runtime/Stage1 results and maintained architecture/state/operations/outline updated.

## Next action

Authorized runtime repairs/report and subsequent Stage1 are complete. Post-preview artifact regression PASS1test/1.837s; Python AST/Node syntax and86owned-document links/whitespace PASS. Final context audit exits1 for236broad existing/intentional source fingerprint differences and stale generated index; no broken links/entry-budget/other errors, no broad refresh. Receipt output/verification/ram-runtime-20261111-final/context-check.txt. Final private-index Guardian checkpoint will be saved under refs/autosave/ram-runtime-stage1-20261111 without moving shared HEAD/index.

Recommended next task: Stage2 strict GIG schema/reference validation and graph-only persistence as specified in SURFACE_V3_STAGE1.md. High-memory model inference, packaged release rebuild and native/browser acceptance were not run. No task-owned worker/model process remains.

Guardian milestone a198f2e36b3dbb0a43b96e6c2cf63b5ffb91011e verified:66named files match the workspace, shared HEAD/index unchanged. Initial wrapper parameter binding failed before commit creation; retry used explicit argument arrays, no recovery/destructive operation. Broad milestone diff-check reports only pre-existing STATE.md trailing blank line; not cleaned as unrelated. Final receipt-only descendant checkpoint uses the same named ref; exact final hash in output/verification/ram-runtime-20261111-final/checkpoint.json.
