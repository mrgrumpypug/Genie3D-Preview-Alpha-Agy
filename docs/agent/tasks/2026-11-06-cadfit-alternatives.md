# CADFit alternative: deterministic whole-surface reconstruction

- Status: complete (investigation/proposal only)
- Updated: 2026-11-06
- Owner: Codex /root
- Goal: investigate alternatives matching the user's clarified intent: process the whole model, reconstruct geometric structure/curvature deterministically, remove geometric irregularities or rebuild the surface entirely.
- Acceptance: source-grounded diagnosis; primary-source comparison; concrete recommended architecture and bounded validation plan; distinguish research from verified implementation.
- Authorized scope: source/documentation investigation and public research; documentation only. No production redesign, model runs, installation, app restart or asset mutation.
- Files owned: this task and docs/agent/CADFIT_ALTERNATIVES.md. Shared STATE/INDEX/CHANGELOG/AGENT_UPDATES receive narrowly scoped entries after re-reading.
- Baseline: main, extensive existing unrelated modifications retained. Mandatory/handoff/latest updates/state/index/workflow and October23 audit read. Overview packet failed size ceiling (119171 > 24000); selective reads used.

## Checkpoints

- Current source confirms closed-volume prerequisite, whole-STL reconstruction, one upstream iteration, fillet/chamfer disabled, and geometric/photographic acceptance gates. October23 findings remain historical test evidence, not rerun results.
- Research complete: [proposal](../CADFIT_ALTERNATIVES.md) compares CGAL/OCCT hybrid construction, commercial surface reverse engineering, Point2CAD, RFEPS and screened Poisson. Seven successful Exa searches/33 result slots plus primary-page fetches; duplicate/secondary results not counted as independent evidence. An initial missing-objective tool schema error was corrected; an unavailable OCCT page was replaced by the official alternate.
- Recommended representation: entire analytic/freeform surface network with shared feature curves, joint continuity/regularity solving and validated tessellation. Explicitly addresses geometric removal versus texture materials, open/invalid inputs, deterministic scope, detail preservation and partial outcomes. No production architecture changes made.
- STATE/INDEX/CHANGELOG receive narrow research entries; shared pre-existing work retained.

## Validation

- No application tests required for research-only changes; no performance/visual capability claim.
- `python scripts/agent_context.py check`: exit1 for broad existing source-fingerprint drift and stale generated source index. No application source was changed by this task; no broad refresh performed.
- No local-link or entry-budget error reported. Application/model/visual/performance tests not run for this documentation-only investigation.

## Recovery / next action

- Next implementation candidate: isolated CPU hybrid-surface fixture with known truth, smooth/creased joins and protected recess; then exact saved-car comparison with unchanged resource guards. This is proposed future work, not started. No task-owned process remains.
