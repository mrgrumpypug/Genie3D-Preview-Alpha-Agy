# Surface v3 Stage5k — independent real-object quality qualification

## Summary

Stage5k establishes frozen independent real-object quality criteria, reference provenance, controls, and an independent quantitative + visual evaluation package for the unchanged Stage5j Geometry Autocorrect baseline across real generated assets (`panda` and `car`).

- **Protocol & baseline preservation**: Unchanged runtime/source-fitting implementation (`HEAD` `95886d34963308a02ea9a70dd15aa0dedfef06c7` untouched; declaration checkpoint at `refs/autosave/surface-v3-stage5k-20261113_declaration` -> `6599583256bca7a295a9e1a4d57caafe69f80c72`); `host_ram_reserve_bytes == 0` throughout (`0` arbitrary host-RAM guards across all audited modules and profiles); `23/23` `delivered.glb` outputs match `original.glb` byte-for-byte.
- **Outcome classification (`declared_real_quality_criteria`)**:
  - `car-hood`: **`review_required_no_independent_3d_truth`** — passes all Stage5k local coherence, dihedral stability (`max 0.965° <= 10°`), protected-region, silhouette (`IoU = 0.957823`, `delta_iou = 0.0`), bounded-edit, and export checks, with sub-visible movement (`max disp = 5.903e-5`).
  - `panda-body`: **`fail`** — passes structural/path clearance, `143,443` locked-vertex identity (`max_disp = 0.0`), `3` inner cavity shells exact, `4` front depth ROIs exact (`0.0`), reference silhouette non-regression (`IoU = 0.966823`, `delta_iou = 0.0`), and macro normal residual / quadratic-plane improvement, **but fails local cotangent-Laplacian (`+36.77%` on core: `6.467 -> 8.845`) and dihedral-stability tolerances (`core max = 47.716° > 10°`, `collar max = 20.326° > 10°`, `20 / 25,623` eligible edges `> 10°`, vs `p95 = 0.869°`)**.
  - **Overall Stage5k verdict**: **`fail`** (`user_approval_state: pending_user_review`, `product_approved: false`, `real_delivery_activated: false`).
- **Root-cause diagnosis**: Deep-dive analysis proves the `panda-body` dihedral/cotangent spikes do **not** occur at `contact_frozen` (`11` vertices, `>= 30` hops away) or `atlas_uncovered` (`11` vertices, `>= 21` hops away) vertices. Instead, `20 / 25,623` edges incident to pre-existing degenerate/skinny **source sliver triangles** (`min_angle` `0.108°–0.639°`, face area `5.62e-9–7.41e-8`, aspect up to `199.5`, many near the core/collar transition such as edges `[111791, 111794]` and `[111794, 113231]`) amplify tiny (`7.47e-6–1.14e-4`) unweighted MLS + ridge offsets into localized `16.4°–47.7°` normal flips while macro normal-residual RMS drops slightly (`9.257e-5 -> 9.249e-5`).
- **Visual truth**: On blind A/B clay renders, source vs rest-parent candidate are visually indistinguishable at macro scale (`mean_abs_pixel_diff`: `0.0568` on panda belly zoom, `0.0029` on car hood zoom), and no independent 3D clean truth exists for the single-view generated assets.

---

## Frozen protocol, provenance & controls (K1–K3)

- **Provenance**: [Reference provenance](../../docs/antigravity/geometry-autocorrect/10_STAGE5K_REFERENCE_PROVENANCE.md) freezes authoritative `panda` (`8cd0f4c9...`) and `car` (`9d8e06f1...`) source GLBs, `input.png` references, ROI/camera definitions, and `genie-subdivision.exe` (`6e30b0c7...`) with `36` SHA-256 bindings and zero mismatches.
- **Profile**: [SURFACE_V3_STAGE5K_PROFILE.json](SURFACE_V3_STAGE5K_PROFILE.json) (`host_ram_reserve_bytes: 0`) freezes cohort definitions (`core`, `collar`, `eligible`), local coherence & dihedral tolerances (`<= 10.0°` max delta, non-worsening cotangent Laplacian / normal residual / quadratic fit within Float32 floors), protected front ROIs (`left_eye`, `right_eye`, `nose_mouth`, `hat_band`), inner cavity shells (`3`), controls, and 7-field outcome semantics.
- **Driver & Tests**: [surface_v3_real_quality_verify.py](../../scripts/diagnostics/surface_v3_real_quality_verify.py) (`freeze` and `run`), [test_surface_real_quality.py](../../tests/test_surface_real_quality.py), [fixture.json](../../output/verification/surface-v3-stage5k-fixture-20261113-a/fixture.json) (`173` bound assets), and [report.json](../../output/verification/surface-v3-stage5k-final-20261113-a/report.json) (`1801.026s`, `peak_sampled_tree_rss_bytes: 1,818,558,464`, `minimum_available_ram_bytes: 16,429,056`, `available_ram_reserve_bytes: 0`).
- **Independent Verifier & Visual Review**: [verify-independent-quality.py](../../output/verification/surface-v3-stage5k-20261113-checkpoint/verify-independent-quality.py) imports no project `genie3d_api` helpers and reproduces [independent-quality.json](../../output/verification/surface-v3-stage5k-20261113-checkpoint/independent-quality.json) with `0` discrepancies against `report.json` (`max_numeric_abs_diff = 5.42e-20`). [review-results.py](../../output/verification/surface-v3-stage5k-20261113-checkpoint/review-results.py) generated `4` non-blank high-resolution PNG sheets inspected directly alongside [blind-ab-key.json](../../output/verification/surface-v3-stage5k-review-20261113-a/blind-ab-key.json) and [review-inspection.json](../../output/verification/surface-v3-stage5k-review-20261113-a/review-inspection.json).

