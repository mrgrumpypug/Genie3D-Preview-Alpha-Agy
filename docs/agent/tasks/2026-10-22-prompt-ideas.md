# 2026-10-22-prompt-ideas — Planning only; implementation reverted

- Status: complete (revert complete; future implementation not authorized)
- Updated: 2026-10-22
- Owner: Codex
- Goal: User clarified planning only. Preserve original composer appearance, typewriter/backspace animation and Tab badge. Discuss structured prompt inspiration before implementation.
- Authorized scope: Undo only Codex changes from this turn and record plan. Preserve all pre-existing edits.
- Starting baseline: main; unrelated installer/shortcut documentation edits and tasks were present before this turn.

## Checkpoints
- Inspected existing fixed ten-example list in DropZone and backend orchestrator/reconstruction prompt adapter. Backend already owns model-specific camera, background and negative instructions.
- Began implementing prematurely; user rejected changed animation/appearance and explicitly requested revert and plan only.
- Independently copied attempted source/table/task/shared log to an external temporary backup before reversal: C:/Users/filip/AppData/Local/Temp/genie-prompt-undo-f7c6cae749e34a32b3ad20835baa3d3d.
- Validated reverse patch, applied through Git Guardian, and moved new promptIdeas.ts into backup. Original DropZone has zero Git diff; no new prompt engine or test file remains. Earlier implementation notes in shared log are superseded by this record.

## Validation
- PASS: git diff --exit-code -- genie3d-app/src/components/DropZone.tsx after reversal.
- PASS: python scripts/agent_context.py check (270 fingerprints).
- Earlier intermediate frontend build passed before final attempted UI adjustments;29 existing intake/media/phone checks passed. New test file write failed from doubled relative path and never existed; no new-engine tests ran. These do not qualify an implementation; all source changes were reverted.
- No app launch/restart, model inference or user-media writes. No owned process remains.

## Proposed approach (discussion only)
- Retain existing visuals and letter-by-letter typing/hold/backspacing; swap only the source of future suggestions.
- First agree a small spreadsheet-like content schema: category,subject,compatible detail/material/color/style,compatibility tags and selection weight.
- Curate coherent combinations and avoid recent repeats; keep prompts concise and illustrative.
- Reuse existing backend model/view adapters; validate examples on actual installed models before claiming improved generation quality.
- Consider one discreet shuffle affordance consistent with existing styling; preserve Tab to accept and explicit generation. Exact control/rotation timing remain to be agreed.

## Recovery / next action
- Planning only. No further implementation until user requests it. Original source restored; unrelated shared documentation edits retained.
