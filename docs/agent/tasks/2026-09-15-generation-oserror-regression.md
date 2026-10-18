# 2026-09-15-generation-oserror-regression — Fix supervised generation failure

- Status: complete
- Updated: 2026-09-15 Europe/Prague
- Owner: Codex `/root`
- Goal and acceptance checks: identify the concrete `OSError` raised after selecting Generate 3D under the new Tauri-owned backend; fix the causal startup/environment or generation-path regression without weakening owned-child cleanup; preserve existing API/UI contracts; add focused regression coverage; compile and run safe affected tests.
- Authorized scope and exclusions: inspect and edit the Tauri backend supervisor, Python generation/job error reporting, frontend generation flow, launch configuration, focused tests, and maintained documentation. Do not change model quality/settings, download weights, run destructive launch cleanup, expose private logs/images/configuration, or perform unrelated refactors.
- Files owned / potentially shared: this task record; likely `genie3d-app/src-tauri/src/backend_manager.rs`, `genie3d_api/gen_runner.py`, `genie3d_api/server.py`, generation-facing React components, focused tests, `docs/agent/STATE.md`, relevant architecture/operations notes, generated source baseline, and `CHANGELOG.md`. Existing uncommitted Tokio implementation belongs to the immediately preceding completed task and must be preserved.
- Starting baseline: commit `d94dd6c` plus the uncommitted, validated Tokio supervisor changes recorded in `2026-09-15-tokio-backend-supervisor.md`.

## Checkpoints

- 2026-09-15: user reports the Generate 3D action now shows the generic pipeline message with exception class `OSError`. Screenshot proves the UI received a backend job error, but not the underlying exception text. Read current repository instructions, state, workflow skill, prior Tokio task, and overview packet. A backend-topic packet exceeded the configured size and was not used.
- 2026-09-15 root cause: filtered `logs/detailed_system.log` evidence shows `[Errno 22] Invalid argument` originates at `gen_runner.py:67`, where `StdoutInterceptor.write()` forwards Hunyuan model-construction output to the original stdout pipe. The Tokio supervisor reads that pipe with `AsyncBufReadExt::lines()`, which terminates on invalid UTF-8 and drops the read handle. Windows Python may encode redirected output using a legacy code page, so a non-UTF-8 progress/log byte can close the reader; subsequent Python writes then fail and the generic formatter masks the pipe error as a generation failure. Planned fix: force UTF-8 child streams and replace the UTF-8 line adapter with a bounded raw-byte decoder using lossy conversion, with regression tests for invalid bytes and chunk boundaries.
- 2026-09-15 implementation: managed Python now receives `PYTHONUTF8=1` and `PYTHONIOENCODING=utf-8`. Rust drains stdout/stderr as arbitrary byte chunks, splits both newline and carriage-return progress records, converts invalid sequences lossily, and caps an unterminated pending record at 64 KiB. This keeps the pipe open even if native/model code writes non-UTF-8 bytes.

## Validation

- Passed: `cargo check`.
- Passed: `cargo test` — 4 backend-manager tests, including non-UTF-8/chunk-boundary log decoding; 0 failures.
- Passed: `cargo clippy --all-targets -- -D warnings -A clippy::needless-borrows-for-generic-args`; the allowed lint is the previously recorded unrelated `mesh_ops.rs` finding.
- Passed: `npx tauri build --no-bundle` completed its frontend production build, then could not replace `target/release/app.exe` because the running app held it open (`os error 5`). This is a deployment lock, not a compile failure.
- Passed: `cargo build --release --target-dir target/codex-verify` produced a complete optimized replacement executable without touching the running app.
- Passed: `python scripts/agent_context.py refresh` and `python scripts/agent_context.py check` — 100 source fingerprints, generated index, local links, and entry budget.
- Passed: `git diff --check` (notices only for pre-existing line-ending normalization candidates).
- Passed: after the user closed PID 19064, copied the verified 9,000,448-byte release build over `target/release/app.exe`; SHA-256 hashes matched. Started the installed app as PID 580 and verified the managed `/health` response.
- Passed runtime regression: local loopback job `f9b373f8` reused the failed job's existing input without inspecting/exporting it and matched the reported UI settings (20 steps, guidance 5.0, octree 128, textures/upscale/enhancement off). Hunyuan 2.1 loaded on CUDA, completed diffusion and shape generation, exported and verified a 1,425,252-byte GLB with 39,570 vertices / 79,136 faces, returned progress 1.0 with no error, and left the backend healthy. No new `Errno 22` occurred.
- Diagnostic-only note: an earlier deliberately minimal 2-step smoke job got past the repaired model-loading/output path but produced no mesh and therefore hit the existing `NoneType.export` error. The production-equivalent 20-step run proves this was an invalid ultra-low-step test condition, not the reported regression.

## Recovery / next action

- No recovery action remains. The updated app is running as PID 580. Generated smoke-test artifacts remain under ignored `output/` for user review or later cleanup.

## Handoff / completion

- Complete. Root cause was lossy Windows stream encoding crossing a strict Tokio UTF-8 line decoder, which closed the pipe and caused Python's next model-construction log write to raise `OSError`. Managed Python now requests UTF-8 and Rust drains bounded arbitrary bytes lossily. Unit, compile, clippy, release, documentation, live backend, CUDA model-load, diffusion, mesh-export, and verification checks passed. The installed application is running with the fix.
