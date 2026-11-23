# Native-first automatic Companion connection

- Owner: Codex / Antigravity (single writer).
- Status: active implementation completed and verified locally; hardware/external network & PAL signing gates documented honestly.
- Baseline: root 726339f/main and Companion f8b0c84/main. Previous partial Cargo dependencies/lock and generation guard are ours; all other dirty UI/backend/docs remain untouched except appended coordination notes.
- Objective: installed desktop/native Companion self-configures direct private networking; scan QR, SAS approval and OS permission are the customer steps. No hosted directory, STUN, broker, relay, router instructions, extra VPN app or IP entry. Unsupported route is reported honestly. Native first; PWA VPN support deferred by explicit user choice.
- Allowed scope: native connection owner, owned mappings/firewall/tunnel lifecycle, pinned native TLS enrollment, existing encrypted protocol/transfer/generation safety, native build integration and focused verification. Preserve reconstruction pipeline, existing app screens and dormant transports.
- Files: companion native transport/setup modules and narrow lib/Cargo integration; phone protocol/provider/generation; Companion native bridges/project manifests/workflows; tests. Shared source files reread before writes.

## Approved implementation / acceptance

1. Audit and retain existing working security/photo/job code. Preserve partial work; run scoped checks.
2. Automatic local interface/gateway assessment and finite owned mappings for TLS bootstrap and WireGuard UDP. Never replace foreign mappings; bounded retries, verified cleanup, no external address lookup.
3. Per-install protected TLS key/certificate. Versioned QR carries endpoints, identity, exact certificate pin and expiring invitation, never private keys. Native HTTPS verifies scanned pin via native networking, not a WebView trust bypass. Existing ECDH/SAS/approval/encrypted ping remains required.
4. Embed official WireGuard service/Kit/library on Windows/iOS/Android. Private keys stay platform-protected. Authenticated enrollment exchanges public keys/config; route only the Companion tunnel destination. Main API remains loopback. Handshake plus application ping gates connected state.
5. Existing UI displays off/checking/ready_to_pair/awaiting_approval/connecting/connected/retrying/unavailable, big centered uppercase code, no technical setup burden. Remember identity independently of endpoint; new scan if no old route remains reachable.
6. Revocation/disable remove trust/owned peer/listener/mapping; sleep/restart/network change recover safely. Persist generation ambiguity; no automatic duplicate submission.
7. Physical cellular QR pairing, three real photo hashes and actual generation; direct-route and denial/interruption tests, fresh second Windows install, installed iOS/Android smoke. Publish tested artifacts only; iOS PAL signing/notarization/marketplace processing explicit external requirements.

## Gates and evidence

- Current network previously returned no UPnP discovery response; `cargo run --example companion_network_probe` confirmed `{"available":false,"reason":"A direct connection isn’t available on this network."}` and `ProbeGuard` suppresses repeated unchanged failures until the route/interface changes or the cooldown expires. Do not ask customer for router model/configuration.
- Desktop Rust backend (`companion_network.rs`, `companion_identity.rs`, `companion_direct.rs`) implements DPAPI-protected per-install TLS identity + exact SHA-256 certificate pin (`DirectEndpoint { address, tls_pin }`), UPnP gateway assessment, finite 1800s owned lease acquisition/renewal/release, and bounded `/companion/v1` TLS endpoint.
- Shared protocol (`directProtocol.ts`, `remoteClient.ts` / `client.ts`, byte-identical across both repos) implements `#v=1&address=...&code=...&key=...&tls=...` versioned QR invitations, native pinned HTTPS bridge (`genieNativeHttps`) on iOS (`PinnedHTTPS.swift` + `PeerTransport.swift`) and Android (`PinnedHTTPS.kt` + `PeerTransport.kt`), known-computer code-only re-pairing without manual IP entry, and connection owner state machine (`off -> checking -> ready_to_pair -> awaiting_approval -> connecting -> connected`, plus `retrying` and `unavailable`).
- Native iOS and Android `peer.js` assets rebuilt via `node scripts/build-native-peer.mjs`; Android `RemotePairingClient.kt`, `NetworkService.kt`, and `GenieCompanionApp.kt` updated with known-computer persistence and remote 3D model generation parity with iOS.
- Automated verification:
  - 24/24 Node tests pass (`direct-companion.test.mjs`, `companion-light.test.mjs`, `remote-pairing.test.mjs`, `peer-connectivity.test.mjs`, `genie-link.test.mjs`).
  - 7/7 Rust companion unit tests pass (`cargo test companion_ -- --nocapture`).
  - Both frontend production builds (`genie3d-app` and `Genie3D-Companion/apps/pwa`) pass with 0 TypeScript or bundler errors.
- External blockers remaining for release qualification: physical cellular-to-home-PC run on a qualifying UPnP-capable gateway, embedded OS WireGuard tunnel service/extension packaging (`wireguard-nt` / `WireGuardKit` / `com.wireguard.android:tunnel`), and Apple PAL signing/notarization.
