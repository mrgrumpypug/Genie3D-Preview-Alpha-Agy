# RAM runtime consistency report — 11 November 2026

Status: source fixes and focused validation complete. Owner: Codex /root.
[Task](tasks/2026-11-11-ram-policy-runtime-fix.md), [policy](RAM_POLICY.md), [original audit](RAM_GUARD_AUDIT_2026-11-11.md).

## Result

The audited app-owned host-RAM cutoffs have been removed. Low reported physical RAM, commit headroom or utilization no longer refuses admission, delays a worker, aborts an operation or reduces requested output quality in the reviewed paths. This includes the new Stage 1 recognition service. No arbitrary host-RAM reservation is configured.

- Surface v1/v2, native evaluation, feature field/detail work and CADFit retain cancellation and actual failures but no 2 GiB admission/abort floor.
- Model preflight treats host RAM as telemetry. CPU/offload availability no longer requires a guessed footprint/minimum; unavailable adapters and GPU limitations still report correctly. The multi-photo route now reports the actual unsupported GPU/model reason instead of telling users to close RAM-heavy apps.
- Batch admission and capacity use GPU reservations, explicit worker limits and ownership. Host-RAM envelope estimates remain informational, without an extra 2 GiB floor or subtractive admission accounting.
- Materials retain GPU-specific checks. Host RAM cannot cause the former 3 GiB wait/refusal, 768 MiB abort, smaller automatic atlas or changed numerical output. Bounded sample chunks remain an implementation detail; they no longer derive a host-RAM reserve. Requested atlas sizes remain explicit.
- Optional legacy generated painting is attempted when requested rather than skipped below 9 GiB free RAM. Fusion25's separate photo-only rule still preserves its fused geometry.
- Alternative Fusion geometry paths no longer abort at 512/768 MiB or compare allocation estimates with free physical RAM. Independent 90/150-million grid-cell limits remain intact.
- Isolated-worker startup no longer waits on a RAM reading. MemoryPressure is passive telemetry; guessed physical/commit floors cannot stop its owned worker tree. Actual allocation errors, including Windows error 1455, still use the existing cleanup/error path.
- Audited diagnostics no longer require RAM cleaning before testing or kill workers at predicted RAM floors. Further scanning found and removed low-RAM aborts in `hunyuan_memory_compare.py` and `material_frontend_verify.py`, and the RAM-only batch qualification floor, in addition to the originally listed checks.

## Verification

- **156 checks PASS**, 60.349 s: new cross-path RAM-policy checks plus preflight, worker pressure/supervision, surfaces, Stage1, batch and material reconstruction.
- **5 geometry checks PASS**, 0.285 s, in the existing qualified CADFit runtime with manifold3d: low-reported-RAM Boolean assembly, unchanged union and geometry-quality behavior.
- **50 additional checks PASS**, 28.534 s: Fusion routes/integration/decisions/Fusion25 and material runtime contracts. These use fixtures; they do not run generation models.
- TypeScript/Vite frontend build PASS. Existing Starlette deprecation and Vite bundle/externalization notices are not claimed fixed.
- Cross-path tests explicitly report zero host RAM while work succeeds, verify identical material quality/plans across host-RAM readings, retain GPU reservation refusal, exercise native evaluation/intersection auditing with zero reported RAM, retain cancellation, preserve source on actual allocation failure, and retain actual OS allocation-error cleanup.
- AST/control-flow review and targeted text search found no remaining host-RAM admission/wait/abort/quality cutoff in the reviewed app/diagnostic scope. Remaining RAM-dependent branches are the generation cleanup notice/GC and Companion heartbeat pressure classification; both are nonblocking. Aggregate telemetry aliases in the scanner were manually distinguished from decision logic. This is source/test evidence, not a proof of every possible runtime path.

The first broad run exposed an open NPZ handle in a Stage1 test and missing manifold3d in the main environment. The handle is now closed explicitly; geometry tests were rerun in their existing qualified runtime. No failing run was counted as a pass and no dependency installation was needed.

## Operational boundary

No actual high-memory model inference or claimed crash reproduction was performed. These changes remove predictive policy blocks; actual allocation failures remain possible and handled. Earlier crashes cannot be retrospectively attributed to RAM guards without their evidence.

Long-lived API processes must import the changed modules before exhibiting the new behavior; packaged distributions need a normal update/build. Fresh Stage1/native diagnostic workers import current source directly. Activation/process ownership is checked separately; do not equate a source patch with a refreshed running process or stop an active user job.

The running development API has now been refreshed through the existing native supervisor. The workspace command/parent chain was verified, IDLE was checked twice and no API child workers were present before terminating only its managed Python redirector. The desktop process and open project were retained. The supervisor restarted the backend from current source; a subsequent `/health` read returned `ok`. Ownership/activation receipt: `output/verification/ram-policy-audit-20261111-a/backend-refresh.json`. This does not claim a packaged release rebuild or a high-memory generation run.

Pre-change source is preserved at `refs/autosave/ram-runtime-before-20261111` (`e08e4045f1a9165f0622db19217be3d2d8ad8fc0`). Shared main/index and unrelated work are retained.

Final documentation/context audit: 86 owned-document links and whitespace checks pass; the project check exits1 for 236 broad existing/intentional source-fingerprint differences and a stale generated inventory, with no other errors. No broad inventory refresh was performed. Final named source/docs checkpoint: `refs/autosave/ram-runtime-stage1-20261111`.

After this report, Stage1 recognition completed on both fixtures and the saved panda/car originals with all source arrays and real GLB bytes unchanged. See [Stage1 results and updated outline](SURFACE_V3_STAGE1.md). No geometry correction or Stage2 GIG is claimed by this report.
