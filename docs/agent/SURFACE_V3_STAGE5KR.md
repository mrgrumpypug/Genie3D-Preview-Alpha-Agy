# Surface v3 Stage5k-R — sliver-safe baseline & reference-guided artist redraw

## Summary

Stage5k-R resolves [Stage5k](SURFACE_V3_STAGE5K.md)'s `panda-body` sliver-triangle failure (`+36.77%` cotangent Laplacian roughness, `47.716°` max dihedral delta) and implements a reference-guided "Automated 3D Artist" redraw pipeline across real generated assets (`panda` and `car`), while keeping all Stage1–5j/5k modules untouched and enforcing `host_ram_reserve_bytes == 0` and unapproved delivery byte-identity (`33/33` `delivered.glb == original.glb`).

- **Reference Observation & Confidence Layer ([reference_confidence_v3.py](../../genie3d_api/surfaces/reference_confidence_v3.py))**: Implements deterministic, cancellable (`check_cancel`) per-vertex confidence extraction (`SCHEMA = 'genie.reference-confidence-v3'`, `host_ram_reserve_bytes == 0`) for both single-view calibrated images (`from_single_image`) and multi-view photogrammetry `EvidenceBundle`s (`from_photogrammetry_evidence`), computing `visibility_confidence` (`cos^3(view_angle)`), `photo_gradient_energy`, `photo_laplacian_energy`, `mesh_roughness_energy`, `smooth_redraw_confidence` (edge/orientation-guarded 3-hop interior diffusion), and `detail_boost_confidence`.
- **Sliver Conditioning & Reference-Guided Redraw Engine ([guided_redraw_v3.py](../../genie3d_api/surfaces/guided_redraw_v3.py))**:
  - **Candidate (a) — `sliver_safe_baseline` (`propose_sliver_safe_baseline` + `regularize_sliver_displacements` + `SliverSafeEditSession`)**: Applies triangle-quality-weighted 1-ring sliver harmonization and joint dihedral / area-normalized cotangent-Laplacian / Float32-Float64 backtracking to the unchanged Stage5h/5k rest-parent. Eliminates `panda-body`'s `47.716°` sliver spike down to `4.2630°` max (`p95 = 0.7447°`, core cotangent `-1.09%`), passes ALL 5 coherence & dihedral tolerances on both `panda-body` and `car-hood` in Float64 and Float32, and passes `8/8` `SliverSafeEditSession` + `synchronized_edit_v3.qualify` bounded edits (`identity`, `translate`, `rotate`, `handle`) plus `16/16` stale/tamper negatives.
  - **Candidate (b) — `reference_artist_redraw` (`propose_reference_artist_redraw`)**: Combines `reference_confidence_v3` with Quality-Weighted Guided Bilateral Face Normal Filtering (edge-stopped by `detail_boost_confidence`) and a scale-invariant Sobolev / Nehab normal-integrated vertex solve (`maximum_movement_extent_fraction = 0.008`), followed by `regularize_sliver_displacements`, Float64+Float32 `organic_v3` orientation path, and exact `path_clearance_v3.both`. Achieves **`7x–20x` larger displacement amplitude** (`1.7278e-03` on `panda-body`, `1.2168e-03` on `car-hood`), improves all 5 coherence metrics and clamps max dihedral deltas (`3.3900°` on `panda-body`, `0.6869°` on `car-hood`), preserves all locks/ROIs/inner cavity shells/silhouettes, and visibly straightens Zebra reflection stripes on smooth body/hood surfaces while keeping contours sharp.
- **Honest Outcome Classification (`declared_real_quality_criteria`)**:
  - `baseline_stage5k`: **`fail`** (`panda-body` fails cotangent & dihedral tolerances; `car-hood` is `review_required_no_independent_3d_truth`).
  - `candidate_a_sliver_safe`: **`review_required_no_independent_3d_truth`** on BOTH `panda-body` and `car-hood` (`user_approval_state: pending_user_review`, `product_approved: false`, `real_delivery_activated: false`).
  - `candidate_b_reference_artist_redraw`: **`review_required_no_independent_3d_truth`** on BOTH `panda-body` and `car-hood` (`user_approval_state: pending_user_review`, `product_approved: false`, `real_delivery_activated: false`).

---

## Frozen Protocol, Implementation & Verification Artifacts

