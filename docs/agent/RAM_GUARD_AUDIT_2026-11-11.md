# Host-RAM guard audit — 11 November 2026

**Historical pre-fix snapshot:** the findings below drove the now-completed [runtime repairs and validation](RAM_RUNTIME_FIX_2026-11-11.md). Stage1 has since resumed and completed its [analysis foundation](SURFACE_V3_STAGE1.md). Preserve this audit as evidence; it does not describe remaining current cutoffs.

Owner: Codex /root. Scope: active app-owned source, relevant diagnostic checks, call sites and tests. Surface v3 Stage 1 is paused at the user's request. **Audit and policy persistence only; runtime guards have not been removed by this task.**

Current requirement: [RAM_POLICY.md](RAM_POLICY.md), [decision D009](DECISIONS.md). Fixed physical-free-RAM/commit floors are policy violations unless tied to an explicit known workload reservation. Earlier "preserve the reserve" notes are superseded.

## Main finding

There is no single RAM-guard switch. Independent checks remain in surfaces/CADFit, batch admission, preflight, materials, Fusion and isolated-worker supervision. Some newer generation code already proceeds with OS paging, so the behavior is inconsistent. My new Stage 1 service copied the older 2 GiB policy; that is an identified violation too.

This is static source evidence, not an experiment that launched pipelines or reproduced all failures. Default versus experimental/legacy paths are distinguished below. No weights/vendor/environment code was scanned.

## Surface / CADFit

| Source location | Condition | Behavior |
| --- | --- | --- |
| [finish.py](../../genie3d_api/surfaces/finish.py), `finish_mesh.guard` | Available host RAM < 2 GiB | Before/during/after isolated surface work; raises, stops owned work through cancellation callback and returns original with a rejected report. A resource rejection can look like an unsuccessful geometry finish. |
| [cadfit_finish.py](../../genie3d_api/cadfit_finish.py), `finish_mesh.guard` | < 2 GiB | Same broad pattern for optional legacy CADFit; original retained. |
| [rebuild_v2.py](../../genie3d_api/surfaces/rebuild_v2.py), `fit.guard`, `rebuild.guard` | < 2 GiB | Experimental inverse fitting/reconstruction refuses or stops work. |
| [quad_layout_v2.py](../../genie3d_api/surfaces/quad_layout_v2.py), `run.guard` | < 2 GiB | Native geometry/layout/proxy process supervision checks repeatedly and terminates owned worker on guard failure. |
| [subdivision.py](../../genie3d_api/surfaces/subdivision.py), `build_basis.guard` | < 2 GiB | Refuses/stops native evaluation; separate stencil/transfer/topology limits also exist and are not host-RAM snapshots. |
| [validity_v2.py](../../genie3d_api/surfaces/validity_v2.py), `audit_mesh` | < 2 GiB at admission or sampled minimum during execution | Stops the intersection audit. A single observed dip remains in `minimum`, triggering rejection. |
| [field_v2.py](../../genie3d_api/surfaces/field_v2.py), `transfer` | < 2 GiB | Refuses field transfer. |
| [detail_v2.py](../../genie3d_api/surfaces/detail_v2.py), `source_anchors` | < 2 GiB | Refuses/stops detail correspondence work. |
| [analysis_v3.py](../../genie3d_api/surfaces/analysis_v3.py), `AnalysisConfig`, `_guard` | Default 2 GiB; config rejects any smaller reserve | **New in the paused Stage 1 work.** Refuses/stops pure recognition even though no reconstruction is requested. Must be reconciled with current policy before resuming Stage 1. |

v1 optional Surface finish is wired into the application; v2 reconstruction/evaluation and the new v3 analysis remain experimental. Worker wrappers can expose additional nested checks, so removing only `finish.py` or changing a configuration field would not remove the behavior.

## Generation, preflight, batch and UI

