# 2026-11-17-popup-layout — Repair pairing and model popup boundaries

- Status: rejected and reverted at user request
- Updated: 2026-11-17
- Owner: Codex /root
- Goal: audit popup boundary/size behavior; repair pairing whole-card scrollbar and model cascade overlap; preserve pairing ownership and model actions.
- Acceptance: popup content can escape the initiating panel; consistent cascade placement; normal pairing content visible; short-screen content reachable; Escape/outside/focus behavior verified. Native desktop boundary intent requested asynchronously and pending.
- Scope: popup presentation/positioning in frontend and existing desktop popup host if required; no inference, model loading, connectivity redesign, native/backend restart, or unrelated cleanup.
- Potential files: GenieLinkPanel.tsx, RemotePairing.tsx presentation, ModelPicker.tsx, ModelInstructionsMenu.tsx, desktop_popup.rs and native routing if outside-desktop windows requested; focused verification, this record and append-only shared notes/changelog.
- Baseline: main, extensively dirty working tree; all existing modifications preserved. Read MANDATORY, AGENTS, state/index, handoff/latest updates, operations and Genie task workflow. No narrower frontend AGENTS found. Overview packet fails pre-existing 169720-character size limit.

**RETRACTED:** The user rejected the design/behavior changes. This record describes a historical, reverted attempt, not current implementation or accepted requirements. See [rollback](2026-11-17-popup-rollback.md).

## Checkpoints

- Initial source findings: pairing portal targets .project-workflow-content with maxHeight:100%/overflowY:auto on full card; ModelPicker main menu is absolute under composer; ModelInstructionsMenu uses independent viewport flips so View can cover the Model parent. Native desktop_popup.rs exists but active menus use same-document portals; old native ModelSubmenuSurface has separate sizing/styling.
- User clarification pending on outer desktop vs initiating panel boundary; independent audit continues.

## Validation

- Pending focused component browser tests, frontend build, context check and logical Guardian checkpoint.

## Recovery / next action

- Before modifying existing source, save scoped baseline copies in output/verification/popup-layout-20261117. Resolve requested desktop boundary behavior, implement scoped presentation repair, then verify with real components and synthetic services only.

## Implementation checkpoint

- User explicitly confirmed native desktop overflow, superseding old same-document blur/viewport guidance.
- New owned files: src/components/useDesktopSurface.ts, DesktopSurface.tsx, ModelMenuPanel.tsx, PairingPanel.tsx, popupPanels.css; src-tauri/src/desktop_surface.rs; isolated native examples/popup_harness.rs + manifest; scripts/diagnostics/popup_layout_verify.mjs and popup_native_verify.mjs.
- Updated existing GenieLinkPanel/RemotePairing presentation, ModelPicker, main.tsx/lib.rs registration and legacy desktop_popup.rs tooltip client-origin/work-area fix. Main runtime remains sole connection/controller; display payload excludes identity/trust/private keys.
- PASS initial build/cargo check, Rust bounds unit, browser-c12checks/0errors and native-c7checks/0errors. Native measured440x736 pairing at(308,63) outside640x360 main at(208,251), two remembered devices fully visible. Model/View actual WebView2 selection/dismiss checks passed.
- Native-a failed before UI because diagnostic example lacked Common Controls v6 manifest; native-b uncovered owner-document outside dismissal gap; both corrected. Final repeat after lifecycle changes pending. Native fixtures never started full App/backend/model/pairing runtime; all owned processes exited.


## Popup source audit and boundary contract

