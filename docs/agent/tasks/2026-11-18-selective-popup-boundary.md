# Selective popup boundary audit

Owner: Codex. Baseline: main 95886d3 with existing working changes. Status: pending visual policy decision.

Objective: restore physical frame crossing for Model / Instructions / View with existing styling and menu hierarchy. Pairing, Developer Tools, other menus and document docks retain current behavior. Reviewed November 18 handoff and its nine visual references. Acceptance requires real Windows edge crossing, interaction, lifecycle, DPI and visual comparison.

October 26 submenu-backdrop task explicitly moved Instructions/View into the main document for composer-border frosting. ModelInstructionsMenu.position flips and clamps against innerWidth/innerHeight and mounts both panels in document.body. The November 17 redesign was rejected and reverted. No last-good commit established. Tauri crate 2.11.5. The existing native renderer uses smaller rows, different controls and an always-on-top host.

| Candidate | Finding |
| --- | --- |
| Body portal | Correct glass and row appearance, clipped at frame |
| OS menu | Can cross frame, changes custom styling |
| Owned WebView at edge | Can reuse current row markup and tokens, but CSS backdrop-filter cannot sample the owner document |

Next: resolve the glass exception for overhanging View only, or investigate compositor-backed parity. Keep contained fallback. No application edits to roll back. Real Windows acceptance pending.Frontend baseline: node --test --test-isolation=none tests/*.test.mjs from genie3d-app: 274 passed, 8 failed; default process isolation was denied by this environment. Model-download backend suite: 2 passed, 4 errors, including Windows temporary directory access denied. Context check: existing source drift and stale generated index. Native acceptance and full backend suite not run.

Codex, Nov 18: user authorized an isolated Windows compositor test. Scope: owned test windows, current View menu markup and glass CSS, synthetic scene, Acrylic on/off, screen-space evidence. No production integration at this stage.

## Windows compositor probe result

Codex, 18 November. Windows build 26200. Tested the installed window-vibrancy 0.8.0 apply_acrylic call with a real owned top-level HWND. Owner x=160..560; popup x=452..668; 108 physical pixels on each side of the owner edge. GW_OWNER matched. DwmGetWindowAttribute(DWMWA_SYSTEMBACKDROP_TYPE) returned 0 before the call and 3 (TRANSIENTWINDOW) afterwards. The popup was destroyed on teardown. Evidence: output/verification/view-acrylic-20261118/win32.json. This lower-level check used synthetic windows, with no Genie3D backend.

The independent Tauri example and current React menu bundle built. The WebView2 fixture did not produce a rendered menu receipt: first setup timed out, later attempts reported that the underlying handle was unavailable. The process runs on an isolated desktop; composited pixel capture in that session also failed. No screenshot, visual parity, or interaction pass. Next: rerun the fixture on an interactive desktop and compare the same bright stripe under the actual menu with Acrylic disabled and enabled. Keep production behavior untouched until that result is available. Probe and executable retained in the verification directory and debug examples output respectively; no production edits. Context checker still reports existing drift and stale index.

Desktop follow-up: no matching Application log event in the inspected time window. Run-View-Menu-Test.cmd in output/verification/view-acrylic-20261118 starts the synthetic fixture on the invoking desktop and saves distinct per-run logs and stage receipts. Verified launcher backend detects missing receipts on the isolated desktop and records the handle error. Interactive visual comparison pending.
