# Realistic native popup fixture and rounded material

- Status: compositor corner candidate verified in isolated preview; user review and production gate pending
- Updated: 2026-11-20
- Owner: Codex (this chat)
- User request: make the isolated test look realistic and fix the rectangular material behind its rounded corners; reopen for interactive inspection.
- Scope: scripts/diagnostics/native_menu_probe.py and .rs, evidence and scoped documentation. Reuse current menu component/CSS; no production frontend/backend changes or integration approval implied.
- Acceptance: realistic synthetic Genie3D workspace; native popup crosses owner frame; 16px corner shape removes rectangular backing without removing blur; actual screenshot and trusted selection/Escape/reopen evidence where supported. Report unresolved material differences honestly.
- Baseline: main, shared dirty tree. Independent full-file preservation and hashes in output/verification/native-menu-realistic-20261120/baseline. Existing diagnostic PID564 received quit before rebuilding; no user app found. Prior production appearance/complete-cascade gate remains open.

## Checkpoints

- Read mandatory/workflow/current state/index/shared updates and scoped sources. Existing HRGN experiment applied only to stock Acrylic; compare region clipping with legacy accent and DWM policy before selecting an approach.
- Next: add realistic fixture with user-accessible reopen/compare controls, test native clipping at actual CSS radius, build outside watched source, capture through Computer Use.

## Validation

- Standalone Rust build and Python compile PASS. Native owned popup216x260, owner x160..1060 and popup x1014..1230:170px outside frame, scale1. Existing component reports five44px rows,16px radius and unchanged gradient/blur tokens.
- Computer Use matched before/after PNGs under output/verification/native-menu-realistic-20261120/: before-0.png shows rectangular accent backing, after-0.png shows rounded native outline. Native region clipping is applied to legacy accent Acrylic; earlier region experiment applied only to stock Acrylic. Interior sample1035,350 is identical RGB25,34,51 before/after; corner samples change toward uncovered background. Small compositor/edge differences remain; no exact pixel-parity or shadow-parity claim.
- Programmatic fixture bridge checks PASS: two repeated dismiss/reopen cycles consume distinct requests, hide native host and reuse the same window; no selection event created. The request token fixes repeated Reopen button clicks being ignored. This is not trusted-input evidence.
- Fresh owned Computer Use Raise(index58) failed twice with `element 58 has no cached secondary actions`; no input bypass or new trusted-selection pass claimed. Earlier November18 trusted-input evidence remains separate. User can inspect manually.
- Context checker exits1 with inherited broad source drift/stale index. No baseline refresh. No production code changes; frontend/backend regressions not rerun for this isolated fixture change.
- Diagnostic24932 is intentionally left running for user review, Python runner11832, auto-exit15minutes after start. Use its Reopen menu / Compare contained / Native popup controls. Source remains outside application watcher; no user Genie app was running or restarted.

## Recovery / next action

Independent preserved versions precede edits. Use Git Guardian for scoped checkpoint, never overwrite shared files from a snapshot. Quit only task-owned fixtures. Keep source outside src-tauri watch tree.

- Final source files: native_menu_probe.py/.rs plus sibling native_menu_scene.html; keep them together. Background and Model panel are synthetic surroundings, actual Instructions/View component and globalCSS remain shared with production. No model/backend startup.
- Declaration commit76f56fe2ad7db4b48f8e5ea4994e0011e8007068 created through Guardian; alias ending `-declaration` was falsely matched by Guardian's deletion regex(`-d`) and refused. No confirmation supplied. Emergency snapshot5631d30e3b1b6375f69486e13b42e0e636d80e0d and independent files retained. Final checkpoint uses ordinary new-ref name without that false match; receipt records actual outcome.
- Next: user inspects realistic appearance/corner fix and native pointer behavior. Production integration still requires the earlier unchanged-design and lifecycle gates; this task does not enable it.

## User correction: test directly over the desktop

- User correctly objected that the larger background window obscures the physical boundary being tested. Their screenshot also reveals a native non-client caption appearing on the popup after interaction; earlier captures did not establish activation stability. Earlier isolated completion does not mean this defect passed.
- Preserve all affected versions under output/verification/native-menu-desktop-20261120/baseline before edits. Quit only owned diagnostic24932. Keep user trusted selection receipts separately.
- Change the fixture to two windows only: top-level owner workspace and its owned popup, extending over the real desktop. Remove backdrop completely. Investigate popup frame flags after activation and recheck rounded clipping. Production remains untouched.

### Desktop follow-up results

