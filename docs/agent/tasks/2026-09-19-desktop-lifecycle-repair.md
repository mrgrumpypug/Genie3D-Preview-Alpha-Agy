# 2026-09-19 desktop lifecycle repair

- Status: complete
- Owner: current Codex root task
- Goal: repair native tooltip clipping, shutdown/recovery races and delayed frontend startup. Preserve UI, model behavior and existing process ownership.
- Scope: Tauri lifecycle/supervisor/popups, frontend lifecycle/tooltip integration, launch path, targeted tests and documentation.
- Baseline: substantial pre-existing tracked and untracked changes; preserve all unrelated edits. No narrower AGENTS.md found in application/API trees.
- Acceptance: cold launch; normal/init/generation close; genuine crash recovery; edge tooltips; existing dropdown regression.

## Checkpoints

- Read supplied report and all three screenshots, project state, overview packet, operations and task workflow. Initial packet command hit Windows encoding error; rerun with `python -X utf8` succeeded.
- Initial diagnosis in progress; no application changes yet.

## Validation

- Runtime acceptance checks not yet run.

## Recovery / next action

- Trace current native close/supervisor, frontend watchdog, detached popup and startup launch path. Present evidence before implementation.

## Repair checkpoint

- Source trace: TitleBar invokes exit_app; shutdown synchronously ran taskkill and a PowerShell port sweep; app.exit triggered ExitRequested/Exit and main-window callbacks repeated cleanup. Child wait could win the shutdown select and publish restarting. Frontend had no shutdown state and retained stale native status in its polling closure. Exact historical milliseconds and number of real respawns were not measured.
- Popup trace: native transparent WebviewWindow submenus in desktop_popup.rs; ToolRail used globals.css pseudo-element. Added tooltip type to shared popup builder/positioner, passive popup surface, serialized frontend show/hide, native movement positioning and focus/hover cleanup.
- Startup trace: setup already spawned an async supervisor and React rendered without awaiting API; launch.ps1 performed global process sweeps and implicit builds before Start-Process. Removed normal launch/exit sweeps and made rebuild explicit (-Build or missing executable).
- Added terminal shutdown state serialized with spawn/status, async grace/force/reap, private Python stdin shutdown entry point, and Windows single-owner lease. Existing external backend is never terminated.
- Added frontend request cancellation/rejection and polling stop; preserve genuine supervisor crash recovery. Added opt-in milestone trace via GENIE_LIFECYCLE_TRACE (events only, no user data).
- Passed: frontend production build after EPERM sandbox retry; Rust 8 tests including real graceful/unresponsive child processes and restart-backoff cancellation; Python compile. Lint exits 0 with existing warnings; final rerun pending.
- Production Rust build running; measured desktop startup/close/crash checks next. Native visual automation tool is unavailable in this session; hover/edge and active GPU generation acceptance are not yet verified.

## Runtime findings and corrections

- A sandbox desktop launch could not initialize correctly and was stopped by its known test PID; excluded from acceptance. Plain Cargo release initially lacked Tauri custom-protocol assets; rebuilt with the production feature before measuring frontend readiness.
- Runtime exposed Tokio Child::wait closing stdin, causing the new cooperative worker to exit. Fixed by retaining ChildStdin outside Child during monitoring; regression now waits on a live worker and verifies it does not exit until shutdown.
- First valid production run: native setup 469 ms, frontend first-paint IPC 623 ms, Python spawn 679 ms/start 689 ms. Native close during initialization completed in 805 ms; no subsequent recovery or spawn. Timestamp IPC arrival can reorder concurrent frontend milestones; subsequent instrumentation sequences loaded/paint and serializes file writes.
- Existing health handler imported engine/Torch code on the API loop, and model preflight was also synchronous work inside an async route. Changed health to inspect loaded state only and preflight to a standard FastAPI threadpool route. No model loading/generation algorithm changes.
- Final tests so far: Rust 8 passed (including stdin retention, graceful/forced reaping, restart cancellation); frontend lifecycle 2 passed using node --test --test-isolation=none (normal node test worker spawn was sandbox-blocked); health 3 passed; final frontend build passed.

## Final startup diagnosis

