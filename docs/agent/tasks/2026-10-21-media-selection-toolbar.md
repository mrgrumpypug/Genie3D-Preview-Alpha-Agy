# Media selection toolbar and explicit selection

- Status: complete
- Updated: 2026-10-21
- Owner: Codex
- Goal: selection pill above import/view controls; plain media card click leaves selection unchanged in list/grid/sidebar/expanded view.
- Scope: ProjectHubContent.tsx, WorkspaceShell.css, mediaLibraryInteractions.ts, focused tests and documentation. Preserve hold/sweep, marquee, circles, modifier/keyboard selection, project opening and native group drag.
- Baseline: main; existing installer-feedback/dev-shortcut documentation changes retained. No overlapping source writer recorded in latest notes.
- Acceptance: focused media/library tests and production build; user owns native visual acceptance. No restart or UI automation.
- Next: implement bounded toolbar and click changes, verify and update context/checkpoint.

## Completed validation
- PASS: node --test --test-isolation=none genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/library-browser-controls.test.mjs genie3d-app/tests/project-library.test.mjs (34 tests).
- PASS: npm run build --prefix genie3d-app (existing browser-module/chunk warnings).
- PASS: python scripts/agent_context.py refresh; python scripts/agent_context.py check (269 fingerprints); git diff --check.
- Reviewed maintained architecture/operations, updated state/changelog and append-only agent notes. No app launch, restart, UI automation, media mutation or owned process.
- Next: user native visual acceptance; scoped code/task/context Guardian checkpoint. Shared documentation retains unrelated pre-existing edits and is excluded from this commit.
