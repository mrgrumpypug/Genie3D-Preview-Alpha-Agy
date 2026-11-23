# 2026-11-08-sidebar-batch-button — Remove redundant sidebar shortcut

- Status: complete
- Updated: 2026-11-08 Europe/Prague
- Owner: Codex /root (sidebar task)
- Goal and acceptance checks: remove the Batch processing button below New project in the sidebar; preserve composer Batch access; frontend build and existing relevant checks pass.
- Authorized scope and exclusions: shared sidebar button only, plus required documentation. No Batch workflow changes, native rebuild/restart or unrelated cleanup.
- Files owned / potentially shared: `genie3d-app/src/components/Shell/ProjectHubContent.tsx`; this task. Append-only updates to shared `AGENT_UPDATES.md`, `CHANGELOG.md` and a narrow clarification in `docs/agent/BATCH_PROCESSING.md`.
- Starting baseline: branch `main`, HEAD `95886d34963308a02ea9a70dd15aa0dedfef06c7`. Sidebar component already contained document-menu changes, preserved exactly by the narrow deletion. Extensive pre-existing tracked/untracked changes in app/backend/docs files remain owned by other work. Latest shared notes concern experimental Surface reconstruction.

## Checkpoints

- Read mandatory rules, shared handoff/latest updates, state/index, task workflow and relevant sidebar source. Overview packet command failed because maintained packet exceeds its 24,000-character limit; used targeted local reads.
- Located a self-contained three-line JSX button dispatching `genie:open-batch`, immediately below New project. Remove only that element; composer routing remains intact.

## Validation

- PASS: `npm run build` in `genie3d-app` (TypeScript and Vite). Existing manifold browser-externalization and large-chunk warnings remain.
- PASS: `node --test genie3d-app/tests/project-library.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/batch-review.test.mjs`: 34/34 checks.
- PASS: `git diff --check -- genie3d-app/src/components/Shell/ProjectHubContent.tsx docs/agent/tasks/2026-11-08-sidebar-batch-button.md`.
- FAIL (exit 1): `python scripts/agent_context.py check` reports broad pre-existing source fingerprint drift/stale generated index, plus the intentional sidebar edit. No broad baseline refresh performed.
- Native visual acceptance/rebuild/restart not run; active desktop retained. Only one TSX component edited; no new tests needed for the three-line removal.

## Recovery / next action

Implementation and validation complete. No pending task-owned processes. Preserve pre-existing document-menu edits if committing the shared component. Guardian private-index checkpoint requested below; HEAD and the shared index remain unchanged.

## Handoff / completion

Removed only the sidebar button; composer Batch entry and existing handlers remain. Updated Batch documentation/changelog and append-only shared notes. No further implementation action required; native visual acceptance remains unrun.

- Guardian checkpoint: 3199e26bd0125b68029167adbf9ebc61917f8350 at refs/autosave/sidebar-batch-20261108. Private index only; HEAD/shared index unchanged. Initial wrapper invocation rejected ambiguous -p; explicit GitArgs retry succeeded.
