# Native frame escape for Model / Instructions / View

- Status: functional-viability follow-up complete; production appearance/owned-pointer gate remains unresolved
- Updated: 2026-11-18
- Owner: Codex (this chat)
- Goal: implement the user-approved complete cascade plan, preserving appearance, current callbacks and centralized state. Require real native crossing, matching glass and pointer/keyboard selection before production integration.
- Scope: isolated probe and, only after its gate passes, ModelPicker / ModelInstructionsMenu presentation, display-only native host, Rust placement/lifecycle, focused tests and docs. Pairing, Developer Tools, docks, tooltips, backend APIs and generation/model lifecycles excluded.
- Potentially shared files: ModelPicker.tsx, ModelInstructionsMenu.tsx, ModelSubmenuSurface.tsx, main.tsx, globals.css, src-tauri/src/desktop_popup.rs and lib.rs; shared documentation is append-only/scoped. Re-read before edits.
- Baseline: main at 95886d34963308a02ea9a70dd15aa0dedfef06c7, extensively dirty before this task. Running user debug app PID 17256. Do not stop/restart it. Source containment is verified; November 17 redesign remains rejected.
- Evidence directory: output/verification/native-menu-cascade-20261118/. Preserve affected full file versions and hashes independently before edits. Git mutations through Git Guardian, private index only.

## Decisions

- User selected entire Model → Instructions → View cascade, superseding the outer handoff's View-only recommendation.
- Contained default and fallback; native suffix only when panels require frame escape. No global always-on-top or capability expansion.
- Existing Win32 Acrylic activation is not visual acceptance. Probe must capture contained CSS, clear native, Acrylic native, and actual input outside the owner.
- Current session reports Default desktop/input access and transparency enabled; this is not a capture or input pass.
- Native creation awaits owner and renderer readiness. Log HWND lookup, owner assignment and build independently; do not assume the previous error was caused by isolation.
- No arbitrary host-RAM floors or unrelated cleanup.

## Checkpoints

- Read mandatory safety, RAM policy, current state/index, shared handoffs/updates, prior selective audit and rejected-design rollback, installed source and original ZIP documents/images during planning. Overview packet exceeded the configured limit; used selective direct reads.
- Rechecked branch/status and active app before implementation. Historical test results are not current acceptance.
- Preserved 16 affected full file versions under evidence/baseline with SHA-256 manifest and initial status. Extracted the complete handoff/probe. Original probe now runs on the interactive desktop and returns both stages; prior HWND error did not recur.
- Added isolated `native_menu_probe.rs` example and `scripts/diagnostics/native_menu_probe.py`. No app_lib/backend initialization. Explicit document readiness and separate HWND/owner/build logs succeed. Shared source component is rendered in contained and native hosts against synthetic stripes, not user content.
- Scoped Git Guardian checkpoint `refs/autosave/native-menu-cascade-20261118-probe` (`c71a7b18901fdb0d1d1425b603aaaa9f675a6961`) preserves task and probe. Receipt confirms shared HEAD/index unchanged. Initial Python-to-PowerShell checkpoint invocation failed; direct Guardian array invocation succeeded; no destructive commands.
- Proof A/B: owner client x=160..800; native View x=688..904, width216, measured height260, scale1. Thus112px overlap and104px physical overhang. All five rows44px; same gradient/filter/border/font. Stock DWM transient material visibly changes tone/corners versus contained CSS. Sizing corrected and rounded native region tested; mismatch persists. Evidence proof-b/contained-and-acrylic-rounded.png and stage reports. Testing older installed-library accent backend before final gate decision.
- Computer Use discovered and captured the actual owned windows. Real pointer click outside owner attempted once, then reactivated/refreshed and retried per skill. Both calls refused the WebView2 child as a different target (`Chrome Legacy Window` vs synthetic background HWND). No selection receipt, no input pass claimed. Production untouched.
- Legacy accent blur and Acrylic paths tested in proof-c. Blur is darker; legacy Acrylic is closer but still changes transparent corners. None meets unchanged appearance. See [feasibility report](../NATIVE_MENU_CASCADE_FEASIBILITY.md) for captures, pixel diagnostics, exact input limitation and WB applicability. This is not proof that all compositor approaches are impossible.
- Correction: adding/editing the first probe under src-tauri/examples triggered the existing development watcher, which automatically restarted debug app17256 (later observed50044). No explicit stop/restart command was issued; runtime state/connection preservation is not established. Moved the diagnostic source to scripts/diagnostics/native_menu_probe.rs and changed the runner to build an output-only Cargo project, avoiding further watched source edits. Earlier notes claiming the user's original process was untouched are superseded.

## Validation

