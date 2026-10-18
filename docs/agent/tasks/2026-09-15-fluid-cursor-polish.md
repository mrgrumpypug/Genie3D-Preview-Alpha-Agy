# 2026-09-15-fluid-cursor-polish — Persistent viewport brush

- Status: complete
- Owner: Codex root
- Updated: 2026-09-15
- Goal: Keep the Fluid brush visible over empty viewport space; retain normal cursors over UI.
- Scope: Viewport cursor presentation and documentation; preserve cutting engines and developer toggles.
- Files: `genie3d-app/src/components/Viewport3D.tsx`, beta documentation, state and changelog.
- Baseline: Existing Fluid beta and subsequent model-orchestration changes; no Git baseline available.

## Checkpoints

- Read current state, workflow and viewport source. Fluid suppresses the DOM ring while the viewport parent hides the native cursor. Surface overlays disappear on ray misses.
- Plan: Canvas-only cursor ownership, capture-phase position tracking, persistent subtle Fluid ring with screen-size matching. Keep projected contact overlay.

## Validation

- `npm run build`: passed (existing bundle-size and Manifold node:module warnings).
- `node --test tests/fluid-eraser.test.mjs`: all 11 passed.
- Browser fixture: native drag across empty space shows a 60px ring. Moving to Spin removes the ring; computed UI cursor is pointer and canvas cursor is none. Surface cutting implementation unchanged.
- Packaged desktop not launched or rebuilt; synthetic browser scene used.
- Standalone browser fixture TypeScript check with `--ignoreConfig`: passed.
- Reviewed sole source drift (Viewport3D), updated beta contract and refreshed baseline. `python scripts/agent_context.py check`: passed, 99 fingerprints and document links/budget.

## Recovery / next action

- Vite test server on 1421, exec session 52619. Do not restart backend or desktop launchers.
- Complete; next user evaluation is the updated viewport in the app. Desktop executable still requires a separate build to embed these frontend changes.
