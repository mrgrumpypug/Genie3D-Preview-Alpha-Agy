# Surface v3 Stage5k-R — sliver-safe baseline & reference-guided artist redraw

- Status: complete
- Updated: 2026-11-16
- Owner: Coordinator (`@coordinator`); single-writer swarm workstreams (`protocol-5kr`, `ref-confidence`, `guided-redraw`, `stage5kr-runner`, `stage5kr-eval`, `verifier-5kr`)
- Goal: Resolve Stage5k's `panda-body` sliver-triangle dihedral (`47.716°`) and cotangent-Laplacian (`+36.77%`) failure via a sliver-safe baseline (Candidate a: `sliver_safe_baseline`) and introduce a reference-guided artist redraw pipeline (Candidate b: `reference_artist_redraw`) combining reference confidence observation, guided bilateral normal filtering, Sobolev/Nehab normal-integrated vertex solving with contour crease/detail boost, sliver regularization, and exact `path_clearance_v3`, while enforcing all Stage5k structural, protection, ROI, silhouette, Float32, and delivery-safety invariants.
- Baseline (verified prior to R1 freeze):
  - `HEAD`: `95886d34963308a02ea9a70dd15aa0dedfef06c7` (`main`)
  - Shared `.git/index` SHA256: `4066b1d9f7f7bef0eaadda9d176f4ea969ada152b730d8de289e07c9115af35a` (preserved untouched)
  - Stage5j ref: `refs/autosave/surface-v3-stage5j-20261113` -> `4d08b7a4109837821b31cb78f0e806faa951ec7f` (preserved untouched)
  - Handoff ref: `refs/autosave/geometry-autocorrect-antigravity-handoff-20261113` -> `77fcdb9073e51733ae2d6e11d04e8d4394910ba7` (preserved untouched)
  - Stage5k declaration ref: `refs/autosave/surface-v3-stage5k-20261113_declaration` -> `6599583256bca7a295a9e1a4d57caafe69f80c72` (preserved untouched)
  - Stage5k final ref: `refs/autosave/surface-v3-stage5k-20261113` -> `59d810e4e9ad69d5d06c49c7be386c39001388cd` (parent for Stage5k-R declaration checkpoint; preserved untouched)
  - Stage5k-R declaration ref: `refs/autosave/surface-v3-stage5kr-20261116_declaration` -> `c028bfdbb3e3724950627bffd121f62ff4e9473d` (parent for Stage5k-R final checkpoint; preserved untouched)
  - Working-tree status at R0: `456` dirty/untracked lines; inherited `scripts/agent_context.py check` source-index drift count = `268`
  - Verified immutable benchmark & Stage5k bindings:
    - `output/verification/surface-image-benchmark-20261107-a/panda/surface/original.glb` SHA256 `8cd0f4c9c634b9361d500e7eacf1c2a3ec88d85ff6a866919568dfc6e53fb026` (ordered `geometry_sha256`: `70be2d00e09be3cd59a8cdf1a084ad2d7d0e9f3d55e12c386206f7954709a63c`)
    - `output/verification/surface-image-benchmark-20261107-a/car/surface/original.glb` SHA256 `9d8e06f1a5b954aca5531a45678bf8736ec9fa039d24afedcb8f61f03416378b` (ordered `geometry_sha256`: `8abe6c95b1addd402a43d2dbaef2bfad457cadc2115c30ca4f49ac65682a28fd`)
    - `output/experiments/surface-rebuild-build/Release/genie-subdivision.exe` SHA256 `6e30b0c79e836a616155dda8bfa85154d9efeca7f81e808874f5b5d49d341e63`
    - `docs/agent/SURFACE_V3_STAGE5K_PROFILE.json` SHA256 `aba8322cb9087a9da28ffe079a2597a247e00787205594e39e3155f1e220cc0f`
    - `output/verification/surface-v3-stage5k-fixture-20261113-a/fixture.json` SHA256 `16285d3829830b4be1e98b04340bab2e524071e1c1be750b3383a0a82b544c9f`
    - `output/verification/surface-v3-stage5k-final-20261113-a/report.json` SHA256 `32773be85c7ce503f15a513f2deaa8791240f4af27d8ac2a68be333c9ec136cb`
    - `output/verification/surface-v3-stage5k-20261113-checkpoint/independent-quality.json` SHA256 `3a8ed2d3ebef29363cbe02c83d881b723954be5a6538d6e353fba5936da4c4c7`
    - `output/verification/surface-v3-stage5k-20261113-checkpoint/final-checkpoint.json` SHA256 `863334722b2208ce6a1cc54c9d108465af4c6124b1133d6bc0a6a483f4b481da`

## Scope & Single-Writer Ownership

