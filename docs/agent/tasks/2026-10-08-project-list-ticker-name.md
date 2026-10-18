# 2026-10-08-project-list-ticker-name — News ticker and fade effect for long project names in list view

- Status: complete
- Updated: 2026-10-08T16:35:00Z
- Owner: Antigravity
- Goal and acceptance checks:
  1. If a project in the Project Hub panel list view has a name longer than the available row width, the right edge displays a smooth gradient fade-out rather than an abrupt cutoff or ellipsis dots.
  2. On hover with a cursor, the overflowing name uncovers the entire text by smoothly scrolling to the left, pausing at the end, smoothly scrolling back to the right to the start, pausing at the start, and looping as long as the user stays hovered.
  3. Non-overflowing project names remain static without fade or animation.
  4. Follows modern UI design principles with smooth cubic-bezier transitions, accessible text rendering, and zero-overhead performance.
  5. All existing frontend tests pass and `python scripts/agent_context.py check` passes.
- Authorized scope:
  - `genie3d-app/src/components/Shell/WorkspaceShell.css`
  - `genie3d-app/src/components/Shell/ProjectHubContent.tsx`
- Starting baseline:
  - Branch: `recovery/test-tree-candidate-3`

## Checkpoints

- Created `ProjectNameTicker` component in `ProjectHubContent.tsx`:
  - Dynamically detects when content overflows container width using `ResizeObserver` and mouse enter triggers.
  - Automatically calculates pixel scroll distance (`--ticker-distance`) and duration (`--ticker-duration`) scaled gracefully based on distance.
  - Wraps item name text cleanly while preserving original DOM text content and accessibility.
- Enhanced styling in `WorkspaceShell.css`:
  - Applied `mask-image: linear-gradient(to right, black calc(100% - 24px), transparent 100%)` for smooth right-edge fade when overflowing, replacing hard ellipsis `...`.
  - Added dual-edge subtle gradient fade when hovering/scrolling (`linear-gradient(to right, transparent 0, black 14px, black calc(100% - 18px), transparent 100%)`).
  - Added `@keyframes project-name-ticker` with ping-pong timing: pause at start (0%-15%), smooth slide left to uncover full name (15%-45%), pause at end (45%-65%), smooth slide back to right (65%-90%), pause at start (90%-100%), looping continuously on hover.
  - Included smooth transition reset (`0.3s cubic-bezier`) so mouse leave eases gently back to origin without abrupt jump.
  - Included `@media (prefers-reduced-motion: reduce)` accessibility override.
- Integrated `ProjectNameTicker` into:
  - Active unsaved project row.
  - Saved project rows in the list view.
  - Recently Deleted rows in the list view.

## Validation

- `npm run build`: built client production bundle with 0 errors in 8.57s.
- `node --test tests/*.test.mjs`: all 69 frontend unit tests pass.
- `python scripts/agent_context.py refresh; python scripts/agent_context.py check`: PASS (214 source fingerprints, generated index, local links, budget).
