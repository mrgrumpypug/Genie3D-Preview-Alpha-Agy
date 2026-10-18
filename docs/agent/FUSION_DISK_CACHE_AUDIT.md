# Fusion memory, disk checkpoints and recovery audit

Audited October 11, 2026, against source after commit `38dfc47`. This is an audit, not implementation or 20-photo runtime acceptance. [Task record](tasks/2026-10-11-fusion-disk-cache-audit.md).

## Verdict

The current pipeline does **not** meet the proposed end-to-end requirement: keep completed work on disk, bound active RAM independently of completed candidate count, pause safely, resume validated work, then stitch within a bounded working set.

It already implements the first part for Hunyuan generation: sequential processes export candidate GLBs and the coordinator retains paths/metadata. It does not implement the same ownership discipline throughout evidence processing, alignment and assembly. Having files on disk is necessary but does not prove that their in-memory copies were released.

The observed per-angle loss of available RAM is real in the recorded failed run. Its cause remains unproven. In particular, the explanation that completed candidate meshes remain loaded during the next Hunyuan generation is contradicted by the current normal engine path. The renderer is a suspect, not an established cause.

## Hypotheses and evidence

| Claim | Verdict | Evidence and limits |
| --- | --- | --- |
| Available RAM declines between angles | Observed in one failed run | Before candidates 1–3: 8.03, 5.56, 3.27 GiB. Drops of 2.47 and 2.29 GiB. Global availability cannot identify an allocating process. |
| Growth is exponential | Not established | Three observations are consistent with roughly linear loss; they cannot establish a general growth law. |
| Completed meshes accumulate during Hunyuan generation | Contradicted for the current coordinator path | `run_engine` stores paths/ShapePrior metadata in `generated`, exports in a separate worker, and only calls `trimesh.load` for alignment after all candidate generation finishes. Does not rule out unrelated/native allocations. |
| Some later stages retain accumulated geometry | Proven by source | Alignment's `candidates` retains each aligned mesh. `assemble_cells` receives them all. Its child `cut_cells` accumulates manifold `pieces` before a batch union while parent candidates remain alive. |
| The renderer causes the per-angle loss | Unresolved | Post-run renderer private commit ~4.63 GiB, JS heap ~65 MiB. No synchronized before/after renderer series from that failed run. Small JS heap does not rule out native/external buffers. |
| SSD caching already makes pause/resume reliable | False as an end-to-end guarantee | Partial reuse exists; full checkpoint integrity, pause state, restart discovery and interrupted-stage recovery are missing. |
| Twenty photos means twenty generated candidates | False today | Normal engine fixes `candidate_limit=4`; all photos still feed evidence processing. Saved-state validation caps sources at 20. |

Historical measurements and their limits are recorded in the [iteration investigation](tasks/2026-10-10-fusion-iteration-memory.md). The subsequent photographic-array release is a concrete ownership correction, not proof that it explains the multi-GiB decline.

## Ownership through the actual pipeline

| Stage | Disk artifacts | Active RAM and scaling | Audit result |
| --- | --- | --- | --- |
| Input normalization | Individual source/mask PNGs | Per-image decode/hash/normalization; last local image can remain live after the loop | Disk-backed input, transient image memory still required |
| DA3 cameras/depth | `evidence.npz` | Entire image set is prepared and passed to one model call; input CPU/GPU tensors and model outputs coexist | Joint inference, not bounded per-photo execution; 20-photo peak unmeasured |
| Evidence support | Same compressed archive | `EvidenceBundle.load` materializes all stored arrays; support/conflict arrays span all views; nested view comparisons | Storage is not lazy or memory-mapped; pairwise work grows with photo count |
| Photo detail | Pair GLBs, quality archive, report | All features and quality maps retained; accepted patch meshes accumulate before return; pair matching is sequential but covers N(N−1)/2 pairs | 20 photos means 190 possible pairs, versus 10 for five; patch memory may grow with accepted pairs |
| Hunyuan generation | `prior-N.glb` plus state records | One candidate worker at a time; completed candidates represented by paths; evidence/detail arrays released before inference | Correct foundation for disk-backed candidate scheduling; worker teardown still needs stronger verification |
| Alignment/evaluation | Aligned candidate GLBs and scores | Reloaded full evidence, plus all successfully aligned meshes retained in `candidates`; derived caches cleared | Saved artifacts coexist with RAM copies |
| Current assembly | Input GLBs, cell specification, assembled GLB | Parent keeps all candidate meshes; child loads/cuts sequentially but retains all cut solids for batch Boolean union | Not an out-of-core stitching algorithm |
| Export/texture | Geometry, support, provenance, result | Multiple mesh copies and an additional evidence load can coexist; earlier candidate references survive | Further ownership boundaries needed before scaling |

Source anchors: [engine](../../genie3d_api/fusion_engine.py), [evidence](../../genie3d_api/fusion_evidence.py), [photo detail](../../genie3d_api/fusion_photo_detail.py), [DA3 and prior workers](../../genie3d_api/fusion_pipeline.py), [active assembly](../../genie3d_api/fusion_patch_cells.py). `fuse_candidates` defaults to `assemble_cells`; legacy implicit/field methods are not evidence of the active path's memory behavior.

## What recovery actually does

