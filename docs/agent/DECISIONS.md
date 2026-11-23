# Decisions

## Model cascade frame escape — 20 November 2026

User approved production integration after reviewing the clipped native material prototype. Only Model, Instructions and View may cross the Windows owner frame; containment remains the default for all other surfaces. One owner renderer holds business state and callbacks. Native popup documents share presentation only, authenticate session/source, reject duplicate actions and delayed presentation requests, wait for renderer paint, and use owned taskbar-free frameless windows without always-on-top. Native descendants preserve stacking; monitor work area and target DPI govern placement. Composition and HWND clips share the16px CSS radius. Keep the contained fallback and tooltip path. The100 native lifecycle run passes open/dispose observation, but handle growth and remaining physical/native regression checks are qualification limitations, not leak-free or cross-platform claims. [Task/evidence](tasks/2026-11-20-native-menu-integration.md).

## D001 — Plain files and selective retrieval (2026-09-12, accepted)

Keep maintained context in repository-local Markdown with a standard-library Python helper. Reason: readable from any editor/model workflow, usable offline, reviewable, and independent of chat history. Tradeoff: host tools may need explicit attachment and agents must save checkpoints. No vector database is introduced.

## D002 — Historical handoff remains background (2026-09-12, accepted)

Preserve `_CODEX_HANDOFF/` and old architecture logs. Route to them selectively; do not copy their broad implementation claims into current facts. Current facts cite inspected code. Tradeoff: historical prose still needs interpretation.

## D003 — Separate stable knowledge and task state (2026-09-12, accepted)

Architecture and runbooks describe the system. One file per task holds objective, checkpoints, ownership, and test evidence; a short state file points to relevant tasks. Avoid shared append logs as an agent work queue. Tradeoff: agents must coordinate overlapping source changes explicitly.

## D004 — Local source baseline excludes runtime and nested vendor state (2026-09-15, accepted)

Use a root Git repository on `main` for Genie 3D source, tests, maintained documentation, lockfiles, model manifests, and small application assets. Keep machine-local configuration, credentials, model weights, environments, datasets, generated output, logs, backups, and user projects out of Git. Existing upstream worktrees in `Hunyuan3D/`, `TRELLIS/`, and `TripoSR/` remain separate repositories and are ignored by the root repository; their local modifications must be committed or backed up within those repositories before destructive maintenance. No remote is assumed. Tradeoff: the root history is small and safe to review, but it does not by itself provide off-machine backup or capture dirty nested worktrees.

## D005 — Tauri owns Python through a Tokio supervisor (2026-09-15, accepted)

Move ordinary Python process orchestration from PowerShell into the Tauri process. Supervise only children this app created, stream their logs, probe health asynchronously, restart exited children with bounded backoff, and use a Windows kill-on-close Job Object for descendant cleanup. Force managed Python streams to UTF-8 but drain them as arbitrary bounded bytes, because treating a Windows pipe as fallible UTF-8 text can close it and turn harmless model output into a generation-failing `OSError`. Never kill or claim an unknown healthy port owner; `GENIE_EXTERNAL_BACKEND=1` explicitly preserves developer-owned `uvicorn --reload`. Keep HTTP/SSE and synchronous mesh commands for this phase. Tradeoffs: the main window can appear before Python is ready and must show truthful startup state; Job Object attachment can fail under host policy and then cleanup is best-effort; an external backend intentionally lacks app-owned cleanup; and current packaging still depends on a separately available Python/model stack. A binary mesh IPC migration remains separate because CPU work needs `spawn_blocking`/worker design and measured serialization evidence, not just async signatures.

## D006 — Multi-view generation consumes explicitly reviewed subject cutouts (2026-09-26, superseded by D007)

Treat 2–4 image input as a Hunyuan3D-2mv workflow, not an implicit arbitrary-photo reconstruction choice. Auto-segment each source sequentially, require the user to inspect every numbered cutout in order, support a drawn replacement selection, and submit only the reviewed RGBA cutout files with unique canonical labels. Skip interactive segmentation pre-caching during this bounded review and purge segmentation engines before 2mv preflight. This adds review latency and makes segmentation availability a prerequisite, but prevents background clutter or the wrong subject from silently entering a costly multi-view generation.

## D007 — DA3-BASE provides unordered-photo geometry before mesh extraction (2026-09-30, accepted)

Replace Hunyuan3D-2mv with the Apache-2.0 Depth Anything 3 Base checkpoint. Accept 2–20 unordered subject photos, let DA3 estimate camera poses/intrinsics and consistent depth, back-project confident masked geometry, and extract a required watertight triangle mesh before handing the result to the existing Genie3D pipeline. VGGT-1B-Commercial was evaluated first because its geometry and camera outputs fit the problem, but its 5.03 GB gated checkpoint could not be fetched on this machine; DA3-BASE is ungated, 542 MB, commercially redistributable under Apache-2.0, and produced an exportable mesh in the reproducible local test. Gaussian or point representations may remain intermediate only; successful jobs must contain verified mesh geometry. Consequence: quality still depends on photo overlap, segmentation, and depth consistency, and real car/native/20-photo acceptance remains required rather than inferred from the two-view diagnostic.

Future entries: ID, date, status (proposed/accepted/superseded), problem, decision, evidence, alternatives, consequences, and superseding ID when applicable. Do not rewrite historical decisions as if they were always true.

## D008 — Retire LLaDA Image Turbo (2026-10-18, accepted)

LLaDA Image Turbo was previously integrated and evaluated for local reference-image generation. The user judged its results insufficient compared with FLUX.2 klein 4B and 9B, and considered it extremely inefficient and excessively large for its value. Retire it from the catalog/picker and remove its obsolete utilities; retain both FLUX models. Do not reintroduce or download LLaDA without a new explicit user request.

Measured local footprint:67,622,751,919 bytes (67.62GB /62.98GiB), including49.28GB original weights,18.25GB GGUF weights and0.09GB dedicated runtime. Both FLUX weight directories together measured28.29GB. Output quality and runtime efficiency are the user's evaluation, not a controlled comparative benchmark; the storage totals are measured. Disk deletion was blocked by automatic approval review, so this decision does not imply those bytes were reclaimed. See [retirement record](tasks/2026-10-18-remove-llada.md).

D008 completion: user subsequently executed manual deletion. All four dedicated LLaDA directories verified absent on2026-10-18; both FLUX directories preserved. The67.62GB local installation has now been removed.

## D009 — No arbitrary host-RAM guards (2026-11-11, accepted)

Explicit standing user requirement across this and future applications: no guessed free-physical-RAM, commit-headroom or utilization threshold may block, delay, abort, disable features or lower requested quality. Let OS virtual memory/paging and actual allocations govern execution. Reserve RAM only for a specific known workload, with documented owner, justified amount, reason, lifetime and release point. Generic OS headroom or inherited 2 GiB/768 MiB constants do not qualify.

Keep passive telemetry, actual allocation-error handling, correct tensor/array ownership, unloading, streaming, cancellation and data integrity. GPU VRAM and independent API/index/geometry correctness constraints remain separate. This supersedes older guard-preservation instructions; current runtime violations are documented, not silently declared removed. See RAM_POLICY.md and RAM_GUARD_AUDIT_2026-11-11.md. Global Codex instructions and a reusable user skill carry the same requirement into new projects.
