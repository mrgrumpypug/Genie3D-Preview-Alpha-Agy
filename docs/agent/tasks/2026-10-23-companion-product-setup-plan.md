# Companion direct connection: setup for every installation

- Owner: Codex /root.
- Status: planning complete; implementation not started. User requested planning only while quota is low. No scheduled continuation or reset-time verification is implied.
- Goal: every downloaded Genie3D installation can enable secure direct phone/tablet communication inside the app. No configuration tailored to the developer PC, customer Docker/VPN install, Genie-hosted directory, signaling relay, traffic relay, Nostr, STUN or TURN.
- Baseline: root de1683e; Companion f8b0c84; compiled Pages d6597e8. Existing direct TLS listener, QR/address/key/code/SAS/ping, encrypted photo transfer and generation adapter are reusable foundations. Their current manual JSON/PEM configuration is not a finished customer setup flow. Previous local/CI tests do not prove public or cellular operation.
- Allowed scope next session: desktop Companion connectivity/setup lifecycle and narrow OS/network/certificate integration; existing PWA/iOS/Android pairing input/status; meaningful connectivity/security verification; existing artifact workflows. Preserve reconstruction, model ownership, existing desktop UI outside this feature, current native app structure, security protocol and historical implementations/trust.
- Planning evidence: mandatory/shared handoff/latest updates/state/index/task skill and relevant direct listener/shared/native source inspected. Unrelated root dirty UI/backend/docs preserved. No implementation, router/firewall modification, app restart, certificate issuance, new account or deployment in this planning turn.

## Product contract

The desktop remains the sole application server. Each install generates and protects its own identity and settings. Phone/tablet pairing and payloads go directly to that computer. No hardcoded developer address, certificate, router, device name, private configuration or shared signing secret may enter a build.

The setup screen should be a small extension of the existing pairing dialog: Enable remote access, Checking network, Preparing secure connection, Ready to pair, or a specific recoverable action. Customers should not edit JSON, run shell commands, install a certificate authority, buy a domain or supply a hosting account on the supported automatic path. An OS firewall permission prompt may still be necessary and must be described honestly.

QR contains an endpoint plus desktop identity and invitation, with the existing large centered bold uppercase code underneath. Short-code-only worldwide lookup remains incompatible with no directory. Manual pairing requires an address or a longer addressed invitation as well as the code; do not hide that limitation. Keep desktop approval, actual encrypted-session verification, remembered peers and revocation.

Distinguish network states: LAN available, remote access not checked, mapping requested, secure endpoint preparing, awaiting phone verification, connected through verified direct session, setup needs action, and direct access unavailable. Router mapping success or a certificate does not prove remote reachability. Do not label Ready for cellular before actual outside-network verification.

## Proposed implementation order and decision gates

1. **Audit and define state ownership.** Reinspect current Git/task state, sources and dependencies before edits. Add a bounded native connectivity owner and a typed snapshot for the renderer; reuse the existing listener/command engine. Store per-install secrets in an app-private location using platform protection where available. Keep the main FastAPI loopback-only. Remote access is an explicit user-enabled feature with a visible off switch; shutdown/disable owns cleanup. No broad VPN, virtual adapter, new backend architecture or model changes.

2. **Read-only network assessment first.** Enumerate viable interfaces, default gateways and routable IPv6 candidates on the user's machine. Query supported local gateway protocols for mapping capability/external endpoint rather than a third-party public-IP lookup service. Account for VPNs, multiple adapters, changing Wi-Fi, double NAT, CGNAT and IPv6 firewalls; a private WAN address alone does not identify which upstream router/ISP is responsible. Produce evidence-based diagnostics without recording credentials or raw private network inventories in handoffs.

3. **Prove automatic direct setup on a real router.** Implement one viable mapping protocol first, selected after auditing maintained Rust dependencies; assess UPnP IGD and PCP, with NAT-PMP compatibility only where useful. Don't build three speculative abstractions before demonstrating one vertical slice. Scope discovery to the selected local network, bound/validate router descriptions and control URLs, and never send router credentials to a service. Request only necessary TCP mappings for this computer; own finite leases, renewal, gateway reboot recovery and cleanup. Never overwrite unrelated mappings, enable DMZ, expose FastAPI or open broad firewall ranges. Unsupported/denied mapping gets exact in-app manual instructions, not repeated blind retries. IPv6 may avoid NAT but still needs firewall permission.

