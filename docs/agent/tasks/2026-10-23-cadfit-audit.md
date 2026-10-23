# CADFit failure audit

- Status: complete (audit only; product defects remain)
- Updated: 2026-10-23
- Owner: Codex /root
- Goal: identify why enabled CADFit produces no useful result; distinguish actual saved failure, runtime readiness, algorithm limits and UI reporting.
- Authorized scope: read-only application/source/artifact audit and bounded CPU checks; audit documentation only. No model generation, runtime installation, app restart or source fixes.
- Files owned: docs/agent/tasks/2026-10-23-cadfit-audit.md; audit report to be added. Shared updates/changelog/state append only.
- Baseline: main; extensive pre-existing source and documentation edits retained. Mandatory/shared notes/state/index/workflow read. Overview packet failed its size ceiling (104671 > 24000); selective source retrieval used.

## Checkpoints

- CADFit toggle/request/job/isolated helper path exists. Helper preserves original and returns a rejection report on most failures. Runtime and pinned-source marker exist at expected paths; executable readiness still unchecked.
- Found one current production finish.json (October 21), to inspect next. Historical October 8 full-car experiment timed out after 600 seconds; synthetic tests alone were accepted for October 15 integration.

## Findings

### 1. Confirmed immediate failure: generated input fails CADFit topology admission

The only production `finish.json` found under current `output/` is `output/08b01411-cadfit/finish.json` (October 21). It records `requested=true`, `accepted=false`, `executed=false`, `worker_dispatch_attempted=false`, `execution=not_started`, reason `CADFit requires an oriented closed mesh; original retained`. There is no `fit/` worker output in that directory. This establishes that saved attempt's cause; association with the user's currently viewed model is not independently verified.

Reloaded preserved `original.glb` with `trimesh.load(..., force='mesh', process=False)`: 492611 vertices, 985314 faces, finite coordinates, consistent winding, zero boundary edges, four nonmanifold edges each incident to four faces. `is_watertight=false`, `is_volume=false`; signed volume alone does not establish a valid solid. This is not simply an open hole: the generic message conceals the actual defect.

Diagnostic copies only: vertex welding changed no counts/validity; duplicate-face removal found zero duplicates. Five degenerate faces exist; removing them eliminates nonmanifold edges but exposes three boundary edges, and the result still fails watertight/volume checks. Volume changes by approximately -4.92e-12. No mesh was saved or repaired. A reliable repair must validate local boundary topology and detail rather than blindly delete faces or globally remesh.

Source: `cadfit_finish.py:68` rejects before dispatch. There is no topology diagnosis/repair between receiving the generated mesh and that check. The guard protects the CAD kernel but the integration does not handle this real generator output.

### 2. Confirmed reporting defect: CADFit failure can appear as successful generation

`gen_runner.py:838` saves `self.cadfit_report`; `finish_mesh` catches ordinary failure/rejection, logs the reason and returns the original. The outer job then exports and completes without `job.error`. `server.py` final `/status/{job_id}` event includes reconstruction/material report but omits the single-image CADFit report. `ProgressOverlay.tsx:40-48` completes whenever `done` has no error; completion callback receives only the download URL. `App.tsx` has no CADFit-specific outcome handling. Thus requested/accepted are not equivalent, and the persisted request toggle alone cannot demonstrate fitting success. Logs are streamed, so the failure is not wholly silent, but there is no durable dedicated single-image result notification through this path.

`batch_worker.py:101` explicitly discards the structured fitting result with `mesh, _ = finish_mesh(...)`. Photo Fusion does retain `state['cadfit']`, warnings and geometry hashes for Fusion2.5; it is better instrumented than single-image/batch. Fix reporting across all paths while keeping successful base generation distinguishable from rejected finishing.

### 3. Real-car capability remains unqualified; algorithm differs from desired local regularization

`fusion_cadfit.py` exports the whole mesh to STL, invokes upstream sketch/extrusion/revolve greedy reconstruction (`max_iterations=1`, fillet/chamfer disabled), then restores coordinates and validates the rebuilt mesh. The upstream may create an approximately 30000-face fitting proxy and can fall back to voxel remeshing that proxy. It is not an implemented region classifier that pins detailed regions and corrects only supported local primitives/relationships. Inference: complex organic/styled surfaces and nearly-million-face input are a difficult match for this global reconstruction plus detail-preservation contract; this audit did not measure their fitting runtime.