- Frontend fresh baseline:282 tests,275 passed,7 failed. Existing failures:two batch intake, four native-FBX, one viewport source assertion. Saved frontend-baseline.txt.
- Focused backend baseline:10/10 tests PASS (`tests.test_model_downloads`, `tests.test_model_installation`).
- Frontend baseline lint completes with existing warnings; TypeScript/Vite build PASS. Rust isolated example build PASS.
- Pending: visual/input feasibility and the approved WB matrix. No production implementation pass claimed.
- `python scripts/agent_context.py check` exits1 for source drift/stale generated index; no broad refresh. Nine scoped production source/config hashes match their independent baseline. No feature/governance opt-in enabled; no reason to rebuild the unchanged production Rust executable.
- Final standalone diagnostic build/start/readiness/quit smoke PASS, exit0. Fixed missing icon and duplicate manifest during standalone build adaptation; embedded one Common Controls v6/PerMonitorV2 resource through tauri-build. Python compile PASS. Final smoke leaves app PID27808 unchanged; no diagnostic processes remain. Final lint exit0 (inherited warnings). Evidence standalone-smoke-final-result.json/final-processes.json. Production cascade implementation and full WB matrix are still not complete.
- Final scoped Git Guardian checkpoint: `refs/autosave/native-menu-cascade-20261118`; [receipt](../../../output/verification/native-menu-cascade-20261118/checkpoint.json). Shared HEAD/index unchanged. Full scoped versions preserve prior shared documentation edits; task-only-delta.patch isolates this task's additions. No further production work authorized past the unmet gate by this plan.

## Recovery / next action

Resume with a native compositor candidate that meets the unchanged glass/corner/shadow requirement, then real pointer and keyboard input through an appropriately targetable owned host. Only after that gate passes, implement shared renderers/state transport/native suffix and execute the full approved matrix. Do not resume rejected November17 code or substitute screenshot glass. Build the standalone runner outside src-tauri; verify process ownership before retrying. Diagnostic processes23156/30956 received quit. The running user app is not task-owned; do not stop/restart it.

## User follow-up — separate native windows and Computer Use

- User explicitly requested viability testing with Computer Use and delivery of screenshots, whether pass or fail. This authorizes further isolated functional testing; it does not waive the earlier production appearance requirements or authorize replacing other popups globally.
- Resume current standalone fixture outside the watched application tree. Try supported accessibility-targeted input after fresh discovery; prior coordinate target rejection is not evidence that the app cannot receive clicks.
- Preserve current diagnostic/task sources under output/verification/native-window-interaction-20261118/baseline. Starting user app PID27808; no task-owned diagnostic process exists.
- Scope: diagnostic sources, test evidence and task/handoff documentation. Production menu source stays unchanged. Record native interaction, source event trust/counts, keyboard selection, visible state, ownership/dismissal and limitations separately. Deliver Computer Use screenshots as local image artifacts.
- Owned mode: Computer Use Raise + Tab + Enter selected Front3/4; one trusted keyboard-generated click reached the owner (initial/selection.json). Accessibility-index click remained blocked by helper root-window validation; no owned pointer pass claimed.
- Initial Escape removed React content but left native host visible. Added diagnostic-only dismiss bridge and owner focus return. Added separate `--independent` comparison mode with a temporary diagnostic taskbar entry; it is not OS-owned and must not be counted as owned-window qualification.
- Independent comparison: actual Computer Use pointer at screen868,408 selected Side Profile beyond owner right800. Trusted click coordinates180,184/detail1; exactly one event. Tab+Enter selected Rear3/4, exactly one additional event with trusted Enter/detail0. Owner display synchronized. Computer Use PNGs03/04 saved.
- Escape now posts a trusted dismiss intent; Rust hides the host and returns owner focus (`visible=false`), PNG05 confirms no blank native rectangle. Reopen retains selection/event count, but the independent host initially reopened behind the owner; adding a non-activating ordinary-z-order raise and rechecking. No always-on-top change or application source change.
- Final host revision: ordinary z-order raise without activation fixes reopen ordering. Computer Use PNG07 shows native window again above owner, same HWND, Side Profile/count1 retained. New actual pointer click and Escape pass on this revision; JSON receipts verified.
- Final OS-owned run: Raise/Tab/Tab/Enter selects Front3/4 once with trusted Enter; both owner and popup update (PNG08). Escape now hides native host (PNG09, visible=false). Owned pointer qualification remains unverified; independent taskbar-visible comparison is explicitly separate.
- [Functional report/screenshots](../NATIVE_WINDOW_INTERACTION.md). Ten scoped observation assertions PASS; Rust build/Python compile PASS. No production frontend changes or full regression/multi-monitor/generation claims. All diagnostic runs exit0 and user app PID27808 stays unchanged; nine production hashes match baseline. Final checkpoint receipt is in output/verification/native-window-interaction-20261118/checkpoint.json.