| Source location | Condition / effect | Classification |
| --- | --- | --- |
| [orchestrator/preflight.py](../../genie3d_api/orchestrator/preflight.py), `check_memory_availability` | Optional manifest `minimum_ram_mb` can return Unsupported; CPU-only execution requires at least half estimated/tested RAM; offload status also requires free RAM >= estimated/tested footprint. | Physical-RAM prediction can mark an otherwise installed model unsupported. Current inspected manifest directory has no literal `minimum_ram_mb` entries; that branch remains enabled for any future manifest supplying one. |
| Same file, `wait_for_memory_availability` | Retries manifest minimum-RAM rejection for up to 2 seconds. | Defined, but no active call site was found in the inspected runtime source. Not proof current ordinary reference generation uses this wait. |
| [server.py](../../genie3d_api/server.py), multi-photo submission around line 992 | `check_memory_availability(...).status == Unsupported` -> HTTP 409, message tells user to close memory-heavy apps. | Actual route-level denial. It conflates RAM and other Unsupported causes in its error text. |
| [ModelPicker.tsx](../../genie3d-app/src/components/ModelPicker.tsx), automatic/fallback selection around lines 259–266 | Filters candidates by `status != Unsupported`; displays unsupported messages. | Preflight influences selection. Picker rows remain clickable; do not claim all rows are disabled by RAM. |
| [hardware_arbiter.py](../../genie3d_api/hardware_arbiter.py), `acquire_batch` | Free RAM minus already-recorded RAM envelopes must cover next worker envelope plus 2048 MiB. | Hard batch admission denial; scheduler leaves the queue waiting. Reservations here are accounting records, not physical memory allocations. They need explicit known-workload justification under the new policy; generic extra headroom is not authorized. |
| [batch_scheduler.py](../../genie3d_api/batch_scheduler.py), `capacity`, `resource_envelope`, `tick` | Capacity uses `(free RAM - 2048) // worker RAM`; envelopes are 4096/6144 MiB, at least 8192 with textures, model-profile maxima for prompts. Dispatch calls arbiter. | Recommendation plus actual RAM-gated queue admission. Separate worker count, exclusivity and GPU admission also exist. |
| [gen_runner.py](../../genie3d_api/gen_runner.py), host preflight around line 610 | Logs RAM and calls `gc.collect()` below 1.5 GiB. | Nonblocking telemetry/cleanup, not a refusal or abort. Do not remove correct lifecycle handling under the RAM instruction. |
| [model_orchestrator.py](../../genie3d_api/orchestrator/model_orchestrator.py) | Imports `check_memory_availability`, but no call appears in current file. | The import is not evidence of an active ordinary reference-image admission guard. |

## Materials

| Source location | Condition | Behavior |
| --- | --- | --- |
| [materials/supermat_runtime.py](../../genie3d_api/materials/supermat_runtime.py), `resource_plan` | Free RAM < 3072 MiB | Refuses material estimation admission. Separate CUDA/VRAM requirements remain independent. |
| Same file, `wait_for_resources` | Admission/automatic atlas selection raises | Waits up to 180 seconds, then fails and tells user to retry; RAM shortage alone can cause the wait. |
| Same file, `automatic_atlas` | Atlas candidates filtered against `(free RAM - 3072 MiB)` workspace estimate and GPU workspace | Can select a smaller automatic atlas or reject all candidates. This is a quality/availability policy based partly on host RAM, not passive telemetry. |
| Same file, `estimate.poll` | Available RAM < `plan.ram_reserve_mb` (768 MiB) | Raises MemoryError and stops supervised material worker even without an actual allocator failure. |
| [materials/reconstruction.py](../../genie3d_api/materials/reconstruction.py), `guarded_check` | < 768 MiB | Stops reconstruction through its callback. |
| `resource_plan` resident/staged choice and chunk size | Host-RAM figures affect performance/chunk plan | Distinguish efficient staging/chunking from a blocking reserve. Performance adaptation that preserves requested output is not inherently a forbidden admission guard. |

## Fusion and isolated-worker supervision

