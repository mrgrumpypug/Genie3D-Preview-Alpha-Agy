# Companion compact composer and native delivery
Owner: Codex. 2026-10-26. Status: active.

Objective: make the iOS composer visually follow the desktop omnibox with small inline thumbnails; preserve existing workspace revision, selection, upload and pairing behavior. Confirm current system tab presentation and expose a build identifier so the installed app can be matched to its public IPA. Align mobile clients where feasible.

Baseline: root main has extensive unrelated changes; Companion codex/companion-workspace clean at bf00a68; Pages main clean at 8d50faf. Pre-edit archive C:/Users/filip/Genie3D-safety-archives/companion-omnibox-20261026-203525.zip, 93 files CRC and SHA256 verified. Previous native SDK 26.2 IPA uses iOS 17 minimum; no UIDesignRequiresCompatibility opt-out found. User reports installed app shows old tab labels on iOS 27; actual installed build unknown.

Scope: Companion SwiftUI composer/settings/build metadata and relevant UI verification; coordinate PWA and Android composer appearance as practical; existing public download delivery, docs. Preserve direct transport, pipeline, unrelated modifications. No physical-device or signed release claims without evidence.

Acceptance: compact desktop-like omnibox with small thumbnails and working authoritative actions; no unsaved draft generation; native system TabView on iOS 26+ and compatible iOS 17; identifiable native build; verified new artifacts and browser/native tests as available. Confirm public artifact and webpage hashes; explicitly identify signing and device verification limits.

Next: implement UI and identity, then native CI and visual evidence.

## Implementation checkpoint
- Private source commits 4dfb7a2 (iOS compact composer/build identifier), 681485e (PWA/Android compact composers), 4f9c5b7 (corrects UI test query). Archived 93 modified/untracked files before edits. Desktop source left unchanged; root browser diagnostic selectors updated for compact UI.
- PWA build PASS; browser direct P2P fixture PASS including exact photos, staging distinction, conflict, reconnect, mask and synthetic result, with generation callback stubbed. Thirteen authority/PWA checks PASS. Context check exit1 on pre-existing source/index drift.
- First iOS run40388226404: release build PASS, first simulator navigation PASS, but populated-composer test failed container accessibility query even though both thumbnail accessibility labels existed. Fixed test to assert the actual thumbnail control; rerun40388693627 in progress. Android build40388590781 in progress.
- Next: inspect fresh iOS screenshots/current and older coverage; publish and verify build-specific public artifacts and PWA. Physical native pairing and actual iOS27 glass animation remain unverified.

## Verified publication
- iOS run40388693627 SUCCESS, source4f9c5b7: actual native navigation and populated synthetic composer tests pass on iOS26 and iOS18 simulators; inspected current screenshot. Earlier run40388226404 release built but test failed due to incorrect container accessibility query, corrected before successful rerun. IPA checked: SDK iphoneos26.2, iOS17 minimum, CFBundleVersion2026102601, no compatibility-mode opt-out.
- Android run40388590781 SUCCESS, source681485e. PWA build from source6636873 PASS, direct browser flow PASS; synthetic photo fixture and stubbed generation, no real GPU result. 13 focused tests PASS. Context check exit1 for pre-existing broad source/index drift.
- Public release https://github.com/mrgrumpypug/Genie3D-Companion-Pages/releases/tag/companion-compact-2026102601 provides unsigned IPA, debug APK, synthetic screenshots/checksums. Anonymous downloads of IPA/APK/current screenshot match SHA256. Live Pages deployment40389597922 at e671fc1 SUCCESS; download page and PWA index/JS/CSS checked against built hashes.
- iOS physical installation, iOS27 glass animation, pairing/real generation, Android physical UI and release signing remain outstanding. Existing desktop checkout integration required. Existing direct application transport and Nostr/STUN discovery unchanged. Desktop DropZone exposes staged inputs but not its transient thumbnail selection as remote action.
- Native test screenshots and local artifacts retained at C:/Users/filip/Genie3D-safety-archives/companion-compact-20261026. Initial unrelated work archived at companion-omnibox-20261026-203525.zip. Root browser diagnostic changed to match compact accessible controls.
Next: user installs signed/provisioned build and confirms Settings shows 2.0.0 (2026102601); test glass interaction and real paired desktop workflow on the physical device.
