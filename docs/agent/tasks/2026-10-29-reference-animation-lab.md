# 2026-10-29-reference-animation-lab — Isolated animation playground

- Status: complete
- Updated: 2026-10-29
- Owner: Codex
- Goal: let Filip tune the reference-generation waving-square animation live, compare the original, and save/export settings without affecting the product.
- Scope: new dependency-free `tools/reference-animation-lab/` browser tool and bounded documentation additions. No production imports, routes, dependencies, backend, model, or launcher changes.
- Files owned: new lab directory and this task. Shared docs are append-only additions reviewed before writes.
- Baseline: main with extensive pre-existing modified/untracked files. Production ReferenceGenerationVisualizer.tsx SHA256 4D6BB6ED2E5CFDFBCD3872B63D6AED802A3F52BE7085CEEAECE6CFFC578420E0.
- Decision: preserve the canvas equations in a frozen development copy; use an independent local server. Rive/Lottie are unnecessary to tune the existing canvas implementation.

## Checkpoints

- Read mandatory/workflow/handoff/current notes, operations and exact source/call sites. No narrower AGENTS.md found under genie3d-app. Overview packet command failed because maintained overview exceeds its 24,000 character budget; loaded relevant files directly instead.
- Implemented 25 controls in an independent Canvas2D lab, four starting points, frozen original-settings comparison, shared clock/pause/step/scrub, four preview layouts, optional text overlay, browser-local drafts and named presets, bounded/validated JSON import/export, PNG export. Production source/package/build/route files untouched.
- Browser screenshots inspected at desktop and phone widths. Enlarged stacked mobile comparison to preserve readable captions. Lab opened beside chat on loopback port 1432 (exec session 74950); this is the only intentionally retained owned server.

## Validation

- `node --check tools/reference-animation-lab/lab.mjs` and renderer syntax PASS.
- `node tools/reference-animation-lab/verify.mjs` PASS in headless Edge: all 25 controls present, real numeric updates, reload persistence, named save/load/delete, pause/play/step/scrub/restart, original comparison equal dimensions, four aspect ratios, JSON export/import and invalid-import retention, PNG signature, responsive no-overflow, reduced-motion preference changes, zero browser errors, no requests outside lab, production source SHA256 unchanged. Evidence: output/verification/reference-animation-lab-20261029/{desktop,mobile}.png (local generated output).
- Initial verification attempts: sandbox child spawn EPERM (rerun with approved escalation); scrub step precision corrected; rapid emulated media changes coalesced in the test, corrected test by waiting for the intermediate preference to settle. Final verification passed.
- `python scripts/agent_context.py check` FAIL for extensive existing production fingerprints/stale generated index; no baseline refresh of unrelated work. Native/GPU/app build unrun because product code/dependencies are unchanged.

## Recovery / next action

- Only new lab files are owned. Preserve all existing work. Scoped Git Guardian logical checkpoint requested for new lab and task only; shared docs contain prior unrelated changes and are excluded from staging.
- User next action: tune http://127.0.0.1:1432 and export preferred JSON. Later product adoption requires a separate explicit integration; presets never change the app. Restart the lab with `node tools/reference-animation-lab/server.mjs` if the retained session ends.
