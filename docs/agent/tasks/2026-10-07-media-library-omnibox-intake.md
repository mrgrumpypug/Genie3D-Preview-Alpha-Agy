# 2026-10-07-media-library-omnibox-intake — Complete media-to-omnibox intake

- Status: complete
- Updated: 2026-10-07 12:30 Europe/Prague
- Owner: Codex `/root`
- Goal and acceptance checks: Add “Send from phone” to the `+` image-choice popup; allow one or more Media Library items to be dragged into the omnibox; support ordinary click replacement, Ctrl/Cmd-click toggle, and Shift-click range selection in the Media Library; preserve the existing file-picker, multi-image, and phone-transfer behavior.
- Authorized scope and exclusions: Frontend media-library, omnibox intake, focused tests, and required maintained documentation only. No reconstruction/backend redesign and no unrelated cleanup.
- Files owned / potentially shared: `genie3d-app/src/components/DropZone.tsx`, `genie3d-app/src/components/Shell/ProjectHubContent.tsx`, `genie3d-app/src/store/useMediaLibraryStore.ts`, focused frontend tests, `docs/agent/STATE.md`, `CHANGELOG.md`. `DropZone.tsx` and the store contain pre-existing fusion-task edits and must be patched narrowly.
- Starting baseline: branch `recovery/test-tree-candidate-3`; working tree is already substantially dirty for the active fusion task. Relevant pre-existing changes import incoming files into `useMediaLibraryStore`, listen for `genie:load-media`, and alter multiview model routing. Those edits are preserved.

## Checkpoints

- 2026-10-07: Read repository safety rules, current state, index, task workflow, and inspected relevant diffs/search results. Confirmed the requested phone UI already exists as a standalone control above the omnibox, while the `+` popup currently exposes only “Pick an image” and “Multiple image generation”.
- 2026-10-07: Added an imperative, reusable open action to `GenieLinkPanel` and exposed “Send from phone” in the omnibox `+` menu. Removed the now-redundant second phone-file library import; the shared staging path remains the single persistence owner.
- 2026-10-07: Added stable internal media drag payloads, store-based ID-to-`File` resolution, non-duplicating library staging, and desktop click/Ctrl-or-Cmd/Shift selection behavior. Dragging a selected card carries the selected group in visual library order; dragging an unselected card carries only that card.
- 2026-10-07: Used the computer-use skill for live verification, but this session exposed no native app inventory/control surface (`cua.getState()` returned no apps and native `getApp` was unavailable). No launcher or process was restarted.

## Validation

- Passed: `npm run build` in `genie3d-app` (TypeScript and Vite production bundle; existing large-chunk warnings only).
- Passed: `node --test --test-isolation=none tests/genie-link.test.mjs tests/multiview-submission.test.mjs tests/media-library-interactions.test.mjs` (17/17).
- Passed with existing warnings: `npm run lint`; the implementation-specific synchronous-effect warning was removed by using an imperative panel handle.
- Passed: bounded `git diff --check` for the owned implementation/test/task paths (line-ending notices only).
- Passed: `python scripts/agent_context.py refresh` followed by `python scripts/agent_context.py check` (207 fingerprints, generated index, local links, and entry budget). The refresh includes the already-active fusion source changes as well as this task's new media interaction module.
- Whole-worktree `git diff --check` still reports a pre-existing blank line at EOF in `genie3d_api/project_library.py`; this task did not edit that file.
- Not run: physical native mouse drag and Ctrl/Shift gesture in the Tauri window because native computer control was unavailable in this session.

## Recovery / next action

- Optional manual acceptance: rebuild/reload the native debug app, open Media Library, verify click/Ctrl/Shift selection, drag one and several selected cards to the omnibox, and open “Send from phone” from the `+` menu.

## Handoff / completion

- Complete. Source edits were kept narrow around the pre-existing fusion work in `DropZone.tsx` and `useMediaLibraryStore.ts`; no reconstruction or backend behavior was changed.
