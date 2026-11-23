# Surface v3 Stage5k — independent real-object quality qualification

- Status: complete
- Updated: 2026-11-13
- Owner: Coordinator (`@coordinator`); single-writer swarm workstreams (`protocol-ref`, `candidate-repro`, `independent-eval`, `client-discovery`, `resource-review`)
- Goal: Establish independent real-object quality criteria, reference provenance, controls, baseline reproduction, independent quantitative/visual evaluation, honest 7-field classification, limiting-cause diagnosis, and a concrete visual/intent review package for real generated assets (`panda` and `car`) without activating unapproved real deliveries.
- Baseline:
  - `HEAD`: `95886d34963308a02ea9a70dd15aa0dedfef06c7` (`main`)
  - Shared `.git/index` SHA256: `4066b1d9f7f7bef0eaadda9d176f4ea969ada152b730d8de289e07c9115af35a` (preserved untouched)
  - Stage5j ref: `refs/autosave/surface-v3-stage5j-20261113` -> `4d08b7a4109837821b31cb78f0e806faa951ec7f` (preserved untouched)
  - Handoff ref: `refs/autosave/geometry-autocorrect-antigravity-handoff-20261113` -> `77fcdb9073e51733ae2d6e11d04e8d4394910ba7` (parent for isolated checkpoints)
  - Working-tree status: 445 dirty/untracked lines; inherited `scripts/agent_context.py check` source-index drift count = 266.
  - Original assets verified:
    - `panda/surface/original.glb` SHA256 `8cd0f4c9c634b9361d500e7eacf1c2a3ec88d85ff6a866919568dfc6e53fb026` (ordered `geometry_sha256`: `70be2d00e09be3cd59a8cdf1a084ad2d7d0e9f3d55e12c386206f7954709a63c`)
    - `car/surface/original.glb` SHA256 `9d8e06f1a5b954aca5531a45678bf8736ec9fa039d24afedcb8f61f03416378b` (ordered `geometry_sha256`: `8abe6c95b1addd402a43d2dbaef2bfad457cadc2115c30ca4f49ac65682a28fd`)
    - `output/experiments/surface-rebuild-build/Release/genie-subdivision.exe` SHA256 `6e30b0c79e836a616155dda8bfa85154d9efeca7f81e808874f5b5d49d341e63`
    - `output/verification/surface-v3-stage5j-fixture-20261113-b/fixture.json` SHA256 `20cdc3b19a6c69692dbd99d85c658339d3edb862be450d471c2b2f975a9f0bc9`
    - `output/verification/surface-v3-stage5j-final-20261113-b/report.json` SHA256 `f3a0444736dd21b7dedea2976db9103460dd042fe462ddc8262d15a6f920728d`

## Scope & Single-Writer Ownership

- **Coordinator**:
  - Owns `docs/agent/tasks/2026-11-13-surface-v3-stage5k.md`, `docs/agent/SURFACE_V3_STAGE5K.md`, `docs/agent/STATE.md`, `docs/agent/INDEX.md`, `docs/agent/ARCHITECTURE.md`, `docs/agent/SURFACE_V3_AUTOCORRECT_PROPOSAL.md`, `AGENT_HANDOFF.md`, `AGENT_UPDATES.md`, `CHANGELOG.md`, and coordinator checkpoint files in `output/verification/surface-v3-stage5k-20261113-checkpoint/`.
  - Handles K0 baseline/declaration checkpoint, K6–K8 synthesis, context check, and isolated-index Git Guardian checkpoints (`refs/autosave/surface-v3-stage5k-20261113-declaration` and `refs/autosave/surface-v3-stage5k-20261113`).
- **`protocol-ref` (Workstream A, K1–K3)**:
  - Owns `docs/antigravity/geometry-autocorrect/10_STAGE5K_REFERENCE_PROVENANCE.md` and `docs/agent/SURFACE_V3_STAGE5K_PROFILE.json`.
  - Freezes provenance matrix, ROIs, cohorts (including uncovered/pinned vertices in denominator), fixed camera views, quantitative criteria, and positive/negative controls before new candidate evaluation.
- **`candidate-repro` (Workstream B, K4)**:
  - Owns `scripts/diagnostics/surface_v3_real_quality_verify.py`, `tests/test_surface_real_quality.py`, `output/verification/surface-v3-stage5k-fixture-20261113-a/`, and `output/verification/surface-v3-stage5k-final-20261113-a/`.
  - Reproduces the unchanged source-only baseline + controls + fresh-Session persistence + canonical/Float32 structural/path gates with `delivered.glb == original.glb` for unapproved real assets.
