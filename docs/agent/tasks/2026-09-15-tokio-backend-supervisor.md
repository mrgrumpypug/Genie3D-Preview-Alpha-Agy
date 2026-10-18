# 2026-09-15-tokio-backend-supervisor — Native async backend supervision

- Status: complete
- Updated: 2026-09-15 Europe/Prague
- Owner: Codex `/root`
- Goal and acceptance checks: move desktop Python-backend orchestration into the Tauri/Tokio process; preserve an external-backend development mode; resolve Python safely across packaged and source layouts; stream bounded startup diagnostics; wait asynchronously for backend health; terminate the managed process tree on app shutdown/crash where the OS permits; keep the existing HTTP/SSE application contract working; compile and test the affected Rust/TypeScript code.
- Authorized scope and exclusions: `genie3d-app/src-tauri`, startup-facing React code/config, launch/development scripts only where needed, tests, maintained agent docs, and changelog. Do not alter model lifecycle, generation/segmentation protocols, vendor/model trees, credentials, or unrelated source. Treat the supplied notes as proposals to verify against source.
- Files owned / potentially shared: this task record; likely `genie3d-app/src-tauri/Cargo.toml`, `src-tauri/src/lib.rs`, a new backend supervisor module, `src-tauri/tauri.conf.json`, startup UI/hooks, operations/architecture docs, `docs/agent/STATE.md`, and `CHANGELOG.md`.
- Starting baseline: clean root worktree at commit `d94dd6c`.

## Checkpoints

- 2026-09-15: read root instructions, current-state/overview packet, context index, workflow skill, user-exported notes, and task template. Chose an incremental boundary: native process supervision/readiness first; retain existing Python HTTP/SSE contract to avoid coupling startup reliability to a full IPC migration.
- 2026-09-15 source audit: Tauri `lib.rs` has only synchronous mesh commands and no lifecycle manager; Cargo has no direct Tokio dependency although Tauri brings it transitively; `launch.ps1` starts/restarts Python and broadly kills all `app` processes plus any port-8765 listener; `start_services.ps1` starts both Python and Vite with similarly broad port cleanup; React polls Python directly and claims an automatic watchdog exists; `/health` becomes available before optional model preloading. Design decisions: supervise only the Python child created by this Tauri instance, never kill an unknown port owner, use async health/log/process tasks and bounded restart backoff, expose native status/log events to the UI, preserve fixed port 8765 until the broader API URL contract is unified, and make `GENIE_EXTERNAL_BACKEND=1` a true no-spawn/no-kill development mode.
- 2026-09-15 implementation: added `backend_manager.rs` with Tokio child/process/log/health tasks, owned-child restart backoff, explicit external/unowned modes, interpreter/root discovery, native state/events, graceful shutdown, and Windows Job Object kill-on-close protection. Wired it into Tauri and React, including retrying `/start_boot` after backend startup/restart. Ordinary launch paths now start only Tauri/Vite and no longer sweep processes. Kept HTTP/SSE and mesh IPC unchanged; recorded why CPU-bound mesh work needs measured binary IPC plus `spawn_blocking`/worker design rather than superficial async conversion.

## Validation

- Passed: `cargo check` in `genie3d-app/src-tauri`.
- Passed: `cargo test` — 3 backend-manager unit tests, 0 failures, including rejection of unrelated HTTP-200 health responses.
- Passed: `cargo clippy --all-targets -- -D warnings -A clippy::needless-borrows-for-generic-args`. The single allowed lint is pre-existing in `mesh_ops.rs`; an initial strict run failed on that existing lint plus a new `Default` suggestion, and the new suggestion was fixed.
- Passed: `npm run build` after the final React startup-race fix. Vite retained existing bundle-size and `manifold-3d` browser-externalization warnings.
- Passed: `npm run lint` with existing warnings in unrelated components and no errors.
- Passed: non-executing PowerShell parser checks for `launch.ps1` and `start_services.ps1`.
- Passed: `git diff --check` (line-ending conversion notices only).
- Passed after documentation review: `python scripts/agent_context.py refresh` and `python scripts/agent_context.py check` — 100 fingerprints, generated index, local links, and entry budget.
- Not run: desktop launcher/backend/CUDA runtime. Per operations policy, launchers have process effects; static compilation does not validate local Python dependencies, Job Object behavior under the actual host, or model inference.

## Recovery / next action

- Next runtime action: launch with `.\launch.ps1 -Build` when it is safe to own local app/backend processes; verify status transitions, Python discovery, managed-child shutdown, crash restart, and GPU release. Then separately test `GENIE_EXTERNAL_BACKEND=1` with developer-owned uvicorn. Do not conflate either with CUDA inference validation.

## Handoff / completion

- Complete for the implementation scope. Native Tokio supervision replaces ordinary PowerShell backend ownership; Windows descendants receive kernel kill-on-close protection when Job Object assignment succeeds; unowned/external processes are never killed; startup diagnostics and delayed/restarted boot requests reach the UI. HTTP/SSE and mesh IPC remain stable. Remaining risks are current non-self-contained Python/model packaging, fixed port coupling, host-dependent Job Object attachment, and unrun desktop/CUDA runtime checks. Decision D005, architecture, operations, audit, state, generated source baseline, and changelog were updated.
