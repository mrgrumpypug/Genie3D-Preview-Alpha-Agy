# Surface v3 Stage 2 — durable Geometry Intent Graph

- Status: complete — graph-only foundation
- Updated: 2026-11-11, Europe/Prague
- Owner: Codex /root; single writer
- Goal: implement minimal versioned GIG, source-scoped evidence/regions/features/relationships/protection, strict source/reference validation and graph-only save/reopen. Then report remaining stages, next step and updated project outline.
- Acceptance: deterministic Stage1 conversion; graph roundtrip without geometry mutation; strict invalid/stale/version/transform/barycentric/artifact rejection; bounded hashed support artifacts; failed writes cannot damage an existing graph; preservation does not become correction permission; fixtures plus saved panda/car evidence; baseline regressions.
- Scope: new surfaces/intent.py, new graph behavior tests and graph diagnostic; narrow docs/coordination. No correction/remeshing, new detectors, evaluator refactor, API/editor/project/GLB integration, model inference or app restart. No arbitrary host-RAM guards; input/file/cardinality bounds are format constraints.
- Owned files: genie3d_api/surfaces/intent.py, tests/test_surface_intent.py, scripts/diagnostics/surface_v3_intent_verify.py, docs/agent/SURFACE_V3_STAGE2.md and this task. Shared state/index/architecture/proposal/changelog/handoff/updates re-read before edits.
- Baseline: dirty main retained; prior verified checkpoint refs/autosave/ram-runtime-stage1-20261111 at57395f1cb907e9c39d7aa96512d18917d775fe8e. Read mandatory/shared/current state/workflow/RAM skill/proposal and relevant source. No narrower AGENTS.md found in owned areas. No overlapping active writer found in latest entries.

## Checkpoints

- Stage2 authorized by latest user instruction. Begin with a strict single-source, ordered-geometry graph; do not fabricate semantic intent or correction acceptance. Source bytes are optional for synthetic inputs, but ordered geometry/frame identity are mandatory. Existing analysis/viewer remain unchanged.
- Implemented intent.py, behavior tests and standalone graph diagnostic. First16graph checks PASS4.417s after correcting the test artifact-mutator to update its content-addressed path as well as hash. Added further source ownership/boundary/late-cancellation checks; final combined regression currently running session13093, no final outcome claimed. Required overview packet exceeds130529/24000chars; selective source reads used.
- First four-case graph diagnostic PASS12.221s/232230912bytes sampled process RSS/zero host reserve. Every graph roundtrips exactly, stale source/future versions reject, all source arrays/artifacts and real GLB bytes unchanged. Final code gained stricter metadata/boundary checks after this run, so a fresh final artifact will follow tests. No app restart/model/geometry correction.

## Validation

Final19graph tests PASS7.043s. Combined93tests PASS90.111s includes18graph+75existing Stage1/surface/RAM regressions; final graph rerun adds late-cancellation test,94distinct checks total. Scoped source whitespace and Python AST PASS. Source checkpoint5a28695f6540da04181630463ad7a19359ca8961 at refs/autosave/surface-v3-stage2-20261111 verified, shared HEAD/index unchanged.

Final four-case artifact output/verification/surface-v3-stage2-20261111-b completes9.249s/219516928bytes sampled process RSS/zero host reserve, minimum observed availableRAM832385024bytes (nonblocking). Boss12regions/9features/11relationships, organic3/0/0, panda4/1/0, car20/17/3; each1protection constraint. Exact graph/artifact roundtrip, stale/future rejection, all source arrays/Stage1NPZ/analysis/realGLB bytes unchanged. Actual original GLBs independently loaded to verify ordered geometry. Final code hashes match run-b receipt. No app/frontend/native change, build, restart, model inference or geometry correction.

SURFACE_V3_STAGE2.md records contract, limits, single-writer atomic/revision behavior, versioned correction boundary, results, reproduction, remaining stages and Stage3 recommendation. Maintained state/index/architecture/proposal/Stage1 pointer/changelog updated. Final56owned-document links/whitespace and source AST/implementation whitespace PASS. Context exits1 for238broad existing/intentional fingerprints/stale generated index only, no broken links/entry-budget/other errors and no broad refresh. Final run-b code hashes independently match workspace. Receipt directory output/verification/surface-v3-stage2-checkpoint-20261111.

## Recovery / next action

All authorized Stage2 work/report/outline complete. Guardian final source/docs checkpoint is named refs/autosave/surface-v3-stage2-20261111, with exact final hash and unchanged shared HEAD/index receipt at output/verification/surface-v3-stage2-checkpoint-20261111/final-checkpoint.json. Recommended next task Stage3 starts by freezing baselines/tolerances before a versioned eligible-band candidate/correction validator. No task-owned process running.
