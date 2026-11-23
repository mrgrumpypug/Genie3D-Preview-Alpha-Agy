# Inline source prompt

- Status: active
- Owner: Codex
- Updated: 2026-10-29
- Objective: Source prompt expands/collapses within Project Structure without navigating the main view.
- Acceptance: collapsed initially; label/chevron and keyboard toggle original multiline text; main view and narrow sidebar stay in place; long text wraps; navigation blocking does not prevent read-only expansion.
- Scope: ProjectExplorer.tsx/css, projectExplorerTree.ts and existing isolated explorer diagnostic. Preserve other agent edits, previews, navigation and original prompt data.
- Baseline: main with extensive existing shared edits; read latest updates and relevant source. Repository workflow skill applied, previously read shared safety/handoff/state instructions still apply.

## Checkpoint

- Current prompt row navigates to ProjectAssetView. Reuse explorer expansion state and add inline prompt content to the tree node. No change to compatibility prompt view required.

## Validation / next action

- Implement bounded inline disclosure, run build/explorer tests and actual-component diagnostic, record context check.

## Completion
- Status: complete. Source prompt label/chevron disclose original text inline, initially collapsed; text wraps with preserved newlines and can be selected. No navigation/guard calls or sidebar close on prompt expansion. Legacy full prompt view retained only for compatibility.
- npm --prefix genie3d-app run build PASS; node --test genie3d-app/tests/project-explorer.test.mjs7/7PASS; node scripts/diagnostics/project_explorer_style_verify.mjs PASS for click/Enter/Space/chevron, blocked navigation read-only access, exact multiline long prompt and no horizontal overflow, unchanged navigation count, narrow sidebar remains open and existing menu/search/navigation checks. Desktop screenshot inspected.
- Native acceptance unrun; no app/API restart. Context check retains baseline source/index drift; no broad refresh. Next normal-use visual acceptance; logical checkpoint requested after shared-baseline review.
