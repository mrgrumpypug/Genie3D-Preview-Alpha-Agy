# Companion PWA transfer controls

- Owner: Codex /root; status: implemented and deployed; phone interaction retest pending.
- Goal: per-file pause/resume and cancel, progress ring, Cancel all for unfinished transfers. User phone now shows Connected Direct P2P and completed uploads over4G; prior connection incident has successful user evidence.
- Scope: PWA queue/controller/UI, shared upload cancellation through direct/RTC/existing peer fallback, receiver cancel-buffer command, focused tests and existing compiled Pages publication. Preserve crypto/receipts/approved peers, desktop reconstruction and unrelated edits.
- Baseline: Companion d51a174 clean. Root contains extensive pre-existing phone/desktop/backend edits; re-read and make only narrow cancellation changes. Public Pages80000fd contains connection diagnostics2.
- Acceptance: pause stops scheduling chunks at a chunk boundary; resume continues or safely restarts expired receiver state; cancel aborts active request/retries and frees matching receiver buffer where acknowledged; Cancel all stops queued/paused/active work without removing completed photos; final desktop intake cannot be silently undone. Queue works from both Home and Transfers. No changes to P2P architecture.
- Communication: GitHub serves static PWA frontend; computer receives files and runs jobs. Current selected candidate can be direct P2P, while public discovery/STUN and encrypted relay fallback still exist. Never claim zero intermediaries or that an old route label certifies each current request.
- Tests: meaningful shared protocol abort/buffer cleanup/paused resume and actual browser queue controls; PWA type/build; regression15 checks. Physical phone gesture/transfer retest remains user verification.
- Next action: implement cancellation signal propagation, receiver cancel_transfer, PWA controller and accessible compact controls; test and publish exact source/artifact identity.

## Implementation checkpoint

- Added PWA TransferControl lifetime, per-file pause/resume/cancel with progress ring and44px accessible controls on Home/Transfers, Cancel all excluding completed/committing files. Kept progress nodes stable to preserve focus/touch; initial browser test caught repeated row animations swallowing clicks, fixed keyed row updates.
- Shared upload now propagates abort through RTC pending waits, pinned HTTPS and encrypted relay retry rooms; paused chunk scheduling resumes in place, >150s idle restarts only uncommitted transfer bytes before receiver expiry. Finish/intake cannot be retracted; verifying rows expose no cancel control. Receiver cancel_transfer deletes only exact matching current device transfer.
-4 meaningful protocol/control checks PASS (paused cancellation/memory release, expired resume exact-byte single commit, stale cancel isolation, in-flight request abort/socket cleanup);13 existing protocol checks and2 PWA regression checks PASS. Production TypeScript/Vite build PASS.
- Real public discovery + WebRTC browser test at393x852 in separate contexts: pause stops chunks, resume resumes, per-file cancel + Cancel all produces no canceled image intake PASS. Last additional completed-receipt preservation case running. Synthetic test only; no user photos, generated jobs, system VPN/network settings or user app restarts. Existing dev Vite may apply source hot updates.
- Companion source checkpoint1ba7b0078ac37cf96ac8d8d4971d2e4e0ac237fb pushed. Compiled source index-CavsjTFA.js / index-C3718asn.css prepared; Pages publication follows final browser check. Native UI unchanged; no native functionality claim from builds.

## Delivery / final evidence

- Additional real-browser case PASS: cancel-all preserved a completed synthetic photo and its stored receipt while canceling subsequent pending/active images. Final screenshot inspected at output/verification/companion-transfer-controls-20261025.png.
- Pages5266d206deea31ba716b5ee58d4c3c66785848a2 published. Exact live index-CavsjTFA.js SHA256 matches production build/source1ba7b0078ac37cf96ac8d8d4971d2e4e0ac237fb; controls and protocol cancellation present. Existing assets/pairing retained. PWA40166086740 and integration40166086700 SUCCESS; native iOS40166086796 SUCCESS but no native UI control claim, Android build still running at initial check.
-19 focused checks total PASS across shared/regression/control runs. Real browser test with actual WebRTC/discovery PASS. Context check exit1 for pre-existing/shared source/index drift; no global refresh or model/API restart.
- Root receiver cancel handler is a6-line independent source change. New root protocol tests and browser diagnostic remain explicit task files; existing root shared client is dirty with earlier agents' changes and was not broadly staged. Its exact mirror is saved/pushed in private Companion1ba7b00.
- Customer notes: reload existing PWA, saved pairing stays. Pause is at chunk boundary; long pause restarts uncommitted bytes if receiver lease is old. Already committed/importing files cannot be canceled or deleted from desktop through these controls. Active sequential pause holds the queue until resume/cancel; other queued files can be individually paused.
