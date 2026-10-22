# START HERE — Genie 3D shared agent handoff

Updated: October 11, 2026, Europe/Prague. Latest checkpoint: after the user-authorized desktop restart, synthetic recovery flow passes with real memory readings; full GPU RAM and seam-quality acceptance remain open. Maintained for **Vibe Code CLI, Gemini, Codex and any other agent** working in this repository. Read [MANDATORY.md](MANDATORY.md), [AGENTS.md](AGENTS.md), this file and the latest entries in [AGENT_UPDATES.md](AGENT_UPDATES.md) before work. Inspect live source/processes; older notes are not proof of current state.

## User goal and delivery priority

Filip wants a functioning local photo-to-3D pipeline and a **game-asset-usable model of the car he photographed**, with visible results by the evening of **October 11, 2026**. This supports his upcoming “18th sigma” submission and data collection; the exact submission date/specification is not established here. Prioritize a demonstrable saved car result over speculative redesign. Do not claim that the deadline, quality or submission readiness has been achieved without evidence.

Work in this order:

1. **Fix RAM ownership and stage handoff (“hotswapping”).** Finish one heavy task, save/validate its artifacts on SSD, release its arrays/tensors/worker, verify release, then admit the next task. Keep completed work on disk and make recovery reliable. No overlapping heavyweight model stages; garbage collection cannot free live references. Do not merely lower the emergency reserve or ask the user to keep pressing a memory booster.
2. **Fix Genie Fusion and produce the photographed car.** Preserve the intended pipeline: Hunyuan 2.1 single-image shape candidates plus DA3/photographic evidence, registration and complementary regional assembly. Preserve chosen quality/resolution. Fix coverage, alignment, visible seams and loss of detail; don't call a closed but visibly broken union a successful asset. Current whole-model candidate cap is four; all eligible photos still supply evidence. Support 20 input photos only after measurement, then plan larger sets without unbounded RAM. Do not silently equate 20 photos with 20 inference candidates.
3. **Then add/refine the CADFit layer.** User analogy: drawing a rough circle in an iPad notes app and having it corrected into a clean circle, but applied to 3D and much more advanced. Recognize supported geometric structure (planes, circles/cylinders, consistent curves and relationships), fit/refine it and polish the reconstructed model while preserving intended shape and real details. Do not globally smooth away headlights, wheels, panels or styling. Geometry regularization must be constrained by evidence and uncertainty; mathematical perfection is not proof of matching the photographed object.

The full geometric target is [adaptive region assembly](docs/agent/ADAPTIVE_PATCH_PLAN.md), not simply planar cell cuts or privileging a single base mesh. CADFit work follows memory/recovery and usable Fusion acceptance; don't restart a broad CADFit experiment while those foundations remain broken.

## Verified work so far

| Area | Implemented / verified | What it does NOT prove |
| --- | --- | --- |
| Hunyuan RAM | App-owned meta initialization and checkpoint block streaming. One real five-photo DA3 → 40-step/256 Hunyuan candidate → GLB succeeded: peak sampled tree RSS 2.78 GiB, minimum available 3.43 GiB. | Four consecutive candidates, 512 resolution, or native UI stability. |
| Evidence lifetime | Photographic/detail arrays released before candidate inference; evidence reloaded for alignment. Persistent per-stage process memory snapshots added. | Root cause of all reported RAM loss. |
| SSD candidate buffers | `fusion_buffers.py` stores exact geometry; normal alignment and cached re-fusion release completed meshes. Assembly preparation loads candidates on demand and releases them before the child runs. | Out-of-core final Boolean union or complete pause/resume. |
| Repeatable buffer verification | Two completed ~17-second runs; 12 focused tests pass. At 20 synthetic candidates: in-memory retained private growth 90.76 MiB versus disk-buffer 0.89 MiB; exact geometry hashes match. | Twenty-photo DA3/Hunyuan/native acceptance. Measures settled buffer retention, not total pipeline peaks. |
| Image intake | Restored JPEG/generic MIME regression fixed earlier; unrelated to removed viewport adjacency tables. | Every native project/import scenario. |

