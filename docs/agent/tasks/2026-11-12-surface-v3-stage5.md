# 2026-11-12-surface-v3-stage5 — Graph-guided local representation

- Status: complete — scoped experiment delivered; Stage5 quality remains open
- Owner: Codex /root (single writer)
- Updated: 2026-11-12 04:38:39 UTC
- Goal: qualify an isolated GIG-guided OpenSubdiv local fitting adapter with explicit source mapping, exact attachment/protection, durable roundtrip and safe whole-assembly rejection; report remaining stages and outline.
- Scope: new offline representation/diagnostic/tests and maintained documentation. No production routes/editor/archive migration, whole-object layout, app/model launch or RAM admission guard. GIG v1 remains preserve-only.
- Baseline: main HEAD 95886d34963308a02ea9a70dd15aa0dedfef06c7; dirty shared tree preserved. Stage4c ref e392301e60faee1eee108bd4e028644a3ba87337.
- Owned: representation_v3.py, surface_v3_representation_verify.py, test_surface_representation.py, Stage5 profile/report/task; shared STATE/INDEX/ARCHITECTURE/proposal/CHANGELOG/HANDOFF/UPDATES (re-read before edits).
- Design: existing v2 inverse fit ignores hard pins. Reuse pinned native OpenSubdiv basis and sparse least squares through a separate source-bound adapter. Fit a local surface; bake by source-relative fixed blend on unchanged triangles. Representation includes residual source geometry, not a pure whole-object SubD conversion. Zero blend protects GIG hard/reject locks and exterior. Only C0 attachment claimed. Ambiguous/folded/noninjective charts reject.
- Acceptance frozen before measurements: profile v1; Stage4c six cases are named representation regressions, **not fresh held-outs**. Check source/graph/frame/profile binding, exact locks/collars, canonical save/load/native reevaluation, native/browser evaluator agreement, canonical/Float32 validity/path/contact, two independent triangle sampling scales, frozen core >=50% truth recovery/collar nonregression and bounded deviation from qualified target. Retain failures; no gate tuning after measurements. Real-panda/product gates remain open.
- RAM: zero host reserve; telemetry only. Actual OOM/cancellation propagate without committing output.

## Checkpoints

- Read MANDATORY/workflow/RAM policy/STATE/index/latest handoff+updates and relevant evaluator/layout/inverse-fit/intent/organic source. Overview packet refuses132923characters against24000cap; selective reads used. No owned workers running.
- Next: freeze protocol checkpoint, implement strict mapping/envelope/fitting and adversarial tests, then measured six-case qualification.

## Validation

- Stage5 not yet run. Stage4c baseline141tests pass; context check243 broad fingerprints/stale inventory.

## Recovery / next action

Do not reset shared tree/index. Use named Guardian commit-tree checkpoints and private index; preserve old experiments. Inspect task and any owned workers after interruption.

- Implementation checkpoint: strict representation/mapping/solver/persistence and11adversarial/native tests implemented. Portable native/actual TypeScript-in-Node agreement passes at1600/4096samples; sourcefit45focused tests pass12.286s. Full152regressions running session72869. One unused cage cell ring avoids open-boundary rounding, discovered on portable affine/quadratic test before benchmark. No benchmark candidates yet. Frozen protocolSHA7d017e9fc3a7531f705e24c617bf43ffad52424acc865b41f854f2731c801303 binds6prior qualified targets, profile and exact code. Next immutable implementation checkpoint and full run; no tuning thereafter.

- First frozen run retained:0/6, all reject at LSMR iteration limit before any candidate quality/audit.19.692s/253898752B sampled treeRSS/reserve0;152tests pass78.672s. Postmortem first design matrix columns0.0003917..5.8063, unscaled stop7/600iterations, condition929.83. Exact right-column scaling of full system including ridge converges stop2/185iterations/condition11.24. No truth or quality scores examined to choose repair. This is a documented numerical implementation repair after v1 failure, not a passing v1 claim; all profile/targets/gates unchanged.12tests now pass2.433s including explicit interior pin/conflicting hard position. Next freeze new source/protocol before quality evaluation; no further fitting/quality tuning.

- Final repaired run:0/6quality qualification, all6structural/roundtrip/protection/detail/reference/evaluator regressions pass. Core34.3559–46.7157percent/collar24.2268–28.4765percent improvement; unchanged50gate missed.24native audits and12actual native/TypeScript comparisons pass; precise position differences zero.225.438147s/612376576B sampled treeRSS/reserve0, minimum available1733722112B telemetry does not gate. No fitting/quality tuning after final freeze.
- Final153regressions PASS75.455s. Independent native-worker-position reconstruction reproduces6exact canonical hashes; graph/source/protocol/target/NPZ/GLB/envelope bindings, locks/export and all core/collar metrics independently verified. final-evidence.json records24/24native passes. Four review figures inspected; no visual overview acceptance substituted for failed quantitative gate.
- Report/current outline and STATE/INDEX/ARCHITECTURE/proposal/Stage4c follow-up/CHANGELOG updated. Next Stage5b fidelity via smaller/adaptive charts or derivative/residual constraints (proposals only), development-only selection and new frozen held-outs. Mixed/mechanical layout, real-panda/nonuniform mesh and actual browser/product qualification remain open; do not promote Stage6.
- No app/model/restart/project mutation or arbitrary RAM guard; no task-owned worker remains. Final documentation/context checks and named checkpoint pending below.

- Final checks PASS:3source ASTs,341local document links,6new-file whitespace checks, original panda GLB bytes unchanged, all review/run/figure/candidate hashes. Context exits1 for245broad existing/intentional source fingerprints (243baseline plus new representation/test) and stale generated inventory only; no other messages/no broad refresh. Full output/context-result.json retained externally.
- Recovery ref: refs/autosave/surface-v3-stage5-20261112. Final14owned-file Guardian checkpoint and shared HEAD/index verification saved to output/verification/surface-v3-stage5-20261112-checkpoint/final-checkpoint.json. Exact final commit belongs in that external receipt to avoid self-referential file hashes. First protocol, implementation, repaired protocol, solver postmortem, both runs and reviews retained; no owned process remains. No outstanding authorized experiment/report work. Next requested development should begin Stage5b, with the quality gate still open.
