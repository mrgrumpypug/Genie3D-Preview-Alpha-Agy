# Model / Instructions / View native host integration

- Status: active
- Updated: 2026-11-20
- Owner: Codex (this chat)
- User authorization: after reviewing the clipped compositor prototype, user approved implementation in the app. Earlier unchanged-design, centralized-state, three-panel scope and production verification requirements remain applicable.
- Scope: extract current menu presentation; selective contained/native cascade coordinator; owned Windows host using clipped composition backdrop; narrow session/snapshot/action/readiness protocol; focused tests, actual app checks, governance and handoff. Pairing, Developer Tools behavior, docks, tooltips, other menus, Python APIs/project format and generation/model lifecycles excluded.
- Starting baseline: main95886d34963308a02ea9a70dd15aa0dedfef06c7, extensively dirty shared tree. Full affected versions and SHA256/status preserved independently in output/verification/native-menu-integration-20261120/baseline. No user Genie native app or cargo dev watcher observed; do not run force-cleanup launchers.
- Candidate evidence: output/verification/native-menu-corner-20261120/ proves clipped native backdrop on white/black/stripes, trusted keyboard selection once/Escape/reopen in isolated fixture. User accepts proceeding; complete cascade and lifecycle still need verification.
- Expected files: ModelPicker.tsx, ModelInstructionsMenu.tsx, ModelSubmenuSurface.tsx, main.tsx; new shared panels/protocol/coordinator; new Rust host/material modules, lib.rs/Cargo dependencies; focused tests and scoped docs. Keep legacy desktop_popup/tooltip behavior separate.

## Decisions / checkpoints

- Preserve ModelPickerProps and business callbacks, filtering/preflight/installer ownership in main. Popup roots render snapshots and emit scoped actions only. Reject stale sessions and duplicate action IDs.
- Default containment; native only when desired placement crosses owner frame; native descendants follow native parent. Use actual client origin, monitor work area and target DPI. No always-on-top or broad capability changes.
- Native creation asynchronous, renderer paint readiness before showing. Reuse panels during an open session, destroy when cascade closes. Hover does not activate; keyboard opens/restores focus. One logical hover/keyboard/dismissal chain.
- Next: fresh frontend/backend baselines, presentation extraction, host/protocol implementation and checkpoint.

## Validation

Pending fresh checks. Historical275/282 frontend and10 backend passes are not current results. Record unrun hardware/live-device checks explicitly.

## Recovery / next action

Independent baseline plus Git Guardian checkpoints; no destructive restore/reset or overwrite of shared files. Review task-only delta for scoped recovery if user requests reversal. Never revive rejected November17 design or add arbitrary host-RAM thresholds.

## 20 November — initial integration milestone

Shared current Model/Instructions/View presentation extracted; ModelPicker public props/filtering/preflight/installer ownership preserved. New coordinator holds one logical session and contained portals; passive native surface accepts snapshots/actions only. Rust adds owned per-session three-panel windows, readiness/paint handshake, source/session/action validation, physical client-origin/monitor-work-area placement and clipped composition backdrop. Legacy tooltip path unchanged; old instructions/view warmups removed. Cancellation, focus restoration and actual desktop qualification remain under active verification.

Fresh baseline: frontend275/282 (seven existing failures: two batch, four nativeFBX, one viewport source assertion); backend model downloads/installation10/10. Frontend initial build PASS; Rust check PASS; three focused geometry tests PASS. Initial Guardian preservation280b52ada056fd9cd3e9ed5abf93208b39186485. Component/UI/native-cycle tests pending; do not call integration complete.

## Desktop qualification in progress

Actual rebuilt Genie owner and independently captured native Model/Instructions/View HWNDs cross physical edges. Early desktop captures found and corrected: native transparency selector erased gradient (surface moved inside transparent wrapper); StrictMode hide/present race (dismissal centralized); invisible AnimatePresence exits retaining native host (explicit session end plus160ms removal); transient foreground identity during rapid replacement (stable foreign-root120ms detection; zero is not another app). Ended sessions do not fall back/reopen. Main page navigation hook closes sessions, and popup roots lazy-separate App import. Native material explicitly closes target and compositor on UI thread. Superseded readiness errors retained in evidence as cancellation, not successful material failures.

First cycle run stopped after73 confirmed native open/dispose cycles at a readiness/deactivation failure. Preserved cycles-pre-fix.json; this is NOT a100cycle pass. Full rerun pending on rebuilt activation/material cleanup. Component keyboard verifier now waits until the actual View option owns focus before sending Escape; earlier immediate key sequencing could race readiness.

Checks so far: actual-component10 checks PASS/no JS errors; frontend284tests277pass with same7 baseline failures; Rust library34pass1ignored; frontend lint/build PASS (warnings retained); backend10pass. Context checker inherited drift/source index remains separate. Owned native outside-frame pointer input is helper-rejected (Chrome Legacy Window versus owner root), not a passing click. Candidate prior user/probe evidence does not certify the production input path.

## Ordered lifecycle correction