- Root cause confirmed in current source, not inferred from screenshot alone: GenieLinkPanel used workflow-local absolute portal plus whole-card overflow; ModelPicker used composer-local absolute placement; ModelInstructionsMenu independently flipped each body portal. ARCHITECTURE.md explicitly prescribed viewport clamps for blur; that guidance is now superseded, and AGENTS.md points to the explicit native desktop boundary rule.
- Repaired active paths: pairing (main GenieLinkPanel/controller + display-only PairingPanel); main ModelPicker and View (single native ModelMenuPanel with back navigation); legacy tooltip screen bounds now use client origin and monitor work area rather than outer origin/full monitor resolution.
- Other inspected in-document paths, requiring separate migration rather than being silently certified by this fix: DropZone Add/Tools and browser context fallback; TitleBarMenu; ProjectExplorer/project-hub project and media context menus; SettingsTipPopup; ModelInstaller; DevTools/CloseGuard/SaveExportDialog modal workflows; FusionSettingsControls details menu. GlobalTooltips already delegates installed-app labels to native tooltip windows. Old ModelInstructionsMenu and ModelSubmenuSurface are inactive compatibility implementations, preserved with existing edits.
- Shared invariant: desktop app bounds are not popup bounds. Use an owned native presentation host; source/main window retains side effects, controllers and data ownership. Monitor work area/actual DPI bound native geometry. Browser body portals remain fallback only. Clipboard writes happen in the focused native webview; no clipboard read or connection lifecycle changes.
- Native windows are parent-owned, not globally always-on-top. Minimize/owner lifetime follow native ownership; popup Alt+F4 notifies main and hides rather than destroying the cached renderer. Menu outside click/focus and owner move/resize dismiss. Distinct opening IDs reject old actions; serialized updates and owner-checked layout prevent late reopening. Only fields needed to display/copy the invitation enter local popup snapshots, not stored trust identity/private keys.

## Final verification (source current)

- PASS: TypeScript/Vite production frontend build. Existing manifold browser-external/chunk-size warnings remain.
- PASS: cargo check and `cargo test --manifest-path genie3d-app/src-tauri/Cargo.toml desktop_surface::tests --lib` (1 bounds test).
- PASS: `node --test genie3d-app/tests/genie-link.test.mjs genie3d-app/tests/direct-companion.test.mjs genie3d-app/tests/peer-connectivity.test.mjs genie3d-app/tests/cookie-cutter.test.mjs genie3d-app/tests/model-appearance.test.mjs genie3d-app/tests/companion-light.test.mjs` (48/48).
- PASS: `node scripts/diagnostics/popup_layout_verify.mjs output/verification/popup-layout-20261117/browser-final-verified` (12 actual-component/browser checks, zero JS errors). Browser fallback escapes transformed/overflow-hidden workflow; narrow320x300 menu; keyboard/back/focus; native-hook callback/stale-session guard; pairing natural size/two devices; short360px body scroll/close; drag/Escape/unmount. One repeat exposed a diagnostic assertion racing a requestAnimationFrame focus restore; corrected the test to wait for focus, not to weaken its condition.
- PASS: `node scripts/diagnostics/popup_native_verify.mjs output/verification/popup-layout-20261117/native-final-refs` (9 real Tauri/WebView2 checks, zero JS errors). Actual native pairing440x736 extends beyond640x360 parent; model248x230 extends above640x180 parent; IPC, moved-position retention, single View page, reopen/Escape and actual OS focus loss verified. Native harness compiles the same desktop_surface.rs with a no-op shutdown stub and mounts only synthetic UI, never App/backend/pairing runtime. Physical mixed-DPI/multi-monitor dragging and real phone/network acceptance not rerun; negative monitor origins tested in bounds unit.
- Focused oxlint exits0, warnings remain for pre-existing state synchronization/mixed exports plus the newly exported pairing hook; no new ref-during-render warnings remain.
- `python scripts/agent_context.py check` exits1 for broad existing/current source fingerprint drift and stale generated index. Saved output in evidence context-check.txt; AGENTS stays3997chars, no new missing-link/size errors. No broad baseline refresh.
- PASS: `cargo build --manifest-path genie3d-app/src-tauri/Cargo.toml --release --bin app` (full optimized build, then up-to-date0.69s confirmation after frontend build). Updated `genie3d-app/src-tauri/target/release/app.exe` prepared; existing debug app26352 was not stopped/restarted. No real phone or model inference run.
- Inspected final native Model and pairing/short-body PNGs. Focus, text, close control, last remembered device and single View page visible as intended.

## Completion / recovery

- Scoped pairing/model repair complete; broader popup audit findings remain listed above and are not a claim that every app dialog has been migrated.
- Source, task, contract and changelog are preserved in the isolated-index Guardian checkpoint at `refs/autosave/popup-layout-20261117`; receipt in `output/verification/popup-layout-20261117/checkpoint.json`. The snapshot contains current full scoped file versions, including their pre-existing shared edits; shared HEAD/index unchanged.
- Next: use the updated release in a normal app relaunch when the user is ready; running debug session was deliberately retained. Broader menu/modal conversion can follow the recorded native boundary contract. No task-owned diagnostic process remains.

