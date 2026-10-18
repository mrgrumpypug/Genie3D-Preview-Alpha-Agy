# Multi-picture duplication and 2MV generation feedback

- Status: complete (implementation and build; native/GPU acceptance unrun)
- Owner: Codex root
- Goal: one dropped picture per staged input; 2MV immediately enters the same loading viewport as single-image mesh generation and reports failures.
- Scope: frontend intake, reconstruction submission, focused regression tests and documentation. Preserve all existing unrelated edits.
- Baseline: recovery/test-tree-candidate-3; extensive pre-existing modifications recorded by git status before work.
- Files: DropZone.tsx, multiImageFiles.ts, App.tsx, targeted tests; task/state/changelog and generated context.

## Checkpoints

- Read mandatory rules, workflow skill, state, operations, relevant intake and reconstruction source. No narrower AGENTS.md found in app/API.
- Intake currently auto-extracts disconnected regions from every image; 2MV waits for POST response before showing the loading viewport.
- Initial overview packet exceeded its default size and Windows encoding; rerun with explicit size and UTF-8 succeeded.

## Validation

- 18 tests passed: `node --test --test-isolation=none tests/multiview-submission.test.mjs tests/generation-history.test.mjs` from app directory. Actual callbacks exercised for repeated delivery, immediate loading, double submission, failed/malformed responses, and late cancellation.
- `npm run build` passed; `npm run lint` exited 0 with existing warnings. Initial sandbox attempts hit process/cache EPERM; tests rerun without child isolation and build rerun with approved elevation.
- Standard desktop build failed because cached plugin permission paths reference a former workspace location. No cache was deleted; fresh `cargo build --release --features tauri/custom-protocol --target-dir target/multiview-fix` passed in 2m 02s.
- Isolated backend routing/endpoint suite passed all 4 tests on elevated retry after sandbox temporary-directory permissions failed. Inference is mocked. Native/GPU acceptance not run.
- `python scripts/agent_context.py refresh` and `check` passed (169 fingerprints). Focused source `git diff --check` passed.
- Workspace-wide `git diff --check` reports pre-existing trailing whitespace in Viewport3D.tsx:982; left unrelated edits unchanged.

## Implementation checkpoint

- Removed heuristic automatic splitting from DropZone intake; original File objects flow to the existing deduplicating append helper.
- Reconstruction now resets stale job/progress state and shows PrintBuildPreview before POST completes. Missing job IDs are errors rather than infinite progress; failure returns to multi review without replacing original pictures with their cutouts.
- Only App.tsx and DropZone.tsx source fingerprints drifted before documentation refresh. Architecture intake paragraph reviewed for the changed behavior.
- Logical commit checkpoint requested in this record; existing shared source edits remain uncommitted and preserved.

## Recovery / next action

- No running build/test sessions remain. Updated normal `target/release/app.exe` from the fresh build after checking that the release executable was not running. Source and installed executable SHA256 match: DB59DABFEBCF378DB8FA942EE8A077C86B91CAEA9A3208820F7E756937D892CA.
- Previous executable preserved at `genie3d-app/src-tauri/target/release/app.before-multiview-20260928-033343.exe`. No Git recovery, cache deletion or Git mutations performed.
- Next manual acceptance: reopen normal app, drop pictures with disconnected subject parts, confirm one thumbnail per file, review 2 named views, generate and observe immediate loading followed by job progress and mesh. GPU inference and native visual acceptance are not claimed.
