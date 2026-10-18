# Mesh selection tools

- Owner: Codex root
- Status: active
- Goal: Box, brush and lasso selection in the mesh viewport, with highlighted selection, Delete and Split actions, inspired by the 2D masking toolbar.
- Scope: Frontend mesh selection, geometry operations, history/export integration, tests and documentation. Preserve existing sculpt/eraser and unrelated working-tree edits.
- Baseline: Existing per-mesh geometry history does not capture new split objects; scene-level reversible edits are needed.
- Acceptance: All three tools select mesh regions; add/subtract and clear work; delete removes the selected region; split creates a separate exportable mesh; undo/redo restores geometry and scene membership; textures/attributes preserved where supported.
- Open preference: asked whether cuts should seal for printing or use ordinary face editing. Selection UI and history work can proceed independently.

## Checkpoints

- Inspected Viewport3D and 2D SegmentView tool buttons, brush size controls, add/subtract modifiers and mask interaction conventions.

## Validation

Pending.

## Recovery / next action

Implement selection primitives and scene history, then integrate operation behavior and test in synthetic viewport.