- **Protocol & Provenance**: [SURFACE_V3_STAGE5KR_PROFILE.json](SURFACE_V3_STAGE5KR_PROFILE.json) (`schema: "genie3d.surface.stage5kr.profile.v1"`, `host_ram_reserve_bytes: 0`, `32/32` bound artifact hashes verified), [10_STAGE5K_REFERENCE_PROVENANCE.md](../antigravity/geometry-autocorrect/10_STAGE5K_REFERENCE_PROVENANCE.md), [2026-11-16-surface-v3-stage5kr.md](tasks/2026-11-16-surface-v3-stage5kr.md), [starting-state.json](../../output/verification/surface-v3-stage5kr-20261116-checkpoint/starting-state.json), and isolated declaration checkpoint `refs/autosave/surface-v3-stage5kr-20261116_declaration` -> `c028bfdbb3e3724950627bffd121f62ff4e9473d` ([declaration-checkpoint.json](../../output/verification/surface-v3-stage5kr-20261116-checkpoint/declaration-checkpoint.json)).
- **Core Modules (New Single-Writer Files; Existing Stage1–5j/5k Modules Byte-Identical)**:
  - [reference_confidence_v3.py](../../genie3d_api/surfaces/reference_confidence_v3.py) (`40,656` B, SHA-256 `f8ec5ce0b3fc5f281648c031a68f013277af88df78446be0828efe75982a8336`).
  - [guided_redraw_v3.py](../../genie3d_api/surfaces/guided_redraw_v3.py) (`82,443` B, SHA-256 `3b245816785964bd9b25cea2f3e385966ea1298df6fd476773bb0c83dc7fdd19`). Note: unmodified `edited_detail_v3.Session` enforces exact equality with unmodified `organic_v3.propose` via `detail_atlas_v3.restore`, so Candidate (a) bounded edits run through `SliverSafeEditSession` + `synchronized_edit_v3.qualify` + `path_clearance_v3` without modifying `edited_detail_v3.py` or `detail_atlas_v3.py`.
- **Unit Tests & Diagnostic Harness**:
  - [test_surface_reference_guided.py](../../tests/test_surface_reference_guided.py) (`43,057` B, SHA-256 `a7c95881dc41007788c288a5b3f1fde407bfac76e9c088b1e1091ff6a4e7a92c`; `6` comprehensive tests covering single-view confidence, 3-view `EvidenceBundle`, `0.1°` sliver stress clamping, bumpy sheet + sharp ridge redraw, `SliverSafeEditSession`, and RAM-policy AST audit; 5-module `unittest` suite `39/39 OK` in `37.266s`).
  - [surface_v3_stage5kr_verify.py](../../scripts/diagnostics/surface_v3_stage5kr_verify.py) (`68,683` B, SHA-256 `25ccece69dfff41cfa90506e6f71295b6e6cedc68957cb813628cb7171b61f17`), [fixture.json](../../output/verification/surface-v3-stage5kr-fixture-20261116-a/fixture.json) (`20,387` B, `84` bound assets, SHA-256 `af50e4ffd16c4c22f7ed9dcc9a48500c19d0d8fa1600f825d614d526f02748b6`), and [report.json](../../output/verification/surface-v3-stage5kr-final-20261116-a/report.json) (`286,473` B, `75/75` checks passed, `0` failed, `2716.13s`, `peak_sampled_tree_rss_bytes: 4,607,123,456`, `minimum_available_ram_bytes: 951,095,296`, `available_ram_reserve_bytes: 0`, `telemetry_errors: 1`, SHA-256 `4a843d56e5b011961eaf4b973425abff6ddff24600e6394ba7f20430b39fd09e`).
- **Independent Quantitative & Visual Verifier**:
  - [verify-independent-stage5kr.py](../../output/verification/surface-v3-stage5kr-20261116-checkpoint/verify-independent-stage5kr.py) (`69,588` B, SHA-256 `daeaf7235ce51ff54d3ff1bf790e7f127c092bde9736fc40bb25b1932938c6a0`) imports zero `genie3d_api` or `scripts` helpers (`zero_genie3d_api_imports: true`, `zero_scripts_imports: true`), recomputing all metrics and pinhole z-buffer silhouettes independently in [independent-quality.json](../../output/verification/surface-v3-stage5kr-20261116-checkpoint/independent-quality.json) (`95,326` B, SHA-256 `afbaecb4d5c0a192c40c7a874d0522dc39efa4af012dc44379e72e2faf70aca7`) with **`673` checked fields, `0` discrepancies (`max_numeric_abs_diff = 5.42e-20`)**, and **`33/33` `delivered.glb == original.glb`** verified byte-exact.
  - [render-stage5kr-review.py](../../output/verification/surface-v3-stage5kr-20261116-checkpoint/render-stage5kr-review.py) (`53,311` B, SHA-256 `6be4a682b50cd621c09e3804b7d68b17ec6ce3bb48f5849f3af4787adc5412af`) generated `4` inspected PNG review figures + [blind-ab-key.json](../../output/verification/surface-v3-stage5kr-review-20261116-a/blind-ab-key.json) + [review-inspection.json](../../output/verification/surface-v3-stage5kr-review-20261116-a/review-inspection.json) (`all_figures_non_blank: true`, `visual_inspection_completed: true`).

