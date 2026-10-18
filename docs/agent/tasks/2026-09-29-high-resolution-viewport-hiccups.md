# 2026-09-29-high-resolution-viewport-hiccups — Keep dense meshes responsive in the viewport

- Status: complete
- Updated: 2026-09-29T16:14:00Z
- Owner: Codex `/root`
- Goal and acceptance checks: remove avoidable frame-time spikes for high-octree meshes while preserving the original GLB and exported geometry; idle/orbit viewport input must not perform dense-mesh picking; texture and wireframe toggles must still update; frontend build and focused regression checks must pass.
- Authorized scope and exclusions: viewport/runtime optimization and focused tests/docs only. Do not change generation resolution, decimate exported geometry, redesign sculpting, or alter unrelated in-progress work.
- Files owned / potentially shared: `genie3d-app/src/components/Viewport3D.tsx`, a focused test under `genie3d-app/tests/`, this task record, `docs/agent/STATE.md`, and `CHANGELOG.md`. `Viewport3D.tsx`, state, and changelog contain pre-existing edits and must be patched narrowly.
- Starting baseline: branch `recovery/test-tree-candidate-3`; dirty worktree with substantial pre-existing changes. `Viewport3D.tsx` was already modified before this task.

## Checkpoints

- Read `MANDATORY.md`, `AGENTS.md`, current state, context index, and the required Genie task skill. Initial overview packet exceeded its 24,000-character guard, so source was retrieved narrowly instead.
- Source evidence: the loaded GLB root is permanently registered as a React Three Fiber pointer target through `onPointerDown` and `onPointerMove`, even when no mesh tool is active. R3F therefore performs triangle raycasting before the handlers' early returns. The component also traverses the whole loaded scene on every rendered frame solely to synchronize texture/wireframe state.
- Working hypothesis: dense-mesh raycasts on ordinary cursor/orbit input are the principal resolution-dependent hiccup; repeated scene traversal is an additional avoidable per-frame cost. Preserve full geometry and conditionally enable picking only for tools that require it.
- Implemented a narrow `Viewport3D.tsx` change: model pointer handlers are present only for active legacy sculpt brushes. Fluid erase and selection retain their independent picking implementations. Converted display-only material synchronization from `useFrame` to a dependency-driven `useEffect`.
- Added `tests/viewport-performance.test.mjs` to guard both performance contracts without loading or altering a model asset.

## Validation

- Passed: `npm run build` (TypeScript and Vite production build; existing bundle-size and browser-external warnings only).
- Passed: `node --test tests/viewport-performance.test.mjs` (2/2).
- Passed: `node --test` (53/53 frontend tests).
- Passed after refreshing the reviewed source baseline: `python scripts/agent_context.py check` (181 fingerprints, generated index, local links, and entry budget).
- `git diff --check` reported whitespace on pre-existing modified `Viewport3D.tsx` lines unrelated to this patch; no new task lines were implicated.
- Not run: native application/high-octree A/B interaction check. Repository operations guidance discourages using launchers as a documentation check, and no known representative dense GLB was supplied as a test fixture.

## Recovery / next action

- Next optional acceptance step: open the same high-octree model in a rebuilt native app and compare idle spin/orbit/pointer smoothness. If a tool-specific hitch remains, profile that tool's independent picker rather than reducing mesh resolution.

## Handoff / completion

- Full generated/exported geometry is preserved. The normal viewport no longer pays dense triangle-picking cost for cursor movement, while sculpting, fluid erase, selection, texture toggling, and wireframe paths retain their intended ownership. No commit was requested or created.