4. **Resolve PWA-compatible TLS before calling setup complete.** Preferred common path to qualify: embedded ACME issuance of a trusted public-IP certificate, eliminating a per-user domain and keeping the existing shared HTTPS client. Let's Encrypt currently supports IPv4/IPv6 certificates with a 160-hour lifetime. Automate issuance/renewal, startup after days offline, clock errors, backoff/rate limits, address changes, atomic key/certificate installation and listener reload. Test against ACME staging first; staging certificates are not browser-trusted. Do not require customer Certbot or Docker. HTTP-01 requires external TCP80; TLS-ALPN-01 uses443 and its exact IP-certificate/client support must be verified before selection. A high Companion port alone cannot satisfy these challenges. Never steal a busy router/server port or reconfigure its management UI; conflicts are an actionable limitation. DNS-01 cannot validate literal IP addresses.

   Certificate authority issuance/renewal is external PKI, not a session directory or traffic relay: the CA validates a public endpoint and signs its certificate; private keys and application content stay on the PC. It still is an external setup dependency and public-IP certificate issuance has privacy implications. State this explicitly. If the user's no-intermediary requirement also forbids CA contact, do not secretly introduce it: automatic publicly trusted PWA TLS then lacks a supported bootstrap route. Native QR-pinned TLS could be separately investigated, but browser fetch cannot adopt arbitrary app-managed trust and native custom trust needs platform-specific security review. Do not redesign native networking merely to defer the unresolved PWA requirement.

5. **Replace developer setup with the existing app flow.** Once routing plus TLS works, generate/store configuration automatically; retain manual import only as an advanced diagnostic path. Create the QR and uppercase code from the actual endpoint. Preserve PWA/iOS visual patterns, current scanners and gallery/transfer/generation controls. Show one concise reason/action for blocked ports, expired TLS, public address changes, unsupported gateway or no public route. Do not expose PEM paths/port protocol details in ordinary success flows.

6. **Remember and reconnect safely.** A phone cannot discover a changed public address through an absent directory. Keep approved identity distinct from endpoint, support authenticated endpoint updates while connected, and require a new scan/address update if all saved addresses fail. Never silently accept a changed identity, disable TLS verification, claim indefinite reconnect across arbitrary ISP address changes or revive the legacy broker. Handle app sleep, network changes, certificate expiry, lease expiry, revoked devices and retries without duplicate generation or image intake.

7. **Qualify before wider publication.** Add focused unit tests for setup transitions, route classification, bounded router parsing, leases/cleanup/ownership, certificate lifecycle and address changes. Keep existing crypto/replay/photo/job tests. Then exercise installed desktop plus physical iOS/PWA over cellular, multiple photos with desktop byte hashes, approval/decline/revoke, remembered reconnect, interruptions and a real generation with real progress. Android build/installed smoke remains separate. Publish through existing private-source/public-compiled-PWA and native artifact workflows; state Apple signing requirements. Do not equate compilation, a local TLS test, simulated NAT or one-computer browser checks with real cellular acceptance.

## Required qualification scenarios

- A fresh install on a second computer without copied config/keys or developer tooling. Each install has a different identity; no developer address appears in its invitation.
- Supported public-IPv4 router: automatic mapping, trusted certificate, cellular pairing/transfer/status, disable removes only app-owned state. Restart/reboot/lease renewal and IP changes checked.
- Public IPv6 with firewall permission: actual cellular IPv6 connectivity, not mere address presence. IPv4-only phone/network gets a truthful unavailable state if no compatible direct route exists.
- Mapping disabled, denied or unsupported: recoverable manual guidance, no admin password prompt in Genie3D and no settings changed behind the user's back.
- Double NAT/CGNAT/blocked incoming traffic: correct diagnosis or explicit uncertainty; no false public-ready badge or hidden relay. Where the ISP offers an incoming route/PCP mapping, qualify it rather than assuming every shared address is impossible.
- Certificate validation port conflict/ISP block, CA unavailable, expired cert after offline time, wrong clock and changed public IP: bounded recovery; no trust bypass or identity replacement.
- PWA/iOS/Android installed/runtime behavior verified separately. Confirm current browser local-network permissions and platform TLS/ATS behavior on supported versions, including legacy stored records staying offline.

## First next-session milestone

Deliver a real automatic-setup feasibility slice: read-only assessment plus one app-owned router mapping and ACME staging validation on an available network, behind explicit remote-access enablement. Also demonstrate a deterministic unsupported-network state. No customer-ready claim until a trusted production certificate and physical cellular session pass. If routing or certificate constraints fail, report the exact failed condition and use that evidence to refine supported configurations; do not substitute another relay design.

## Primary references verified during planning

- IP certificates/160-hour lifetime: https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability
- Certificate challenge requirements and IP validation: https://letsencrypt.org/docs/challenge-types/
- Current Certbot support illustrates issuance versus server installation; not a proposed customer dependency: https://letsencrypt.org/2026/03/11/shorter-certs-certbot
- NAT-PMP mapping/external-address discovery and transition to PCP: https://www.rfc-editor.org/info/rfc6886/
- Apple manual server-trust handling and ATS limitations, relevant only if native pinning is investigated: https://developer.apple.com/documentation/Foundation/performing-manual-server-trust-authentication

## Completion evidence for this planning turn

Planning document only. No implementation tests/builds rerun because no application code changed. Run documentation check and record its actual result before handing off. Current 30 focused tests and build artifacts belong to the earlier direct-only foundation, not the proposed product-wide automatic setup.

Documentation check executed: exit1, shared source-fingerprint drift/generated index staleness persists; no global refresh of unrelated source. No missing-link result reported. Planning complete and ready for next implementation session; application/network changes remain unimplemented.
