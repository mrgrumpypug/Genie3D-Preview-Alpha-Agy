# 2026-11-21-batch-mode-labels — Manual and Auto menu labels

- Status: complete
- Owner: Codex (current chat)
- Updated: 2026-11-21
- Goal: rename batch prompt context choices to Auto and Manual, retaining descriptions and behavior.
- Scope: two DropZone menu labels, existing diagnostic selectors, batch documentation/current state/changelog and shared completion notes. Custom editor heading remains outside this menu-only request.
- Baseline: main with extensive pre-existing modified/untracked work. Mandatory rules, current state, handoff/latest updates and relevant source read. No narrower AGENTS.md found. Native menu sources are frozen and excluded.
- Acceptance: Auto maps to randomized; Manual maps to custom; existing menu/editor diagnostic passes.
- Initial context packet: overview exceeds the existing 24,000-character limit; no broad context refresh planned.

## Checkpoints

- Located choices in DropZone.tsx and existing role-based selectors in omnibox_tools_verify.mjs. No behavior change required.

## Validation

- Existing actual-component diagnostic: 20 checks PASS, zero JavaScript errors. Command: `node scripts/diagnostics/omnibox_tools_verify.mjs output/verification/batch-mode-labels-20261121`. Initial sandbox Edge launch failed with EPERM; approved rerun passed.
- Mandatory `python scripts/agent_context.py check`: exit 1, inherited broad source drift plus scoped label edit and stale generated index. Report: output/verification/batch-mode-labels-20261121/context-check.txt. No broad refresh.
- Build not run for this two-label change; actual DropZone renders and both mode paths are covered by the existing browser diagnostic.

## Recovery / next action

- User review. Scoped Guardian checkpoint records these files including their pre-existing edits; shared HEAD/index retained. No task-owned browser/server remains.
