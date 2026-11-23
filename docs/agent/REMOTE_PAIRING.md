# Companion: direct-only requirement (current)

The desktop pairing dialog centers inside the main workflow container, excluding
the title bar, document dock and open project explorer. It follows container resizing
and scrolls internally when the available height is short.

Desktop phone entry button: a remembered device displays neutral **Phone paired**
without an online light. Its tooltip clarifies that pairing does not imply a current
connection. **Phone online** and the green light follow the existing Companion
runtime connected state or local-link heartbeat; remembered trust alone never
activates them. Companion peer presence expires after 20 seconds without an
authenticated command, checked every 10 seconds.

The latest user directive excludes discovery/signaling/traffic intermediaries.
Default desktop startup now uses DirectDesktop and a dedicated native HTTPS
listener, not PeerDesktop/Nostr, STUN/TURN or the old hosted mailbox. Phone/tablet
connects to the computer's /companion/v1 endpoint only. The main reconstruction
API stays on loopback. Previous implementations and trust files are preserved;
relay-based saved native/PWA records cannot silently reconnect in the updated UI.

QR carries the computer HTTPS address, P256 public key and expiring uppercase code.
Manual entry needs address plus code. The centered bold uppercase code below the
QR remains. Desktop approves only after both screens display matching SAS; client
pins scanned key and completes pairing only after an authenticated encrypted ping.
The existing P256 ECDH/HKDF/AES-GCM, integrity-checked multi-photo transfer, bounded
intake and generation/status adapter are reused. No arbitrary API proxy is exposed.

## Local endpoint configuration and actual limits

The listener is closed unless companion-direct.json exists in Tauri's app config
directory (Windows normally %APPDATA%/com.genie3d.app). Use the schema/example in
[companion-direct.example.json](../../genie3d-app/src-tauri/companion-direct.example.json):
address is this computer's reachable HTTPS origin; bind is its local socket;
certificateFile/privateKeyFile are local PEM paths. Example address is documentation
space, not a live endpoint. Use [::]:5393 for IPv6 or 0.0.0.0:5393 for IPv4; match
actual routing/port mapping. Restart normally or Retry connection after configuring.
No app/API/router/firewall change or restart has been performed for activation.
Never commit private keys/configuration or use TLS-verification bypasses.

The address must reach this PC directly: public IPv6 or public IPv4 with a working
incoming route. PWA requires browser-trusted TLS matching that address; a self-signed
certificate does not work merely because the QR contains an application key.
No automatic certificate provisioning, address discovery, router mapping or firewall
configuration is implemented. A short code alone cannot locate an arbitrary PC
without a directory. CGNAT/blocked incoming traffic may make strict direct unavailable.
This is not yet qualified as internet plug-and-play. Current PC has no configured
public IPv6; public IPv4 reachability and a certificate are not supplied/verified.
Physical phone/tablet/cellular and actual GPU-generation acceptance remain pending.

Code/build/evidence/next action: [direct-only task](tasks/2026-10-23-companion-direct.md).
Old published peer artifacts use an intermediary and are superseded by direct builds.

## Historical peer implementation (does not meet latest requirement)

# Companion: desktop peer server (current default)

The PC now serves the encrypted Companion connection without a hosted Genie HTTP
service. Antigravity's RTC/STUN, P256/HKDF/AESGCM, photo validation and command
processor are reused. PeerDesktop generates the uppercase code locally, approves
the actual matching SAS and reconnects remembered devices using their ECDH secret.
Customers need no Docker, separate VPN installation, hosting account or domain.
The primary reconstruction API remains on loopback and the pipeline is unchanged.

Setup uses encrypted ephemeral introductions through public Nostr WSS relays
(relay.damus.io, nos.lol, relay.primal.net) and the existing Google/Cloudflare STUN.
These are external dependencies, not zero infrastructure: relays see IP/timing and
may retain ciphertext. Only pairing/SDP enters discovery; photos and application
commands use the direct encrypted RTC channel. Code-derived routing/encryption keys
use PBKDF2/210000 and purpose-separated HKDF. Explicit SAS approval remains required.

The same engine is bundled internally into existing native apps, with no replacement
UI or downloaded scripts. Platform secure storage remains. Android uses a local
HTTPS WebViewAssetLoader origin; iOS loads bundled files. Peer identity storage is
separate from preserved LAN/legacy records. Empty service configuration selects
peer mode; deliberately configured HTTPS mode remains available.

Verified:27 focused checks, production desktop/PWA builds, Windows release build,
and71641a3 native/PWA/integration GitHub builds PASS. Real public discovery + RTC
browser test passes SAS, ping, recoverable transfer rejection, two exact synthetic
photos, fixture generation/status, desktop restart/reconnect and revoke. Observed
direct_p2p on one computer. Physical cellular/native/GPU qualification is unrun;
no production TURN fallback is configured for networks blocking direct RTC.

Current PWA: https://mrgrumpypug.github.io/Genie3D-Companion-Pages/ .
Current evidence/artifacts/limits: [peer task](tasks/2026-10-23-companion-peer.md).
Desktop executable: genie3d-app/src-tauri/target/release/app.exe; no user app restart.

## Historical Light implementation notes (hosted prerequisite superseded)

Customer flow: open Genie3D and the existing iOS app/PWA, scan the QR or enter the
large centered bold uppercase code below it, compare the six-digit number on both
screens, and approve on desktop. Customers do not install Docker or server software.

## Implemented source

