# Fluid targeting and stroke flow

- Owner: Codex root
- Status: complete
- Updated: 2026-09-15
- Goal: Acquire small remnants under the brush footprint; allow drag-in strokes starting on empty canvas; retain rapid precision clicks while a previous stroke finishes. Plan a less deforming Smooth tool.
- Scope: Fluid component, focused picking/input helpers and tests, synthetic browser fixture, eraser/Smooth documentation. Preserve legacy engine toggles and unrelated desktop/backend changes.
- Baseline: Git working tree contains unrelated desktop/backend/UI changes; inspect and preserve them. Fluid component remains the first beta implementation.
- Acceptance: footprint targeting finds subpixel fragments without snapping beyond its bound; outside-start drag acquires a mesh; rapid clicks execute against each preceding committed result; cancellation clears pending work; existing eraser tests/build pass.

## Checkpoints

- Source confirms center-ray-only targeting, early return on pointerdown misses, and ignored pointerdowns during finalization.
- Added world-space BVH projected-triangle footprint acquisition on center-ray misses (85% brush radius, maximum 24 CSS pixels); confirmed ray hit keeps visible front-side geometry. Projected overlay follows actual acquired contact. UI/outside points do not acquire.
- Empty presses arm a captured gesture; first contact begins the transaction. Buffered pointer events replay after finalization against current geometry. Cancellation clears pending events; every completed gesture retains separate history.
- Inspected Smooth's in-place updates, event-dependent sampling, Euclidean patch and X-only scale conversion. Wrote [repair plan](../SMOOTH_BRUSH_PLAN.md); no Smooth implementation changes.

## Validation

- `node --test tests/fluid-eraser.test.mjs`: 12/12 passed, including subpixel fragment acquisition, bounded distance and behind-camera rejection.
- Synthetic browser fixture: empty-start drag; 3 immediate taps with 3 distinct cut states and 3 undo entries; queued Escape rollback all passed.
- Native browser input: empty-space drag carved a visible continuous channel. Double-click produced triangle states 25,274 → Undo 24,974 → Undo 24,706, restoring pre-click drag result.
- Existing hold + Escape rollback fixture passed after native tests.
- Production `npm run build`: passed after sandbox spawn restriction was retried with escalation. Existing Manifold node:module and large-bundle warnings remain.
- Standalone fixture TypeScript check (`--ignoreConfig`): passed. `npm run lint` uses oxlint and reports existing warnings, no new Fluid findings. An initial ESLint invocation was unavailable because the project now uses oxlint; no dependencies installed.
- User's cat mesh and packaged Tauri application not tested/rebuilt. No GPU/backend process changes.
- Documentation check detected an unrelated pre-existing PrintBuildPreview source drift as well as the owned source changes. Preserve that unrelated drift for its owner rather than silently acknowledging it.
- Refreshed owned source baseline/index after documentation review, retaining the prior PrintBuildPreview fingerprint. Final `python scripts/agent_context.py check` reports only that unrelated file's drift; it is not a passing workspace check.

## Recovery / next action

- Test Vite server runs at 127.0.0.1:1421, exec session 52412. It does not launch the backend.
- Next: evaluate acquisition on the user's real remnant; implement the first slice of the Smooth plan separately. A drag still locks a single mesh and its initial surface. This change improves acquisition/input flow, not Boolean throughput or universal magnetic smoothing.
