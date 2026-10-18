# 2026-10-08-fusion-resolution-audit — Screenshot and multi-angle audit

- Status: active
- Owner: Codex /root
- Goal: Explain candidate/main viewport discrepancy, actual resolution defaults and multi-angle fusion limitations before implementation.
- Authorized scope: read-only source and relevant saved diagnostic inspection; audit documentation only. No app changes, launches, model runs, or Git mutations.
- Baseline: recovery/test-tree-candidate-3; substantial pre-existing changes in frontend, Fusion backend and docs remain untouched.
- Files owned: this task record only.

## Checkpoints
- Read mandatory rules, state/index and Fusion contract. Overview packet failed its 24000-character ceiling (53511 characters); targeted source retrieval used instead.
- Confirmed independent candidate/main render paths and conservative topology-preserving donor projection as default.

## Validation
- Source inspection ongoing. No runtime or GPU checks requested or run.

## Recovery / next action
- Trace frontend resolution defaults through backend; inspect relevant saved reports without running reconstruction; report limitations and proposed changes for later implementation.

## Completed audit findings
- Candidate chooser serves original prior GLBs (server.py reconstruction_state); main viewport serves active result. Candidate identity cannot be matched conclusively to the screenshots alone.
- FusionInspector renders saved materials with ambient .6 and directional 1.4; Viewport3D applies neutral clay, ACES exposure .95, different lights and environment. No chooser-only decimation found. Faceting versus smooth appearance cannot be attributed exclusively to resolution without matching assets/normals.
- useGenerationSettings starts Low (octree 128); hardware below 11 GiB stays Low. MultiImageInput consumes settings but exposes only texture checkbox, no resolution controls. Server /reconstruct fallback is also 128. Presets exist at 128/256/384/512. Hardware reconnection can overwrite user settings; remember-settings does not persist octree/steps/guidance.
- Fresh Fusion generates up to four separately conditioned Hunyuan 2.1 candidates, registers them to DA3 evidence, then defaults to fuse_selective. Requires at least two independent supporting views; excludes prior-assisted views from local support. Two iterations; each displacement limited to min(two local edge lengths, 1.5% object span). Retains base connectivity; no missing-hole/part creation.
- regional_resolution 384–512 is ignored by selective dispatch; it only controls the alternate implicit path. Cached re-fusion offers no resolution input and reuses meshes/evidence.
- Existing output/verification/fusion-live-acceptance.json confirms topology_preserved=true, donors 409+692+494 of 33358 vertices (~4.8%); this is saved earlier-run evidence, not proof of the screenshot's exact active result.
- Proposal for later implementation: consistent comparison renderer and identities; visible geometry-resolution control with higher default and retained lower options; regeneration distinguished from cached fusion; visible donor/fallback diagnostics. Validate an increased default on this hardware before claiming performance or quality.

## Final validation and scope
- python scripts/agent_context.py check: PASS, 214 fingerprints (before final documentation-only checkpoint).
- No application code changed; no model jobs, launches, runtime tests, or Git mutations performed.
- Overview packet limit failure remains pre-existing; no fingerprint refresh needed.
- Status: complete (audit only). Next: user reviews findings before implementation, per explicit request.