Relevant commits: `38dfc47` evidence release/attribution; `f949495` audit; `fc24944` disk buffers; `f5e4aa6` repeatable verification. Check current Git history rather than resetting to these commits.

## Known failures and incomplete work — do not hide these

Latest restart/simulation update: user explicitly allowed restart even if edits were unsaved. Old app and all 13 observed owned processes exited. Old renderer private commit was 4.742 GiB; largest new WebView was ~152 MiB initially and ~81 MiB later. The API is healthy. Run `fusion-simulation-20261011-f` passes five/twenty-photo recovery checks in 33.06 s with actual memory readings (still synthetic inference and inline geometry). Global RAM availability remains only ~1 GiB, below model-stage launch reserve. Seam-quality flags still fail. Earlier failures below remain historical evidence, not the latest recovery result.

- Failed real run had available RAM **8.03 → 5.56 → 3.27 GiB** before angles 1–3. Approximately linear decline; exponential growth and exact cause are unproven.
- Genie renderer was observed at about **4.63 GiB private commit**, while the aggregate JS heap probe reported about 65 MiB. That identifies a suspect, not the allocating component or a causal link to each angle. No controlled UI/static-preview comparison is complete.
- DA3 still processes the photo set jointly. Evidence archives load complete arrays. Photo matching is pairwise. The active Boolean child accumulates cut solids. SSD storage does not eliminate active algorithm memory.
- Disk working buffers exist; a durable, integrity-checked job queue with Pause/Resume and restart discovery does not. Current `previous_state` reuse is partial. Do not promise mid-inference continuation; completed-candidate boundaries are the immediate target.
- Actual car assembly was previously rejected for visible seams. Close-up registration/refinement and arbitrary patch stitching remain incomplete. CADFit has only bounded synthetic evidence, not accepted full-car finishing.
- The initial real-headroom simulations failed at memory guards. Later attempt `e` passes synthetic five/twenty-photo interruption/reuse/identical-output checks, using hardcoded tiny cubes, in-process geometry and explicitly modeled headroom. It is **not real RAM or model acceptance**; regional seam acceptance remains false. Attempt `d` exposed memory exhaustion being misclassified as quality fallback; corrected to a resource error with a regression test. See the simulation task before rerunning.
- A Windows Memory Cleaner launch was attempted under prior explicit user authorization. Its terminal session ended without a captured final result; process presence alone is not proof cleanup succeeded. At handoff, no simulation child is intentionally running. Recheck process ownership before another launch; do not kill user apps or assume an old process is ours.

## Run these instead of repeatedly spending context on investigation

Read [operations](docs/agent/OPERATIONS.md) before launches. Use PowerShell from this repository and a **new output directory per run**:

```powershell
.\venv\Scripts\python.exe scripts/diagnostics/fusion_buffer_verify.py --output output/verification/fusion-buffer-NEW-ID
.\venv\Scripts\python.exe scripts/diagnostics/fusion_pipeline_simulate.py --output output/verification/fusion-simulation-NEW-ID
python scripts/agent_context.py check
```

Wait for every diagnostic to finish; inspect exit code, final `report.json` and failed logs. A started process is not verification. Report failure/timeout/insufficient-memory honestly. No memory cleaner during a measured trial; if needed between trials, record its use separately. Never lower production guards to manufacture a pass.

Buffer reports: `output/verification/fusion-buffer-20261011-a/` and `...-b/` both pass. Simulation attempts `output/verification/fusion-simulation-20261011-a/`, `...-b/`, `...-c/` do not pass. The simulation substitutes DA3/Hunyuan and registration; its current tiny CPU geometry child bypasses model-launch admission but retains the geometry guard. It cannot certify production memory admission or inference quality.

