# Companion authoritative workspace — 2026-10-25
Owner: Codex (single implementation owner)
Status: active, audited baseline; implementation in progress.

## Objective / allowed scope
Extend existing desktop React state and encrypted protocol plus PWA, SwiftUI and Compose clients to review and edit the same desktop workspace. Preserve pairing, transfer controls, pipeline, navigation and unrelated changes. No new network services or dependencies.

## Preservation
Verified external ZIP C:/Users/filip/Genie3D-safety-archives/companion-workspace-20261025-204354.zip: 241 files, CRC and per-entry SHA256 verified. Includes root modified/untracked files and both companion repositories' tracked source. No reset/clean/recovery.

## Audit / implementation plan
1. Existing transport authenticates encrypted commands and deduplicates envelopes. Existing generation adapter instead remembers received photos and submits hardcoded settings: not omnibox state. DropZone owns draft prompt/files locally; SegmentView owns mask and settings; App owns active view/job; project store owns project/history/results. Adapt these owners, do not introduce another generation pipeline.
2. Add bounded versioned workspace contract, authoritative revision/conflict checks, operation deduplication before awaits, direct-channel-only workspace dispatch and bounded previews. Publish actual current owners and invoke their existing callbacks. Received files require explicit staging.
3. Evolve Home in all three clients using the same contract and named controls, refresh on connection/reconnect and periodically over the paired channel; preserve unsaved edits and display conflicts. Remove legacy received-photo generation buttons from workflow.
4. Expose only implemented stage actions and actual result/job/export capabilities. Missing remote mask/post-processing support must be explicit, never simulated. Extend real tools where practical.
5. Focused synchronization/security/retry tests, PWA build and native CI if available; document SDK/device gaps, update shared notes/changelog and context check.

## Architecture evidence / constraints
Current PeerDesktop uses existing public Nostr discovery and STUN; encrypted RPC fallback also exists over Nostr. Direct peer traffic must be distinguished from that fallback. New workspace commands must not use fallback; retain established negotiation. Static Pages is distribution only. No universal cellular reachability claim.

## Acceptance checklist
- [ ] Actual project/prompt/staged images/selection/settings visible in three clients.
- [ ] Mobile acknowledgement, stale-revision conflicts, desktop and multi-client propagation.
- [ ] Upload receipt distinct from staging; selected IDs validated before actions.
- [ ] Real text/image/batch stages and guarded generation via existing callbacks.
- [ ] Actual jobs/results and functioning export/post-processing only.
- [ ] Initial/reconnect reconciliation; disconnected distinct from failed job.
- [ ] Existing pairing/transfers and platform builds/checks.
- [ ] Physical devices tested (unavailable until evidenced).

## Touched files / tests
Pending implementation. Baseline existing source has extensive unrelated modifications; do not stage broad files indiscriminately.

## Next concrete action
Finish targeted audit of stage callbacks, native bridge and screens, then implement shared authoritative controller and desktop bindings before client UI.

## Checkpoint — shared contract and all client bindings
Added workspaceProtocol/workspaceDesktop/useCompanionWorkspace/useWorkspaceJob and focused test. Extended existing DropZone, SegmentView, App, BatchReviewWorkspace and encrypted dispatch; all client Home implementations and shared native bridge updated. PWA production build passes;5 workspace tests and2 existing PWA regressions pass. Desktop TypeScript initial pass; rerun pending. New workspace/current-client uploads require direct channel; legacy fallback retained only for compatibility and negotiation. Existing native CSP blocked configured WSS endpoints; allowlist corrected.

Remaining: native CI compile, real React/PWA browser integration, resolve admission/acknowledgement edge cases, full focused regression, result preview/export provenance, mobile multi-view tooling gaps, physical device/network tests, docs/context check. No claim of completed release. Next: checkpoint private Companion branch and dispatch existing native build workflows.

## Workspace implementation / verification checkpoint
- Desktop production frontend TypeScript/Vite PASS (existing manifold browser-external/chunk-size warnings only). Extended Node suite81PASS, then new >1024-chunk replay-window regressionPASS (11 workspace checks total). Existing batch/multi-view callback harnesses now inject the actual controller; initial8 harness failures were missing the new dependency, then all81 passed. Python status-route testPASS executing actual extracted route with a synthetic job (module invocation conflicted with installed tests namespace; direct file invocation passed).
- Actual DropZone + SegmentView, production PWA, two paired browser contexts and actual WebRTC PASS: acknowledged edits, stale conflict without overwrite, second companion state, exact PNG transfer, receipt versus staging, previews, reload/reconnect, existing mask canvas/history/confirmed settings. Real backend generation callback is deliberately stubbed; this does not prove GPU generation.
- Real P2P verified GLB download/browser save PASS using an exported synthetic cube, not a user-generated mesh. Bundled native engine with its actual CSP PASS pairing, actual original PNG bytes/progress, pause/resume/cancel, protected final commit in another browser context. This qualifies shared JavaScript, not device WebViews/native UI.
- CI sourceccb1bde iOS40231311953 and Android40231314290 SUCCESS, including download screens. Source857bb9c iOS40232516254 and Android40232518385 SUCCESS, including native transfer controls/photo byte preservation/projects. Small final shared/native changes require final build verification.
- No app/API/model restart or real GPU job. Native SDKs absent locally; GitHub SDK builds used. iOS IPA unsigned; signing/provisioning/PAL acceptance unproven.
- Context check exit1 for pre-existing broad source/index drift plus this task's edits. No broad refresh (CLI has no scoped option).

