# Native menu cascade — feasibility gate, 18 November 2026

## Outcome

**Production integration remains blocked at appearance and OS-owned pointer qualification.** A later same-day [Computer Use follow-up](NATIVE_WINDOW_INTERACTION.md) established real outside-frame pointer/keyboard selection, dismissal and reopening in an independent native-window comparison, plus keyboard/dismissal in OS-owned mode. The initial results below are retained as history. The required unchanged glass/transparent corners remain unproven. Model → Instructions → View production code is unchanged. No new governance exception is enabled. This does not prove every possible compositor implementation is impossible.

User scope is the full cascade, superseding the earlier View-only proposal. Pairing, Developer Tools, docks, tooltips and generation remain excluded. The rejected November 17 implementation was not restored.

## Reproducible implementation

- [Rust diagnostic](../../scripts/diagnostics/native_menu_probe.rs) creates only synthetic background, owner and native View windows. It does not load app_lib, start Python, or fetch real models. The runner generates its own Cargo project in ignored evidence output, outside the application's watched source tree.
- [Fixture runner](../../scripts/diagnostics/native_menu_probe.py) bundles the current actual ModelInstructionsMenu against synthetic stripes, serves it on loopback and records renderer readiness/layout and selection receipts. State-changing test controls are limited to its owned native windows.
- Reproduce from the repository root with `python scripts/diagnostics/native_menu_probe.py --output output/verification/native-menu-cascade-20261118/NEW_RUN`. Use a fresh run directory. The runner builds offline, then runs for up to15minutes. Write `contained`, `clear`, `acrylic`, `acrylic-rounded`, `accent-blur`, `accent-acrylic` or `quit` to that run's control.txt to choose a stage or close it. Read stage JSON and native.log; geometry/automatic receipts alone are not visual/input acceptance.
- Each native stage logs document readiness, owner HWND, owner association, popup build, popup HWND and renderer readiness independently. The previously reported handle error did not recur on this desktop.
- Source versions/hashes, original package, logs, stage receipts, screenshots and checkpoint receipts are in [evidence](../../output/verification/native-menu-cascade-20261118/).

Windows build26200, WebView2 144.0.3719.93, Tauri Rust2.11.5 / JS2.11.1, window-vibrancy0.8.0, scale100%, transparency enabled. Physical owner x160..800 and native menu x688..904 give112px overlap and104px overhang. The native window is genuinely owned, taskbar-free and not always-on-top. Actual row measurements are44px; panels use the same216×260 content,16px radius, labels, font and CSS glass tokens.

## Visual evidence

In the paired captures the left panel is the contained CSS reference; the right panel is native and crosses the owner edge at screenshot x640. The blue owner outline and contrasting synthetic background make that edge explicit. CSS reference and native overlap use the same stripe phase. The input helper's cursor/feedback is visible near the right panel; sampled patches exclude it.

- [Clear native control](../../output/verification/native-menu-cascade-20261118/proof-b/contained-and-clear.png): stripes remain sharp beneath native content. Shared backdrop-filter CSS cannot frost the other document.
- [Stock Windows11 Acrylic](../../output/verification/native-menu-cascade-20261118/proof-b/contained-and-acrylic.png): background is frosted, but tone is greyer and the OS material fills transparent corners. In installed library source this Windows11 branch sets DWMSBT_TRANSIENTWINDOW; the supplied color is not used by that branch.
- [Exact-size/rounded-region experiment](../../output/verification/native-menu-cascade-20261118/proof-b/contained-and-acrylic-rounded.png): correcting the old272px host to measured260px and applying a native16px-radius region did not resolve the observed DWM material mismatch.
- [Legacy blur](../../output/verification/native-menu-cascade-20261118/proof-c/contained-and-accent-blur.png) and [legacy Acrylic](../../output/verification/native-menu-cascade-20261118/proof-c/contained-and-accent-acrylic.png): tested the accent backend already implemented for older Windows in the installed library. Blur is darker; Acrylic is closer inside but still changes transparent corners.

