# 2026-10-17-pwa-persistent-pairing — Remember phone pairing

- Status: complete
- Owner: Codex /root (PWA session)
- Goal: remember pairing across Wi-Fi absence and desktop restarts; retry on phone foreground/online; explicit reset revokes pairing.
- Scope: Link Rust service, embedded phone assets, GenieLinkPanel, focused tests and documentation. No cloud relay or general API LAN exposure.
- Baseline: codex/independent-recovery-20261017; concurrent media library and two-mode-release edits excluded.
- Files: genie_link.rs, link-web/app.js/index.html/sw.js, GenieLinkPanel.tsx, lib.rs command registration, Link tests, architecture/operations/changelog.
- Decision: retain bearer credential and stable port in private desktop app data; phone localStorage already persists credential. Browser cannot discover an arbitrary changed PC IP; same address remains required.
- Validation: see completed evidence below. Overview packet attempted but exceeds existing 24k budget; directly read relevant maintained sources instead.
- Next: implement persistence, authenticated heartbeat and reconnect; run native/client behavior tests and builds. No app restart authorized or needed for source work.

## Checkpoints and validation
- Implemented retained bearer/port, no TTL, reconnect heartbeat, desktop resume retry, explicit Forget/reset revocation including in-flight upload admission, listener-close acknowledgement before reset/rebind. Home intake remount reannounces bounded pending images.
- PASS: `cargo test genie_link --lib -j 1` —3 tests, including persistence/reload/validation/removal.
- PASS: `node --test --test-isolation=none genie3d-app/tests/genie-link.test.mjs` —6 tests. VM runs actual mobile client, verifies network loss keeps credential, foreground reconnect and401 revocation state. Initial default test runner spawn denied; approved retry passed.
- PASS: frontend production build; existing dependency/chunk warnings only. Final follow-up build result recorded in shared update.
- PASS: `git diff --check`.
- FAIL: `python scripts/agent_context.py check` —15 concurrent source drifts outside owned PWA paths. Architecture/operations reviewed; selectively updated only own3 fingerprints without certifying other tasks. No link/index/budget failures reported.
- Corrected initial inserted punctuation encoding before passing Rust compilation.

## Handoff / completion
- Status: complete (source implementation and automated checks).
- Physical phone acceptance, release executable replacement/restart not run. Current desktop process continues running its previous build. No source-only claim is a live phone acceptance claim.
- Limitation: fixed browser origin requires stable computer IP. If DHCP changes it, scan the desktop current address; retained token/port remain. Full background discovery/offline loading cannot be guaranteed on plain LAN HTTP.
- Next: integrate into next coordinated desktop release, then exercise phone away/return, desktop restart and explicit Forget on physical Wi-Fi. Concurrent release/media tasks retain their files. Logical Guardian commit requested at completion.
