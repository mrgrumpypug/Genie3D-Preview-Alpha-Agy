# Companion automatic direct setup

- Owner: Codex /root; one implementation owner.
- Status: active; approved implementation, not customer-ready.
- Baseline: root 726339f on main; Companion f8b0c84. Existing unrelated dirty UI/backend/shared docs preserved. No source reset or app restart.
- Objective: every supported Windows installation enables its own directly reachable trusted HTTPS Companion endpoint; addressed QR or address plus bold uppercase code, verified encrypted pairing, intact multi-photo transfer and actual generation progress.
- Scope: existing direct Rust transport and native setup owner, minimal pairing UI integration after network gate, focused generation submission guard, tests and existing artifact workflows. Preserve existing native/PWA apps, crypto, dormant historical transports, reconstruction pipeline and other agents' edits.
- Locked decisions: no directory/signaling/traffic relay/STUN/TURN/Nostr; CA issuance allowed; first automatic route public IPv4 with UPnP and incoming TCP80; manual forwarding fallback. No universal-connectivity claim. No customer Docker/VPN/domain/config-file requirement on automatic path.
- Owned files: new companion_setup Rust module/supporting modules, Cargo dependencies/lock, narrow companion_direct/lib integration, remoteGeneration and focused tests; pairing UI only after gate.

## Approved sequence and acceptance

1. Audit and baseline focused tests. Use existing task2026-10-23-companion-product-setup-plan only as historical context; this approved implementation supersedes its open choices.
2. Use pinned igd-next 0.18 and instant-acme 0.8.5: scoped gateway discovery, finite owned TCP mapping (prefer5393), temporary HTTP01 TCP80 challenge, staging then production IP certificate. Protected local credentials, lease/cert lifecycle, bounded cancellation and exact unsupported states. Never overwrite foreign mappings or expose loopback API. No substantial UI/publishing before real mapping/certificate gate.
3. Native status/enable/disable owner; checking/configuring/securing/ready/needs_action; current pairing dialog gets generated setup and big centered code. Keep application identity independent from TLS certificates; renewed/changed IP cannot silently replace pairing trust. No ready/cellular claim from mapping alone.
4. Preserve session verification and transfer hashes. Guard generation before asynchronous submission, keep ambiguous outcomes locked rather than duplicate jobs.
5. Focused lifecycle/security tests, then fresh second PC, physical PWA/iOS cellular pairing, three real photos/hash comparison, real generation, reconnect/revoke/interruption/disable and installed Android smoke. Compile/artifact success is not physical acceptance.
6. Publish through existing workflows only after functional checkpoint. Verify exact source/build identity and report signing/provisioning blockers. No unverified completion.

## Execution discipline

Read source narrowly; checkpoint coherent changes using Git Guardian. Do not repeat failed network attempts without changed conditions, broad-build all clients after desktop edits, or repair unrelated context drift. If blocked, finish independent scope, record exact missing condition and do not substitute an architecture. Preserve keys/images/private network inventories outside handoffs.

## Acceptance ledger

| Requirement | Evidence/status |
|---|---|
| Existing secure direct foundation | Source present; previous tests/builds recorded in companion-direct task; current baseline run pending |
| Per-install automatic mapping and TLS | Pending |
| Real staging then production endpoint | Pending; available router capability unknown |
| Minimal customer setup UI / uppercase code | Existing uppercase code present; automatic setup integration pending gate |
| Generation duplicate/unknown guard | Pending |
| Physical cellular / second PC / actual generation | Not run; needs devices and suitable route |
| Release artifacts / iOS signing | Prior artifacts preserved; new release gated |
| Repository context check | Overview packet currently subject to existing size/drift; final check pending |

## Checkpoint: user rejects router-dependent customer experience

- User clarified that customers (including nontechnical family members) must not need router-model knowledge or router settings. Stop the UPnP-first implementation path pending resolution of this conflict with the earlier strict no-intermediary requirement. Do not proceed into gateway-specific setup or silently introduce a relay.
- Current baseline: 17 Companion Node tests PASS; 2 direct Rust TLS/cancellation tests PASS. Historical relay tests are preservation checks, not evidence of default relay usage.
- One bounded read-only SSDP probe returned no responses. This does not distinguish disabled UPnP, filtering, or unsupported hardware. No mapping, firewall change, certificate issuance, app restart or deployment occurred.
- In-progress changes preserved: pinned igd-next/instant-acme dependencies and resolved Cargo.lock; remoteGeneration adds pre-await submission guard and retains admission for ambiguous/unknown outcomes. These edits are NOT yet tested or complete; do not describe them as shipped. No native setup implementation was added.
- Overview packet still exceeds budget (104671 characters versus24000); targeted reads used. Unrelated dirty files preserved.

## Next action

Resolve product constraint honestly: universal low-friction across-network operation needs coordination and, on restrictive networks, encrypted relay fallback; direct-only without any intermediary cannot guarantee this. Read actual current changes before resuming. Do not discard dependency/guard changes or build/deploy the incomplete branch automatically.
