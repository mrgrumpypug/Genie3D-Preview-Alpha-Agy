# Connections wireframe icons

- Status: complete
- Owner: Codex
- Updated: 2026-10-22
- Objective: Add left-aligned wireframe icons to every Connections menu item; recreate the reference's three stacked cubes for Batch with slightly heavier lines.
- Scope: SVG component and DropZone menu/pill icon placement, usage/changelog and source context. Keep existing selection/popup/corner entry behavior.
- Baseline: main137cfa5; pre-existing shared docs/unrelated task edits preserved. Read mandatory rules, latest updates and relevant composer source.
- Files: ConnectionIcon.tsx, DropZone.tsx; own task and shared docs append only where appropriate.

## Checkpoints / verification

- Plan: draw clean rounded SVG paths, 18px/2.2 stroke on32px viewBox, consistent icon/text gap. Placeholder Connections get simple cube/layers glyphs. Reuse Batch cubes in selected pill. Frontend build and context checks pending; no model tests or app restart.
- Implemented ConnectionIcon SVG variants and explicit menu icon assignments. Decorative SVGs use currentColor and aria-hidden; fixed icon size/gap preserves text alignment. Reviewed React component checklist; no hooks/state added.
- `npm run build` PASS; `python scripts/agent_context.py check` PASS (280 fingerprints) after refresh; `git diff --check` PASS. Browser menu visual check PASS against running Vite; screenshot output/verification/connection-icons-20261022/menu.jpg. Temporary browser tab closed. Native WebView acceptance not run; no model tests/app restart.

## Next action

Complete; no owned process remains. Optional user/native visual acceptance next. Preserve unrelated shared edits when checkpointing.
