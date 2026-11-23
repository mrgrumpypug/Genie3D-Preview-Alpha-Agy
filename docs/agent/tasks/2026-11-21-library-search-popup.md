# Library search popup

- Status: complete
- Updated: 2026-11-21
- Owner: Codex (search popup chat)
- Goal: Media Library-sized search popup with upper-left magnifier/search and centered All / Media Library / Projects segmented pill; working cross-library filtering and existing item actions.
- Scope: ProjectHubContent, shared expanded-dialog header, scoped search CSS. No backend/native/session scheduler changes.
- Shared files: genie3d-app/src/components/Shell/ProjectHubContent.tsx, LibraryBrowserControls.tsx, WorkspaceShell.css; all contain pre-existing changes. Preserve project-session queue work.
- Baseline: main, extensively dirty workspace. Read MANDATORY, handoff, latest updates, state/index/operations and task workflow. Overview packet fails its existing size limit; used narrow direct reads instead.

## Checkpoints

- Follow-up: remove redundant small collapse/close icon from expanded library toolbars, retaining sidebar expand buttons and the main corner cross. Scope shared LibraryViewControls rendering only; verify existing browser flow and toolbar controls.
- Implemented: expanded LibraryViewControls render only sort/list/grid; sidebar retains expand. Existing browser verification confirms no secondary close controls, exactly one corner close button and three controls per library toolbar. Projects screenshot inspected. Six browser groups, six existing control tests and final frontend build PASS, zeroJS errors. Context check exit1 retains inherited drift/stale source index; output/verification/library-single-close-20261121/context-check.txt. No app/backend restart or task-owned process remains; next user review.

- Follow-up: align the popup scrollbar's top with the thumbnails. Move the current section heading/controls outside the results scroller, preserving one shared scroll owner and all media/project actions. Scope limited to existing hub layout/CSS and browser geometry verification.
- Follow-up complete: split fixed media toolbar from thumbnail content, place active section controls above the scroller, and remove the measured 16px first-image inset (scroller8 + grid2 + tile6). Retain row height by moving tile top padding to bottom. Scrollbar/first thumbnail top now match within1px at desktop All/Media and360px; screenshots inspected with actual visible scrollbars.

- Inspected existing expanded library dialogs, media selection ownership, project actions and search trigger. Reuse panels in a single mounted location to retain item behavior and ref ownership.
- User follow-up expanded scope: unify all three large library/search entrances, selecting All for Search and corresponding Media Library/Projects segment for their expand controls. Implemented one shared mounted dialog, independent query, cross-library filtering including live sessions, preserved media selection/import/actions and project open/sort/view/actions.
- Header uses the same glass dialog, compact left search and centered segmented pill; 760px breakpoint moves pill to second row. Desktop and 360px screenshots inspected. Arrow/Home/End segment navigation and entry-specific focus return retained. Item action wrappers now let Tab reach the existing modal focus containment.

## Validation

- Follow-up PASS: `node scripts/diagnostics/library_search_verify.mjs output/verification/library-search-scrollbar-20261121` — existing six grouped flows plus strict <=1px scrollbar/image alignment, actual overflow scrolling and fixed toolbar position in All/Media/narrow views, zeroJS errors. Initial geometry check caught the remaining16px inset; final pass fixes it. Frontend build PASS. Context check exit1 retains inherited broad source drift/stale index; report in same output directory. No task-owned process remains.

- PASS: `npm run build --prefix genie3d-app`, including final rerun after keyboard/filter edits. Existing manifold externalization/chunk-size warnings only.
- PASS: `node --test --test-isolation=none tests/library-browser-controls.test.mjs tests/project-library.test.mjs tests/media-library-interactions.test.mjs tests/media-selection-gesture.test.mjs` from genie3d-app: 37 checks.
- PASS: `node scripts/diagnostics/library_search_verify.mjs`: six grouped actual-component checks, zero JavaScript errors. Covers three entrances/initial segments, focus/return, both-library case-insensitive search, scope/query retention, empty/clear, arrow navigation, centered desktop pill, 360px containment, media/project Tab wrapping and saved-project open. Synthetic assets/API only. Screenshots/report in output/verification/library-search-20261121.
- Browser harness initial Vite attempts timed out on navigation; switched to existing static esbuild fixture pattern, final checks pass. Initial Tab assertion used the Close button rather than last item; corrected fixture and exposed/fixed the actual item-options Tab propagation issue.
- Focused oxlint exit0 retains two pre-existing shared ProjectHubContent warnings (FolderSubject effect and media gesture refs); new header/dialog clean. React checklist applied: typed small header, labeled pressed buttons/searchbox, controlled query, cleanup and focus lifecycle, one panel mount/ref owner.
- Context check exit1 retains broad inherited source drift/stale generated index. Full result: output/verification/library-search-20261121/context-check.txt. No broad refresh.
- Native visual acceptance unrun; no app/backend/model restart or live user data mutation.

## Recovery / next action

- User review. Browser fixture/static server/final build have exited; no task-owned live process remains. Scoped private-index Guardian checkpoint follows; it preserves pre-existing edits in touched shared files without moving main/shared index.

- Guardian checkpoint: refs/autosave/library-search-20261121-181638 (1dd365d32364dab3d1de0daa79903e8cd33d7fd6). Named files via private index; main/shared index untouched. Includes pre-existing shared-file edits.

- Follow-up Guardian checkpoint: refs/autosave/library-scrollbar-20261121 (5a3c6a22d5acabef3813a24d112fee5e60c4f6ad). Private index; main/shared index unchanged; pre-existing shared edits included.

- Single-close Guardian checkpoint: refs/autosave/library-single-close-20261121 (45fe14cf270d5bc95c0d679cda71a997877fe516). Private index; main/shared index untouched, existing shared edits preserved.
