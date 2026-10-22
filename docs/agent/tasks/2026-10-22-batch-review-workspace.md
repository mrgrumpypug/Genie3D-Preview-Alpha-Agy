# Batch review using the editor layout

- Owner: Codex
- Status: complete
- Updated: 2026-10-22
- Objective: Implement approved large-preview/filmstrip image review, prompt composer/cards, shared right settings, bounded grid, existing queue actions, and session draft retention. Preserve corner popup and one-object editor.
- Scope: new frontend batch review model/components/styles/tests and bounded App/DropZone integration; existing preview route/atomic worker thumbnail publication; usage/STATE/changelog/shared append-only updates. No API schema/model-loading changes.
- Baseline: main6fdd719 plus completed, uncommitted omnibox/copy/explorer work. App/DropZone/BatchWorkspace and shared docs already changed; preserve those edits. Reviewed current source and latest owners' complete task records/updates.
- Acceptance: no upload/generation until Start; image/prompt routing; exclude/inspect/grid; counts/settings; bounded previews/pages48; start/progress/cancel/resume/retry/open child; browser responsive/keyboard checks and frontend tests/build/context.

## Decisions / checkpoints

- Separate session-owned draft outside project store. Existing popup remains unchanged. Reuse GeometrySettingsControls and normal editor visual presentation, not SegmentView's project/mask lifecycle.
- Review stays mounted when returning to input, allowing an active queue/import to remain owned; UI and preview nodes hide/unmount. Group/item IDs and server state remain authoritative after submission.
- Parallel recommendation and admission remain existing API behavior. No new inference runs needed for this frontend change.
- Source inspection found live prompt previews were unavailable until completion. Scope extended narrowly to batch_worker.py atomic bounded preview publication after concept/isolation and batch_routes.py existing preview endpoint fallback to the current attempt. No API schema/model lifecycle changes.

## Validation / next action

- Implemented session draft; image/prompt omnibox + paste/picker routing; review/filmstrip/grid pages48; shared sidebar; prompt cards/counts; live group polling/actions/child opening; atomic current-attempt preview.
- `npm run build` PASS (existing externalized node:module/large-chunk notices).
- `node --test --test-isolation=none tests/batch-review.test.mjs tests/batch-processing.test.mjs tests/multiview-submission.test.mjs tests/project-explorer.test.mjs tests/library-browser-controls.test.mjs` PASS42 (10 new review checks). Tests include5000 File refs, no draft IO, prompt/single-object isolation, exclusion/settings submission, double starts, upload interruption, cancel/resume/retry errors, bounded polling/resource notice and2-decode cleanup.
- `venv/Scripts/python.exe -m unittest tests.test_batch_processing` PASS27. Inference explicitly mocked. Current-attempt preview HTTP coverage checks atomic replace, size bound, regeneration and no stale prior-attempt leak. Initial misplaced original assertions and VM fixture scope/cross-realm expectations corrected; final runs pass.
- Targeted oxlint reports0 errors and5 advisory react(set-state-in-effect) warnings for URL/session synchronization. Reviewed hooks/accessibility/resource lifecycles; no unrelated lint cleanup.
- Browser using50 synthetic PNGs: first preview,48 cards/9 loaded thumbnails, page2=2 cards, exclude50→49, select49/zoom125%, Back/return selection, prompt counts3+2/add/edit/empty validation,800px settings overlay/focus trap/Escape PASS. No Start clicked. Screenshots under output/verification/batch-review-20261022/. Browser escape attempt on nonfocusable aside failed as a tool action; retry on focused button passed without generation.
- Source guard prevents Batch prompt typing from renaming the one-object project. Clean-load browser prompt test confirms unchanged Genie3D Preview Alpha title, review visible and zero console errors. Prior temporary tab logged expected HMR dependency-array warnings while hooks were being edited; fresh load is clean.
- Final context check PASS288 after reviewed docs refresh; diff check PASS. Corner popup open/close and return to retained7-model prompt draft PASS. Viewport reset and both temporary browser tabs closed. Backend live-preview support needs the updated API at its next normal startup; API/app not restarted. Real GPU/native loaded-model flow not rerun for this frontend change.

## Completion / recovery

- No owned process remains. Source/UI behavior is implemented and internally/browser verified. Next optional user/native visual acceptance and normal API restart to activate running concept previews.
- Scoped component/worker/route/test checkpoint excludes shared App/DropZone integration and shared docs that already contained completed Gemini/copy/explorer work; those integrations remain present and verified in the working tree. Preserve them. Do not overwrite shared files from HEAD when resuming.
- After restart, durable groups remain reachable through the original popup/project library; unsubmitted review drafts intentionally last only for the current app session.
