# 2026-11-08-cookie-cutter-new-project — Exit cutter on New project

- Status: complete
- Updated: 2026-11-08 Europe/Prague
- Owner: Codex /root
- Goal and acceptance checks: New project exits Cookie cutter editor/selection and returns to fresh normal intake; canceled existing project save guard retains cutter state; saved cutter draft survives.
- Authorized scope and exclusions: App reset path, focused existing regression test file, cutter contract/changelog and shared update notes. No model/app restart or Batch redesign.
- Files owned / potentially shared: `genie3d-app/src/App.tsx`, `genie3d-app/tests/meaningful-save.test.mjs`, this task; shared docs append/update only.
- Starting baseline: main; extensive existing edits, including App.tsx. Preserve all unrelated changes. Sidebar shortcut removal complete in prior owned task.

## Checkpoints

- Source confirms sidebar/title menu/Ctrl+N use handleStartNew → requestAction → resetWorkspace. resetWorkspace resets reconstruction only; cookieCutterOpen remains true and hides the fresh project behind the editor. Cutter composer selection/input also remain. Cutter unmount already aborts client waiting and disposes geometry worker; persistent draft is independent.
- Decision: clear editor open state, selected tool and session-only cutter intake in resetWorkspace after the existing save guard accepts. Keep persisted cutter designs.

## Validation

- New callback-level reset/guard regression fails before the fix and passes after it: editor closes, cutter selection/files/input clear, chosen model and persistent draft remain; awaiting/canceled guard and saving refusal preserve state.
- `node --test genie3d-app/tests/meaningful-save.test.mjs genie3d-app/tests/cookie-cutter.test.mjs genie3d-app/tests/project-library.test.mjs`: final37/37PASS. Initial suite35/37 exposed stale pre-existing extracted-callback fixture dependencies (cutter intake and Companion prompt state); supplied missing fixture globals without changing production behavior, rerun passed.
- `npm run build` in genie3d-app: PASS TypeScript/Vite; existing manifold externalization/chunk-size warnings.
- `git diff --check -- genie3d-app/src/App.tsx genie3d-app/tests/meaningful-save.test.mjs docs/agent/tasks/2026-11-08-cookie-cutter-new-project.md`: PASS.
- `python scripts/agent_context.py check`: FAIL1, broad existing source-fingerprint drift/stale generated index including intentional App edit. No broad refresh performed.
- Native visual acceptance/rebuild/restart unrun. Single production TSX component edited.

## Recovery / next action

Implementation complete. Existing cutter unmount cleanup handles canceled waiting/workers; saved draft remains independent. No task-owned process running. Native visual acceptance is the remaining manual check; no app restart performed.

## Handoff / completion

New project now closes Cookie cutter and clears temporary cutter intake through the existing save-guarded reset. Prior sidebar button removal retained. Contract/changelog/shared notes updated; Guardian private-index checkpoint follows without changing HEAD/shared index.

- Guardian checkpoint79d8347aaeb7244f70888f8bb0f3f26a86adcdcf at refs/autosave/cutter-new-project-20261108; HEAD/shared index unchanged.