| Source location | Condition | Behavior / reachability |
| --- | --- | --- |
| [fusion_automatic.py](../../genie3d_api/fusion_automatic.py), `_reserve` | < 768 MiB | Repeated checks throughout automatic field/buffer/rejoin work; raises ReconstructionResourceError. This is an experimental path, not evidence every normal Fusion run invokes it. |
| [fusion_patch_cells.py](../../genie3d_api/fusion_patch_cells.py), `cut_cells` | < 768 MiB | Stops per-candidate cuts; source buffers retained. |
| [fusion_patch_join.py](../../genie3d_api/fusion_patch_join.py), `propose_regional_join` | < 768 MiB before and within patch loop | Stops experimental patch joining. |
| [fusion_assembly.py](../../genie3d_api/fusion_assembly.py), `assemble_surfaces` | Estimated allocation + 768 MiB > available; later < 512 MiB | Refuses/stops legacy/alternative assembly with a quality-error type. The same branch also has an independent 150 million cell cap. |
| [fusion_regions.py](../../genie3d_api/fusion_regions.py), `stitch_regions` | Estimate + 512 MiB > available | Refuses regional stitching with a quality-error type. Separate 90 million cell cap is independent. Runtime call sites determine whether this alternative runs. |
| [fusion_engine.py](../../genie3d_api/fusion_engine.py), generated-color branches around lines 113 and 547 | 9 GiB available required for optional generated painting | Can skip generated color and leave unsupported regions neutral. The later branch additionally requires `not fusion25`; do not attribute all Fusion25 neutral fill to RAM. |
| Same file, completed-run resource report around line 594 | Sampled minimum < 512 MiB | Adds a warning claiming laptop memory acceptance failed; does not itself stop the completed job. This prediction should not masquerade as a demonstrated quality failure. |
| [isolated_worker.py](../../genie3d_api/isolated_worker.py), `_wait_for_memory` | < 1024 MiB | Waits up to 10 seconds, then explicitly **proceeds** and logs that OS paging manages allocation. More permissive than older hard stops, but still a threshold-triggered delay. |
| [worker_pressure.py](../../genie3d_api/worker_pressure.py), `MemoryPressure.check` | Physical available < 768 MiB and commit headroom also < 768 MiB for 10 seconds | Raises a resource error; it is a prediction, not a caught allocation failure. If commit measurement is unavailable, sustained physical RAM alone triggers it. If commit is ample, a physical dip only logs a warning. |
| [isolated_worker.py](../../genie3d_api/isolated_worker.py), supervision around line 297 | Calls MemoryPressure for `genie3d_api.fusion_*` and batch worker target | A raised pressure error enters owned-process cleanup and stops the job tree. Separate actual Windows allocation/commit error 1455 handling must be distinguished from this proactive guard. |

## Diagnostics and nonblocking measurements

Additional hard floors appear in `scripts/diagnostics/surface_v2_assess.py`, `surface_v2_detail_verify.py`, `surface_v2_relief_verify.py` (2 GiB), `fusion_cells_union_compare.py`, `fusion_material_coverage.py`, `fusion_material_rebake.py` (768 MiB), `fusion_transition_smoke.py` (1536 MiB), configurable `fusion_cadfit_experiment.py`, and waiting logic in `material_frontend_verify.py` (3 GiB). They can prevent verification independently of runtime changes. The new `surface_v3_analysis_verify.py` delegates admission to the new analysis service; its own samples are passive telemetry.

`fusion_resources.py`, `system_logger.py` and native `hardware_monitor.rs` report usage/availability without blocking. `companion_receiver.py` classifies memory pressure for a heartbeat; the inspected branch only reports it. RAM fields in frontend model/batch types and the hardware meter are not themselves guards. No native Tauri host-RAM admission/abort branch was found in the targeted source search.

Do not remove tensor ownership/unload, streaming, disk buffers, cancellation, topology/intersection validation, finite-coordinate checks or unrelated data/index/API/cardinality limits while addressing these RAM policy defects. Actual allocation errors remain meaningful failures.

## Tests and removal scope

Existing tests in `test_reference_memory_preflight.py`, `test_batch_processing.py`, `test_material_reconstruction.py`, `test_worker_pressure.py`, `test_isolated_worker.py`, `test_fusion_patch_cells.py`, `test_memory_fix_verification.py` and the new `test_surface_v3_analysis.py` encode some old reserve behavior. They must be revised around the user policy when removal is authorized. A passing old test is not permission to restore a forbidden guard.

Recommended implementation sequence after this audit/persistence task:

1. Remove/reconcile my new Stage 1 RAM admission check and its modeled-memory tests; retain cancellation and independent shape/input checks.
2. Remove physical/commit snapshot refusals and waits from integrated surface/CADFit, materials, multi-photo/preflight and batch paths. Preserve separately justified GPU constraints and explicit known-workload reservations.
3. Reconcile alternative Fusion/diagnostic paths and misleading resource-as-quality reports; verify source retention and actual allocation-error cleanup.
4. Test low reported RAM with successful stub allocations: work must proceed. Separately test actual allocation failure, cancellation and any explicitly documented workload reservation. Run relevant real workloads only within current user authorization; Stage 1 remains paused.

No global runtime switch is claimed to exist. This audit has not changed application execution, restarted the API/app or run models.