- Removed background window and route entirely. Main window now loads owner.html directly, has a standard movable/resizable native titlebar, and owns exactly one popup. No containing backdrop. Popup repositions from actual owner client origin/scale when reopened; owner move/resize/scale changes hide it.
- User's earlier screenshot exposed a real caption defect. First attempt stripping WS_CAPTION/related styles passed activation but failed deactivation (classic title overlay returned). Retained frame-first-attempt.rs and earlier activated capture as history. Final host installs a popup-only non-client paint subclass on its owning UI thread, waits for setup readiness, skips classic NC paint/activation paint and removes subclass on destroy. No system-wide hook or other-app modification.
- Final standalone Rust build PASS; Python compile PASS. Computer Use activated popup and clicked owner titlebar: inactive-fixed PNGs confirm no popup caption after focus return. Native16px clip retained.
- Actual Computer Use titlebar drag moved owner outer origin to67,210 and dismissed native host (single screenshot returned). Real Reopen menu button click reopened existing native HWND at922,441. Owner outer size902x632; popup216x260, so popup right1138 exceeds actual owner right969 by169px. No outer test window exists.
- Final trusted keyboard Tab/Tab/Enter selects Front3/4 once: source popup, count1, trusted Enter/detail0; owner display syncs. Trusted Escape hides native host and returns focus (visible=false). Real header-button click reopens with Front3/4/count1 retained and rounded frameless appearance, ready PNGs. Final diagnostic26536/runner27940 intentionally open, auto-exits15minutes after start.
- Computer Use outside-owner pointer attempt on earlier desktop revision still refused different Chrome Legacy Window target. No current agent-pointer pass claimed. Prior user's four trusted pointer receipts from old owned fixture preserved in prior-user-selections.json; latest click148,225 was outside that owner. Do not relabel these as final-host tests.
- Context checker exit1: inherited source drift/stale index; no refresh. No production source/backend changes or broad regression reruns. Full cascade/lifecycle/multi-monitor/100cycles and exact glass/shadow acceptance remain open.
- Next: user inspects popup directly over desktop, clicks options beyond actual frame, changes focus and moves/resizes owner. Use Reopen menu afterward. Final evidence/checkpoint receipt in output/verification/native-menu-desktop-20261120/. Earlier screenshot proof of corner clipping did not establish caption stability; use final desktop captures for this revision.

## Light-background corner correction

- User supplied a new screenshot showing a gray rectangle behind rounded corners on white. Prior dark-background captures were insufficient; withdraw complete corner-fix wording. Caption stability and input evidence remain separate.
- Preserve full affected versions under output/verification/native-menu-corner-20261120/baseline. Quit only owned diagnostic26536. Scope remains isolated sources/fixture evidence/docs, no production changes or reduced-blur/design substitution.
- Instrument actual native HRGN after frame changes and activation; compare DWM blur-region, HWND/child clipping and material composition as needed. Use an optional separate independent white/black contrast-card window behind actual owner/popup, never an enclosing test host. Require visible light-background proof before claiming success.

### Light-background outcome (supersedes earlier corner-fix claims)

- Reproduced user's gray rectangle on a separate white card. Runtime GetWindowRgn initially returned0 after frame/show setup, despite prior SetWindowRgn success. Applying the region on the UI thread after queued show/style updates and restoring it on focus keeps complex region3 with all four corner points excluded. This ordering repair alone did not remove Acrylic's gray backdrop outside the CSS curve. DWM_BLURBEHIND round-region comparison also failed; retained as historical evidence, not a pass.
- Added diagnostic-only native_menu_material.rs. A Windows.UI.Composition host-backdrop brush is drawn in a SpriteVisual with a rounded16px geometric clip. Clear both stock and legacy Acrylic first, so the independently composed backdrop is itself clipped. Keep React/CSS menu unchanged. This is Windows composition interop, not a WinUI app migration or another backend/application.
- UI-thread composition target/dispatcher setup is awaited. Target.Close and host-backdrop cleanup run on that thread when switching material or closing the fixture. Reopen reuses host and material. Default preview and Native popup button now use composition-rounded; historical Acrylic stages remain explicit diagnostic comparisons.
- Actual Computer Use captures: composition-white-0.png, composition-black-0.png, composition-stripes-0.png show rounded backdrop on white/black and real blur hiding10px stripes inside the panel. white-ready-0.png is final revision after lifecycle checks. Far right corner background samples change from old gray to near-white/near-black; capture antialiasing/compression remains, no invented pixel tolerance or exact-glass parity claim.
- Final build PASS (initial extra Windows bindings rebuild2m42s; later incremental build PASS), Python compile PASS. Actual UI Compare contained → Native popup disposes/recreates material on same HWND successfully. Trusted keyboard Front3/4 once, owner sync, trusted Escape hide and actual Reopen button retain selection/count1. Six scoped receipt assertions PASS in verified-results.json. Final native log has no creation/cleanup errors; actual region3 remains after focus.
- Final review diagnostic32304, runner30644, starts12:06 and auto-exits15minutes later. Independent contrast card is an optional --contrast window behind the real owner/popup; not a parent/enclosing test window. Its White/Black/Stripes controls allow manual inspection. Production frontend/backend untouched; exact material/shadow parity, final revision owned pointer, full cascade/lifecycle/mixed DPI/100cycles remain unqualified. Context checker exit1 remains inherited drift/stale index; no refresh.
- Reproduce with python scripts/diagnostics/native_menu_probe.py --output FRESH_DIRECTORY --contrast. Keep all four sibling diagnostic files together, including the new material module. Evidence/baseline and checkpoints under output/verification/native-menu-corner-20261120/. Do not recover by overwriting shared working files; use preserved versions/delta for a scoped reviewed reversal if requested.
