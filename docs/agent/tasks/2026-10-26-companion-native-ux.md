# Companion native workspace UX and iOS appearance
Owner: Codex. Status: implementation in progress. Date: 2026-10-26.

Objective: implement approved UX correction across SwiftUI, Compose and PWA. Five tabs Workspace/Capture/Projects/Activity/Settings. One iOS app, iOS17 minimum; new SDK/system Liquid Glass on iOS26, native older-system appearance on older supported OS. Preserve paired direct workflow and existing desktop callbacks.

Baseline: rootmain dirty (unrelated work preserved); private Companion codex/companion-workspace e1f6e7f; Pagesmain165bfce. Verified external pre-edit ZIP companion-native-ux dated20261026, full path recorded by tool output; all modified/untracked root files and tracked nested source/distribution archived with SHA256/CRC.

Plan: update iOS CI SDK and simulator qualification; replace native Home administrative List with desktop-like omnibox/compact project/status, intake tray, stage-focused content and prominent next action; coordinate Compose/PWA navigation/presentation; extend only existing desktop controls missing from workspace contract; verify direct synchronization and native builds, publish public artifacts/preview with precise device/signing gaps.

Scope: Companion native/web UI, existing shared workspace types, desktop DropZone workspace binding and focused tests, CI, documentation and compiled public distribution. No new transport/services/pipeline changes. Archive initial state before modifications, use Guardian scoped checkpoints.

Acceptance: actual native TabView using iOS26SDK and old OS compatibility; five consistent tabs; prompt/selected thumbnails/model/settings/action dominate; separate received intake; direct state/ack/conflicts retained; functioning previews and actual stage actions; all available checks/builds and public downloads verified. Do not claim physical device or real GPU acceptance without evidence.

Next: implement SDK change and native/PWA workspace hierarchy, run focused checks.

## First native checkpoint
- Pre-edit archive: C:/Users/filip/Genie3D-safety-archives/companion-native-ux-20261026-170501.zip,276files SHA256/CRC verified.
- iOS4866582 build40356135117SUCCESS: currentSDK/Native TabView + ScrollView workspace; actual XCUITest5tabs navigationPASS on iOS26.2/iPhone17Pro and iOS18.6/iPhone16Pro. Coverage artifacts retrieved. These are unpaired simulator navigation checks, not physical pairing/workflow acceptance.
- Androidb2ef01d build40356456056SUCCESS; Compose workspace and preserved drafts/state holder.
- Root desktop bindings: received intake now registers bounded previews; existing ModelPicker publishes only installed/supported legacy options; current nonlegacy model label matches desktop; existing remove/batch callbacks exposed compatibly. No pipeline/transport changes.
- Desktop buildPASS;52 relevant authority/batch/multiview/transfer/PWA checksPASS. Actual direct browser synchronization/conflict/staging/received preview/mask/download/native-engine qualificationPASS before latest activity-only additions.
- Source db84ccd adds visual PWA intake/five tabs, dirty-prompt generation guard, actual job Activity across clients; final native runs40357210891/40357216517 in progress. Final qualification will export native screenshots and logSDK/minimumOS.
- Applied React checklist: hooks remain unconditional, options callback memoized/deduplicated, no additional network fetch or design dependency introduced.
Next: final browser run + native artifact evidence, public distribution and docs.

## Final implementation and verification
Status: implementation delivered; required physical/real-pipeline qualification remains pending.
- Native built sourcece95a9a4dc929ee653ea54c20137c00482a13cdc. Final iOS40358207687SUCCESS (unsigned device app and real five-tab UI navigation + screenshots on current/older simulators); Android40358212926SUCCESS. IPA plist independently verifiedDTSDKNameiphoneos26.2 andMinimumOSVersion17.0. Earlier result-focus sourcec2ed127 native runs40357693216/40357698448 alsoSUCCESS. Same app uses actual new/old native system navigation, no custom glass imitation.
- Final exported screenshots in output/verification/companion-ios-current-ce95a9a.png and companion-ios-older-ce95a9a.png; inspected both actual native bars. These are fresh/unpaired simulator screens. Screenshot manifests report system major26/18; runner inventories label available runtimes26.2/18.6. Do not imply paired native workflow was exercised.
- Final PWA sourcebf00a68b2b6d23102d92656ad7225f2225932674 (later docs/link-only commits after native source); TypeScript/VitePASS. Final actual direct browser fixturePASS, including dirty-prompt launch disable, actual two-client sync/conflict, received thumbnails before staging, exact bytes, mask bindings, real command/download transport and bundled native engine controls. Generation callback remains stubbed.52 focused/regressionchecksPASS; desktop frontend buildPASS.
- Public prerelease https://github.com/mrgrumpypug/Genie3D-Companion-Pages/releases/tag/companion-native-ux-ce95a9a contains APK/unsignedIPA/checksums/newer+older native screenshots. Anonymous downloads200/exact SHA256 verified for all4binary/image files. APKa5219ef5a0dfcd69911772981111aa9ba453804fb0805486980083de8c58dfad; IPA841e92ff0abea126c26cfcd383498270cee0e8ba2bfa3c3932af94fa9e29e098.
- Pages8d50faf updates preview and current public download page; live deployment verification next. Stable root transfer app preserved with preview/download links. Existing desktop runs debug app with dev listener1420; no app/API restart performed. Updated desktop bindings are necessary for received previews and new input actions.
- Context checkexit1 for broad existing source/index drift including owned additions; no global refresh. Independently compared initial archived root files:ZERO original files outside owned scope changed. Root integrations remain in mixed working tree; owned patch and verified final source ZIP preserve exact owned changes without broad staging.

Remaining acceptance: physical paired iOS/Android UX and accessibility/keyboard/reduced-motion/transparency, cellular interruption/recovery, real text/image/batch generation and result/export/slicer, iOS signing/PAL. Manual multi-view/batch subject reselection and independent XYZ/mesh inspector remain prior protocol gaps. No new intermediary or pipeline.
Next: verify live Pages hashes/download targets and let user test signed app/new APK against updated desktop.

Final live verification: Pages40359415694SUCCESS at8d50faf; live BUILD sourcebf00a68, HTML/CSS/JS exact SHA256 match; downloads page points to ce95a9a APK/IPA and both OS screenshots. This scoped implementation/publication is delivered. Physical/real-pipeline acceptance remains pending above.