---

## Measured Comparison: Source vs Stage5k Baseline vs Cand (a) vs Cand (b)

All metrics are independently recomputed on actual exported Float32 GLB meshes (`candidate.glb`, exact Float32 round-trip parity with canonical `candidate.npz`, `faces_index_order_exact: true`) using **full cohort denominators** (no uncovered, unsupported, or contact-frozen vertices excluded).

### `panda-body` (`6,418` core / `1,927` collar / `8,345` eligible; `143,443` locked; `11` contact-frozen; `11` uncovered)

| Metric | Original Source | Stage5k Baseline (GLB) | Cand (a) `sliver_safe_baseline` (GLB) | Cand (b) `reference_artist_redraw` (GLB) |
| --- | ---: | ---: | ---: | ---: |
| Core `normal_residual_rms` | `9.257e-05` | `9.249e-05` (`-0.09%`) | `9.106e-05` (`-1.64%`) | `9.146e-05` (`-1.20%`) |
| Core `quadratic_plane_fit_residual_rms` | `2.911e-05` | `2.525e-05` (`-13.23%`) | `2.588e-05` (`-11.09%`) | `2.884e-05` (`-0.91%`) |
| Core `uniform_laplacian_roughness` | `2.58656e-03` | `2.58648e-03` (`-0.003%`) | `2.58648e-03` (`-0.003%`) | `2.55420e-03` (`-1.25%`) |
| Core `cotangent_laplacian_roughness` | `6.46716` | **`8.84490` (`+36.77%`, FAIL)** | **`6.39639` (`-1.09%`, PASS)** | **`6.45630` (`-0.17%`, PASS)** |
| Collar `cotangent_laplacian_roughness` | `18.5486` | `18.6363` (`+0.47%`) | `18.3599` (`-1.02%`) | `18.5010` (`-0.26%`) |
| Eligible `cotangent_laplacian_roughness` | `10.5647` | **`11.8477` (`+12.14%`, FAIL)** | **`10.4549` (`-1.04%`, PASS)** | **`10.5403` (`-0.23%`, PASS)** |
| Dihedral delta `p95 / max` (Core) | `—` | `0.882° / 47.716°` (**FAIL**) | **`0.745° / 4.263°` (PASS)** | **`0.588° / 3.390°` (PASS)** |
| Dihedral delta `max` (Collar) | `—` | `20.326°` (**FAIL**) | **`3.250°` (PASS)** | **`1.727°` (PASS)** |
| Displacement `max / rms` (Eligible) | `0.0` | `2.437e-04 / 3.433e-05` | `1.169e-04 / 2.495e-05` | **`1.7278e-03 / 2.364e-04`** (`7.09x` max) |
| Locked vertices `max_disp` | `0.0` | `0.0` (`143,443` exact) | `0.0` (`143,443` exact) | `0.0` (`143,443` exact) |
| `4` ROIs, `3` cavity shells, unowned depths | exact | exact (`0.0`) | exact (`0.0`) | exact (`0.0`) |
| Reference silhouette `IoU` (`delta_iou`) | `0.966823` | `0.966823` (`0.0`) | `0.966823` (`0.0`) | `0.966823` (`0.0`) |
| `path_clearance_v3` & `audit_mesh` (F64+F32) | `—` | `PASS` | `PASS` (`0` unproven) | `PASS` (`0` unproven) |

### `car-hood` (`1,719` core / `588` collar / `2,307` eligible; `115,739` locked; `0` contact-frozen; `0` uncovered)

