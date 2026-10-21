# Shared sidebar behavior for expanded views

- Status: complete
- Owner: Codex
- Updated: 2026-10-22
- Goal: expanded views temporarily collapse sidebar until close/back; restore previous requested sidebar state. Apply globally to current expanded library/project views and existing Save & Export full view.
- Scope: shared expanded-view lifecycle hook/store, App navigation derivation, ExpandedLibraryDialog, hover-preview visibility/lifetime, focused tests and docs. No backend/model/user-data changes.
- Baseline: main with pre-existing shared installer/shortcut documentation edits retained; source clean. Existing App special-case SaveExport collapse/restore superseded by shared policy.
- Design: reference-counted expanded-view leases; derive effective navigation visibility from requested state and active leases without overwriting preference. Cleanup idempotent for nested/StrictMode/unmount close/back. Keep hover preview owner mounted but visually hidden during expansion; guard delayed/outside dismissals so portal stays alive.
- Acceptance: lifecycle tests for open/closed preference,nested/idempotent disposal,dialog registration/close cleanup; existing library/media checks; build/context/diff. Native visual acceptance user-owned. No restart/UI automation.
- Next: implement shared hook and integrate, then validate. React checklist applies to multiple TSX changes.

## Validation / completion
- PASS node --test --test-isolation=none genie3d-app/tests/expanded-view-sidebar.test.mjs genie3d-app/tests/library-browser-controls.test.mjs genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs (34).
- Covers open/closed preference,overlap,idempotent release,StrictMode mount/cleanup,dialog registration,hover owner visibility and delayed/outside dismissal guards.
- PASS npm run build --prefix genie3d-app (existing module/chunk warnings only).
- PASS python scripts/agent_context.py refresh; python scripts/agent_context.py check (270 fingerprints); git diff --check.
- React checklist reviewed: primitive store selectors,stable acquire/effect dependencies,unconditional hook calls,idempotent cleanup,existing focus trap/Escape/return focus preserved,hidden hover content retains portal owner,handlers read current store to avoid stale timers. No extra dependencies or inference work.
- Architecture/operations/state/changelog and shared update log maintained. Shared pre-existing docs excluded from scoped code/test/task/context checkpoint.
- No app/backend restart,UI automation,user-media writes or owned process. Native visual acceptance remains pending user. Next: verify expand/close/back from sidebar and hover preview; future expanded menus register useExpandedView.
