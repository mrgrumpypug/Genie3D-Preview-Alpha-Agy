# 2026-11-21-filmstrip-preview-menu — Explicit filmstrip Preview command

- Status: complete; user visual review pending
- Updated: 2026-11-21
- Owner: Codex (/root)
- Goal: preserve thumbnail click-to-select; move the filmstrip Preview overlay action into a right-click menu labeled Send to Preview.
- Authorized scope: GenerationHistoryRail interaction, focused verification, documentation. Preserve existing styling, generation/navigation callbacks and other Preview entry points. Responsive width correction is deferred.
- Owned files: GenerationHistoryRail.tsx; focused diagnostic and updates to existing document-dock diagnostic if required; this task. Shared docs: AGENT_UPDATES.md, CHANGELOG.md, docs/agent/DOCUMENT_DOCK.md.
- Baseline: main; GenerationHistoryRail.tsx and many other app files already modified by earlier work. Read current source and cross-agent notes; native-menu review source remains out of scope.
- Acceptance: click/keyboard selection never opens Preview; context command opens clicked concept/mesh exactly once without selecting it; menu keyboard invocation, dismissal/focus return and viewport containment work; loading/disabled dock has no command; reused source-picker callbacks remain unchanged.

## Checkpoints

- Research task: [findings](2026-11-21-filmstrip-ux-research.md). Exact initial source preserved under output/verification/filmstrip-preview-menu-20261121. Removed the overlay button and added a portal context menu using existing project-options styling. Thumbnail wrapper/appearance and selection/regeneration callbacks retained. No layout-width correction, launcher/restart or inference; existing app hot-refresh picked up the change.
- Initial focused diagnostic failed from immediate render assertions and targeting a thumbnail center occluded by another menu. Fixed diagnostic synchronization/target point only; no product workaround. User requested autonomous verification and screenshot after interruption; completed focused checks and real desktop capture.

## Validation

- `node scripts/diagnostics/filmstrip_preview_verify.mjs`: PASS, 16 actual-component checks, zero page errors. Selection, concept/mesh context target, masks, keyboard, dismissal, disabled/loading states, original regeneration callback and 900/360px menu containment. Report/menu PNGs in evidence directory; inspected desktop-size fixture screenshot.
- `node scripts/diagnostics/document_dock_verify.mjs output/verification/filmstrip-preview-menu-20261121/dock-regression`: PASS, zero page errors/API writes; existing drag/clipboard/navigation and 12 model-viewer switches retained.
- `npm run build` in genie3d-app: PASS with existing browser externalization/chunk warnings.
- Computer Use: right-clicked actual desktop filmstrip, captured Send to Preview menu in genie3d-menu.png and dismissed with Escape. No project reference/generation changes. Full native matrix not claimed.
- `python scripts/agent_context.py check`: exit 1, broad inherited source drift plus scoped GenerationHistoryRail drift and stale generated index. No broad refresh.

## Recovery / next action

No owned processes remain. Send the real desktop screenshot for user review. Responsive filmstrip width is separate next-step work. Files/checks are saved; exact-file Guardian checkpoint requested next, preserving shared HEAD/index and including pre-existing edits in the scoped files.