- **`protocol-5kr` (R0–R1 Declaration Freeze & R6 Final Docs / Checkpoint)**:
  - Declaration artifacts: `docs/agent/tasks/2026-11-16-surface-v3-stage5kr.md`, `docs/agent/SURFACE_V3_STAGE5KR_PROFILE.json`, `output/verification/surface-v3-stage5kr-20261116-checkpoint/starting-state.json`, `output/verification/surface-v3-stage5kr-20261116-checkpoint/declaration-checkpoint.json`, `private-index-decl`.
  - Final documentation & checkpoint artifacts: `docs/agent/SURFACE_V3_STAGE5KR.md`, maintained updates (`STATE.md`, `INDEX.md`, `ARCHITECTURE.md`, `SURFACE_V3_AUTOCORRECT_PROPOSAL.md`, `CHANGELOG.md`, `AGENT_HANDOFF.md`, `AGENT_UPDATES.md`, this task file), and `output/verification/surface-v3-stage5kr-20261116-checkpoint/{private-index-final, final-checkpoint.json}`.
- **`ref-confidence` (R2 Reference Observation & Confidence Layer)**:
  - Owns `genie3d_api/surfaces/reference_confidence_v3.py` (`40,656` B, SHA-256 `f8ec5ce0b3fc5f281648c031a68f013277af88df78446be0828efe75982a8336`).
- **`guided-redraw` (R3 Sliver Regularization & Reference-Guided Redraw Engine)**:
  - Owns `genie3d_api/surfaces/guided_redraw_v3.py` (`82,443` B, SHA-256 `3b245816785964bd9b25cea2f3e385966ea1298df6fd476773bb0c83dc7fdd19`). Existing Stage1–5j/5k `genie3d_api/surfaces/` modules remain byte-identical.
- **`stage5kr-runner` (R4 Diagnostic Freeze & Benchmark Execution)**:
  - Owns `scripts/diagnostics/surface_v3_stage5kr_verify.py` (`68,683` B, SHA-256 `25ccece69dfff41cfa90506e6f71295b6e6cedc68957cb813628cb7171b61f17`), `output/verification/surface-v3-stage5kr-fixture-20261116-a/fixture.json`, and `output/verification/surface-v3-stage5kr-final-20261116-a/report.json` + per-case artifacts.
- **`stage5kr-eval` (R5 Independent Verification & Visual Review Package)**:
  - Owns `output/verification/surface-v3-stage5kr-20261116-checkpoint/verify-independent-stage5kr.py`, `independent-quality.json`, `render-stage5kr-review.py`, and `output/verification/surface-v3-stage5kr-review-20261116-a/` (`4` PNGs + `blind-ab-key.json` + `review-inspection.json`).
- **`verifier-5kr` (R4 Unit Tests, Review & R6 Delivery/Context Audit)**:
  - Owns `tests/test_surface_reference_guided.py` (`43,057` B, SHA-256 `a7c95881dc41007788c288a5b3f1fde407bfac76e9c088b1e1091ff6a4e7a92c`) and `output/verification/surface-v3-stage5kr-20261116-checkpoint/check-delivery.py` (plus running `unittest` and `scripts/agent_context.py check`).

## Guardrails

- **No Arbitrary Host-RAM Guards ([RAM_POLICY.md](../RAM_POLICY.md))**: `host_ram_reserve_bytes == 0`, `allow_arbitrary_ram_guard == false`; zero arbitrary free-RAM, percent-RAM, or commit-headroom admission/abort/downgrade guards. Only passive telemetry and real `MemoryError` propagation.
- **Immutable Stage1–5j/5k Sources & Evidence**: Do not modify `organic_v3.py`, `detail_atlas_v3.py`, `edited_detail_v3.py`, `synchronized_edit_v3.py`, `path_clearance_v3.py`, or any `output/verification/surface-v3-stage5*` / `surface-v3-stage4*` / `surface-image-benchmark-20261107-a` files.
- **No Unapproved Real Activation**: Until `declared_real_quality_criteria == 'pass'` and explicit human `user_approval_state == 'approved'`, all real `delivered.glb` outputs must remain byte-exact copies of `original.glb` (`product_approved == false`).
- **Full Cohort Denominator Enforced**: Never exclude `contact_frozen`, `atlas_uncovered`, or `solver_unsupported` vertices from `core`, `collar`, or `eligible` scoring denominators.
- **No Shared Git Index or HEAD Mutation**: Use `scripts/git-safety/git-safe.ps1` with `GIT_INDEX_FILE` pointing to an isolated private index.

## Candidate Specifications ([SURFACE_V3_STAGE5KR_PROFILE.json](../SURFACE_V3_STAGE5KR_PROFILE.json))

