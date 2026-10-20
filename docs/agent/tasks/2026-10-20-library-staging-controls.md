# 2026-10-20-library-staging-controls

- Status: implementation complete; user visual/native acceptance pending
- Owner: Codex
- Goal: Omnibox drops/paste/picks remain temporary until Continue; Media Library/Projects both expose sort,list,grid,expand; expanded window uses glass material without blurred surrounding backdrop.
- Scope: DropZone intake callback, shared library controls/dialog/sort helper, ProjectHubContent integration/CSS, focused tests/docs. Preserve existing media selection/Clear behavior and explicit Import images. No deletion of previously imported media,backend/model changes or restart/UI automation.
- Baseline: clean mainbd45f9b. Mandatory,shared handoff/updates,state/workflow and relevant frontend/intake sources read. No narrower AGENTS.md.
- Findings: stageImages imports immediately; App's deliberate single/multi Continue callbacks also import. Media lacks sort; Projects lacks expand; media backdrop applies blur while dialog opaque. Use existing Continue as retention boundary; explicit library import stays immediate.
- Acceptance: stage/clear never writes library; Continue does. Both controls use same four actions and sorting follows visible media order for range/group selection. Expanded projects actually works with focus/Escape/close; backdrop unblurred,dialog glass.
- Next: implement staging boundary and shared controls/dialog with internal regression checks. User owns visual acceptance.

## Implementation checkpoint
- Omnibox stage no library write; deliberate Continue imports remain in App and explicit Import images untouched. Shared controls/dialog/sort helper integrated for both sections; existing project panel reused in actual expanded Projects view. Media selection uses sorted visible IDs.
- Initial frontend build PASS (existing warnings). Dialog uses glass effect; surrounding backdrop no blur. Next behavioral intake persistence,sorting/control callback tests and focus/source review; no visual automation.

## Validation checkpoint
- PASS49: node --test --test-isolation=none genie3d-app/tests/library-browser-controls.test.mjs genie3d-app/tests/multiview-submission.test.mjs genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/project-library.test.mjs.
- PASS final npm run build --prefix genie3d-app (existing warnings only). Tests execute actual stage callback (zero library writes),intentional Continue callbacks (retained inputs),immutable sort/visible-ID range+group behavior,identical four controls/menu callbacks for both labels,and shared modal backdrop/Escape/focus cleanup including disabled/hidden focus targets.
- Shared view controls stay available during media selection; selection actions compact into import area. React review: stable close callbacks,disposed menu/modal listeners,one mounted expand ref per browser,sorted visible order,keyboard menu/focus access. No UI automation,restart,backend/model work or existing-media deletion.
- Maintained docs updated. Next context/diff review and Guardian source/docs checkpoint; user visual/native acceptance pending.

## Completion
- Context check PASS269 fingerprints,generated index/local links/entry budget; diff check PASS. No owned process remains. New staged files persist only at intentional Continue or explicit library Import; no automatic removal of prior library entries. Source/docs ready for Guardian checkpoint. Next user checks layout/glass appearance in their app; no visual automation performed.
