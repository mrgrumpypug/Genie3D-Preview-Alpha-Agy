# 2026-10-22-v2-remote-pairing — Shared TV-style pairing

- Status: active — source implemented/local verification; hosting and device qualification pending
- Updated: 2026-10-22, Europe/Prague
- Owner: Codex /root
- Goal: QR alternative with a large, centered, bold uppercase pairing code beneath the desktop QR, shared by PWA 2.0 and native Companion 2.0.
- User decisions: pairing must work across networks; plan a new hosted service rather than assume an existing server/domain.
- October 22 continuation: user confirms customers must only install Genie 3D and their chosen phone app; Docker is optional hosting-side packaging only. User resumed implementation after clarification. Finish managed Node hosting instructions; no customer-facing server setup. Public hosting account and URL remain unspecified.
- Authorized scope: implement shared desktop/mobile pairing and hosted discovery/relay; user authorized implementation after approving the plan. No hosting account, paid provisioning, deployment, or runtime restart performed.
- Files owned: this task record, GenieLinkPanel.tsx, new src/features/phone files, bounded genie_link.rs/lib.rs commands; companion services/rendezvous new pairing server/tests/deployment files, packages/pairing-client, apps/pwa pairing/API/state integration, native pairing/network integration. Shared notes/state/changelog append-only additions. Both repositories inspected; no overlapping source ownership reported in latest notes.
- Baseline: root main with pre-existing staged icon assets and unstaged UI/documentation changes; companion main clean when inspected. Preserve all existing changes.

## Verified source

- Desktop QR: genie3d-app/src/components/GenieLinkPanel.tsx; native LAN listener and remembered bearer/port: genie3d-app/src-tauri/src/genie_link.rs; embedded current phone client: src-tauri/link-web/.
- Current QR contains a local address and bearer. It cannot by itself support short-code discovery across networks.
- Separate 2.0 apps exist under Genie3D-Companion/apps/{pwa,ios,android}. Inspected pairing paths consume manually supplied endpoints/tokens rather than a shared short-code flow.
- Genie3D-Companion/services/rendezvous/src/server.ts forwards opaque WebSocket messages by client-supplied fingerprints. It is a scaffold, not a verified authenticated/encrypted remote transfer system. No short-code registry exists in the inspected implementation. Comments about encryption do not establish implemented cryptography.
- genie3d_api/companion_receiver.py has a separate pairing flow; do not expose the main Python API publicly or reuse its unverified challenge confirmation as a remote trust boundary.

## Proposed bounded implementation

1. Define one versioned pairing contract for desktop, PWA, iOS and Android. Keep current LAN pairing operational during integration.
2. Add a hosted HTTPS/WSS service for temporary code registration/resolution and bounded relay. Use server-generated, cryptographically random uppercase codes with an unambiguous alphabet, collision checks, short expiry, failed-attempt limits and atomic redemption. Example display format: XXXX-XXXX; length/TTL remain implementation choices pending threat review.
3. Authenticate desktop registration using a private session credential; the displayed code grants only a pending pairing request. Require desktop approval before issuing durable device credentials. Bind approval and redemption to the requested device/session; prevent replay and session replacement.
4. Display the actual active server-issued code centered immediately beneath the QR in large bold uppercase text. Include expiry/refresh and clear offline/error states. QR and typed code must resolve to the same pairing session. Do not display a nonfunctional placeholder or derive a short code from a permanent bearer.
5. Add Enter pairing code to PWA/iOS/Android. Persist per-device trust with explicit revoke/forget. Expiring an unused code must not revoke existing devices.
6. Establish authenticated end-to-end encrypted transport with a reviewed standard protocol/library and verified peer keys. Prefer reachable direct local transfer; use bounded encrypted relay across networks. Never claim transport TLS alone prevents relay access to photo contents.
7. Apply transfer size, queue, lifetime, idle and resource bounds. Desktop makes outbound connections; keep the loopback Python API private. No router port forwarding.
8. Qualify pairing expiry/collision/replay/brute-force limits, desktop rejection, concurrent requests, reconnect/restart, revoke, relay interruption, photo integrity and staging. Verify actual phone on cellular versus desktop Wi-Fi before claiming remote acceptance.