- **`independent-eval` (Workstream C, K5–K6)**:
  - Owns `output/verification/surface-v3-stage5k-20261113-checkpoint/verify-independent-quality.py`, `independent-quality.json`, `review-results.py`, and `output/verification/surface-v3-stage5k-review-20261113-a/`.
  - Independently recomputes all cohort metrics directly from `.glb`/`.npz`/`basis.bin` artifacts and renders/inspects matched clay views + blind A/B panels.
- **`client-discovery` (Workstream D, Read-Only Stage5l Prep)**:
  - Owns `docs/antigravity/geometry-autocorrect/11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md`.
- **`resource-review` (Workstream E, Read-Only Session & RAM Policy Audit)**:
  - Owns `output/verification/surface-v3-stage5k-20261113-checkpoint/resource-and-ram-policy-audit.json`.

## Guardrails

- **No Arbitrary Host-RAM Guards (`docs/agent/RAM_POLICY.md`)**: Keep `host_ram_reserve_bytes == 0`; never add memory-threshold admission/abort checks.
- **No Unapproved Real Activation**: Keep all real `delivered.glb` files byte-identical to `original.glb`.
- **No Overwriting Prior Evidence**: All `output/verification/surface-v3-stage5*` directories remain untouched.
- **No Shared Git Index Mutation**: Use `GIT_INDEX_FILE` isolated private index derived from `77fcdb9073e51733ae2d6e11d04e8d4394910ba7` via `scripts/git-safety/git-safe.ps1`.

## Explicit 7-Field Acceptance Dimensions (K6)

1. `source_valid`
2. `proposal_reproducible`
3. `structural_path_gates_pass`
4. `protected_geometry_reference_checks_pass`
5. `declared_real_quality_criteria_outcome` (`pass` | `fail` | `review_required_no_independent_3d_truth`)
6. `fresh_session_persistence_export_pass`
7. `user_approval_activation_state` (`false` unless explicit Filip approval)

## Milestone Checklist

- [x] K0: Starting state recorded and Stage5k task created
- [x] K1–K3: Reference provenance & Stage5k profile frozen + declaration checkpoint saved (`refs/autosave/surface-v3-stage5k-20261113_declaration` -> `6599583256bca7a295a9e1a457caafe69f80c72`)
- [x] D & E: Parallel read-only client/editor gap analysis and resource/RAM policy audit completed (`11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md`, `resource-and-ram-policy-audit.json`)
- [x] K4: Unchanged baseline reproduction, controls, and unit tests completed (`surface_v3_real_quality_verify.py`, `test_surface_real_quality.py`, 26/26 unit tests PASS, `fixture.json`, `report.json`)
- [x] K5–K6: Independent metric verification and inspected visual review package completed (`verify-independent-quality.py` -> `independent-quality.json`, `0` discrepancies, `23/23` `delivered.glb == original.glb`; `review-results.py` -> `4` inspected PNGs + `blind-ab-key.json` + `review-inspection.json`; `panda-body` = `fail`, `car-hood` = `review_required_no_independent_3d_truth`, overall = `fail`)
- [x] K7–K8: Limiting-cause diagnosis, maintained docs updated ([SURFACE_V3_STAGE5K.md](../SURFACE_V3_STAGE5K.md)), `check-delivery.py` and `agent_context.py check` recorded, final exact-file Git Guardian checkpoint saved at `refs/autosave/surface-v3-stage5k-20261113`

## Verification Receipts

- Targeted unit tests (`unittest tests.test_surface_real_quality tests.test_surface_path_clearance tests.test_surface_path_controls`): `Ran 26 tests in 6.010s` — `OK`.
- `check-delivery.py`: `overall_passed: true` (`12` docs, `5` Python ASTs, `12` evidence files, `519` local markdown links / `0` broken, `23/23` `delivered.glb == original.glb` byte-exact, `host_ram_reserve_bytes: 0`).
- `scripts/agent_context.py check`: `EXIT_CODE=1` strictly for `266` inherited `Source drift:` entries + `Generated source index is stale.` (recorded in `output/verification/surface-v3-stage5k-20261113-checkpoint/context-final-check.txt`, zero new drifts or errors; no broad `refresh`).
- Guardian final checkpoint: `refs/autosave/surface-v3-stage5k-20261113` (`output/verification/surface-v3-stage5k-20261113-checkpoint/final-checkpoint.json`), leaving shared `HEAD` (`95886d34963308a02ea9a70dd15aa0dedfef06c7`), `.git/index` (`4066b1d9f7f7bef0eaadda9d176f4ea969ada152b730d8de289e07c9115af35a`), `refs/autosave/surface-v3-stage5j-20261113` (`4d08b7a4109837821b31cb78f0e806faa951ec7f`), and `refs/autosave/geometry-autocorrect-antigravity-handoff-20261113` (`77fcdb9073e51733ae2d6e11d04e8d4394910ba7`) untouched.