Next useful action: inspect current available/committed RAM and renderer/API owners, complete the synthetic interruption/reuse check with sufficient headroom, then run an attributed real multi-candidate car reconstruction. Save before/after geometry and screenshots, actual settings, timings, memory, and which stages were reused. Preserve user images locally; don't place them or raw private logs into provider handoffs.

## Cooperation contract — every agent must leave change notes

1. **Before edits:** read the latest shared notes, run `git status --short` and `git branch --show-current`, inspect relevant source, and claim a bounded task in `docs/agent/tasks/` with agent name, files and next action. Check another agent isn't editing those files. One writer per task; never overwrite another agent's work.
2. **After each coherent change, before testing for a long time, and before yielding:** append a dated comment to [AGENT_UPDATES.md](AGENT_UPDATES.md). Identify yourself as Codex/Gemini/Vibe Code CLI, list changed paths/commit, explain why, give exact test commands and outcomes, and state remaining issues/next action. Record running process IDs/output directories when handing off. These comments are for the other agents as well as Filip; do not rely on chat history.
3. **Update the relevant task record** and correct this handoff's verified/open status when evidence changes. Keep the shared update log append-only; re-read immediately before appending to avoid clobbering concurrent updates. If another writer is active, put your note in your owned task and reconcile sequentially.
4. Add source comments where memory ownership or disk lifecycle is non-obvious, explaining when resources must be released. Do not litter code with conversational handoff notes; the shared log is their home.
5. Use Git Guardian for Git mutations. Never reset/restore/clean away changes. Checkpoint coherent work and run documentation checks. Do not mark unrun tests as passed or erase failed reports.

No agent automatically knows what another CLI did. These on-disk records are the shared source of context, not a guarantee that a host auto-loads them. If your CLI doesn't discover AGENTS.md, explicitly tell it to read this file first.

## Definition of a useful result tonight

- A saved car reconstruction completes the needed multi-candidate run without a crash or continually increasing retained stage memory, with settings and evidence recorded.
- Candidate buffers survive interruption; claimed resume behavior is demonstrated, with incomplete work clearly distinguished from completed validated artifacts.
- The exported GLB reopens and is visually checked from several angles against the source photos: recognizable silhouette/proportions, usable wheels/body/features, no major assembly seams or broken geometry. Validate normals/materials and record triangle count, texture availability and inferred regions. Exact engine-specific topology/LOD/UV requirements still need a target; do not invent them.
- Show Filip the real saved result and remaining defects. A synthetic box, low RAM number, successful export or watertight flag alone does not mean the car is game-ready. Do not let this checklist postpone the first visible artifact behind unrelated refactors.

Detailed references: [current state](docs/agent/STATE.md), [RAM/cache audit](docs/agent/FUSION_DISK_CACHE_AUDIT.md), [buffer implementation](docs/agent/tasks/2026-10-11-fusion-disk-buffers.md), [verified buffer diagnostic](docs/agent/tasks/2026-10-11-fusion-buffer-verification.md), [unfinished simulation](docs/agent/tasks/2026-10-11-fusion-pipeline-simulation.md).

## 2026-10-22 — Codex — Batch Processing group projects
- Implemented separate image/prompt batch workspace, folder/SQLite groups with individual v2 child projects/GLBs, tandem and guarded parallel scheduling, shared interactive/segmentation/prewarm ownership, OS single-writer group leases, crash/restart/retry and paged intake/gallery. See docs/agent/BATCH_PROCESSING.md and task2026-10-22-batch-group-project.
- Final81 focused backend checks,31 frontend checks,frontend build,normal Tauri release build and context279 PASS. Includes automatic multi-GPU admission after the first worker occupies a GPU. Real10step/128 tandem2/2 passes349.59s,3.07GiB sampled tree RSS peak /3.18GiB minimum free RAM; normal HTTP saved-project/hash readback passes.
- Real parallel admission blocked at current headroom; no concurrent qualification/profile enabled. Real prompt/optional finishing/native visual acceptance unrun. Current debug app34940 retained; rebuilt release ready, no restart/owned model process. Existing unrelated shared doc edits preserved.