| Metric | Original Source | Stage5k Baseline (GLB) | Cand (a) `sliver_safe_baseline` (GLB) | Cand (b) `reference_artist_redraw` (GLB) |
| --- | ---: | ---: | ---: | ---: |
| Core `normal_residual_rms` | `1.532e-05` | `1.105e-05` (`-27.83%`) | `1.156e-05` (`-24.51%`) | `1.262e-05` (`-17.62%`) |
| Core `quadratic_plane_fit_residual_rms` | `7.799e-06` | `1.420e-06` (`-81.79%`) | `2.838e-06` (`-63.61%`) | **`4.686e-06` (`-39.91%`)** |
| Core `uniform_laplacian_roughness` | `1.28643e-03` | `1.28639e-03` (`-0.003%`) | `1.28639e-03` (`-0.003%`) | `1.27554e-03` (`-0.85%`) |
| Core `cotangent_laplacian_roughness` | `0.70271` | `0.62928` (`-10.45%`) | `0.66112` (`-5.92%`) | **`0.61789` (`-12.07%`, PASS)** |
| Collar `cotangent_laplacian_roughness` | `0.99830` | `0.98849` (`-0.98%`) | `0.99715` (`-0.12%`) | `0.98355` (`-1.48%`) |
| Eligible `cotangent_laplacian_roughness` | `0.78864` | `0.73764` (`-6.47%`) | `0.76099` (`-3.51%`) | **`0.72872` (`-7.60%`, PASS)** |
| Dihedral delta `p95 / max` (Core) | `—` | `0.269° / 0.965°` | `0.264° / 1.872°` (`PASS`) | **`0.160° / 0.687°` (PASS)** |
| Dihedral delta `max` (Collar) | `—` | `0.727°` | `0.517°` (`PASS`) | **`0.515°` (PASS)** |
| Displacement `max / rms` (Eligible) | `0.0` | `5.903e-05 / 1.494e-05` | `5.903e-05 / 1.330e-05` | **`1.2168e-03 / 8.987e-05`** (`20.61x` max) |
| Locked vertices `max_disp` | `0.0` | `0.0` (`115,739` exact) | `0.0` (`115,739` exact) | `0.0` (`115,739` exact) |
| Euler `-18`, unowned reference depths | exact | exact (`0.0`) | exact (`0.0`) | exact (`0.0`) |
| Reference silhouette `IoU` (`delta_iou`) | `0.957823` | `0.957823` (`0.0`) | `0.957823` (`0.0`) | `0.957823` (`0.0`) |
| `path_clearance_v3` & `audit_mesh` (F64+F32) | `—` | `PASS` | `PASS` (`0` unproven) | `PASS` (`0` unproven) |

### Reference Confidence, Bounded Edits & Controls

- **Single-view confidence observation (`reference_confidence_v3`)**:
  - `panda` (`bundle_sha256`: `088a086356fae0bf6222e5aaf90b7c8d2fd92bf8597aa2b138b041eba6b9f8ee`): `panda-body` faces the calibrated view (`smooth_high_confidence_vertices = 7,703`, `smooth_high_confidence_rms_disp = 2.451e-04`, `detail_boost_vertices = 822`, `detail_boost_rms_disp = 1.065e-04`).
  - `car` (`bundle_sha256`: `e741365ca0d0728899879ad94f1db800e21043223c66754e71b904f1237658ca`): single front-low camera strikes the flat hood at a grazing angle (`cos^3(view_angle)` attenuates `visibility_confidence`; `car` whole-mesh `smooth_redraw_confidence` `p90 = 0.328`, `max = 0.983`, `car-hood` mean `0.2981`), so `0` `car-hood` vertices cross the `> 0.5` binary telemetry threshold even while the continuous confidence-weighted guided bilateral + Sobolev solver moves `2,245/2,307` eligible hood vertices (`max_disp = 1.2168e-03`) and drops cotangent roughness `-12.07%` and quadratic fit `-39.91%`. This directly demonstrates why multi-view `from_photogrammetry_evidence` will further sharpen grazing regions in follow-on runs.
- **Candidate (a) Bounded Single-Edit Transport**: `8/8` (`identity`, `translate`, `rotate`, `handle` on both `panda-body` and `car-hood`) pass `SliverSafeEditSession` + `synchronized_edit_v3.qualify` (`0` inconclusive clearance pairs), exact locks, unowned reference depths, fresh Session reopen (`fresh_session_persistence.passed = true`), and `16/16` (`8/8` per object) stale-token/tamper negatives rejected.
- **Stage5k-R Controls**: `identity_control` passed; `intentional_feature_preservation_control` passed; `synthetic_broad_laplacian_oversmoothing_negative_control` (`17,601` smoothed vertices, `max_disp = 1.021e-02`) independently verified violating `left_eye` (`3.650e-03`), `right_eye` (`3.364e-03`), and `nose_mouth` (`9.491e-03`) -> rejected (`preserve-source`, `delivered.glb == original.glb`); retained invalid-source controls `1103` & `2909` rejected (`4` self-intersecting faces each); `33/33` `delivered.glb` hashes match `original.glb` / control `input.glb` byte-for-byte.

