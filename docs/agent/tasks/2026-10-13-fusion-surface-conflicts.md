# Fusion surface conflicts

- Status: active
- Owner: Codex /root
- Updated: 2026-10-13
- Goal: address the reported lumpy car without restoring the displaced TSDF hull or nearest-neighbor vertex pulling; preserve tandem inference, disk buffers and animated preview.
- Scope: fusion_seamless.py, focused tests, cached CPU diagnostic and maintained documentation. No inference/model lifecycle changes or replacement of saved user outputs.
- Baseline: recovery/test-tree-candidate-3; extensive pre-existing edits including Gemini's evidence-poisson-v2 and duplicate-hull removal. Latest Gemini task marked implemented; re-read before edits.
- Findings: facing/mask/confidence currently omit depth agreement; weights discarded; entire first candidate anchors observed and unobserved areas; acceptance and component count hardcoded. Attached plan is a proposal, and Poisson guarantees/absolute metric claims are unsupported.
- Acceptance: reject occluded/depth-conflicting detail, keep completion out of observed surfaces, validate actual topology, focused regressions and a separate cached-car artifact if available. Visual quality remains an explicit check.
- Next: implement bounded evidence gates without changing frames, then compare cached outputs and record limitations.

## Checkpoint
- Implemented depth/visibility/free-space gates and restricted completion; no coordinate normalization or vertex displacement restored.
- Focused tests running, session 81115. Next: inspect tests and isolated cached-car proposal using existing evidence/candidates. Logical Git checkpoint requested after validation; shared pre-existing edits remain unstaged.

## Matched cached comparison
- Completed scripts/diagnostics/fusion_depth_gate_compare.py using four cached-aligned NPZ meshes and the five-photo evidence bundle; no inference, no user output replacement. Source is the existing e679a54b reconstruction outside this checkout (path supplied in earlier handoff and verified locally).
- Valid comparison: output/verification/fusion-depth-gates-20261013-b/report.json and before/after PNG/GLB. Baseline reproduces v2 facing/mask/confidence pooling plus full primary anchor, with deterministic sampling on both paths. Trial a used a stale world-mesh duplicate blob and must not support claims about the latest v2.
- V3 retained 30418 detail points plus 6688 inferred completion points. Four candidate contributions [9280,7936,9225,3977]. 107360 vertices / 214936 faces, watertight and one retained component. Discarded area 0.21696% fails the 0.1% dust allowance. CPU fusion ~15 seconds in this individual trial.
- All five depth residuals improve; silhouettes improve in four views, but fifth IoU falls 0.8443 to 0.8304. Render inspection: cleaner sides, frontal roughness persists, wheel detail softened. Not accepted. No production/app visual acceptance or full inference memory test performed.
- Architecture dependency: finishing the reported deformities requires coherent evidence-selected patch ownership with preserved interiors and narrow transitions. Current Poisson pooling still merges competing proposals. Primary hidden completion is explicitly an intermediate fallback; CADFit must remain optional and evidence-constrained. Do not claim depth confidence guarantees accuracy or absolute metric scale.
- Updated architecture/state/changelog. Final focused tests and context check pending. No diagnostic processes intentionally left running after final checks. Shared files/pre-existing changes preserved; logical Git checkpoint requested, not staged wholesale.
- Status: checkpointed, surface-quality goal incomplete. Next: implement complementary patch ownership against the matched baseline; require useful details from multiple candidates and per-view fidelity before replacing saved results.

## Final verification
- PASS: venv/Scripts/python.exe -m unittest tests.test_fusion_seamless tests.test_fusion_buffers tests.test_fusion_integration tests.test_isolated_worker tests.test_fusion_evidence — 43 tests, 21.066 seconds.
- PASS: python scripts/agent_context.py refresh then check — 238 fingerprints, index, links and entry budget. Maintained documentation reviewed before refresh.
- PASS: scoped git diff --check for architecture/state/changelog. Runtime/visual limitations above remain; this checkpoint does not mark the surface-quality goal complete.
- No running test/diagnostic sessions remain. Changes left uncommitted with existing cross-agent edits intact.
