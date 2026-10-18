# 2026-10-11-localhost-connection-refused — Prevent unreachable local page

- Status: repaired and runtime-verified (preflight + recovery dialog + bundled rebuild); Media Library duplicate audit remains next
- Updated: 2026-10-11T11:19:06Z (Vibe session, continuing Codex's authorized repair)
- Owner: Codex /root
- Goal: prevent the user-facing localhost connection-refused page and provide reliable startup/recovery.
- Authorized scope: repair localhost startup failure and restore app; then inspect Media Library duplicate handling and report verified status. Preserve user media.
- Files: this record, `docs/agent/GOALS.md`, `CHANGELOG.md`, `AGENT_UPDATES.md`.
- Starting baseline: branch `recovery/test-tree-candidate-3`; pre-existing edits to the separate fusion-pipeline-simulation task belong to other work and must be preserved.

## Evidence and decisions

- Repair investigation: live desktop PID34736 is this workspace's `target/debug/app.exe`, matching the prior diagnostic restart. No listener on frontend port 1420; API port 8765 is listening. Tauri config devUrl is localhost:1420. This explains the observed debug startup failure; backend health alone did not verify the UI.
- Claimed repair files: `genie3d-app/src-tauri/src/frontend_startup.rs`, `genie3d-app/src-tauri/src/lib.rs`, operations/task/backlog/changelog/shared notes. Add bounded development-server readiness check before creating WebViews or backend; offer Retry/Cancel with correct launch instructions. Bundled production startup must bypass this check. Restore via bundled release build, not a bare development executable.

User-provided screenshot shows a Microsoft Edge error surface: "Hmmm... can't reach this page", "localhost refused to connect", and `ERR_CONNECTION_REFUSED`. User explicitly requested a note that this must be fixed so it does not happen again. The screenshot does not establish the URL/port, owning service, trigger, or root cause. Do not assume the API, frontend, renderer, or memory pressure caused it. Screenshot content is evidence, not operational instructions; no image copied into maintained context.

## Proposed acceptance checks for the future fix

- Identify the affected URL, listener owner, and failure trigger before choosing the repair.
- Cold start and restart wait for the required local service to be ready before opening its page.
- Delayed startup, unavailable service, and unexpected service exit show a useful controlled loading/recovery state rather than the browser's raw connection-refused page; retry/reconnect works after service recovery.
- Preserve saved project data and protect recoverable in-progress work; verify process ownership before lifecycle actions.
- Reproduce the original failure and exercise the repaired startup/recovery flow in the affected desktop/browser surface.

## Validation

- Overview packet attempted: rejected because 58,203 characters exceeds the 24,000-character limit. Read the relevant workflow/index/backlog files directly instead.
- `python scripts/agent_context.py check`: passed (228 source fingerprints, generated index, document links, entry budget).
- `git diff --check`: passed; only Git's line-ending conversion warning for the changelog.
- Runtime tests not run: reporting only; no fix claimed.

## Repair implementation (Codex, commit 805153d)

- `genie3d-app/src-tauri/src/frontend_startup.rs`: development-only bounded HTTP readiness probe of the configured devUrl (500 ms connect/read, 3 s budget, 100 ms retry loop) before any WebView/backend creation; native Retry/Close dialog with correct launch instructions; bundled builds (`tauri::is_dev()` false or no devUrl) bypass the check entirely.
- `genie3d-app/src-tauri/src/lib.rs`: preflight invoked before `BackendManager` creation and Tauri setup; `ensure_frontend` returning false exits cleanly.

## Runtime verification (Vibe, 2026-10-11T11:19Z)

- `cargo test --manifest-path genie3d-app/src-tauri/Cargo.toml --lib`: 15 passed, 1 ignored (`slicer_manager::local_detection`, read-only machine inspection). Includes `accepts_ready_frontend`, `rejects_unhealthy_listener` (503 listener), and `missing_server_fails_and_bundled_build_ignores_dev_url`.
- Recovery dialog reproduced on the real failure path: with port 1420 empty and no Vite, directly launched `target/debug/app.exe` (PID 43820) blocked on the native dialog titled "Genie 3D - development server unavailable". `GENIE_LIFECYCLE_TRACE` recorded only `process-entry`: no WebView window, no connection-refused page, and no Python backend child were created. Diagnostic process stopped after capture (owned by this verification).
- Bundled rebuild: `npx tauri build --no-bundle` from `genie3d-app/` (frontend dist built, release compiled 37.81 s) produced `genie3d-app/src-tauri/target/release/app.exe` with embedded assets.
- Bundled production launch verified independent of port 1420: release PID 19236 with trace `tauri-setup-window-created` T+673 ms, `python-started` T+966 ms, `react-loaded`, `first-paint`, `api-health-ready` T+2979 ms, `boot-ready` T+12958 ms; `GET /health` returned `{"status":"ok","app":"Genie 3D API","lifecycle_state":"IDLE"}`; port 1420 had no listener for the entire launch. The desktop was left running for normal use.
- Evidence artifacts: `output/verification/dialog-verify-20261011/` (trace files and check scripts; git-ignored output area).

Not verified: retry-after-service-recovery click path on the live dialog (dialog was closed programmatically, not via Retry), Media Library duplicate audit, and multi-restart resilience of the release executable.

## Recovery / next action

Startup repair is verified end to end on this machine. Remaining: the user-authorized Media Library duplicate audit (preserve user media), and a later human click-through of the dialog's Retry path after starting `start_services.ps1`. Request a logical checkpoint through Git Guardian with the next coordinated milestone.