---

## Visual Review Figures & Decision Requested from Filip

Inspect the four visual review PNGs in `output/verification/surface-v3-stage5kr-review-20261116-a/`:
- [panda-stage5kr-comparison.png](../../output/verification/surface-v3-stage5kr-review-20261116-a/panda-stage5kr-comparison.png) (`3075x3225`): 4-way comparison (`Original`, `Stage5k Baseline`, `Cand (a)`, `Cand (b)`) across shaded clay, surface normal map, Zebra reflection stripes, and displacement + sliver dihedral zoom inset (`47.72°` red spike eliminated to `4.26°` / `3.39°`).
- [car-stage5kr-comparison.png](../../output/verification/surface-v3-stage5kr-review-20261116-a/car-stage5kr-comparison.png) (`3075x2925`): 4-way comparison on hood shaded clay, normal map, Zebra reflections (visibly straightened stripes on Cand (b)), and source roughness / displacement heatmaps.
- [reference-confidence-and-metrics.png](../../output/verification/surface-v3-stage5kr-review-20261116-a/reference-confidence-and-metrics.png) (`3150x2475`): `input.png` beside projected `visibility_confidence`, `smooth_redraw_confidence`, and `detail_boost_confidence` maps, plus quantitative cohort charts.
- [blind-ab-artist-review.png](../../output/verification/surface-v3-stage5kr-review-20261116-a/blind-ab-artist-review.png) (`3150x2475`; key in [blind-ab-key.json](../../output/verification/surface-v3-stage5kr-review-20261116-a/blind-ab-key.json)): unlabeled side-by-side `Original` vs `Cand (b)` zoom pairs (`Zebra` max pixel diff `226` on Panda belly, `184` on Car hood; `Clay` max pixel diff `<= 2`).

**Concrete review questions for Filip before Stage5k-R-tuned / Stage5l / Stage6**:
1. Comparing **Original Source** vs **Candidate (a) `sliver_safe_baseline`** vs **Candidate (b) `reference_artist_redraw`** on the Zebra reflection stripes and shaded clay zoom panels in `blind-ab-artist-review.png` and `*-stage5kr-comparison.png`: does Candidate (b)'s `7x–20x` bump smoothing (`max_disp ~ 1.2e-3–1.7e-3`) hit the right visual balance between cleaning generator surface ripples and preserving seams/contours, or do you want even stronger redraw amplitude (up toward the `0.008 * extent` cap) in a tuned Stage5k-R pass?
2. Should Stage5k-R next run `from_photogrammetry_evidence` across multi-view real captures (so grazing regions like `car-hood` get full multi-view confidence rather than single-view `cos^3` attenuation), or proceed directly to Stage5l client/editor integration ([11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md](../antigravity/geometry-autocorrect/11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md)) with `Cand (a)`/`Cand (b)` gated behind explicit opt-in (`product_approved` remains `false` until explicit approval)?

---

## Updated Project Outline

- Stage1 through Stage5j: Verified structural, GIG, native SubD, source-detail preservation, bounded editability, synchronized integer-dyadic path clearance, and fresh Session persistence.
- Stage5k: Evaluated unchanged Stage5j baseline (`car-hood` = `review_required_no_independent_3d_truth`; `panda-body` = `fail` on localized sliver-triangle cotangent/dihedral spikes).
- **Stage5k-R (this stage)**: **Complete for declared R0–R5 gates** — `sliver_safe_baseline` fixes all Stage5k sliver-triangle dihedral/cotangent failures (`4.2630°` panda / `1.8721°` car, `8/8` bounded edits); `reference_artist_redraw` implements single-view + `EvidenceBundle` photogrammetry confidence, guided bilateral normal filtering, Sobolev/Nehab normal integration with detail boost, sliver regularization, and exact `path_clearance_v3` (`3.3900°` panda / `0.6869°` car, `7x–20x` movement, visible Zebra fairing). Both candidates classify as `review_required_no_independent_3d_truth` (`user_approval_state: pending_user_review`, `product_approved: false`, `33/33` `delivered.glb == original.glb`).
- **Stage5l / Stage6 (next after Filip visual review)**: Client/editor integration (`L0–L4`) and optional multi-view photogrammetry Stage5k-R evaluation; explicit opt-in / production gating remains `false`.