[Pixel diagnostics](../../output/verification/native-menu-cascade-20261118/pixel-diagnostics.json) quantify matching empty patches only. Reference mean RGB≈20.88/27.21/41.20; stock native≈33.65/38.29/47.69; legacy Acrylic≈24.28/30.57/42.98. Reference/native outer-corner samples also differ. These are observations, **not** invented acceptance thresholds.

## Initial input gate (see later follow-up above)

Computer Use successfully discovered and captured the owned windows. An actual coordinate click at screen868,408, beyond owner right800, was attempted on Side Profile, then retried after activation and fresh observation. Both were rejected by the helper: point was over WebView2's "Chrome Legacy Window", rather than the synthetic background target HWND. No selection receipt exists. No action-time approval rejection occurred; this is target validation, not user permission. Programmatic selections in the original packaged probe do not count as physical-input evidence. Native keyboard selection is also unrun.

## Baseline and acceptance matrix

- Fresh frontend:282 tests,275 pass,7 baseline failures (two batch intake, four native-FBX, one viewport source assertion). Focused backend:10/10 pass. Frontend lint completes with pre-existing warnings; TypeScript/Vite production build passes. Rust isolated probe builds with the Common Controls v6 manifest.
- WB-03: physical crossing demonstrated in the diagnostic only; overall case remains incomplete because appearance/input failed the gate.
- WB-01/WB-22: same-source row/style measurements established; production source hashes unchanged. Native visual parity fails.
- WB-05/WB-06/WB-18: no real native pointer/keyboard callback pass; current helper refused the owned target. Full-cascade interaction and action-count tests remain unrun.
- WB-02/WB-04/WB-08–WB-17: production monitor/lifecycle/repeated-cycle/generation matrix unrun because integration did not pass its prerequisite gate. Single100% monitor geometry is not mixed-DPI qualification.
- WB-07: new context-menu escape is out of scope; production regression remains pending.
- WB-19–WB-21: production pairing/docks/navigation untouched; live regression checks unrun.
- WB-23: capability manifest remains byte-identical; no permission expansion.
- WB-24: non-Windows implementation/qualification unrun; containment retained.
- Context checker exits1 for source-fingerprint drift/stale generated index, including the new diagnostic source. No broad refresh or unrelated repair.

## Recovery and next action

Nine production source/config files match their independently preserved baseline SHA-256 values. Diagnostic windows/processes are closed. No production-source rollback is needed. Recoverable scoped changes are the two diagnostic sources, task and documentation, preserved through Git Guardian without moving shared HEAD/index.

**Unintended development-watcher effect:** the first probe source was added as a Rust example under src-tauri. Although no app/backend stop or restart command was issued, the existing development watcher automatically rebuilt/restarted the debug app (initial PID17256; later observed50044). The diagnostic was moved out of that watched tree into scripts/diagnostics, and future builds use a generated output-only Cargo project. Removing the temporary example can itself trigger the watcher once more. The application is running again; preservation of unsaved runtime state and live connections across those automatic restarts is not established. Do not describe the original process as untouched.

The final standalone build/start/readiness/quit smoke passes (exit0) with Common Controls v6 and PerMonitorV2 embedded once by tauri-build. Initial standalone attempts exposed missing icon resources and duplicate manifest embedding; both were fixed in the diagnostic-only build. App PID27808 stayed unchanged across this final smoke, and no diagnostic process remained afterwards. Evidence: standalone-smoke-final/ and final-processes.json.

Resume only at the unmet gate: a native compositor candidate must preserve the current glass, transparent corners and shadow, then actual pointer and keyboard input must reach the owner once. Do not silently accept the observed material differences, enable the old native renderer, add snapshot-based fake glass, or proceed to production wiring on the strength of geometry/CSS measurements alone. The entire cascade implementation and WB qualification remain pending.
