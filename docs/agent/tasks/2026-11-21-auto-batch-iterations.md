# Auto batch iteration question

- Status: complete
- Owner: Codex (auto batch chat)
- Updated: 2026-11-21
- Goal: Auto asks for the iteration count when the prompt does not specify one; compact popup follows existing glass, typography, close and gradient Proceed controls. Explicit counts bypass the question and enter existing batch review.
- Scope: DropZone Auto path, new count parser/dialog, minimal App prompt-count handoff, focused tests/browser fixture, maintained batch docs and checkpoints. No model, backend, native menu, queue architecture or RAM policy changes.
- Baseline: main; extensive pre-existing dirty work retained. Read mandatory rules, handoff/latest updates, state/index, batch/operations docs and genie-task skill. No narrower app AGENTS.md found. Overview packet exceeds its existing size cap.
- Shared files: App.tsx has active project-queue work; limit edits to existing batch prompt callback and one DropZone prop; re-read immediately before editing. DropZone and existing omnibox diagnostic also contain earlier retained batch work.
- Acceptance: missing count asks without submitting; valid positive whole number reaches review; explicit numeric/written request counts bypass; dimensions/3D/steps/limb counts are not inferred as iterations; invalid, cancel, keyboard, narrow layout, Manual and image routing regressions checked.

## Checkpoints

- Inspected Auto: currently only selects a menu radio item. Existing backend already creates independent prompt jobs with distinct seeds from review counts. Reuse that flow and keep processing behind the existing Start batch action.
- Implemented `autoBatchIterations.ts`, `BatchIterationsDialog.tsx` and compact shared CSS. DropZone Auto either uses an explicit quantity or asks with no default; App's existing prompt-review callback now accepts the count (Manual still defaults to one). Existing queue/session edits retained.
- Shared-glass screenshot inspected at desktop and 360×400. Focused browser fixture covers missing/explicit/invalid counts, focus trap, Enter/arrow submission, dismissal/draft retention, source reset, Manual editing and image routes. Counts use existing independent job seeds; no new semantic prompt-list generator.

## Validation

- PASS: `node --test --test-isolation=none genie3d-app/tests/auto-batch-iterations.test.mjs genie3d-app/tests/batch-review.test.mjs` — 25 tests, including review count preservation and existing start serialization.
- PASS: `node scripts/diagnostics/omnibox_tools_verify.mjs output/verification/auto-batch-iterations-20261121` — 23 actual-component browser checks, zero JS errors. API responses substituted; no model inference. `auto-iterations.png` and `auto-iterations-360.png` visually inspected.
- PASS: `npm run build` in genie3d-app (existing manifold node:module/chunk-size warnings).
- React checklist: small typed portal component, effect cleanup/focus restoration, labeled modal/input/error, guarded submit and contained keyboard/paste; existing design controls reused.
- Focused oxlint exit 0; existing DropZone/App effect/ref/dependency warnings remain. No new dialog/helper warnings reported. No unrelated cleanup.
- `python scripts/agent_context.py check`: exit 1, inherited broad source drift and stale generated index plus this scoped source change. Full result: `output/verification/auto-batch-iterations-20261121/context-check.txt`. No broad refresh.
- No native application rebuild/restart or real model generation performed.

## Recovery / next action

- User review. Browser fixture and Vite server have both exited; no task-owned process remains. Scoped private-index Guardian checkpoint follows, preserving existing modifications in touched files without moving main or changing the shared index.

- Guardian checkpoint: refs/autosave/auto-batch-iterations-20261121-174416 (6a6b8e3d27d52071a2580d9799c450943e39dfd5). Private index; main/shared index unchanged. Includes pre-existing modifications in touched files. Initial wrapper invocation rejected ambiguous PowerShell -p; corrected by passing the explicit GitArgs array.
