# Companion preview and download correction

Owner: Codex. Date: 2026-10-26. Status: in progress.

Objective: fix inaccessible native downloads and bring the PWA workspace hierarchy closer to the actual shared concept without replacing existing components, protocols or native applications.

Baseline: Companion branch codex/companion-workspace at927fccd; Pages main ata57db37; root main with preserved unrelated dirty work. All modified/untracked root files and tracked nested app/distribution files archived before edits: C:/Users/filip/Genie3D-safety-archives/companion-download-ux-20261026-153008.zip (273 files, CRC and SHA256 verified).

Evidence: both private Actions artifacts exist and are unexpired; in-app browser shows404. Public binary release assets are needed. Stable PWA root is still the older transfer UI; workspace-preview is the new implementation. Shared chat's interactive concept is disabled publicly but the original user browser renders it: compact Workspace heading/sync, omnibox input card, settings, primary action, secondary activity. Existing preview has excess connection/capture chrome.

Plan: (1) public prerelease of existing927fccd APK/unsigned IPA with exact hashes and qualifications; (2) simplify existing PWA workspace hierarchy/capture/connection presentation, preserving IDs/event listeners and authoritative state; (3) build/check existing flows and publish preview with explicit stable-root navigation; (4) verify anonymous download and live assets, update shared records.

Allowed scope: existing PWA main/style/desktopWorkspace, public compiled Pages preview/download entry, release assets, owned docs. Native functionality and protocol unchanged. Do not claim unsigned IPA installability, physical tests, or completion of overall workflow qualification.

Acceptance: anonymous public APK/IPA downloads return real binaries; preview is clearly discoverable; Workspace/actual omnibox/primary action precede secondary transfer details; focused PWA checks/build pass; authoritative protocol unaffected.

Next: create public prerelease and apply compact PWA hierarchy.

## Implementation checkpoint
- Public prerelease companion-workspace-927fccd in existing public compiled Pages repository. Anonymous urllib downloads both200 and exact SHA256 match: APK508f5d96c7a9277fec2ca3a77f3ff88cc9628bde0110466b59847707b1149e23; IPA889f8624ca2d79edfea530bc3a49311d4bb446a198879e61448f8eaa354a8600. Existing native binaries reused, no native changes/rebuilds claimed.
- PWA sourcee1f6e7f: compact Workspace/project/mode/stage, actual omnibox grouping, capture inside input area, current model essentials, next action, connected details collapsed below workspace. Existing5tab navigation, styles, encryption and protocol preserved. No mock modes/previews/progress. Settings links public test release.
- PWA TypeScript/Vite buildPASS;2 existing PWA service regressionsPASS. Browser qualification rerunPASS after final markup, including assertions for Workspace heading, actual prompt and capture inside omnibox, collapsed connected details; actual direct WebRTC synchronization/conflict/staging/mask controls/download and bundled native engine controlsPASS. Synthetic preview/backend callback remains stubbed; physical tests not run.
- Pages165bfce contains updated workspace-preview/source hashes, stable-root link to preview/download page. Previous root runtime/bundles preserved. Deployment verification pending.
- Workflow diagnostic touched only owned script; no desktop/application protocol edits this follow-up. Overall prior physical/signing/generation qualification remains outstanding.
Next: verify Pages deployment/live assets and public download page; record context check and completion.

## Final validation / handoff
Status: this scoped preview/download correction complete; overall Companion physical/workflow acceptance still pending.
- Pages deployment40341210802SUCCESS at165bfce. Live preview BUILD sourcee1f6e7f, HTML/CSS/JS hashes exact-match tested local build. Anonymous root banner/download page verified and downloads page rendered in browser. Both binary downloads200/exact-hash without credentials.
- Root context checkFAILED for broad pre-existing source/index drift (same existing drift class); no global refresh. Nested source and distribution worktrees clean. No native source changes this follow-up:927fccd binaries intentionally reused.
- Next product action: black-box updated desktop + workspace-preview + APK; signed iOS installation and physical cellular/native/real-pipeline acceptance remain outstanding in prior task. Manual batch/multiview subject refinement and independent XYZ/mesh inspector gaps remain. Concept visuals are a reference, not evidence unsupported controls work.
