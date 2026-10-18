# Project library and controlled memory cleanup

- Status: complete
- Owner: /root
- Goal: replace fake project entries with real saved files, add rename/delete, reset new-project naming, and expose safe idle memory cleanup from RAM meter.
- Scope: project library/store/sidebar, backend project operations, status meter and idle cleanup. Preserve unrelated pending edits, user documents and active jobs.
- Baseline: recovery/test-tree-candidate-3 with extensive pre-existing edits. Read MANDATORY, STATE, workflow and relevant lifecycle/source code. Overview packet exceeds limit; used narrow source reads instead.
- Decisions: new work starts as Untitled project; image/prompt provides initial name; manual name persists. Default directory Documents/Genie 3D/Projects. Saved entries identify actual paths; legacy name-only entries removed. Delete is reversible app trash, with UI confirmation. Cleanup affects only idle Genie models/process; never other applications.
- Files: useProjectLibraryStore.ts, useProjectStore.ts, ProjectHubContent.tsx, App.tsx, HardwareMeter.tsx, new project-library backend router, server.py, focused tests/docs.

## Checkpoints
- Initial inspection: sidebar seeds five fake projects and switching only changes current name. clearProjectSession does not reset name. Existing /pipeline/unload lacks an ownership reservation.

## Validation
- Pending implementation and focused checks.

## Recovery / next action
- Implement file-backed library and guarded cleanup; request a logical Git Guardian checkpoint after validation, without touching unrelated changes.


## Implementation checkpoint
- Added `project_library.py` router: verify/list/open real files, collision-safe rename with streamed assets and metadata, reversible sibling `.trash` move.
- Replaced seeded/name-based frontend library with path identities, validated discovery, saved-file registration, and three-dot actions in both views. Unsaved changes use existing close guard; errors are in-app.
- New project resets name/file identity and invalidates late concept results. Save tracks real destination, including Save As, and avoids self-collision copies.
- RAM menu invokes reserved idle cleanup, releasing model owners then trimming only backend working set on Windows. No global cache/process manipulation.
- Logical milestone ready for a Git Guardian checkpoint; no Git mutations performed because the tree also contains unrelated earlier work.

## Validation checkpoint
- PASS: 29 frontend tests across project-library, generation-history, real-export, multiview-submission.
- PASS: 3 project-library backend tests (real synthetic ZIP files: list/prune, rename assets/metadata, collisions, reversible delete).
- PASS: 3 memory handler tests (busy refusal, owner release, exception cleanup), model dependencies mocked.
- PASS: Python compile and focused diff whitespace checks.
- Browser preview verified no seeded projects and Untitled project title/draft. Backend intentionally not launched for this preview; native telemetry/RAM menu and full project action UI were not runtime exercised.
- Initial test attempt used a nonexistent `.venv`; corrected to available Python. Sandbox temporary-directory restrictions required elevated synthetic file tests. Build dependency-cache junction also required elevation. These are environment failures, not passing app tests.
- Final build and documentation checks pending below. Vite preview session 37362 must be stopped before handoff; no model process started.

## Completion
- PASS: final `npm run build` (existing manifold/chunk warnings only).
- PASS: `python scripts/agent_context.py check`, 179 source fingerprints.
- Temporary browser tab closed and owned Vite preview stopped. No GPU model run or user-file deletion performed.
- Next user action: restart development app/backend with `./launch.ps1 -Dev`; native loaded-model cleanup amount and desktop end-to-end action acceptance remain unverified.