---

## Measured results (K4–K5)

### Primary cohort metrics (`panda-body` vs `car-hood`)

Cohorts: `panda-body` (`core = 6,418`, `collar = 1,927`, `eligible = 8,345`; `143,443` locked vertices; `11` `contact_frozen`; `11` `atlas_uncovered`) and `car-hood` (`core = 1,719`, `collar = 588`, `eligible = 2,307`; `115,739` locked vertices; `0` `contact_frozen`; `0` `atlas_uncovered`).

| Metric | `panda-body` Before | `panda-body` Rest-Parent (GLB) | `car-hood` Before | `car-hood` Rest-Parent (GLB) |
| --- | ---: | ---: | ---: | ---: |
| Core `normal_residual_rms` | `9.257e-05` | `9.249e-05` (`-0.09%`) | `1.532e-05` | `1.105e-05` (`-27.8%`) |
| Core `normal_residual_source_normal_rms` | `9.257e-05` | `9.103e-05` (`-1.67%`) | `1.532e-05` | `1.123e-05` (`-26.7%`) |
| Core `uniform_laplacian_roughness` | `2.58656e-03` | `2.58648e-03` | `1.28643e-03` | `1.28639e-03` |
| Core `cotangent_laplacian_roughness` | `6.46716` | **`8.84490` (`+36.77%`, FAIL)** | `0.70271` | `0.62928` (`-10.45%`) |
| Core `quadratic_plane_fit_residual_rms` | `2.911e-05` | `2.525e-05` (`-13.2%`) | `7.799e-06` | `1.420e-06` (`-81.8%`) |
| Collar `cotangent_laplacian_roughness` | `18.5486` | `18.6363` (`+0.47%`) | `0.99830` | `0.98849` (`-0.98%`) |
| Eligible `cotangent_laplacian_roughness` | `10.5647` | **`11.8477` (`+12.14%`, FAIL)** | `0.78864` | `0.73764` (`-6.47%`) |
| Dihedral delta `p50 / p95 / max` (Core) | `—` | `0.203° / 0.882° / 47.716°` (**FAIL**) | `—` | `0.061° / 0.269° / 0.965°` |
| Dihedral delta `p50 / p95 / max` (Collar) | `—` | `0.080° / 0.853° / 20.326°` (**FAIL**) | `—` | `0.039° / 0.200° / 0.727°` |
| Displacement `max / rms` (Eligible) | `0.0` | `2.437e-04 / 3.433e-05` | `0.0` | `5.903e-05 / 1.494e-05` |
| Locked vertices `max_disp` | `0.0` | `0.0` (`143,443` exact) | `0.0` | `0.0` (`115,739` exact) |
| Reference silhouette `IoU` (`delta_iou`) | `0.966823` | `0.966823` (`0.0`) | `0.957823` | `0.957823` (`0.0`) |

Canonical NPZ vs Float32 GLB round-trip parity is exact (`export_float32_exact: true`, Float32 quantization floor `3.310e-08` on `panda-body` and `3.066e-08` on `car-hood`, `faces_index_order_exact: true`). Secondary patches (`panda-central-belly`: `1,073` core / `565` collar; `car-central-hood`: `131` core / `177` collar) confirm `panda-central-belly` already increases cotangent roughness from `4.097` to `7.486` (`organic_v3` target) and `7.519` (`Stage5d` candidate) with max dihedral `33.14°–33.27°`, whereas `car-central-hood` decreases cotangent roughness (`0.399 -> 0.120`) with max dihedral `<= 0.554°`.

