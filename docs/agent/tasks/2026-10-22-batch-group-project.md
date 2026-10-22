# Batch Processing as a Group Project

- Status: complete (implementation); qualification limits recorded below
- Updated: 2026-10-22
- Owner: Codex (this chat)
- Goal: independent image/prompt items, tandem/guarded parallel execution, durable folder group projects with editable child projects and paged UI.
- Acceptance: durable failures/restart/retry; bounded thousands-item intake; resource reservation races; standard child project round-trip; frontend build; real tandem and parallel qualification before automatic parallel recommendations.
- Scope: new batch backend/UI/tests, narrow shared hardware/isolated-worker/project-library integration. Preserve Fusion 2.5 behavior and unrelated pending documentation.
- Files owned: new `genie3d_api/batch_*`, `hardware_arbiter.py`, batch frontend feature/tests; shared `gen_runner.py`, `isolated_worker.py`, `server.py`, project service/library, App/Projects integration only as needed.
- Baseline: main; only existing shared docs and installer/shortcut/prompt-ideas task files dirty. No implementation edits were made before user's pause; resumed explicitly.

## Decisions

- One image per model; prompts support lists and repeat counts, auto concept/isolation/mesh.
- Hunyuan 2.1 per item; reuse established model and process lifecycle rather than multi-view fusion.
- Group folder has an atomic JSON header, disk-backed SQLite item journal, copied inputs and standard .genie3d/GLB child artifacts. Bounded pages/uploads/workers; no all-image decoding.
- Tandem default. Parallel recommendation remains one until a matching hardware/settings profile has real measured qualification; manual override still obeys hard live RAM/VRAM admission.
- Preserve completed results; rerun interrupted item from its beginning. Continue after individual failures.

## Checkpoints

- Repository/handoff/current source, model unloading, global reservations, project v2 format and operations inspected. No launcher/restart/GPU work performed. Task claimed before substantial edits.
- Backend milestone: added SQLite folder journal, hardware arbiter, disposable item pipeline, scheduler and bounded API intake/assets. Existing interactive reservation delegates to arbiter; isolated workers accept explicit CUDA assignment; project service streams mesh paths with provenance. Source is not yet validated. Next focused tests and frontend integration; no owned model process.

## Validation

- PASS final81-check backend batch/ownership/lifecycle/isolated-worker/Fusion-route/memory/project suite, including prompt concept→isolation→mesh provenance and qualified automatic multi-GPU scheduling after the first GPU becomes occupied.
- PASS31 frontend batch intake/prompt/parser/library/expanded-browser/multiview checks. Frontend production build PASS; normal Tauri release `npm exec -- tauri build --no-bundle` PASS,1m11s. Existing warning categories retained. Rebuilt `genie3d-app/src-tauri/target/release/app.exe`; current debug app34940 was not restarted.
- PASS reduced real tandem b:2/2 outputs,349.59s,10steps/128/guidance5,3.07GiB peak tree RSS,3.18GiB min free RAM. Saved GLB geometry/archives validated. `readback.json` additionally passes both actual HTTP artifact hashes and normal `/project/load` v2 readback.
- Real parallel diagnostic a resource-blocked (estimated capacity1);0 admitted workers, no real concurrent inference and no automatic profile enabled. Real prompt/isolation/UV/CADFit quality and native visual acceptance are unrun. These limits are not marked passing.
- PASS `python scripts/agent_context.py check`:279 fingerprints/index/local links/entry budget after reviewing batch docs and completed concurrent composer/QR/branding task records/source context. Context refresh acknowledges source only; it is not runtime acceptance for those tasks.
- No UI automation, launcher/app restart, existing-user-media writes or deletion. No owned inference/build/test process remains.

## Recovery / next action

Use rebuilt release through a normal user-controlled start; inspect Batch processing visually. Next qualification requires sufficient hardware headroom for real concurrent items, then an explicit matching real profile. Prompt and optional-feature production quality remain separate checks. No owned running process. Preserve failed/blocked report a and successful b; do not reduce guards or infer success from a started job.

- UI milestone: separate modal workspace preserving editor state, Projects group entries, file/folder import, prompt variations, shared geometry controls, paged status/results, cancellation/resume/retry. Segmentation/prewarm hardware participation added after lifecycle audit. React checklist applied.
- Validation checkpoint:55 backend tests PASS (`tests.test_batch_processing`, generation ownership/lifecycle, isolated worker, Fusion routes, memory cleanup);15 Node batch/project/browser checks PASS; frontend build PASS. No UI automation/restart. New smoke diagnostic will run real10-step/128 tandem when live admission permits; parallel requires measured overlap before profile qualification. Test-only stages are labelled in test sources.

- Reduced-settings real diagnostic a completed with resource-blocked report: no worker admitted, ~4.13 GiB free at initial snapshot /3.80 GiB minimum, hard2GiB reserve unchanged. No GPU inference occurred. `output/verification/batch-real-20261022-a/report.json` preserves evidence.
- Review found the queue parent unnecessarily importing Torch just to query memory/unload nonexistent owners. Added lightweight nvidia-smi snapshots when Torch is not already loaded and cleanup limited to actual imported owners; this avoids several hundred MiB of idle runtime commitment without lowering guards. Dependency preflight now pauses a group before repeated missing-model failures. Next remeasure after regression processes exit, then retry10-step/128 real smoke if admission permits.

- Real diagnostic b admitted first item: exec35485, output/verification/batch-real-20261022-b, two synthetic RGBA block inputs,10steps/guidance5/res128/textures+CADFit off. Default API8765 absent. Lower queue-parent import cost allowed admission without guard changes. No heavy tests/builds during inference. Observed first item diffusion start and3.61GiB free afterward; wait for final report before acceptance claims.

- Real tandem b PASS in349.59s:2/2 SUCCEEDED, real10step/128/guidance5 Hunyuan;3.07GiB peak sampled tree RSS;3.18GiB minimum free RAM,5.71GiB minimum free VRAM. Each generated/reopened GLB finite/nonempty, saved child archive CRC checked. Model counts85838v/171672f and85822v/171640f;distinct sequential recorded seeds. Source synthetic masked blocks; not prompt/isolation/production-quality qualification. Session35485 exited; no owned model process.
- Follow-up scope: installer_setup.py narrow mount lifecycle bridge, because mounted server apps do not receive main-app lifespan automatically. Main API now uses lifespan. Progress logging repair and one-thread native retry preserve generation settings/source attempts; targeted regressions added. Source feature/profile pin includes relevant runtime code, so unqualified code cannot inherit a parallel recommendation.