## Validation

- Final browser QA uses scripts/diagnostics/pairing_preview.mjs: actual React panel + disposable real service + Rust QR renderer; native storage/intake are simulated and isolated from user data. Observed code below QR, computed font40px/weight800/uppercase, center offset0px; New pairing code rotates it. This is local layout/flow evidence, not public or installed-native acceptance.
- Managed Node template added at Companion render.yaml; optional paid-service/disk blueprint only. No Docker/customer install dependency, account provisioning or cloud cost incurred. Hosting account still unspecified.
- Footer UX request: no port/API/temporary-connection copy; Waiting for phone/Phone connected status and small copy-link fallback with copy feedback. Existing transfer/auth behavior unchanged.

- Implementation checkpoint before the clarification pause: service/desktop/mobile WebCrypto integration 8 tests PASS; Rust Link 4 tests PASS; PWA production build PASS; targeted new desktop files lint clean. Desktop production build initially passed, then a final run was blocked by a concurrent SegmentView unused sourceId. That unrelated line is now absent; final build rerun pending.
- Implemented UI: white 28–40px bold 800 uppercase, centered immediately below the v2 QR, real server-generated XXXX-XXXX code, 10-minute lifetime, refresh and six-digit matching-number approval. No fake code in unconfigured builds.
- Implemented service: persistent SQLite credential hashes, authenticated desktop approval, isolated mobile credentials, expiry/rate limits, bounded opaque message queues and idempotent decisions/replies. P-256/HKDF/AES-GCM endpoint encryption, timestamp checks, durable final-transfer replay guard and queued revocation retry.
- Desktop runtime provider remains mounted outside intake; validated remote photos enter the native bounded pending queue. Source integrations in App.tsx are limited to a provider import/wrapper over pre-existing edits.
- Native iOS/Android pairing and transfer source added; native compilers/SDKs absent from PATH, so platform builds and physical device acceptance remain unrun. No production service/account/domain created, no app/API restart performed.

- Earlier planning milestone (historical): read-only source inspection only.
- Root overview packet attempted: failed existing 24,000-character ceiling (reported 100,857 characters). Relevant maintained sources read directly instead.
- PASS: python scripts/agent_context.py check — 296 fingerprints, index, links and entry budget. Application tests not run for this planning-only milestone.

## Recovery / next action

Source implementation is ready for the next qualification stage. User asked for hosting costs before provisioning: official Render pricing checked October22: base service USD7/month +1GiB disk USD0.25/month; Hobby workspace has no separate fee;5GB/month outbound included then USD0.15/GB. Prices exclude applicable taxes and additional usage. These are operator costs; no customer server/Docker install. No paid provisioning authorized or performed. Choose the operator account/budget and actual service/PWA URLs before public deployment. Then build/release configured clients and qualify physical cellular-to-Wi-Fi transfer and native mobile builds. Do not restart the running app just for documentation.

## Handoff

Local implementation and layout are verified; public/installed acceptance remains pending. Final automated evidence:10 service/crypto/desktop-mobile checks,6 legacy Link client checks,5 Rust Link/QR/validation checks, desktop and PWA production builds PASS. Targeted phone lint has0 warnings/errors;6 deployment/CI YAML files parse. Managed blueprint is source-only, not a provisioned deployment. Browser verifies40px/800/uppercase, zero horizontal-center offset, real QR/code rotation and retained active code after close/reopen. QA uses isolated native adapters and real disposable service/native QR; it is not a live user pairing.

The initial final desktop build failed on another task's unused SegmentView variable; after that owner removed it, the full build passed. Context check initially reports owned plus concurrent source/index drift; final scoped-baseline/check result recorded below. Preserve all unrelated edits. Logical Guardian checkpoints will include only owned source and App provider import/wrapper hunks. Temporary QA process/tab cleanup is required before handoff; record completion below.
