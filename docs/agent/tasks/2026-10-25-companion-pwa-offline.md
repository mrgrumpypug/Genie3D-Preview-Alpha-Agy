# Companion PWA paired/offline on the same Wi-Fi

- Owner: Codex /root.
- Status: reopened after physical phone retest still showed paired/offline; initial transport admission fix deployed, further diagnosis active.
- Objective: fix the GitHub Pages Companion remaining paired/offline after desktop approval, preserving saved identity and encrypted verification. User confirms both devices use the same Wi-Fi.
- Baseline: root main726339f with extensive unrelated dirty work; nested Companion maina9d8c10 clean before changes. Existing live PWA includes a direct-only API wrapper rejecting peer://genie3d-v1 even though pairing now saves that protocol.
- Scope: PWA API transport admission and heartbeat state recovery, actual app-layer regression tests, compiled PWA publication through existing public artifact repository; concise documentation/task checkpoints. No networking architecture changes, native rebuilds, user app restarts, main pipeline changes or deletion of saved pairing.
- Owned files: Companion apps/pwa/src/services/api.ts, narrow stateMachine.ts fixes if proven necessary, dedicated tests/integration workflow; root task and append-only shared notes. Public compiled Pages artifacts only after tests.
- Acceptance: approved peer pairing reaches authenticated PWA heartbeat rather than being rejected locally; upload/start/status use the same supported transport; legacy arbitrary service endpoints remain blocked; failures still produce offline; reconnect works; live hashed asset contains the verified fix. Physical phone acceptance remains user testing.

## Initial evidence

- ApiService wrappers reject every connection except direct:https:// at lines5-10. Pairing UI and current native/shared client accept peer://genie3d-v1.
- Desktop PeerDesktop sets connected from remembered trust/approval before a verified live session; its green label does not independently prove phone reachability. Do not use that label as test evidence.
- StateMachine transitions to paired_offline when ApiService.verifyHeartbeat catches that local rejection. Same Wi-Fi cannot bypass this guard.
- Prior13 focused tests exercise shared protocol, not PWA ApiService; therefore they missed this regression.

## Next action

Add a regression exercising the real PWA service and connection state machine through the existing encrypted peer receiver, apply minimal transport admission fix, run PWA/type/protocol checks, then publish the compiled PWA and verify live content. Preserve existing pairing records.

## Fix and verification checkpoint

- Confirmed regression RED before fix: actual PWA StateMachine remained paired_offline when transport type was peer://genie3d-v1. Test intercepts only transport boundary, leaving real API/state logic.
- Fix admits exact peer protocol alongside existing direct HTTPS; unrecognized/legacy broker endpoints stay blocked. Existing saved pairings are untouched. Remote offline text no longer incorrectly attributes all failures to LAN reachability.
- Tests GREEN:2 new PWA regressions cover heartbeat, upload/generation/status delegation, offline/recovery, direct compatibility and legacy rejection.13 existing shared protocol/crypto/photo/job checks PASS. PWA TypeScript/Vite build PASS; output index-F3XqGn6W.js. Mock transport and synthetic shared receiver tests are not physical phone acceptance.
- Source checkpoint e6a9f72271730851054c453d58c6e89aa4005b43 pushed private Companion main. Public compiled Pages checkpoint1c6931bbb9429c144cc19e75797878f0a53bce7c pushed; deployment/live verification pending. Existing hashed assets preserved, no source maps published. Metadata now identifies exact source and acknowledges encrypted relay fallback; no zero-intermediary claim.
- No desktop/API/model/native app restart or user-device state changes. Desktop's optimistic connected label remains an existing separate issue; changing it requires deployment of desktop code, outside this PWA fix.

## Remaining action

Verify GitHub build/deployment and exact live JS hash, then ask user to reload existing PWA and test saved pairing. No need to forget/re-pair solely for this admission fix.

## Final verification

- GitHub PWA run40164611990 SUCCESS; integration run40164612031 SUCCESS at sourcee6a9f72. Pages build1c6931b reports built.
- Live site HTML selects index-F3XqGn6W.js. Exact SHA256 matches the locally tested production bundle; old direct-only rejection absent, supported-peer guard present. BUILD.json matches sourcee6a9f72271730851054c453d58c6e89aa4005b43.
- Context check exit1: pre-existing/shared source fingerprint and generated index drift. Overview packet105075 chars over24000 limit; no broad refresh or unrelated source edits.
- User action: reload/reopen GitHub Companion (saved pairing retained), tap Reconnect if needed. Physical Wi-Fi transfer remains the user's black-box test; no claim that an actual phone session was observed.

## Retest follow-up

- User phone still reports paired/offline. Do not claim root cause fully resolved by first fix.
- New real headless browser test through public discovery and actual WebRTC: synthetic desktop + real PWA ApiService heartbeat PASS, route direct_p2p. No private keys/user images used; fixture approval only. This is one-browser evidence, not phone acceptance.
- Current desktop is debug app using IPv6-loopback Vite on port1420. Current served PeerDesktop includes encrypted RPC fallback; this rules out the simple stale-source/no-fallback hypothesis for the served development source, but does not prove phone state or browser policy.
- PWA currently discards heartbeat exceptions and ignores offline reason in the UI. Next change: retain/display safe failure reason and public build identifier, preserve saved pairing, and exercise actual deployed PWA plus external desktop fixture through public relays. No blind re-pair/reset or architecture change.

## Real browser / diagnostics checkpoint

- Full built production PWA exercised in separate headless Edge browser contexts against a synthetic desktop using actual public discovery. QR/SAS approval, authenticated PWA heartbeat, reload with persisted pairing PASS with direct_p2p; repeat with RTCPeerConnection disabled PASS via existing encrypted fallback. No user trust/key/image changes. This does not reproduce iOS Brave failure.
- Running desktop served current PeerDesktop with RPC support from IPv6-loopback Vite; no app restart. Phone screenshot is iOS Brave; its policy/cache/saved-record status cannot be inspected remotely from this workspace.
- Source d51a174 adds optional heartbeat failure callback, propagates actual reason through state machine and renders it safely with textContent. Adds public build marker25Oct connectioncheck2 and Check connection again button under collapsed Connection details. Existing saved pairing kept. Two app-layer regressions and TypeScript/production build PASS.
- Published source d51a1744575c878f02232032342c76bf31e20599; Pages artifact index-B-w7GGmQ.js pushed, live check pending. Need phone's newly visible reason to identify remaining cause; do not claim fixed from desktop fixture alone.

- Diagnostics release verified live: Pages80000fdb1a789c92234d32305cc8eda7918b9887 serves index-B-w7GGmQ.js with exact tested SHA256 and connectioncheck2 marker. GitHub PWA40165255347 and integration40165255295 SUCCESS. Await phone error text after Check connection again; physical issue remains open.

- User screenshot now shows Connected Direct P2P over4G, two completed photo receipts and one upload in progress. Phone transfer success is user evidence for this route; original same-Wi-Fi path was not separately reconfirmed. Follow-up task2026-10-25-companion-transfer-controls handles new queue UX request.
