# Shared expanded toolbar search

- Status: complete
- Owner: Codex
- Updated: 2026-10-22
- Goal: expanded views have sidebar-styled search at far left of icon toolbar; working name filtering in Media Library and Projects,shared reusable design for future expanded menus.
- Scope: LibraryBrowserControls,ProjectHubContent,libraryView helper,CSS,focused tests and docs. Preserve sidebar,selection,sort,import,expanded lifecycle.
- Baseline: main; unrelated shared installer/shortcut docs retained. No overlapping source work recorded.
- Decisions: reusable ExpandedViewToolbar with controlled accessible search/clear,left field and right actions/icons. Projects existing query; media own query only applied when expanded; immutable trimmed case-insensitive name filtering before sorting; displayed IDs continue driving selection/drag. No-result state; update scroll fades when displayed count changes.
- Acceptance: filter/toolbar callback/clear/integration checks,existing media/lifecycle tests,frontend build,context/diff. User owns visual acceptance; no UI automation/restart/media writes.
- Next: implement,test,React review,docs/checkpoint.

## Completion / validation
- PASS final node --test --test-isolation=none genie3d-app/tests/library-browser-controls.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/expanded-view-sidebar.test.mjs genie3d-app/tests/project-library.test.mjs (41).
- First run40/41: strict equality compared VM-created array prototype to host array. Normalized host test array; product behavior unchanged. Final41/41 pass.
- PASS npm run build --prefix genie3d-app (existing module/chunk warnings),context refresh/check270,diff check.
- React checklist reviewed controlled accessible search,button labels/focus,stable memo dependencies,immutable filtering,displayed selection order,conditional rendering without conditional hooks,shared import handler and flexible toolbar wrapping. No new dependency.
- Architecture/state/operations/changelog and update log maintained; scoped source/test/task/context checkpoint excludes shared pre-existing docs.
- No UI automation,restart,backend/model/media writes or owned process. Next user native visual acceptance; future expanded browsers reuse ExpandedViewToolbar.
