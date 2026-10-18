# DeepSeek engineering handoff — Genie Fusion

Updated October 12, 2026. User-selected successor to Mistral for the unfinished RAM/stage-handoff engineering. This document supersedes the previous recommendation to assign Mistral implementation and DeepSeek read-only review. It does not assume a particular DeepSeek host's context limit or automatic compression.

## Copy-paste starting prompt

You are taking over unfinished engineering in `C:\Genie3D_TREE3_TEST`. Act as the implementation owner for memory ownership, sequential stage handoff and reliable reuse of completed work. Do not merely review Mistral's notes or produce another proposal. Diagnose, make a small justified repair, measure it, and leave a usable checkpoint. Codex retains Fusion geometry, regional stitching and CADFit work; coordinate before editing those shared files. If the user explicitly assigns you the broader pipeline afterward, follow the architecture below.

Read `MANDATORY.md`, `AGENTS.md`, `AGENT_HANDOFF.md`, the latest `AGENT_UPDATES.md`, `docs/agent/STATE.md`, and `docs/skills/genie-task/SKILL.md`. Then read `docs/agent/tasks/2026-10-11-post-mistral-plan.md` and Mistral's `docs/agent/tasks/2026-10-11-memory-attribution-and-handoff.md` as historical evidence, not verified instructions. Read `docs/agent/OPERATIONS.md` before any app launch or model test. Do not ingest all historic tasks, environments or weights. The overview context packet currently exceeds its default size budget; targeted documents are sufficient.

Run Git status and branch inspection. Preserve the dirty tree with Git Guardian before edits; never reset, restore or clean it. Create your own task record with exact claimed files, objective, acceptance and next action. Do not overwrite Mistral's record or another agent's changes. Current unrelated sidebar work includes `ProjectHubContent.tsx` and `WorkspaceShell.css`; leave it alone. Verify current processes rather than trusting old PIDs.

### What we are building and must preserve

Local photo-to-3D on 16 GB RAM / 8 GB VRAM. Hunyuan 2.1 single-photo candidates provide complementary shape/detail; DA3 and photographs provide registration and evidence. Fusion assembles supported surface regions while retaining detail and asymmetry. Hunyuan 2mv is explicitly rejected. More useful photos should improve coverage/detail, not merely increase an arbitrary confidence score. Duplicate photos are not independent support.

Read `docs/agent/ADAPTIVE_PATCH_PLAN.md` for the geometric target. The current whole-object candidate cap is four; all eligible photos may provide evidence. Twenty photos do not mean twenty generated meshes. Preserve source resolution, chosen inference/extraction settings, seeds and original images. Do not reduce quality or lower reserve thresholds to obtain a pass. Heavy model stages run sequentially; saved SSD artifacts must outlive the worker, but saving does not itself release memory.

CADFit is later, reversible regional geometric regularization, not global smoothing or a replacement generator. Licensing is delegated elsewhere; leave existing licensing notes intact and focus on engineering. No cloud uploads of private photos/logs.

### Exact interrupted state to verify first

Mistral changed `genie3d_api/fusion_patch_cells.py:cut_cells` from retaining all trimmed solids to sequential pairwise Boolean union. It still calls `Manifold.batch_boolean([result_solid, solid], Add)`. The growing accumulator and native Boolean temporaries invalidate any unmeasured claim of constant memory. Native ownership/deferred evaluation needs checking; Python `del` alone is not proof of release.

Mistral also moved the 768 MiB memory check from every iteration to once before the loop. Restore ongoing reserve checks when reviewing this change. Its new `tests/test_memory_fix_verification.py` forbids the string `batch_boolean`; Codex ran it October 11 and it FAILED against the actual implementation. Replace that source-text assertion with a meaningful behavior check. Do not report all checks passing from historical notes.

The reported 200–400 MiB saving is not measured. Buffer verification concerns a previous disk-buffer implementation, not this Boolean change. Three reported geometry tests used a temporarily lowered guard; that does not certify normal production behavior. Assembly happens after candidate generation, so it cannot alone explain memory falling before consecutive candidates.

Earlier evidence: one real five-photo DA3 → 40-step/256 Hunyuan candidate → GLB completed with sampled peak tree RSS 2.78 GiB and minimum available RAM 3.43 GiB. This does not prove four candidates, 512 resolution or desktop stability. An older run's available RAM fell 8.03 → 5.56 → 3.27 GiB before candidate stages. A renderer reached about 4.7 GiB private commit while the JS heap probe reported about 65 MiB. Neither observation establishes the cause. A restart released renderer memory; the cause/regrowth remains unverified.

Existing work already includes Hunyuan meta initialization/checkpoint streaming, evidence-array release before generation, disposable workers and SSD geometry buffers. Read current implementation before proposing these again. Full joint DA3, complete evidence-array loads, pairwise matching and the active assembly accumulator remain possible scaling costs. Synthetic interruption/reuse checks are not real inference acceptance.

### Implementation order

1. Review the interrupted Boolean patch. Keep its scope narrow: reserve checks, actual ownership and output equivalence. Measure old/new assembly in isolated workers on identical cached geometry, without changing the working tree back to an old revision. Record peak private commit/RSS, time and geometry/seam outcomes. If the optimization does not help, report the evidence and propose the smallest correction; do not spend the whole session polishing this side issue.
2. Attribute the reported memory loss with one controlled stage trace. Separate desktop renderer, API, model workers and descendants. Record start, peak and settled values, system availability/commit and GPU use at consistent boundaries. A peak is different from retained growth. If renderer growth recurs, compare equivalent cached-preview interactions against a static-view control. Do not infer a leak from one system-wide available-RAM number.
3. Fix the demonstrated owner. Save and validate completed artifacts, release arrays/tensors/worker descendants, verify exit/release, then admit the next stage. Never kill unrelated applications or silently restart unsaved user work. No memory-cleaner use during measurements. Do not broaden into an unrelated framework refactor.
4. Verify a real consecutive-candidate run at unchanged selected settings when reserves permit. Reuse valid completed candidates; demonstrate actual claimed recovery at candidate boundaries. Do not promise mid-denoising resume. If blocked on host headroom, leave exact attribution and reusable artifacts and identify the blocker; do not manufacture acceptance by lowering guards.
5. Hand Codex a concise outcome so cached-car geometry improvements and deployment can proceed. You own memory/recovery, not an unrequested redesign of surface scoring or CADFit. Coordinate `fusion_patch_cells.py`, `fusion_engine.py` and `fusion_cached.py` before edits because geometry work may share them.

### Completion and continuity

Work through the assigned objective without asking for approval at each routine step. Do not stop merely because a timebox elapsed. Preserve checkpoints after coherent edits and BEFORE long tests: exact files, commands, outputs, failures, owned PIDs and next action. This is crash/context recovery, not a requirement to restart every 30 minutes. Keep relevant architecture and evidence in context; avoid huge raw logs and repeated broad scans.

Use focused checks for the changed behavior and an attributed real run, rather than a broad repetitive test campaign. Update your task, append named dated `AGENT_UPDATES.md` entries, update relevant docs/changelog, run `python scripts/agent_context.py check`, and use Git Guardian for recoverable milestones. Never equate a documentation check or refreshed fingerprint with runtime correctness.

Final report must answer: which process/allocation owned the growth; what changed; measured before/after with identical settings; whether real multi-candidate generation completed; whether descendants exited; what is still unverified; exact next action. Include artifact locations and identify fallback behavior honestly. If no cause was proven, say so.

Start with current source/diff inspection and the failing test. Then implement; do not return only another plan.
