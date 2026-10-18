# 2026-10-16-status-bar-background — Static background during startup

- Status: complete
- Updated: 2026-10-16
- Owner: Codex
- Goal and acceptance checks: Keep bottom status bar background stationary and opaque from first paint while preserving its content entrance animation and all other startup animation.
- Authorized scope: StatusBar in genie3d-app/src/App.tsx only, plus task/changelog/shared notes and context fingerprints.
- Baseline: recovery/test-tree-candidate-3 with extensive existing shared edits. Latest shared notes reviewed; no active competing claim on StatusBar recorded.
- Evidence: Entire StatusBar motion.div fades from opacity 0 and rises from y:20 after 1.05 seconds; its background and top border move with its contents. Move existing animation unchanged onto the content cluster; outer bar becomes a static div.

## Validation

- PASS: `npm run build` (TypeScript/Vite; existing module externalization and bundle-size warnings).
- PASS: `python scripts/agent_context.py refresh` and `python scripts/agent_context.py check` (256 fingerprints, index, links and entry budget). Documentation reviewed; no architecture change.
- Source verified: existing opaque --bg-base color retained, existing content entrance parameters preserved, background wrapper has no motion props.
- Native visual startup acceptance not run. No new test required for this bounded presentation change.

## Recovery / next action

- Ready for user startup visual review. No launch/restart or owned process. Logical commit suggested after review of shared App.tsx edits; no Git mutations performed.