Instrumented failure logs distinguish native foreground dismissal from originating-renderer end. The75-cycle run exposed StrictMode begin requests arriving in reverse order (newer owner ready, then older begin disposed it). Serialized owner starts and skip disposed listener continuations. Per-panel client presentation sequence rejects delayed RPC/worker requests. Focus restoration now scopes to current session to avoid fading old portals. Rust delayed-sequence test and frontend async startup/failure queue test pass. Component11checks including100contained cycles/listener equality pass after focus fix. Prior73/40/75 runs remain failures, not100passes. Next: fresh100native cycles, production cascade/input capture, remaining checks and governance.

## Native keyboard defect found by user

User confirms actual outside-frame Front click applies, closes the chain and remains selected on reopen. The next user keyboard test failed (Right did nothing). Installed Tauri source distinguishes WebviewWindow::set_focus (native window only) from Webview::set_focus (WebView2 controller). Added both on keyboard opening, parent restoration and owner return, retaining no-activation hover and restoring material clip. Also dispose late snapshot listeners when StrictMode effect has already ended. Rebuild/physical keyboard rerun pending; do not report keyboard qualification PASS yet.

The ordered lifecycle run completed100actual native Model open/dispose observations. Evidence cycles-ordered-100.json. Process664->874handles (870settled),36,261,888->39,956,480private bytes (39,931,904settled), threads42->40. This is not a leak-free claim; resource growth needs attribution. Actual-component11checks including100contained cycles retain identical global listener inventory. Frontend285tests278pass/same7baseline failures; Rust35pass1ignored; backend10pass. Same-size comparison images inspected;220/216px nested widths,16px radius,44px rows/14px text and glass tokens retained. Physical mixed-DPI/live generation/phone checks remain unrun.

## Code-first snapshot isolation diagnosis

Latest user direction: inspect code first, avoid excessive Computer Use, and provide a stable review without changing the build during user testing. No Computer Use, app launch/restart, production source edit or live build change in this diagnostic turn.

Confirmed against installed Tauri2.11.5 source: Emitter::emit broadcasts to all webviews, including when called on a WebviewWindow. model_menu.rs uses popup.emit for snapshot updates, while each ModelSubmenuSurface accepts every snapshot with no host/session/revision guard. Actual-component isolated reproduction proves View payload replaces Instructions, matching the user's screenshot. This also replaces the keyboard handlers/content in a host that Rust still validates as Instructions, so actions can be rejected by the source-panel validator. Do not attribute all remaining focus faults to this without further checks.

Prepared candidate only under output/verification/native-menu-integration-20261120/snapshot-isolation: Rust emit_to(label), receiver host/session/panel identity and monotonic revision validation. snapshot-isolation-repro.mjs reproduces the old bug and passes five candidate checks, including foreign panel/session rejection, stale revision rejection and correct Instructions keyboard action after foreign updates. This is isolated browser/bridge evidence, not native interaction certification. candidate.patch and source SHA256 manifest make the exact delta reviewable; neither candidate file is applied to active sources.

Governance requirement for next review: promote this actual-component cross-window regression into maintained tests when applying the fix; test all three panels concurrently and asynchronous update ordering; record build/source hashes and PID; freeze code/build for the entire review; distinguish native keyboard/pointer qualification from contained/mock tests. The user's roughly15percent keyboard success report supersedes earlier success impressions. Status remains active, current live build remains known unreliable. Next: apply this small reviewed candidate in one controlled build, then stable review only after native cascade/focus checks, per user direction on fix/keep.

## Apply broadcast repair after repeated screenshot regression

User's new screenshot shows the unchanged running app still displaying View in Instructions. Proceeding with the tested narrow repair now, rather than leaving it staged. Rechecked branch/processes/source hashes: sources match candidate baseline; current app33024 is under a Tauri dev watcher, and source edits can trigger one rebuild. Preserved exact pre-fix files independently in broadcast-fix-baseline. Changes limited to targeted Rust snapshot emission, popup identity/revision acceptance, maintained actual-component regression and related records. No Computer Use or user review until checks finish; freeze sources/build afterward. Do not claim existing native keyboard or resource limitations resolved without evidence.

## Broadcast repair applied — frozen review

Applied targeted Rust emit_to(label) and receiver label/session/panel/revision validation. Added maintained scripts/diagnostics/model_menu_snapshot_verify.mjs: six checks PASS, zero JS errors, with three simultaneous actual popup roots; covers foreign panel/session broadcasts and paint acknowledgments, duplicate/older revisions, keyboard routing after foreign updates, delayed bootstrap and StrictMode listener disposal. Frontend lint/build and cargo check PASS (existing warnings retained). Tauri dev watcher rebuilt/restarted app automatically after the Rust change; verified current frontend serves the receiver guard. frozen-review.json records the one current process, binary/source SHA256 and verification limits. No Computer Use this turn.

This supersedes the prior staged-only status: the fix is now in active source and the running rebuilt app. Architecture/changelog now require targeted snapshots, receiver identity/order checks, the maintained cross-window regression, and a frozen identified review build. No further source edits/rebuilds while the user reviews. Native keyboard reliability after this repair, broader desktop/hardware scenarios and earlier handle/private growth remain unqualified; overall task stays active. Await user review/fix-or-keep direction, without asking them to test during ongoing changes.