Remaining acceptance: physical iOS/Android controls and save UI, real GPU text/image/batch job + progress + result/post-processing/export, actual installed-device/cellular interruption/recovery, native visual parity. Manual multi-view/batch subject reselection stays desktop-only; phone can review inputs and supported settings/start existing jobs. XYZ physical sizing/independent mesh inspector are not available desktop capabilities; no simulated controls added.
Next: final native/PWA CI, publish isolated static preview (stable root preserved), scoped Guardian checkpoint + owned diff against archived baseline, final evidence/status report.

## Final implementation checkpoint / release evidence
Status: implementation ready for black-box qualification; overall acceptance NOT complete.

- Source branch: Genie3D-Companion codex/companion-workspace,927fccd49a36d4073c520d3fc25f41f531198b2e. Existing main/native applications preserved; no regeneration of app projects.
- Final desktop production frontend buildPASS.82 Node workspace/transport/batch/multiview/history/library checksPASS;2 PWA checksPASS;1 actual status-route contract testPASS (85 total). Native engine and React/PWA browser fixturePASS, including real WebRTC, synchronization/conflicts, mask/callback settings, exact bytes, downloads and shared native controls. Backend generation remains stubbed in the browser fixture.
- Final CI927fccd: iOS40233451432SUCCESS; Android40233454058SUCCESS; PWA40233456673SUCCESS; integration40233459046SUCCESS. Android debug artifact12614290773; unsigned iOS artifact12613323625. These are build artifacts, not installed-device acceptance or Apple signing/PAL distribution.
- Static isolated preview: https://mrgrumpypug.github.io/Genie3D-Companion-Pages/workspace-preview/ — Pages commita57db373ddb709f325dad0e805cbc75200844815, deployment40233562467SUCCESS. Live index-D2Lq3IHu.js exact SHA256 matches local tested build/source927fccd; stable root still index-CavsjTFA.js. Preview requires the updated desktop checkout; no packaged desktop installer produced.
- Root integrations remain in the existing dirty working tree to avoid committing unrelated Antigravity changes. Scoped owned diff: C:/Users/filip/Genie3D-safety-archives/companion-authoritative-workspace-owned-20261025.patch. Current owned-source backup: C:/Users/filip/Genie3D-safety-archives/companion-authoritative-current-20261025-220334.zip (27 files, ZIP verified). Independent comparison against the initial archive foundZERO changes to original modified/untracked files outside the owned scope. Private Companion source is checkpointed/pushed through Git Guardian; root task checkpoint next.
- Context check remainsFAILED for broad existing source/index drift plus owned edits; no broad refresh. Production build has existing manifold node:module externalization and bundle-size warnings only.

## Required next acceptance / genuine gaps
1. Use updated desktop checkout + static preview / built APK / appropriately signed iOS app. Test actual phone/tablet P2P over Wi-Fi and cellular, including interruptions/reconnect/revocation and OS file saving. No universal network reachability claim: existing Nostr discovery/STUN dependencies remain; current workflow data and heartbeat require a direct path.
2. Real text→proposal→mask→3D, image→mask→3D and individual batch generation, real progress/terminal states, existing result regeneration/post-processing, actual desktop exports/slicer launch and downloaded GLB. No real GPU job or model/API restart performed in this task.
3. Native visual/accessibility/reduced-motion/keyboard/safe-area qualification remains unrun on physical devices. Native controls are platform components; system TabView retained.
4. Manual multi-view/batch subject reselection remains desktop-only; phone review/settings/start and single-image mask brush work. Independent XYZ sizing/mesh-inspection flows are not exposed by this Companion contract. Existing export units/repair/auto-level and generation enhancement flags are available; no fake controls.
5. iOS signing/provisioning and AltStore PAL notarization/public distribution are outstanding. Current IPA is unsigned.

Do not mark the overall goal complete until the above physical/real-pipeline evidence exists. Resume from this record; do not repeat the completed audit/architecture detours or replace the transport.