1. **Candidate (a) — `sliver_safe_baseline`**:
   - Rest-parent (`organic_v3` + `detail_atlas_v3` Stage5h/5k rest-parent) + quality-weighted sliver displacement regularization + joint dihedral / area-normalized cotangent-Laplacian / Float32-Float64 coherence damping.
   - Achieves `max_dihedral_delta <= 4.2630°` (`core p95 = 0.7447°` on `panda-body`; `1.8721°` / `p95 = 0.2635°` on `car-hood`), improves core cotangent Laplacian roughness (`-1.09%` panda / `-5.92%` car), passes all 5 coherence & dihedral tolerances in Float64 + Float32, and passes `8/8` `SliverSafeEditSession` + `synchronized_edit_v3.qualify` bounded edits (`0` inconclusive clearance pairs) + `16/16` stale/tamper negatives.
2. **Candidate (b) — `reference_artist_redraw`**:
   - Reference confidence observation (`genie.reference-confidence-v3`) + quality-weighted guided bilateral face normal filtering + Sobolev/Nehab normal-integrated vertex solve + sliver displacement regularization + Float64/Float32 orientation path + exact `path_clearance_v3`.
   - `maximum_movement_extent_fraction = 0.008` budget (`1.7278e-03` max disp on `panda-body`, `1.2168e-03` on `car-hood`; `7x–20x` larger than Stage5k baseline), clamps max dihedral (`3.3900°` panda, `0.6869°` car), passes all coherence/structural/path/protection/ROI/shell/silhouette checks in Float64 + Float32, and visibly straightens Zebra reflection bands on smooth surfaces while preserving creases.

## Explicit 7-Field Acceptance Dimensions

1. `source_valid`: `true`
2. `proposal_reproducible`: `true`
3. `structural_and_path_gates_pass`: `true`
4. `protected_geometry_and_reference_checks_pass`: `true`
5. `declared_real_quality_criteria`: `fail` (`baseline_stage5k`); **`review_required_no_independent_3d_truth`** (`candidate_a_sliver_safe` & `candidate_b_reference_artist_redraw`)
6. `fresh_session_persistence_and_export_pass`: `true`
7. `user_approval_state`: `pending_user_review` (`product_approved: false`, `real_delivery_activated: false`, `33/33` `delivered.glb == original.glb`)

## Milestone Checklist (R0–R6)

- [x] **R0 — Baseline Verification & Starting State**: Verified `HEAD` (`95886d34963308a02ea9a70dd15aa0dedfef06c7`), `.git/index` SHA256 (`4066b1d9f7f7bef0eaadda9d176f4ea969ada152b730d8de289e07c9115af35a`), Stage5j/Handoff/Stage5k refs, and benchmark/Stage5k artifact hashes into [starting-state.json](../../../output/verification/surface-v3-stage5kr-20261116-checkpoint/starting-state.json) (`host_ram_reserve_bytes == 0`).
- [x] **R1 — Stage5k-R Protocol & Declaration Freeze**: Froze [SURFACE_V3_STAGE5KR_PROFILE.json](../SURFACE_V3_STAGE5KR_PROFILE.json) (`genie3d.surface.stage5kr.profile.v1`, SHA-256 `c25ecd53e777ebbc6d0bb490c960e50cfc2bb39af3a1761284bdcfafd1bdf94e`, `32/32` bound artifact checks) and saved isolated-index declaration checkpoint `refs/autosave/surface-v3-stage5kr-20261116_declaration` -> `c028bfdbb3e3724950627bffd121f62ff4e9473d` ([declaration-checkpoint.json](../../../output/verification/surface-v3-stage5kr-20261116-checkpoint/declaration-checkpoint.json)).
- [x] **R2 — Reference Observation & Confidence Layer (`M1`)**: Implemented and smoke-tested [reference_confidence_v3.py](../../../genie3d_api/surfaces/reference_confidence_v3.py) (`from_single_image`, `from_photogrammetry_evidence`, `validate_confidence_bundle`, `to_json_summary`).
- [x] **R3 — Sliver-Safe Baseline & Reference-Guided Artist Redraw (`M2`)**: Implemented and verified [guided_redraw_v3.py](../../../genie3d_api/surfaces/guided_redraw_v3.py) (`triangle_quality_metrics`, `regularize_sliver_displacements`, `propose_sliver_safe_baseline`, `SliverSafeEditSession`, `propose_reference_artist_redraw`).
- [x] **R4 — Unit Tests & Full Benchmark/Control Evaluation**: Completed [test_surface_reference_guided.py](../../../tests/test_surface_reference_guided.py) (`39/39` unit tests OK in `37.266s`), [surface_v3_stage5kr_verify.py](../../../scripts/diagnostics/surface_v3_stage5kr_verify.py) `freeze` ([fixture.json](../../../output/verification/surface-v3-stage5kr-fixture-20261116-a/fixture.json), `84` assets) and `run` ([report.json](../../../output/verification/surface-v3-stage5kr-final-20261116-a/report.json), `75/75` checks passed, `0` failed, `2716.13s`).
- [x] **R5 — Independent Quantitative Verification & Visual Review Package**: Completed standalone [verify-independent-stage5kr.py](../../../output/verification/surface-v3-stage5kr-20261116-checkpoint/verify-independent-stage5kr.py) (`zero_genie3d_api_imports: true`, [independent-quality.json](../../../output/verification/surface-v3-stage5kr-20261116-checkpoint/independent-quality.json), `673` fields / `0` discrepancies / `max_numeric_abs_diff = 5.42e-20`, `33/33` `delivered.glb == original.glb`) and [render-stage5kr-review.py](../../../output/verification/surface-v3-stage5kr-20261116-checkpoint/render-stage5kr-review.py) (`4` inspected PNGs in [review-inspection.json](../../../output/verification/surface-v3-stage5kr-review-20261116-a/review-inspection.json), `all_figures_non_blank: true`).
- [x] **R6 — Synthesis, Documentation & Final Isolated Checkpoint**: Published [SURFACE_V3_STAGE5KR.md](../SURFACE_V3_STAGE5KR.md) and updated maintained docs (`STATE.md`, `INDEX.md`, `ARCHITECTURE.md`, `SURFACE_V3_AUTOCORRECT_PROPOSAL.md`, `CHANGELOG.md`, `AGENT_HANDOFF.md`, `AGENT_UPDATES.md`); verified via `check-delivery.py` (`overall_passed: true`, `540` markdown links / `0` broken, `33/33` `delivered.glb == original.glb`), `scripts/agent_context.py check` (`context-final-check.txt`, `271` `Source drift:` lines = `268` inherited + `3` new Stage5k-R modules + `Generated source index is stale.`), and saved final exact-file isolated-index Git Guardian checkpoint `refs/autosave/surface-v3-stage5kr-20261116` (`output/verification/surface-v3-stage5kr-20261116-checkpoint/final-checkpoint.json`).