- `previous_state` reuses compatible DA3 evidence and candidate files into a new reconstruction identity. Sources/masks, seed, Hunyuan weight revision and shape settings participate in candidate matching. Changing source sets invalidates joint evidence; reusable single-image candidates can still be eligible.
- `state.json` uses temporary-file replacement. Candidate GLB and evidence writes do not have equivalent completed-artifact transactions and checksums. A file existing is not proof of an intact checkpoint. Atomic rename alone also does not establish power-loss durability.
- A candidate result is recorded by `stage` before the subsequent `priors` update. A crash between export and manifest registration can leave an orphaned valid file that normal prior matching does not reuse. A crash during export can leave an incomplete file. `_prior_only` also uses file existence to decide whether to skip generation.
- Cache matching is partial: evidence keys include the DA3 weight identity and settings, but do not include all preprocessing/configuration/code dependencies; candidate matching is not the full engine source/configuration key. Output artifact hashes are not checked before reuse.
- State validation checks schema, source count and safe filenames, not completed artifact integrity. An outer guard can kill the coordinator while its persisted status remains `running`.
- The API accepts `reconstruction_id` for reuse. The current inspector offers refinement from an existing mesh and re-fusion from registered candidates. This is not a durable queue of interrupted jobs with Pause/Resume controls. SSE/backend in-memory job state is not a replacement for that queue.
- No checkpoint of Hunyuan's intermediate denoising state exists here. Pausing at completed candidate boundaries is feasible; interrupting midway currently means rerunning that candidate. This is ordinary checkpointing, not a capability categorically unavailable to other AI pipelines.
- Isolated-worker cleanup kills/waits for known descendants, but ignores wait survivors on normal success. The scheduler should positively establish release before admitting another heavy stage.

Source anchors: [worker cleanup](../../genie3d_api/isolated_worker.py), [API](../../genie3d_api/server.py), [inspector](../../genie3d-app/src/components/FusionInspector.tsx), [app recovery wiring](../../genie3d-app/src/App.tsx).

## Required target contract before increasing scale

1. Disk is the authoritative store for completed work. Each artifact has input/settings/model/code identity, byte size, content hash and validation outcome. Write to a temporary artifact, validate, publish, then mark the stage complete. Handle interrupted publication and missing/corrupt artifacts explicitly. Check free disk space and preserve recoverable work on write failure.
2. The coordinator holds a manifest and small metadata. One heavy worker owns its active arrays/geometry; verify its exit before admitting the next. Release parent copies before launching disk-fed alignment/assembly workers. Logs and previews also have explicit bounds.
3. Pause after the current durable unit; immediate cancellation may discard only its unfinished unit. Resume discovers the job after app/backend restart, validates completed artifacts, and schedules only invalid/missing work. Changed inputs invalidate dependent stages rather than blindly reusing them. Never silently delete valid checkpoints.
4. Alignment loads one candidate and the evidence subset it needs, writes its result, releases it. Pair matching writes each completed pair rather than keeping all patch meshes. Large evidence needs a per-view/chunked storage contract; the current compressed archive loader materializes everything.
5. Stitch by bounded spatial regions or a separately measured disk-fed merge strategy, checkpointing intermediate outputs. Pairwise merging alone is insufficient if its accumulator grows without bound. Preserve cross-region coordinates, ownership and seam validation; do not substitute arbitrary cuts and call them the completed regional architecture.
6. DA3 is a separate scaling dependency: disk caching completed meshes cannot reduce its joint model-call peak. Prove 20-photo acceptance first; larger sets require a validated strategy for globally consistent camera estimation across groups. Simply running photos independently changes the geometric problem.
7. Budget unavoidable active RAM/VRAM and I/O explicitly. SSD storage cannot make inference or geometry kernels use zero RAM. Windows paging and a memory cleaner are not the application's checkpoint mechanism. Do not reduce the emergency reserve as a substitute for ownership control.

These are proposed acceptance requirements, not implemented promises. CADFit stays after memory/recovery and stitching acceptance. Later CADFit must be judged against measured geometric tolerances and photographic evidence; it cannot guarantee a geometrically perfect or true-to-object result by itself.

## Measurements that settle the remaining hypothesis

Use the same sources, geometry settings and seeds. Preserve checkpoints. Do not run a memory cleaner during a measured trial; if used for emergency recovery, record it and exclude that interval from attribution.

1. Record per-PID private commit/RSS, process creation/exit, available RAM and system commit through model load, inference, export, teardown and settled stage boundaries. Include renderer, API, coordinator and descendants. Stage snapshots now exist but do not capture within-stage peaks or exact allocator ownership.
2. Repeat the generation UI/animation without inference using synthetic inputs and replayed progress. Compare its renderer slope with a static preview under the same duration/events. This tests a renderer-growth explanation without another GPU-heavy run.
3. Run the identical candidate sequence without the generation UI, then with it. Compare boundary private-commit slopes by owner, not global available RAM alone. Confirm no previous candidate worker survives. A renderer-only difference supports UI attribution; a coordinator slope demands tracing its retained objects; unchanged owners with declining global RAM demands system/other-process accounting.
4. Exercise 3, 5, 10 and 20 photos, reporting photo count and candidate count separately. A four-candidate cap cannot certify twenty candidate meshes. Use synthetic disk artifacts first to test alignment/stitching growth, then real inference for the supported bound.
5. Fault-inject between export and manifest publication, during file writes, after two complete candidates, during alignment and during stitching. Restart the app/backend; verify intact work is reused, corrupt work is rejected/recomputed, and final output agrees within the same quality tolerances. Include disk-full handling and changed-input invalidation.

Pass criteria must specify a measured per-stage RAM/VRAM budget on this machine, no surviving previous workers, and no sustained boundary growth proportional to completed candidates beyond documented metadata. Metadata may grow modestly with job size; meshes/tensors must not accumulate. Record a baseline/noise band before assigning a numeric leak threshold. Current observations and model-free tests do not meet these runtime gates.

## Audit outcome and order of work

First isolate the unexplained growth with the controlled measurements above. Next implement durable checkpoint/recovery and complete disk-backed ownership through alignment and stitching; address DA3's joint peak explicitly. Demonstrate 20-photo acceptance and restart recovery before lifting limits or adding CADFit. No production code was changed for this audit.