### Protection, controls & bounded edits

- **Protection & reference checks**: On `panda-body`, all `4` front depth ROIs (`left_eye`, `right_eye`, `nose_mouth`, `hat_band`), `unowned_reference_depths` (`max_abs_diff = 0.0`), and all `3` negative-volume inner cavity shells (`euler = 2`) are exact (`0.0` diff). On `car-hood`, `unowned_reference_depths` are exact (`0.0`). Canonical 4-camera silhouette IoU (`front`, `threequarter`, `side`) is `1.0` (`top` `0.999983` on panda from `1` pixel out of `59,187`; `1.0` on car).
- **Synthetic broad-Laplacian negative control (`16` iterations, `0.5`, `17,601` vertices)**: Violates `left_eye` (`max_abs_diff = 3.650e-03`), `right_eye` (`3.364e-03`), and `nose_mouth` (`9.491e-03`) — `3/3` `must_violate` ROIs triggered and rejected (`preserve-source`, `delivered.glb == original.glb`).
- **Invalid source controls**: Retained seeds `1103` and `2909` (`4` self-intersecting faces each) are rejected (`reject-control`, `delivered.glb == original.glb`).
- **Bounded edits (`identity`, `translate`, `rotate`, `handle` on both assets)**: `8/8` pass structural/path clearance, locked-vertex identity (`0.0`), unowned reference depths, front ROIs, and inner shells. `8/8` stale-token and tamper negatives (`parent-token`, `revision-token`, `parent-rehash`, `revision`, `cage`, `transport`, `result`, `profile`) are rejected. (Note: strict core cotangent-diff bound check under rigid `translate`/`rotate` reports `~0.0023–0.0030` vs the `2.02e-06` Float32 bound because cotangent weights are sensitive to Float32 rounding on sliver angles.)

---

## Outcome classification (K6)

| Field | `panda-body` | `car-hood` | Overall Stage5k |
| --- | --- | --- | --- |
| `source_valid` | `true` | `true` | `true` |
| `proposal_reproducible` | `true` | `true` | `true` |
| `structural_and_path_gates_pass` | `true` | `true` | `true` |
| `protected_geometry_and_reference_checks_pass` | `true` | `true` | `true` |
| `declared_real_quality_criteria` | **`fail`** | **`review_required_no_independent_3d_truth`** | **`fail`** |
| `fresh_session_persistence_and_export_pass` | `true` | `true` | `true` |
| `user_approval_state` | `pending_user_review` | `pending_user_review` | `pending_user_review` |

All safety invariants remain enforced: `product_approved: false`, `real_delivery_activated: false`, `delivered_original_bytes_exact: true` (`23/23` GLBs).

---

## Limiting-cause diagnosis (K7)

Using the Stage5k limiting-cause taxonomy:

1. **Primary on `panda-body` — Correction / Mesh Conditioning (Sliver-Triangle Amplification)**:
   - `20 / 25,623` eligible edges exceed the `10°` dihedral delta limit (`226 / 25,623` exceed `2°`).
   - Top worst edges (e.g., `[111791, 111794]` with `delta = 47.716°`, `[111794, 113231]` with `47.684°`, `[111791, 113231]` with `47.196°`) and worst per-vertex cotangent jumps (e.g., vertex `111794`: `10.42 -> 264.94`) lie `>= 30` hops (`>= 0.185` Euclidean) from `contact_frozen` vertices and `>= 21` hops (`>= 0.132` Euclidean) from `atlas_uncovered` vertices, ruling out freeze/hole boundary discontinuities.
   - Instead, those vertices border extreme source sliver triangles (`min_angle` `0.108°–0.639°`, face areas `5.62e-9–7.41e-8`, aspect ratio up to `199.5`) concentrated near the core/collar transition (`0–1` hop from the boundary). Under unweighted `organic_v3` MLS + ridge fitting, sub-`0.00011` differential displacements pivot tiny sliver edges into `16°–48°` face-normal spikes, which Stages 5d/5h missed because they tracked only source-normal residual RMS.
2. **Primary on both objects — Bounded Movement Amplitude & Evaluation Uncertainty**:
   - Even inside the unfrozen smooth core, vertex displacements are capped at `<= 2.437e-4` on `panda-body` (`rms = 3.606e-5`) and `<= 5.903e-5` on `car-hood` (`rms = 1.589e-5`), producing near-zero macro change in multi-view shaded clay renders (`blind-ab-review.png`: `mean_abs_pixel_diff <= 0.0568` on panda belly zoom and `<= 0.0029` on car hood zoom).
   - Because single-view image-to-3D assets lack independent 3D noise-free ground truth, Stage5k cannot prove whether smoother local quadratic fit on `car-hood` represents genuine visual quality improvement to a human reviewer or merely unobjectionable micro-perturbation.

