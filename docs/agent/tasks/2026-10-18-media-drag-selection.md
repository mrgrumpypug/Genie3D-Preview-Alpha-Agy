# 2026-10-18-media-drag-selection

- Status: complete
- Owner: Codex
- Goal: restore hold-and-sweep photo selection and usable desktop-style marquee in sidebar and expanded media library.
- Scope: media gesture hook/helpers, ProjectHubContent, bounded CSS, focused behavioral tests/docs. Preserve selected-group Omnibox drag, normal click/modifiers/double-click, source metadata and user media.
- Baseline: clean77472d9 on codex/independent-recovery-20261017; latest handoff/updates and prior media task reviewed; no narrower source AGENTS.
- Findings: card drag starts native transfer for all cards; prior task explicitly removed brush selection. Marquee excludes every card and checkbox, leaving narrow gutters only. Selection toolbar appearing/disappearing changes surface origin mid-gesture; current rectangle start uses old coordinates and no final release sample.
- Decision: sweep from unselected card or selection circle; selected-card body retains native group drag. Blank gutter starts marquee; stable reserved selection-toolbar slot; capture/global gesture cleanup and scroll-aware hit testing.
- Validation planned: real pointer state machine tests with fake geometry/event targets; frontend build; browser pointer interactions in both layouts with no user-file mutation. No app/backend restart.
- Next: implement bounded gesture controller and integrate, reproduce and verify.

## Implementation checkpoint
- Gesture controller integrated; build and17 media/project checks PASS. Shared surface reserves toolbar space and provides16px gutters; native drag starts from selected bodies, check circles sweep add/remove. Browser synthetic-media fixture uses actual ProjectHubContent/store/CSS with refresh disabled; temporary fixture/tab must be removed after validation. Next real pointer verification.


## Final validation / completion
- PASS18: node --test --test-isolation=none genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/project-library.test.mjs. Actual controller executed against pointer/capture/scroll geometry; covers fast skipped cards, additive selection, deselection, trailing click suppression, shrinking/final-sample marquee, content scroll offsets, edge autoscroll and cancellation cleanup. Existing modifier and group-transfer checks retained.
- PASS production frontend build (npm run build --prefix genie3d-app); existing manifold externalization/chunk warnings only. React review confirms gesture resources dispose on unmount/view changes, fresh store selection reads, accessible native click/keyboard controls and no new dependencies.
- Actual browser mouse gestures on the real ProjectHubContent/store/CSS with12 synthetic photos and refresh disabled: sidebar list sweep selects1–4; native selected-card drag carries the exact four-ID group; sidebar list rectangle selects1–5. Expanded grid sweep adds7–10, rectangle selects1,2,3,7,8,9, circle sweep deselects1–3. Compact grid rectangle selects1–6; normal card click replaces selection correctly. MutationObserver recorded the actual marquee DOM/style during native drags; it is removed on release. Screenshots: output/verification/media-selection-20261018/{expanded-selection,sidebar-selection}.png.
- Browser fixture/tab removed. No user media files, metadata, backend or native app changed/restarted; development Vite updates current frontend. Packaged release rebuild and native-window-specific acceptance remain unrun.
- Docs/changelog/state updated. Next documentation fingerprint check and logical Guardian source/docs checkpoint. No owned background process. User can sweep unselected cards/circles or box-select from widened blank gutters; selected bodies keep group dragging.

- Final context check PASS270 fingerprints; git diff --check PASS. Logical Git Guardian checkpoint records this complete task and all owned paths; no push requested.

- Guardian misclassified the word Restore in the initial commit title as a destructive restore command; it preserved snapshot20894f4 and aborted without changes. Retried the ordinary logical commit with an unambiguous Fix title; no destructive Git operation or confirmation bypass.

## Authorized follow-up: long-press activation feedback
- User requests that holding still selects the first image, visibly confirming sweep activation. Bounded change to gesture controller/timer tests; use350ms threshold on unselected card bodies. Keep circle clicks immediate, ordinary short clicks, marquee and selected-group native drag. Next implement cancellable timer and verify hold/release/cancel/movement cases. Clean baseline3ebf526; latest shared notes reviewed.

- Follow-up complete:21 focused tests and frontend build PASS (existing warnings only). Deterministic350ms boundary verified: first photo selected while pointer remains down, subsequent sweep includes it, release click suppressed; early release/cancel/blur/disposal prevent delayed activation. No new browser/native stationary-hold trial claimed; prior real sweep/marquee evidence retained. No owned process or runtime restart; context check and Guardian checkpoint follow.
