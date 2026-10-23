# 2026-10-23-companion-light — Reuse, adapt, verify, ship

- Status: active — audit and preservation
- Owner: Codex /root
- Updated: 2026-10-23, Europe/Prague
- Objective: deliver Companion 2.0 Light by adapting existing iOS/PWA, preserving encrypted pairing/transfer and WebRTC, adding real generation/status, and publishing Pages/native artifacts through existing GitHub workflows.
- Authority: user's October23 directive supersedes the earlier Render hosting plan. No mandatory paid Render polling, app regeneration, desktop UI redesign, reconstruction pipeline/model lifecycle changes, or deletion of prior work.
- Scope: existing Companion apps/{ios,pwa,android}, packages/pairing-client, GitHub workflows and bounded desktop phone transport/API adapters/tests. Root App integration only if needed; preserve all unrelated source/doc edits.
- Starting state: root main at0883229 with extensive unrelated uncommitted edits plus earlier phone work; nested Companion main at1d194c7 with earlier pairing and Antigravity WebRTC/PWA edits uncommitted. No staged changes observed in initial audit. Do not apply the previous task's precomputed App index patch against this new state.

## Audit evidence

- Existing SwiftUI source behind the IPA is intact: Home/Capture/Projects/Transfers/Settings TabView, dark #0B1020/#11182E cards, system text, blue/purple actions. Existing shared design tokens match those colors. Adapt PWA screen structure and tokens; retain camera, queue, local pairing fallback and native AR capture.
- Antigravity added RTCDataChannel code to both shared TypeScript client and desktop receiver. Existing signaling uses encrypted HTTPS messages to the configured Fly endpoint. STUN-only candidates do not prove cellular connectivity. Preserve and test; no TURN/direct-route claims without observed evidence.
- Desktop transport has optional generation callbacks, but runtime provider does not wire them. Fallback reports started:true and progress100 without a real job. This must become real generation/status or explicit unavailability before shipping.
- PWA heartbeat falls back to broker-reported connected after encrypted ping failure. Acceptance requires verified actual peer session, so this fallback must not claim authenticated connection.
- GitHub read-only audit: private mrgrumpypug/Genie3D-Companion, main, admin/push permissions, has_pages=false; Pages GET404; no repository variables returned. Existing successful iOS build workflow/artifacts derive from1d194c7. Existing PWA workflow uploads a build artifact but has no Pages deploy job. Android workflow calls missing gradlew in inspected directory.
- Overview packet attempted but exceeds existing24k ceiling (103708 characters); relevant source/docs inspected directly.

## Acceptance and validation plan

1. Preserve current uncommitted source before code edits; review narrowed ownership each milestone.
2. Pairing QR/code/SAS and encrypted peer confirmation, multiple exact-byte image transfers, timeout/retry/revoke, no fake job/connection progress.
3. Reuse WebRTC channel with encrypted commands, correct message bounds/backpressure, explicit observed route and truthful failure/fallback. Qualify same-machine/direct test separately from actual cellular testing.
4. Existing desktop generation API receives only validated transferred images and allowlisted settings; real job IDs/status returned. No new model pipeline or broad API LAN exposure.
5. PWA/iOS share existing screen structure, colors/icons/spacing and minimal controls. Native IPA/APK build and Pages deployment through reviewed GitHub workflow changes. Keep repo private; report Pages plan/signing blockers rather than changing visibility.
6. Focused regressions, production builds, native checks where available, GitHub build outcomes/artifact URLs, python scripts/agent_context.py check. Never mark physical/native inference checks as passed when unrun.

## Next action

Create independent local source archives, inspect remaining PWA/native queue and desktop generation routes, then implement the smallest integration gaps. Public GitHub publishing is authorized; do not publish credentials/images/private config, change repository visibility or provision paid hosting. Real phone/cellular acceptance may need the user's physical device and must remain explicit.


## October 23 implementation checkpoint — Codex

- Preserved pre-edit source archives (58 root and 32 Companion dirty/untracked files) in output/verification/companion-light-20261023; clean tracked source remains in Git. No recovery, deletion or app/model restart.
- Desktop: removed fake generation/status fallbacks; new bounded RemoteGeneration adapter submits selected per-phone verified files to existing loopback /generate or /reconstruct and consumes actual /status SSE. No pipeline/model lifecycle code changed. Both encrypted transports share authenticated reply/in-flight execution cache; revocation rechecked, channel commands serialized, missing callbacks reject.
- Shared client: 16KiB WebRTC chunks (negotiated size checked), larger legacy HTTPS chunks retained, connection retry cooldown, invalid reply cleanup, no automatic transport replay for uncertain generation command, truthful route. P256/HKDF/AES-GCM preserved and mirrored byte-identically.
- PWA: reused SwiftUI five-tab layout and shared tokens, existing camera/gallery/queue; no initial camera permission request; error/retry/new batch, real transfer receipts/job IDs/progress, authenticated ping required. Missing manifest icons reuse existing Genie desktop icon; public builds omit source maps. Removed dead Fly hostname default.
- iOS: existing SwiftUI Transfers gains PhotosPicker and real job progress; heartbeat verifies encrypted ping. Existing QR modal was a rectangle placeholder: added AVFoundation QR camera path in the same source. Existing AR scan retained. Android heartbeat now also uses encrypted ping; existing Android workflow uses Gradle8.5 instead of missing wrapper.
- Local evidence: desktop production build PASS (before final small patches; rerun pending), PWA production build PASS,12 focused encrypted pairing/service/photo/adaptor/replay regressions PASS. First pre-optimization HTTP test timed out with16KiB mailbox chunks; corrected by retaining384KiB HTTPS chunks, final pass17s.
- External blockers verified: Fly default hostname DNS failure; GitHub Pages creation HTTP422 explicitly says current plan does not support Pages for private repo. No visibility/account/paid-service changes. Pages deploy workflow prepared behind GENIE_PAGES_ENABLED after provisioning; static/native artifacts remain buildable. No repo service URL variable present. No physical cellular/phone/GPU acceptance claimed.
- Next: scoped Companion GitHub source checkpoint/builds; fix real native CI failures; browser checks and durable documentation/context validation. Physical cellular/NAT acceptance and public endpoint remain external blockers.
