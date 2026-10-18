# Fluid eraser implementation

- Status: complete
- Updated: 2026-09-13
- Owner: Codex /root
- Objective: implement the first usable, reversible Fluid beta with Method A, responsive surface-attached targeting, optional screen-space size and bounded hold-to-deepen. Preserve A/B/C and legacy interaction.
- Authorized scope: frontend sculpting, viewport integration, developer settings, history/diagnostics, focused tests and documentation. No GPU/model/backend changes; B2 remains a later experiment.
- Acceptance: frontend build/lint, actual Manifold geometry tests, session ordering/cancel checks, visual preview if available; document unrun hardware checks honestly.
- Files: src/features/sculpting/, Viewport3D.tsx, DevTools modal/diagnostics, useDevStore.ts, relevant docs and tests. One writer: /root.
- Baseline: existing source fingerprint record; source-only backup to .task-backups/2026-09-13-fluid-eraser before edits. No established root Git baseline.

## Checkpoints

- Read overview with prior task, operations, workflow and relevant current source. No narrower AGENTS.md found in scoped application search.
- User screenshot is visual evidence of faceting and a displayed 78.8 ms measurement, not a benchmark performed by this task.
- Source and package manifests backed up. Baseline TypeScript passed; Vite initially hit sandbox EPERM, then baseline build passed with approved escalation.
- Implemented worker-owned Manifold kernel with swept hulls and material provenance, bounded serial queue, projected BVH surface brush, screen sizing, bounded optional hold, cancellation/rollback, beta controls, attribute-preserving history, display-only texture/wireframe changes, honest diagnostic states, lazy serialized legacy lifecycle.
- Corrected legacy Manifold hull call to installed API's array signature. Three-mesh-bvh 0.8.3 was already installed transitively; now declared directly without downloading.
- Seven focused geometry/math/queue tests pass, including UV/material groups, STL round-trip, sample-rate consistency, discontinuity, nonuniform transforms, invalid/empty inputs and cancellation. TypeScript passes. Lint has warnings (existing and new hooks warnings being reviewed), no errors.
- Browser-tested the real viewport with synthetic textured sphere and secondary mesh: native continuous drag, Undo/Redo, texture and wireframe preservation, worker smoke, synthetic stationary hold and Escape/late-result rollback. Fixed temporary invisibility from empty draw groups and stale disabled Undo. Verified Legacy A remains visible/usable after beta and Ctrl+Z restores the beta cut.
- Added mirrored-transform winding correction, one-pass queued-path simplification with a 1%-radius error bound, overflow test, and legacy initialization/finalization regression test. Final suite has 11 passing tests.
- Benchmarked raw kernel batches at 48,768 and 195,840 triangles; the dense-mesh update target remains unmet. Results and interpretation are in FLUID_ERASER_BETA.md. Do not equate the last compute metric with end-to-end interaction latency.
- Updated implementation contract, architecture, state, index, proposal status and changelog. Reviewed fingerprint drift: limited to owned frontend/package files, including newly added modules.

## Validation

- PASS: `node --test tests/fluid-eraser.test.mjs` — 11 tests.
- PASS: `npm run build` — TypeScript plus Vite; worker/WASM emitted. Existing large-chunk and Manifold browser-externalization warnings remain.
- PASS with warnings: `npm run lint` — no errors; existing viewport ref/effect and unrelated component warnings remain. New runtime modules are lint-clean.
- PASS: browser worker smoke; native drag + Undo/Redo + display preservation + Legacy switch/keyboard undo; synthetic hold/Escape rollback (pointer capture stub only in synthetic timing harness, actual capture exercised by native drag).
- MEASURED: `node tests/fluid-eraser.bench.mjs`; CPU/kernel only. No universal performance pass claimed.
- NOT RUN: new desktop executable build, packaged Tauri/WebView verification, user's private mesh, 1M-triangle benchmark, full application/GPU inference suites. No model/backend code changed or model jobs started.
- Documentation fingerprint refresh/check pending final execution below.

## Recovery / next action

- Delivery: first opt-in beta complete; source default stays Legacy. Enable Method A + Fluid beta in the lab on the updated frontend. Next engineering work is performance profiling on representative generated meshes and remaining roadmap items in FLUID_ERASER_BETA.md.
- Isolated Vite test server left running at 127.0.0.1:1421, exec session 25626; synthetic fixture /tests/fluid-preview.html. Browser tab marked deliverable. Verify live port owner before stopping it; do not use project launchers for cleanup.
- Original source and package manifests remain under .task-backups/2026-09-13-fluid-eraser. Restore selectively only after reviewing subsequent changes; this is not blanket permission to overwrite newer work.

## Handoff / completion

- Completed the bounded first beta delivery, not the entire long-term proposal. Existing A/B/C are retained; B2/soft blending, persisted stroke replay/project journal, broader attribute support and full topology certification remain future work. The running desktop application was not restarted or repackaged.
