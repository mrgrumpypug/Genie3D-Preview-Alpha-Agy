# 2026-10-22-meaningful-save-warnings — Meaningful save protection

- Status: complete (source implementation; native acceptance pending)
- Updated: 2026-10-22
- Owner: Codex (save-warning chat)
- Goal: warn for actual content edits/results, never staging/navigation/initial auto-selection; retain originals only on Continue or explicit Media Library Import; persist multi-photo selections.
- Acceptance: import-only clean; real edits and effective undo/redo dirty; snapshots unchanged clean; failed saves remain protected; review round trips and legacy reads; intake failure retains staging.
- Scope: frontend document/edit/intake/guard paths and optional v2 photo-review storage/capability; focused tests and documentation. No launch/restart/model lifecycle or unrelated cleanup.
- Shared files: App, DropZone, SegmentView, Viewport3D, MultiImageInput contain pre-existing explorer/intake/remote changes. Re-read before modifying; preserve them. Remote-pairing owner retains phone/native files.
- Baseline: main; existing dirty shared source/docs listed in initial git status. Audit baseline 27 frontend tests pass; context check has pre-existing source/index drift.

## Checkpoints

- Read safety rules, handoff/current-state/index and workflow during audit; rechecked rules, current status and latest updates before implementation. User explicitly confirms temporary omnibox staging, retention only on Continue/Import, manual-selection warnings, sticky warning after undo, and multi-photo persistence in scope.

## Validation

- Frontend build PASS. 98 focused frontend checks PASS (save/edit/intake/history/eraser/export/batch). 19 backend unittest checks plus all 7 project-container function checks PASS. pytest is absent; used unittest FunctionTestCase for the existing container functions.
- Targeted lint: no errors; existing advisories remain; new callback dependency advisories repaired before final build. Native real-image/GPU acceptance unrun. No application/API restart.
- Isolated browser smoke: existing Vite server HTTP200; fresh home page rendered and console errors were empty. File-chooser automation timed out before upload, so staging/full UI acceptance is not claimed. Test tab closed; no media writes or inference performed.

## Recovery / next action

- Source is implemented in the working tree. Existing application/API were not restarted; on the next normal startup the backend exposes photo-review storage capability. Native interactive acceptance and a scoped Guardian checkpoint remain follow-up steps. Preserve shared unrelated edits. No owned running process/tab remains.

- Implementation checkpoint: real mask pixels compared at edit boundaries, async PNG completion guarded by source/write ownership; unchanged restoration/navigation is quiet. SceneHistory no-op detection preserves redo; effective user operations dirty the document. Multi-photo source IDs/cutouts are optional v2 metadata with backend capability gating and atomic-save validation. Continue retains originals before editor replacement; failed retention keeps staging; matching multi-photo Continue resumes review.

## Final validation and handoff

- `npm --prefix genie3d-app run build`: PASS after final source changes.
- Related frontend `node --test` suite: 98/98 PASS, including no-op masks/geometry, actual undo/redo, failed/successful generation, intake failure retention, resume without replacement, save races and review restoration.
- `venv/Scripts/python.exe -m unittest tests.test_photo_review tests.test_project_transfer tests.test_project_library`: 19/19 PASS. All 7 existing project-container functions run through unittest FunctionTestCase: PASS.
- Python compile and scoped `git diff --check`: PASS. Targeted lint has no errors; existing advisories remain.
- `python scripts/agent_context.py check`: FAIL for source fingerprints/index drift across this change and active remote-pairing/earlier UI work. Architecture/state/changelog were updated; a global refresh would acknowledge another active owner baseline and was deliberately not run. No missing-link failure reported.
- No native rebuild/restart, real GPU generation, or complete interactive UI acceptance. Shared pre-existing source/docs edits preserved; no Git reset/restore/cleanup.
