# 2026-11-08-cookie-cutter-projects — Native cutter project persistence

- Status: complete
- Updated: 2026-11-08
- Owner: Codex /root
- Goal: Cookie cutter Save/Save As writes normal .genie3d projects, registers them in Projects and reopens the editable cutter with references, curves, details and dimensions. Existing project save guards protect switching; cancellation/failure retains work.
- Scope: additive cutter project payload/assets/capability in existing format v2; shared project store, App workspace routing, cutter Save & Export, focused roundtrip/regression checks and maintained docs. No models, launchers, app restart, unrelated reconstruction or curve changes.
- Shared files: App.tsx, useProjectStore.ts, project_service.py, server.py, project_library.py, cutter feature; reread before edits. Existing extensive edits/untracked cutter work retained.
- Baseline: main / 95886d34963308a02ea9a70dd15aa0dedfef06c7; latest cutter toast checkpoint 0693a69caf5bcd569f8c54b5cab337714b5bcb04. Working tree already extensively dirty. Current cutter only exports JSON and local draft; regular project persistence ignores it.

## Checkpoints

- Read mandatory/workflow/shared updates/current state and inspected actual save/import/App/cutter paths. Native project integration explicitly requested by user. Plan uses existing atomic project writer and common save guard, with required capability so an old backend cannot silently drop cutter state.
- Implemented additive cookie_cutter schema/capability and separate embedded PNG roles through existing multipart atomic writer. Store saves/imports complete state, reuses actual path, preserves failed/canceled sessions and revision races. App guards admission, routes loaded cutter/normal projects, remounts by document session; cutter publishes snapshots and offers Project/Project As plus JSON export. Unfinished shapes remain saveable. Library supports reference and outline thumbnails.
- Initial build passed. 52 focused frontend checks pass including four new persistence/failure/race/import cases; 20 backend unittest cases pass including five new actual container/multipart/import/library tests. pytest is unavailable in system and repository venv; used unittest rather than installing dependencies. Browser end-to-end and final review still pending. Native application/API retained.
- Browser-a caught a genuine session transition race: normal import briefly rendered an old cutter against the newly imported document. Added explicit admitted cutter session identity in App, including reset/resume/import paths. Browser-b passed both workspace directions. Final browser-c also passed actual composer image admission, embedded references, edited-point Back/resume without retracing, menu project-name parity and global slicer routing. All receipts retained, including failing a.

## Validation

- PASS `npm run build` after final source changes (TypeScript/Vite; existing manifold externalization/chunk warnings). Scoped cutter/store lint clean; whole App lint exposes existing unrelated hook/ref/control-regex warnings, retained.
- PASS 52 frontend tests: cutter geometry/history/intake, new project persistence cases, meaningful save and normal project library. PASS20 backend unittest cases (cutter project/transfer/library) and seven existing container/export function checks. Initial pytest attempts unavailable; no dependency install.
- PASS `node scripts/diagnostics/cookie_cutter_project_verify.mjs output/verification/cutter-projects-20261108-c`: six actual React/App callback→real isolated multipart API→ZIP/library roundtrip groups, zero page errors. Native path picker simulated; deliberate disk failure/old-backend cases produce expected error feedback. Saved synthetic projects retained with report/screenshots. Source references, details/stamp, curve/sharp nodes, processing settings and meaningful guards checked.
- PASS existing complete cutter regression `output/verification/cutter-projects-regression-20261108-a`: eight groups, zero page errors, real workers/Three/STL/JSON/SVG/edit/history/mobile, simulated AI/native export adapters; standalone fixtures retain isolation. Visual inspection of project menu, detailed reopened editor and320px workspace complete.
- Context audit FAIL1 broad existing/intentional fingerprint drift and stale generated source index. No broad refresh. Maintained cutter/architecture/STATE/changelog updated.
- Read-only running `/project/format` advertises format2/photo_review/surface_controls but not cookie_cutter: normal backend restart is required to activate updated source. No live app/API restart, inference/model task or physical native acceptance performed.

## Recovery / next action

- Implementation/tests complete. All owned fixture Python/Vite/browser/build processes exited. Do not reconstruct/reset files from checkpoint; existing unrelated edits remain. To activate on the running desktop, preserve current work (JSON export is still available) and use normal backend/app restart; the old API intentionally refuses partial saves. Guardian private-index checkpoint follows.

## Completion

Cookie cutters now use .genie3d Save/As and Projects reopen with editable design and embedded decoded references. Native project opening and dirty guards are shared with other workspaces; print formats remain cutter-specific. Temporary shape-only draft and JSON export remain additional recovery paths. Physical native dialog/restart/printing remain unrun; no claim that the old running API has loaded the new routes.

- Guardian checkpoint56ff6c4c64b8b228869d2539faa139b28c1f6891 at refs/autosave/cutter-projects-20261108, verified successful update; HEAD/shared index unchanged. Final task receipt remains in working tree.
