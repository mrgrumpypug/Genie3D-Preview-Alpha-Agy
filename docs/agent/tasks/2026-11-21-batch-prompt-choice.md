# 2026-11-21-batch-prompt-choice — Batch prompt context window

- Status: complete
- Updated: 2026-11-21
- Owner: Codex (current chat)
- Goal: submitting a prompt with Batch processing selected first opens the same anchored glass context UI as unassigned multi-image intake, offering Randomized list of prompts and Customize each prompt.
- Acceptance: Enter and arrow open the choice without submitting a batch; exactly two selectable options; prompt retained; Escape/outside dismissal and keyboard navigation work; image intake and other tools retain existing behavior; responsive layout and frontend build pass.
- Scope: first choice window only. Subsequent randomization/customization screens await the user's next instructions. No backend/model/native-menu work or app restart.
- Files: DropZone.tsx, one App.tsx prop removal, batch-review.test.mjs, existing omnibox/cutter-composer diagnostics, relevant batch/current-state/changelog/shared notes. Shared menu sources remain frozen under the separate native-menu task.
- Baseline: main with extensive pre-existing changes. Read MANDATORY, shared handoff/latest updates, current state/index, operations, batch contract and relevant source; no narrower AGENTS.md found. Overview packet refuses its existing 171397-character size (24000 limit); selective source/docs used.

## Checkpoints

- Existing DropZone invokes onBatchPromptSubmit directly and App opens the old review. Existing Tools menu provides anchored glass surface, heading, icon rows, keyboard navigation and dismissal to reuse.
- Implemented shared-menu prompt choice, exclusive session selection, keyboard entry/focus/Escape, prompt/tool reset and named arrow action. Removed old direct App handoff. Reuses the same surface, icon circles, row and heading CSS, with shuffle/pencil icons.
- First browser launch sandbox-blocked (Edge spawn EPERM); approved diagnostic retry ran. Initial browser retry used an obscured textarea as its outside-click target; corrected to empty page space. Next retry caught real360px clipping; shifted the new chooser40px left to align with the action row. Final browser run passes and desktop/360px screenshots inspected.
- React checklist applied: stable hooks/dependencies, cleaned-up document listeners, semantic exclusive menu items, keyboard focus and no generation on selection. Native-menu source freeze preserved; no Rust/main/model-menu edits or app restart command.

## Validation

- PASS: `node scripts/diagnostics/omnibox_tools_verify.mjs output/verification/batch-prompt-choice-20261121-b`:15actual-component checks, zero JS errors. Enter/arrow, two choices, exclusive mouse/keyboard selection, Escape/reopen focus, outside click, prompt/tool reset,360px glass/layout, existing image/25file/folder/photo/cutter flows. Report and screenshots retained in that output directory; failed earlier attempts retained separately.
- PASS: `npm run build --prefix genie3d-app`, including final position correction; existing dependency/chunk warnings only.
- Initial focused command (`node --test --test-isolation=none` with batch-review, multiview-submission, stage-navigation, meaningful-save)56/57 pass. Existing batch-review callback harness lacked photogrammetrySelected/needsToolChoice/MAX_IMAGES defaults. Added defaults matching the other harnesses; reran `node --test --test-isolation=none genie3d-app/tests/batch-review.test.mjs`:20/20 pass. All57covered tests pass across these runs; do not describe initial run as green.
- Lint emitted existing repository warnings and a set-state-in-effect warning for local choice invalidation; no lint errors observed. No claim of warning-free lint.
- Mandatory `python scripts/agent_context.py check`: exit1, broad inherited source drift plus task changes and stale generated source index. No broad baseline refresh; no broken links reported. Overview packet remains oversized.
- Not run: packaged native UI/manual acceptance, backend inference (outside this first-step scope). No task-owned diagnostic/browser/server remains after final browser run.

## Recovery / next action

- Ready for user review and next instructions for the two subsequent paths. Scoped Guardian checkpoint receipt: `output/verification/batch-prompt-choice-20261121-b/checkpoint.json` (request after documentation finalization); retains full current versions of scoped files including pre-existing edits and preserves shared HEAD/index.