The existing desktop Link dialog retains Local Wi-Fi and adds Companion 2.0 when
VITE_GENIE_PAIRING_URL and VITE_GENIE_COMPANION_URL are configured. Codes are issued
by the actual pairing service, expire, and can be refreshed. There is no fabricated
offline code. The old port/API/temporary-connection paragraph is removed; copy link
is a secondary action. Paired devices are labeled Paired, never unconditionally P2P.

RemotePairingProvider remains mounted independently of the dialog. RemoteDesktop
pins the public key approved through SAS, persists revocations and replay guards,
and passes encrypted, checksum-verified images through the existing Rust validation
and bounded native intake queue. The primary FastAPI port remains on loopback.

P256 ECDH / HKDF-SHA256 / direction-specific AES256-GCM and authenticated message
IDs remain unchanged. Connected requires an encrypted ping from the actual desktop,
not broker-reported presence. WebRTC and mailbox commands share an authenticated
reply/in-flight execution cache. Revoked device keys are checked on each command.

The PWA retains Antigravity's WebRTC DataChannel implementation and attempts direct
connectivity with the existing STUN configuration. Large messages use16KiB raw chunks
on WebRTC, under the negotiated message limit; legacy encrypted HTTPS uses384KiB
chunks. Sequential acknowledged chunks bound outstanding sends. Reconnect attempts
have a cooldown. Route labels reflect observed RTC stats or HTTPS fallback, not a
promise of same-Wi-Fi or cellular connectivity. Native iOS/Android currently use the
encrypted HTTPS transport; native WebRTC is not implemented.

Image limits:32MiB per file,32MiB combined active desktop transfer allocation,
three-minute idle expiry, native pending queue20 files/64MiB. HEIC import depends on
browser decoding; unsupported files fail recoverably. Native PhotosPicker converts
selected images to JPEG. Do not claim universal HEIC support or byte identity to the
original HEIC after conversion; integrity checks apply to the transmitted image.

RemoteGeneration is a bounded adapter to existing /generate (one image) or
/reconstruct (multiple images). It accepts explicit transfer handles belonging to
that phone, retained at most10 minutes,20 photos per phone/64MiB total. It returns a
real backend job ID and reads actual /status SSE progress/done/error. It does not
change models, memory admission, reconstruction code or desktop Viewport state.
Job status is scoped to the requesting phone. Unknown/disconnected status never
becomes success merely because a progress value reaches100. Check desktop before
retrying an uncertain generation submission. Project assignment remains on desktop.

PWA Home/Capture/Projects/Transfers/Settings reuses the existing SwiftUI structure
and shared design tokens. Existing iOS AR capture remains; Transfers adds gallery
multi-selection and generation controls. The QR modal now uses AVFoundation rather
than the earlier rectangle placeholder. Approved Companion sphere icons are reused
from docs/design/companion-v2-icons (copied with provenance into Companion packages).

## Deployment and evidence

Companion source is published in private mrgrumpypug/Genie3D-Companion/main. Existing
GitHub workflows build a static PWA archive, unsigned iOS IPA and Android debug APK.
The PWA is publicly deployed at
https://mrgrumpypug.github.io/Genie3D-Companion-Pages/ (HTTP200 and browser UI verified).
The separate public Pages repository contains compiled assets only; original source
visibility stays private. Existing private workflow builds the artifact, then an
authenticated maintainer publishes it to the public repository's Pages main branch.
No cross-repository token is installed. Native builds are not signed iPhone installs.

Verified October23 blockers:
- The earlier default genie3d-pair.fly.dev hostname does not resolve. The unavailable
  default was removed. No production pairing endpoint has been configured or proven.
- GitHub Pages creation returnedHTTP422: current account plan does not support Pages
  for this private repository. Visibility was preserved; no paid hosting provisioned.
- Private-source Pages deployment remains gated behind GENIE_PAGES_ENABLED. Public
  compiled-artifact Pages deployment is live via the separate public repository.
  Configure GENIE_PAIRING_SERVICE_URL before enabling public code pairing.
- IPA is unsigned: Apple signing/provisioning is required before device installation.

No mandatory Render deployment or customer Docker installation is introduced.
WebRTC still needs a reachable service for initial pairing/signaling. STUN alone
cannot guarantee cellular/NAT traversal; TURN/other hosting decisions require actual
network evidence and an approved deployment choice, not an assumption of free hosting.

Local evidence: desktop/PWA production builds;12 targeted crypto/service/two-photo/
replay/job-adapter checks;6 existing Link checks. A real browser test observed a direct
WebRTC route with SAS approval, encrypted ping, two exact-byte synthetic multi-chunk
files and revocation. This was one computer, not a physical cellular test. API fixture
progress tests are not GPU inference qualification. Native/physical execution remains
separate from CI compilation. Current build/artifact links and context drift are in
[tasks/2026-10-23-companion-light.md](tasks/2026-10-23-companion-light.md).

## Focused verification

```powershell
node --test genie3d-app/tests/companion-light.test.mjs genie3d-app/tests/remote-pairing.test.mjs Genie3D-Companion/services/rendezvous/test/pairing.test.mjs
node --test --test-isolation=none genie3d-app/tests/genie-link.test.mjs
node scripts/diagnostics/companion_light_preview.mjs
```

From genie3d-app: npm run build. From its src-tauri: cargo test genie_link --lib -j1.
From Companion apps/pwa: npm run build. Diagnostic preview uses only loopback,
synthetic bytes and isolated memory. Stop its owned process after browser verification.
