# 2026-10-07-library-drop-fix — Library drag acceptance and phone spacing

- Status: complete
- Owner: Codex /root
- Updated: 2026-10-07
- Goal and acceptance checks: Selected library images drop into the omnibox; phone action sits below the omnibox with clear spacing; frontend checks pass.
- Authorized scope: Frontend drag acceptance and home layout, focused verification, maintained docs. No backend or model changes.
- Files: DropZone.tsx, ProjectHubContent.tsx, useMediaLibraryStore.ts, mediaLibraryTransport.ts, focused media tests, task/state/changelog and generated context baseline.
- Starting baseline: recovery/test-tree-candidate-3; git status reports no tracked changes (inaccessible temporary test directory warnings).

## Checkpoints

- Read mandatory rules, current state, operations and prior intake task. Existing library payload and drop capture are present, but custom ID drags lack explicit dragover acceptance. Native file interception is already disabled in Tauri config.
- Dependency inspection refined diagnosis: react-dropzone cancels dragover for all payloads but assigns copy dropEffect only to file drags. Added capture handlers that explicitly negotiate copy and show hover feedback for internal IDs; busy intake rejects them. Moved phone panel below tips with 42 px total spacing. No backend or native config edits.
- Live reproduction found the shared runtime failure missed by the structural tests: direct binary fetches from the localhost development frontend to `127.0.0.1:8765` failed, so both drag/drop and the button received zero `File` objects while the button immediately displayed a false success toast. Media API calls now use Vite's existing same-origin `/api-proxy` during development, keep the direct loopback backend for packaged origins, and URL-encode filenames. Load actions resolve with the actual count or report an error.

## Validation

- Passed production frontend build after approved escalation for linked node_modules TypeScript cache permissions; existing bundle warnings remain.
- Lint exits successfully with existing warnings.
- Passed focused media/phone tests (10/10), including copy-only hover acceptance, busy rejection and external-file passthrough. Passed context refresh/check (207 fingerprints) and git diff --check.
- Concurrent edits appeared during verification in App.tsx, ModelPicker.tsx, MultiImageInput.tsx, gen_runner.py and server.py. These were not edited by this task; generated baseline refresh includes their current fingerprints. Broad reconstruction-test failures may reflect that concurrent work.
- Broader multiview-submission suite: four failures in unchanged reconstruction submission code because VM test harness lacks localStorage; not altered in this scoped fix.
- Live acceptance after the user reproduced the issue: on the running `localhost:1420` frontend used by the debug app, a one-image button action staged a thumbnail; a two-selected-image card drag staged both thumbnails; after clearing, the two-image “Stage in Omnibox” action staged both and reported the real count. The prior browser console `TypeError: Failed to fetch` no longer occurs. Native-window automation was unavailable, but no reload or restart was required because the debug app uses the same hot-reloaded frontend.
- Passed focused media/phone tests (11/11), production frontend build, and lint (existing warnings only) after the transport repair.

## Recovery / next action

- Complete. If a packaged build is produced later, repeat one selected-library stage there to exercise the retained direct-loopback transport branch. No Git mutations performed.
