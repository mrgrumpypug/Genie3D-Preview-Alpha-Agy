# Companion 2.0 Light: pairing, transfer and generation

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
