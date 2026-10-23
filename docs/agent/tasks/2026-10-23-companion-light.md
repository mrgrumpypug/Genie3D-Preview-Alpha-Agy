# 2026-10-23-companion-light — Reuse, adapt, verify, ship

Hosting activation below is superseded by [desktop peer mode](2026-10-23-companion-peer.md). The current default needs no configured Genie HTTP host. Physical device/network acceptance remains separate.

- Status: source/artifacts delivered; public pairing and physical acceptance blocked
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


## Final source/artifact checkpoint — Codex

- Root source checkpoint9b8b004 includes only phone-owned changes and the3-line App provider wrapper staged against current HEAD. Unrelated dirty App/UI/backend/docs changes remain uncommitted and preserved. Companion commits26d84fc/c7e1d2d/878a91b/88b6425/69aad0d/d318bc5 published on main; later README-only checkpoint does not change artifacts.
- CI repairs: Swift immutable captures fix concurrency compilation; Android SDK action requested removed `tools` package, replaced with explicit platform/build-tools; enabled existing AndroidX and raised Gradle build heap3GiB/workers2 after actual D8 OOM. Existing AR scan delegate retained until tab disappears after compiler warned it was immediately deallocated. No AR/pipeline redesign.
- Existing approved Companion icon pack discovered in STATE and reused across native/PWA with full source/provenance; initial temporary desktop-icon substitution superseded. Native gallery errors retained; New Batch permits recovery after full/expired batch. PWA empty retry disabled; observed route refresh and image-object-URL cleanup included.
- Final local checks: desktop production build PASS; PWA production build PASS;12 crypto/service/two-photo/replay/job-adapter checks PASS;6 existing Link checks PASS;5 Rust Link/native validation/QR/trust checks PASS. API fixture test verifies real adapter parses backend SSE; it does not run GPU inference.
- Browser evidence: production PWA Home/Settings/Transfers navigation and missing-service recoverable error verified. Isolated actual broker/crypto/WebRTC test PASS: SAS approval, authenticated ping,600000+450000-byte synthetic files compared exactly, revoke. Observed direct_p2p on one computer; no cellular/native validation implied. Temporary QA servers/tabs are being closed; no desktop/API/model restart.
- GitHub artifacts verified and downloaded to output/verification/companion-light-20261023: PWA run39875729472 atd318bc5 (all manifest icons/no maps); iOS run39875729385 atd318bc5 (Payload/app, arm64 Mach-O, bundle ID, Assets.car; unsigned); Android run39875646595 at69aad0d (manifest/dex/resources; debug signed by Gradle, latest Android source). Native packages were inspected, not executed. artifact-verification.json records hashes.
- CI contract/service checks run39875729444 PASS. First iOS/Android failures were corrected, rather than presented as signing blockers. Apple signing/provisioning remains required to install the unsigned IPA.
- Pages workaround completed within authorized public PWA deployment: created public mrgrumpypug/Genie3D-Companion-Pages containing only the reviewed compiled artifact/no source maps/credentials, commit55620e4. Original Companion source repo stays private. Pages API build `built`, public URL HTTP200, actual browser UI loads with no captured errors. URL: https://mrgrumpypug.github.io/Genie3D-Companion-Pages/ . Future source-workflow artifacts require an authenticated maintainer publish; no new broad CI credential created.
- Current external blocker: no reachable public signaling/pairing service. Former Fly default DNS fails; dead default removed from desktop/PWA. Native build variable absent. Public site deliberately reports missing pairing configuration. QR uppercase-code UI is implemented but needs a real service-issued code; no fake offline success or free-hosting promise.
- Unrun acceptance: physical iOS/Android install/scanner/gallery, phone-to-desktop cellular/NAT traversal, real GPU generation/status through phone, and native PWA/iOS visual comparison. No TURN guarantee or mandatory paid Render introduced. Desktop API/model processes were not restarted.
- Context check executed: reports existing shared source drift/index staleness including this phone work and unrelated parallel UI/backend edits. No global fingerprint refresh was used to label unrelated work reviewed. Application tests are separate evidence.

## Next action / handoff

Provide/approve a reachable HTTPS signaling deployment (no customer Docker needed),
configure service URL and allowed PWA/Tauri origins, rebuild the existing workflows,
then publish their new compiled PWA artifact to the public Pages repository. Sign
and install the IPA, install the debug APK, and test both Wi-Fi and physical cellular
pairing/transfer/generation with the updated desktop source. Confirm installed local
models and available memory before real generation. Hosting choice/account remains
required; no service was provisioned or purchased. Keep all previous implementations
and the independent archives. Do not reuse the old precomputed App index patch.