Actual preserved evidence: `cadfit-selective-single-worker-20261008/experiment.json` reports timeout; the task records 600.289 seconds and no final STL/program/IoU triple. `adaptive-cadfit-ring-bounded-20261008` completed in 51.521 seconds, final IoU 0.9976126. Today's exact `validate_fit` on its saved original/proposal PASSES: p95 0.0004120964, maximum 0.0007402301, relative volume change 0.0000978516. Do not compare its old nearest-sampled-point p95 directly to the new point-to-triangle gate; they are different metrics. A later ring resume was RAM-reserve blocked. This is evidence of simple-shape capability, not accepted full-car finishing.

### 4. Conservative acceptance and resource limits deliberately retain the original

Current gate requires matching connected component count and Euler number; bounds change <=0.5% of maximum extent, volume change <=2%, bidirectional sampled surface p95 <=0.2% and maximum <=0.5%. Photo paths additionally require per-supported-view non-regression and measurable coverage/objective improvement (`fusion_evidence.refinement_accepted`); equal-quality geometry can be rejected even if regularized. No curvature/primitive-quality score measures the user's desired improvement. These limits protect detail; loosening them alone is not a demonstrated fix.

Production limits: 2 GiB available RAM monitored throughout and 600-second worker deadline. Application call does not pass the adapter's optional `resume_from`, so production attempts do not resume completed analysis. Saved October21 attempt was rejected at topology admission, not these later checks. Current sampled free RAM 3.209 GiB is only a present-time observation, not historical evidence or a resource guarantee.

### 5. Local runtime is healthy; fresh-install capability is not provisioned here

Expected runtime and upstream marker exist. Python3.11 imports `trimesh`, `cadquery`, `rtree` successfully; all pinned upstream file hashes match. An ezdxf cache-directory warning was nonfatal. Missing packages/source are not the cause of this local saved rejection.

Distribution staging copies allowlisted API/vendor sources and does not include `output/experiments/cadfit-source` or the separate CAD runtime. `runtime-requirements.txt` explicitly calls CADFit optional. Helper resolves those hardcoded workspace-relative paths; settings provide no readiness query/gating. Inference from staging source: a clean standard staged installation without separately provisioned CAD assets will retain the original with a missing-runtime reason. No new installer was built or installed to qualify this independently.

## Validation

- PASS runtime imports and all pinned upstream source SHA256 comparisons.
- PASS bounded topology inspections and in-memory copy diagnostics above; original artifacts preserved.
- PASS current exact geometry gate on the saved synthetic ring proposal.
- PASS `output/experiments/cadfit-runtime/Scripts/python.exe -m unittest tests.test_cadfit_finish tests.test_cadfit_resume`: 10 tests, 1.885 seconds after approved rerun. Seven initial errors were sandbox Windows Temp permissions, not functional test failures. Worker dispatch in wrapper acceptance tests is mocked; these tests do not establish full upstream fitting performance.
- `python scripts/agent_context.py check`: exit1 for extensive pre-existing/concurrent source fingerprint drift and stale generated index; no global refresh performed. Overview packet previously failed size limit.
- Full-car fitting, GPU inference, native UI and installer acceptance NOT RUN. No application source, app process, saved mesh or runtime dependencies changed.

## Next action / proposed repair sequence

1. Expose requested/started/accepted/rejected/reason as persisted CADFit outcome across single-image, photo and batch completion; show the actual mesh defect and runtime readiness.
2. Reproduce this saved input in a bounded topology regression; implement a separate conservative local repair proposal with preserved original, geometry validation and explicit failure outcome. Do not assume welding/deleting degenerates closes it.
3. Run CADFit on a validated derivative under unchanged reserve/deadline and compare result/detail/timing. Keep synthetic and real-object acceptance distinct.
4. Decide whether the intended product requires region-constrained geometric fitting rather than global CAD reconstruction. That is architectural scope beyond this audit; record/agree before redesign. Do not weaken preservation thresholds to manufacture acceptance.

No owned process remains. Audit-only task complete; source fixes are proposed, not implemented.