---

## Parallel Workstreams D & E (Stage5l & RAM Policy)

- **Workstream D — Client/Editor Gap Analysis** ([11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md](../antigravity/geometry-autocorrect/11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md)): Audited `SurfaceEditor.tsx`, `SurfaceView.tsx`, `useProjectStore.ts`, `Viewport3D.tsx`, `ExportService`, and `genie3d_api/surfaces/*`. Identified concrete Stage5l prerequisites across L0–L4: versioned `v1`/`v2`/`v3` representation dispatch (`genie-subdivision.exe` SHA reporting + explicit opt-in), missing `session_v3.py` HTTP bridge over [`edited_detail_v3.py:Session`](../../genie3d_api/surfaces/edited_detail_v3.py#L151-L294), hybrid client composition parity, explicit provisional-drag vs `source -> candidate` linear path qualification UI with structured rejection payloads, `.genie3d` persistence for GIG + atlas + clearance witnesses, and raw-byte `delivered.glb == original.glb` bypass of `trimesh.export`/`GLTFExporter` when unapproved.
- **Workstream E — Resource & RAM Policy Audit** ([resource-and-ram-policy-audit.json](../../output/verification/surface-v3-stage5k-20261113-checkpoint/resource-and-ram-policy-audit.json)): `overall_passed: true` (`0` arbitrary host-RAM guards, `0` non-zero `host_ram_reserve_bytes` across `13` audited Stage5 profiles, `check_cancel` propagation, atomic temp+fsync+replace writes, explicit `Session.close()` cleanup, and clean `MemoryError` propagation).

---

## Concrete Visual & Product-Intent Question for Filip (Review Package)

Review the four generated PNG figures in `output/verification/surface-v3-stage5k-review-20261113-a/`:
- [panda-real-quality-review.png](../../output/verification/surface-v3-stage5k-review-20261113-a/panda-real-quality-review.png)
- [car-real-quality-review.png](../../output/verification/surface-v3-stage5k-review-20261113-a/car-real-quality-review.png)
- [cohort-metrics-and-controls.png](../../output/verification/surface-v3-stage5k-review-20261113-a/cohort-metrics-and-controls.png)
- [blind-ab-review.png](../../output/verification/surface-v3-stage5k-review-20261113-a/blind-ab-review.png) (key in [blind-ab-key.json](../../output/verification/surface-v3-stage5k-review-20261113-a/blind-ab-key.json))

**Decision requested before Stage5k-remediation or Stage5l**:
1. On blind A/B clay renders (`car-hood` and `panda-body`), is the current sub-`2.44e-4` automatic rest-parent smoothing too conservative to matter visually, or is subtle/conservative smoothing with zero facial/silhouette drift what you actually want as the default automatic pass?
2. Given that `panda-body` fails strict sliver-triangle dihedral (`47.72°` max on `20` sliver edges) and cotangent-Laplacian (`+36.8%`) checks even while macro normal residual improves slightly, should we add **triangle-quality-weighted / sliver-regularized rest-parent fitting (or exclude extreme source slivers from eligible dihedral evaluation)** before proceeding to Stage5l client/editor wiring, or prioritize user-selected regional/brush fairing where stronger smoothing is explicitly requested?

---

## Updated project outline

- Stage1 through Stage5j: Verified structural, GIG, native SubD, source-detail preservation, bounded editability, synchronized integer-dyadic path clearance, and fresh Session persistence (real quality, general client/editor behavior, and product approval remained unverified).
- **Stage5k (this stage)**: **Executed and classified honest `fail` overall** (`car-hood`: `review_required_no_independent_3d_truth`; `panda-body`: `fail` on localized sliver-triangle cotangent Laplacian `+36.77%` and `47.716°` dihedral delta); protected regions, identity/preservation/broad-Laplacian/`2/2` invalid-source/`8/8` tamper controls, and `23/23` `delivered.glb == original.glb` byte identity pass; awaiting Filip visual/intent review and Stage5k remediation vs Stage5l decision.
- **Stage5l (next after review)**: Client/editor integration (`L0–L4` checklist in [11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md](../antigravity/geometry-autocorrect/11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md)) — v3 dispatcher, `session_v3.py`, client hybrid evaluator, provisional vs certified drag/trajectory UI, `.genie3d` persistence, and byte-exact fallback export.
- **Stage6 (later)**: Explicit opt-in / gated production integration only after Stage5k quality resolution and Stage5l end-to-end client/editor proof pass.
