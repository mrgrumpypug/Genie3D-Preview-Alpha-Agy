# 2026-09-29-slicer-orientation-followup — Correct slicer handoff orientation

- Status: complete
- Updated: 2026-09-29
- Owner: Codex
- Goal and acceptance checks:
  - Opening a generated model through **Send to Slicer** preserves the intended upright model orientation and places it correctly on the slicer bed.
  - The correction is deterministic and does not depend on a loose convex-hull facet heuristic that can tip organic models.
  - Existing independent slicer-unit scaling remains intact.
- Authorized scope and exclusions:
  - Scope: slicer/export transform path, focused tests, and required agent documentation.
  - Exclusions: reconstruction/model-generation changes, unrelated UI work, and cleanup of pre-existing changes.
- Files owned / potentially shared:
  - `genie3d_api/export_service.py`
  - `genie3d-app/src/components/Viewport3D.tsx` only if shared transform behavior requires alignment
  - focused export/slicer tests
  - this task record, `docs/agent/STATE.md`, and `CHANGELOG.md`
- Starting baseline:
  - Branch `recovery/test-tree-candidate-3` with extensive pre-existing uncommitted work.
  - The prior `2026-09-29-slicer-units-and-auto-level` task changed the same export/orientation path; its claims require source-level verification.
  - User evidence: Genie 3D preview appears naturally upright, while the slicer handoff result has an unwanted orientation after the prior attempted fix.

## Checkpoints

- Investigation started: inspect current export transform, its diff, mesh coordinate conventions, and focused tests before editing.
- Root cause verified: the prior backend still selected a convex-hull support facet and was allowed to rotate an already-upright model by as much as 10°. It also inferred whether the source was Y-up from relative bounding-box dimensions even though the source is a glTF/GLB with a defined Y-up coordinate system.
- Implementation: changed `auto_level_to_bed` to preserve the authored pose, apply a deterministic +90° X-axis conversion for GLB/glTF input, center XY, and ground the minimum Z at zero. Removed backend convex-hull alignment and bounding-box axis guessing. Conversion failures now propagate instead of silently producing a wrongly oriented export.
- Regression coverage: added a Y-up prism with a seven-degree sloped base and asserted that its authored vertical edge remains exactly Z-up after leveling while its lower bound is grounded at Z=0.

## Validation

- Passed: `python tests/test_real_export.py` — 4 tests, including orientation preservation, grounding, all real export formats, and failure preservation. The sandboxed attempt could not write Windows temporary directories; the same command passed outside the sandbox.
- Passed: `node --test tests/real-export.test.mjs tests/slicer-preferences.test.mjs` from `genie3d-app` — 8 tests covering verified export, independent slicer units, native launch requirements, and slicer preferences. The sandboxed attempt could not spawn Node workers; the same command passed outside the sandbox.
- Passed: `python -m py_compile genie3d_api/export_service.py`.
- Initial `python scripts/agent_context.py check` reported expected source-fingerprint drift for the related slicer/export files; the maintained architecture/state/task documentation was reviewed and updated before refreshing the generated inventory. After `python scripts/agent_context.py refresh`, `python scripts/agent_context.py check` passed with 180 source fingerprints, generated index, local links, and entry budget valid.
- Not run: native Creality Print visual acceptance; launching the desktop app or slicer was not required for the deterministic transform regression and would stop/replace active processes per repository operations policy.

## Recovery / next action

- No source follow-up is required. On the next normal desktop run, visually confirm one real **Open in Creality Print** handoff; if it differs from the authored pose, preserve the exported STL and compare its axes before changing the transform.

## Handoff / completion

- Complete. Slicer export orientation is deterministic and pose-preserving; independent slicer-unit scaling remains unchanged.