- The long-start test exposed a new private-channel regression: blocking stdin read in the Windows watcher stalled NumPy native extension initialization. Reproduced independently with a minimal stdin thread plus NumPy import; replaced blocking read with PeekNamedPipe polling (50 ms), with byte/EOF shutdown detection. The same reproducer now exits successfully. Temporary faulthandler instrumentation was removed.
- Stack evidence also identified segmentation catalog imports on the API event loop; catalog now uses FastAPI's worker thread handling, like preflight.
- Uninterrupted final production startup: setup 585 ms; Python spawn 796 ms/start 806 ms; React loaded 851 ms; first-paint milestone 957 ms; API reachable 2412 ms; start_boot 2422 ms; native health ready 2823 ms; boot ready 6875 ms. These are native-received milestones relative to process entry, not OS-level paint profiling.
- Normal native close: shutdown requested 6945 ms; graceful request 6946 ms; 750 ms grace expired at 7698 ms; owned process reaped/application exit requested 7700 ms. External process wait measured 812 ms total close. No recovery after close.
- Tests: Python runtime 2 passed (NumPy with idle pipe, shutdown byte and parent EOF); health 3 passed; Rust 8 passed; frontend lifecycle 2 passed; frontend and custom-protocol production builds passed. Context check passed after documentation review/refresh; context harness 4 passed outside sandbox after temporary-directory permissions prevented sandbox execution.

## Completion and acceptance evidence

- A (cold launch): passed production milestones, frontend approximately 0.74–1.05 s across valid runs; API reachable about 2.4–2.5 s; boot ready about 6.9 s. Existing visuals/intro not redesigned.
- B (normal close): passed native process close checks, approximately 0.81–0.86 s; terminal supervisor state and no subsequent restart. Native event loop stayed responsive during checks. No shell cleanup is launched in the Job Object guarded path. No visual assertion about console flashes/toast rendering was made.
- C (close during initialization): passed measured 805–807 ms termination and no restart, including the deliberately stalled initialization diagnostic run. Cancellation and initial/backoff watch retention also have unit coverage.
- D (close during active work): passed local /text2image request using sana-0.6b and a synthetic cube prompt with HF_HUB_OFFLINE/TRANSFORMERS_OFFLINE enabled. /health returned GENERATING while the request was incomplete; native close finished in 809 ms, forced/reaped after grace, no restart. This tests concept generation cancellation, not every 3D inference stage.
- E (real crash): passed after boot. Owned Python terminated at T+10157 ms; exactly one recovery scheduled; replacement spawn T+12160 ms; health ready T+14195 ms; API independently confirmed healthy. Subsequent close 863 ms, no restart.
- Ownership: second app trace contained zero Python spawns; second close completed and owner's API stayed healthy. Windows venv launcher plus its interpreter child are one owned process tree, not duplicate backends.
- F/G: native visual edge-hover and nested menu interaction could not be exercised with this session's available UI automation tools. Code/build verification passed; user visual confirmation remains necessary. Do not claim these checks passed.
- Final automated evidence: Rust 8; frontend lifecycle 2; health 3; Python desktop runtime 2; documentation harness 4. TypeScript/Vite production and Rust custom-protocol release builds passed. Lint exits 0 with unrelated existing warnings; no warnings in new lifecycle/tooltip files. Existing Vite large chunk/Manifold externalization warnings remain.
- All test app/backend processes were checked after cleanup; no application left intentionally running. Release executable rebuilt in the normal launch location. Other workspace edits preserved; no commit created.

## Recovery / next action

- Launch normally using launch.ps1/launch.bat (current release already built). Visually check left-toolbar labels at window/screen edges and model Instructions > View menus. For future source changes use launch.ps1 -Build explicitly.
- If a lifecycle issue recurs, set GENIE_LIFECYCLE_TRACE to a local file and inspect milestones, ownership and current processes before retrying. Do not treat a two-process Windows venv launcher tree as a duplicate supervisor.

## Native visual verification (2026-09-20)

- Later tool discovery exposed mcp__node_repl__js and @oai/sky. The earlier statement that native automation was unavailable was superseded. Initial app-access approval timed out; retry succeeded.
- G passed: observed model picker, detached Instructions window, detached View window with all five choices, current Auto selection, and selection/dismissal. No model selection or original project assets were changed.
- F passed for the reported image tool rail: loaded a synthetic local PNG in a separate test instance and hovered Lasso, Smart Brush, Add Brush and Erase Brush near the left native edge. All complete labels were visible and correctly associated. Tested again after window movement/display-scale transition; keyboard Tab moved the label from Lasso to Smart Brush. Leaving focus/hover removed the popup; native window enumeration confirmed no visible detached popup remained. No claim of exhaustive coverage of every monitor/DPI configuration.
- Two additional visual-test instances were closed via native Alt+F4; original user-owned window (observed id 5178742) was preserved. No backend-lost toast appeared during these observer-instance closes. The synthetic image stayed local and was never sent to an external provider.
- git diff --check reports pre-existing trailing whitespace in unrelated/previously edited files (including unchanged portions of server.py); no unrelated whitespace cleanup performed.
- Remaining operational note: future source changes require explicit launch.ps1 -Build. No pending test worker/session remains from this task.
