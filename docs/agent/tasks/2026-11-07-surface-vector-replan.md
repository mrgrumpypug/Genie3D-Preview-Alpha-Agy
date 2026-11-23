# Surface reconstruction replan after real-object failures and wireframe correction

- Status: complete — revised plan only; implementation remains unrun
- Updated: 2026-11-07 Europe/Prague
- Owner: Codex /root
- Goal and acceptance checks: revise implementation/reuse plan around feature-driven shape reconstruction and coherent surface wireframe, with shaded editing/precision; explicitly address panda/car failure evidence and the difference between surface edges and off-surface spline poles. Provide ordered experiments, measurable gates and bounded implementation seams.
- Authorized scope: planning/research documentation only; no engine, UI, runtime or existing report changes, model downloads, inference, launches or user project mutations.
- Files owned: docs/agent/SURFACE_VECTOR_REBUILD_PLAN.md, this task; narrow pointers in SURFACE_RECONSTRUCTION_PLAN.md/SURFACE_FINISH.md/STATE.md/INDEX.md and append-only shared notes/changelog.
- Baseline: main, extensive pre-existing dirty tree. Benchmark task complete:2fresh generations/0accepted finishes. Prior source/docs checkpointfd45279599876b9e0cbf137990edccd304c5765d preserved. No other active source owner observed in latest shared notes.

## Checkpoints

- Read MANDATORY/workflow/shared handoff/latest updates/STATE/INDEX, historical plan, benchmark and relevant source. Overview packet exceeds24000budget (121474characters); selective reads used. Source confirms whole-shape-only analytic recognition, raw-source reprojection during quad layout, and report buildNet connecting off-surface control poles. Those are implementation limitations, not a vectorization solution.
- Primary-source research in progress: CGAL regional shape detection, feature-driven QuadWild and OpenSubdiv surface evaluation. New dependencies remain candidates until source/build/runtime qualification. Existing native Truck/quadfit/CADCraft reuse will be scoped to what each actually provides.

## Validation

- Read-only source/primary-document inspection complete for bounded CGAL shape detection, QuadWild CLI/build configuration and OpenSubdiv Far/Bfr example code. These establish candidate capabilities, not a pinned Windows build or real-model success. QuadWild's Gurobi/CoMISo dependency is explicitly a qualification risk, not a required default installation.
- New plan records primary quad/SubD representation, regional feature/regularization/layout stages, separate on-surface wireframe versus cage/analytic guides, bounded analytic components, v2 persistence, deliberate correction policy, measurable proof gates and five implementation milestones. The first milestone is an aligned editable curved-panel evaluator proof; full reconstruction qualification follows before product integration.
- Owned plan/task local-link and whitespace validation PASS. Narrow tracked doc diff check PASS; shared STATE retains its pre-existing blank EOF. Context check exit1 for existing broad source-fingerprint/index drift; log output/verification/surface-vector-replan-context-20261107.txt, no local-link/budget error reported. No broad refresh.
- No application source, model, runtime or report changes; no builds/inference/app restarts. Existing18backend/40frontend and0/2finish benchmark results remain historical evidence, not tests of v2.

## Recovery / next action

- Planning complete. Next implementation task claims a bounded version2 document/OpenSubdiv adapter and native/browser surface-wireframe proof, then qualifies regional feature reconstruction and constrained layout. Do not resume v1 with only a pole-overlay change or loosen its gate to relabel rejected results. No owned process remains.

## Handoff / completion

- Revised plan: ../SURFACE_VECTOR_REBUILD_PLAN.md. Historical v1 plan marked superseded; Surface contract/INDEX/STATE/changelog updated with planning-only status. Latest user intent and annotation addressed: infer clean features/curves and connected geometry, with a coherent editable surface wireframe. Preserve existing generation-settings entry point and usable editor/precision/job infrastructure. Final Guardian checkpoint follows.
- Guardian checkpoint475bd7191c976d6b179dbcc45ce4aad124da31bb at refs/autosave/surface-vector-replan-20261107 preserves final plan/docs; main/shared index unchanged. Completion receipt only follows checkpoint.