## Verification Receipts (R0–R6)

- Declaration freeze: `refs/autosave/surface-v3-stage5kr-20261116_declaration` (`c028bfdbb3e3724950627bffd121f62ff4e9473d`) off `59d810e4e9ad69d5d06c49c7be386c39001388cd`.
- Unit test run (`@verifier-5kr`): `.\venv\Scripts\python.exe -m unittest tests.test_surface_reference_guided tests.test_surface_real_quality tests.test_surface_path_clearance tests.test_surface_path_controls tests.test_ram_policy` -> `Ran 39 tests in 37.266s` — `OK`.
- Diagnostic run (`@stage5kr-runner`): `output/verification/surface-v3-stage5kr-final-20261116-a/report.json` (`75/75` checks passed, `0` failed, `2716.13s`, `peak_sampled_tree_rss_bytes: 4,607,123,456`, `minimum_available_ram_bytes: 951,095,296`, `available_ram_reserve_bytes: 0`).
- Independent verification (`@stage5kr-eval`): `output/verification/surface-v3-stage5kr-20261116-checkpoint/independent-quality.json` (`673` fields, `discrepancy_count: 0`, `33/33` `delivered.glb == original.glb`).
- Visual review (`@stage5kr-eval`): `4` inspected PNGs in `output/verification/surface-v3-stage5kr-review-20261116-a/` (`all_figures_non_blank: true`, `visual_inspection_completed: true`).
- Delivery audit (`@verifier-5kr`): `.\venv\Scripts\python.exe output\verification\surface-v3-stage5kr-20261116-checkpoint\check-delivery.py` -> `overall_passed: true` (`10` required docs, `7` Python ASTs, `11` evidence files, `540` markdown links / `0` broken, `33` `delivered.glb` byte-exact, `discrepancy_count: 0`, `report_checks_passed: "75/75"`, `host_ram_reserve_bytes: 0`).
- Context check (`@verifier-5kr`): `.\venv\Scripts\python.exe scripts\agent_context.py check` saved to `output/verification/surface-v3-stage5kr-20261116-checkpoint/context-final-check.txt` (`15,645` B, SHA-256 `a154400888c37da56bcb443fc103c8c30cf482130bfce10399b8f39c7739e68f`, `exit 1` strictly for `271` `Source drift:` lines [`268` inherited + `reference_confidence_v3.py`, `guided_redraw_v3.py`, `test_surface_reference_guided.py`] + `Generated source index is stale.`, `0` other errors).
- Final Guardian checkpoint: `refs/autosave/surface-v3-stage5kr-20261116` (`output/verification/surface-v3-stage5kr-20261116-checkpoint/final-checkpoint.json`), leaving shared `HEAD` (`95886d34963308a02ea9a70dd15aa0dedfef06c7`), `.git/index` (`4066b1d9f7f7bef0eaadda9d176f4ea969ada152b730d8de289e07c9115af35a`), and prior `refs/autosave/*` refs untouched.
