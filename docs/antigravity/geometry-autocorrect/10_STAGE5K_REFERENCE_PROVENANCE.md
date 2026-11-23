# Stage5k Reference Provenance, Authority Matrix, and Frozen Evaluation Protocol

**Scope:** Frozen Tasks K1, K2, and K3 protocol for Stage5k independent real-object quality qualification on `panda` and `car`. This document freezes references, authority boundaries, source-defined cohorts, protected ROIs, fixed cameras, local coherence metrics, quantitative tolerances, positive/negative controls, and the 7-field outcome classification BEFORE any new candidate evaluation.

**Host-RAM Policy:** Enforces [docs/agent/RAM_POLICY.md](../../agent/RAM_POLICY.md) with `host_ram_reserve_bytes: 0`. No arbitrary free-RAM, percent-RAM, or commit-headroom admission/abort/downgrade guard is permitted.

---

## 1. K1 — Complete Reference Inventory & Verified SHA256 Bindings

### 1.1 Workspace Baseline & Pinned Executable

- Workspace: `C:\Genie3D_TREE3_TEST` (branch `main`, HEAD `95886d34963308a02ea9a70dd15aa0dedfef06c7`, shared index SHA256 `4066b1d9f7f7bef0eaadda9d176f4ea969ada152b730d8de289e07c9115af35a`)
- Stage5j final ref: `refs/autosave/surface-v3-stage5j-20261113` (commit `4d08b7a4109837821b31cb78f0e806faa951ec7f`)
- Handoff ref: `refs/autosave/geometry-autocorrect-antigravity-handoff-20261113` (commit `77fcdb9073e51733ae2d6e11d04e8d4394910ba7`)
- Native subdivision evaluator: `output/experiments/surface-rebuild-build/Release/genie-subdivision.exe`
  - Bytes: `366,080`
  - SHA256: `6e30b0c79e836a616155dda8bfa85154d9efeca7f81e808874f5b5d49d341e63`

### 1.2 Benchmark Sources (`output/verification/surface-image-benchmark-20261107-a/`)

Note on layout: `camera.json`, `input.png`, `measurements.json`, `report.json`, `delivered.glb`, `generator-input.png`, and `generator-input-white.png` reside directly under `<object>/`, while `original.glb` and `finish.json` reside under `<object>/surface/`. Neither `preprocess.json` nor `result.json` exists in `<object>/surface/`.

#### Panda (`panda`)
| Artifact | Path | Bytes | SHA256 | Notes |
| --- | --- | ---: | --- | --- |
| Original GLB | `output/verification/surface-image-benchmark-20261107-a/panda/surface/original.glb` | 5,464,960 | `8cd0f4c9c634b9361d500e7eacf1c2a3ec88d85ff6a866919568dfc6e53fb026` | 151,788 vertices, 303,560 triangles, 4 watertight components, Euler 8 |
| Ordered Geometry | (loaded from `original.glb`) | — | `70be2d00e09be3cd59a8cdf1a084ad2d7d0e9f3d55e12c386206f7954709a63c` | Float32 quantized coordinates on load (`float32_roundtrip_floor = 0.0`); extents `[1.24486214, 1.98693562, 0.92119807]`, max extent `1.9869356155395508` |
| Input Image | `output/verification/surface-image-benchmark-20261107-a/panda/input.png` | 168,198 | `121fb9da610c2a1aa8b5ace19ea48a18cfe1d14f558d51013bda82f86c1f9d54` | 512x512 RGBA |
| Calibrated Camera | `output/verification/surface-image-benchmark-20261107-a/panda/camera.json` | 850 | `7fba14123efa50c4ba19bb769a2dea365b5a3fe54a8d5bafd7b59566c09ddcb7` | `silhouette_fit`, 512x512, `x-right_y-down_z-forward`; baseline IoU `0.9668232693104878` (69,969 / 72,370) |
| Legacy Finish Receipt | `output/verification/surface-image-benchmark-20261107-a/panda/surface/finish.json` | 976 | `c3a7be7bd04bf0e60cd57b9a260c03ce4bbe42613dd0e1440767c996e7db85f8` | Status `rejected` (`euler -3`, not finite oriented closed volume) |
| Benchmark Measurements | `output/verification/surface-image-benchmark-20261107-a/panda/measurements.json` | 5,732 | `982d46013b2e90259c5a99a51de746b673803ec19fd72865a64c92eb8c61f249` | — |
| Benchmark Report | `output/verification/surface-image-benchmark-20261107-a/panda/report.json` | 4,383 | `918f60a5879a7b17f7b8cf6c69d217a84f58414f850403c4799e534a9e885312` | — |
| Delivered GLB | `output/verification/surface-image-benchmark-20261107-a/panda/delivered.glb` | 5,464,960 | `8cd0f4c9c634b9361d500e7eacf1c2a3ec88d85ff6a866919568dfc6e53fb026` | Exact copy of `original.glb` |
| Generator Inputs | `.../panda/generator-input.png`, `.../panda/generator-input-white.png` | 139,329 / 120,756 | `f9405d41...` / `e8cffe94...` | Preprocessed generator inputs |

#### Car (`car`)
| Artifact | Path | Bytes | SHA256 | Notes |
| --- | --- | ---: | --- | --- |
| Original GLB | `output/verification/surface-image-benchmark-20261107-a/car/surface/original.glb` | 4,250,872 | `9d8e06f1a5b954aca5531a45678bf8736ec9fa039d24afedcb8f61f03416378b` | 118,046 vertices, 236,128 triangles, 1 watertight component, Euler -18 |
| Ordered Geometry | (loaded from `original.glb`) | — | `8abe6c95b1addd402a43d2dbaef2bfad457cadc2115c30ca4f49ac65682a28fd` | Float32 quantized coordinates on load (`float32_roundtrip_floor = 0.0`); extents `[0.78681844, 0.66803637, 1.98587656]`, max extent `1.9858765602111816` |
| Input Image | `output/verification/surface-image-benchmark-20261107-a/car/input.png` | 455,406 | `b9f2659f24702902dda61c708b5bca3f619c3e9d51a49f602744471d70e42786` | 1057x810 RGBA |
| Calibrated Camera | `output/verification/surface-image-benchmark-20261107-a/car/camera.json` | 854 | `4f981cc01bb2b728f8a49fc4d62701a9759343ce9e5b2b1477f8afe5885e2759` | `silhouette_fit`, 1057x810, `x-right_y-down_z-forward`; baseline IoU `0.9578233970958698` (262,730 / 274,299) |
| Legacy Finish Receipt | `output/verification/surface-image-benchmark-20261107-a/car/surface/finish.json` | 958 | `16bdf74621b3a586dae7ad7c31b0641ea8e0274fd103c6382610f15ac21f3edc` | Status `rejected` (changed holes/handles: Euler 1 vs -18) |
| Benchmark Measurements | `output/verification/surface-image-benchmark-20261107-a/car/measurements.json` | 5,751 | `6f3175460d6ff6420e23f4a61f2b1be388d7c5a1eafea251917487dcbf8c434d` | — |
| Benchmark Report | `output/verification/surface-image-benchmark-20261107-a/car/report.json` | 4,347 | `5981c499c913da819608525fb9e2b96c3d558b0ca25197423f1738a5e2649e12` | — |
| Delivered GLB | `output/verification/surface-image-benchmark-20261107-a/car/delivered.glb` | 4,250,872 | `9d8e06f1a5b954aca5531a45678bf8736ec9fa039d24afedcb8f61f03416378b` | Exact copy of `original.glb` |
| Generator Inputs | `.../car/generator-input.png`, `.../car/generator-input-white.png` | 192,258 / 168,010 | `6f97a7e9...` / `58ac4482...` | Preprocessed generator inputs |

### 1.3 Stage2 Geometry Intent Graphs (`output/verification/surface-v3-stage2-20261111-b/`)

- **Panda GIG (`gig-9c9cab5e57d1cbfa662f769feeb33aea`, revision 1):**
  - `intent.json`: `output/verification/surface-v3-stage2-20261111-b/panda/intent.json` (6,327 bytes; file SHA256 and canonical `graph_sha256` = `2d7295733c0650029e445af23aed6156dd7628014e3f6c51a34837649675d2b4`).
  - Bound artifacts: `00060405...` (2,965,283 B, `region-source`), `23b91e2c...` (2,180,311 B, `analysis-evidence`), `50b19ee0...` (893,012 B, `region-unknown`), `985dce92...` (176,775 B, `plane-3d3ba1f622f70d3f`, 9,283 vertices), `ab658da9...` (149,373 B, `anchors`), `fda65eae...` (18,256 B, `region-protected`).
  - All decisions: `choice = "preserve"`, `permitted_movement = 0`.
- **Car GIG (`gig-982b2d9442f7b7c9a421ff43b5e16888`, revision 1):**
  - `intent.json`: `output/verification/surface-v3-stage2-20261111-b/car/intent.json` (34,109 bytes; file SHA256 and canonical `graph_sha256` = `2be83fc0290ffb1caf81bc21b758101733c7115af06ac13e74ca5ffc06ab5c7b`).
  - Bound artifacts: 22 JSON artifacts including `df26cb6e...` (`region-source`), `71f3950b...` (`analysis-evidence`), `f02a16ce...` (`region-unknown`), `7f643b62...` (`region-protected`), `bcd6089e...` (`anchors`), and 17 detected plane hypotheses.
  - All decisions: `choice = "preserve"`, `permitted_movement = 0`.

### 1.4 Stage4b, Stage5d, Stage5h, Stage5i, and Stage5j Artifacts & Profiles

| Stage | Artifact / Profile | Path | Bytes | SHA256 |
| --- | --- | --- | ---: | --- |
| Stage4b | Profile (`v9`) | `docs/agent/SURFACE_V3_STAGE4B_PROFILE.json` | 3,416 | `5ce5638a3de60c45eac8cb12713a709ac46b4f2eef8df8220d71b36d592a1510` |
| Stage4b | Fixture manifest | `output/verification/surface-v3-stage4b-fixture-20261112-a/fixture.json` | 1,371 | `f02d4c868c615cf90817301f808c204e8d6dd0b1f94c6497fd167265ff898c27` |
| Stage4b | Final report | `output/verification/surface-v3-stage4b-final-20261112-a/report.json` | 1,382,860 | `7e4b5d0ed2f91211891810dfc03a22306eec42f216ca908a9f3506a7f8843ecd` |
| Stage5 | Local SubD profile | `docs/agent/SURFACE_V3_STAGE5_PROFILE.json` | 586 | `c4375f8c5e639f7388ce250d535a0ddac007a51e8ce8e121d4576903e041fe2f` |
| Stage5b | Projection profile | `docs/agent/SURFACE_V3_STAGE5B_PROFILE.json` | 399 | `f5a5950c60c73034e4fda84efb1c8d51360ac87e1404e1fc9c798ecbc8b7e832` |
| Stage5d | Profile | `docs/agent/SURFACE_V3_STAGE5D_PROFILE.json` | 2,490 | `b6f21080833725fe954bd17315dc9bd559a72430fdafe067b34f58aaa80ddf5f` |
| Stage5d | Fixture manifest | `output/verification/surface-v3-stage5d-fixture-20261112-a/fixture.json` | 12,839 | `021d70ab0d491a1829aba1116f89fc1568d68914a0d43d62a0dc21740b1c79b0` |
| Stage5d | Final report | `output/verification/surface-v3-stage5d-final-20261112-a/report.json` | 29,281 | `9a864bb9abcc0ea284138b475e01f0350a47b1e73ca83523e63f5340e24dece2` |
| Stage5d | Case reports | `.../panda-body/report.json`, `.../panda-central-belly/report.json`, `.../car-hood/report.json`, `.../car-central-hood/report.json` | 854 / 8,347 / 8,251 / 8,229 | `d2cf44be...` / `46f6b9c2...` / `d0db3666...` / `f6dc8751...` |
| Stage5h | Profile (`v2`) | `docs/agent/SURFACE_V3_STAGE5H_PROFILE.json` | 648 | `4f806b23181517e0b2a90f6f25e96ee6f743e975436546da14f2c6ce0ca80ede` |
| Stage5h | Fixture manifest | `output/verification/surface-v3-stage5h-fixture-20261112-b/fixture.json` | 110,489 | `6e24e3b7fefbd8ad59cfd28f5447df068aec39e4b73667c2610a9d0f13fe908b` |
| Stage5h | Final report | `output/verification/surface-v3-stage5h-final-20261112-b/report.json` | 89,057 | `b38d1c05fc0b059e3b693d300fb88dc0c783c05677ac1c77661ed7c7390b7b27` |
| Stage5h | `panda-body` artifacts | `report.json`, `atlas.json`, `candidate.npz`, `candidate.glb`, `delivered.glb` | 19,135 / 4,832,775 / 10,928,864 / 5,464,944 / 5,464,960 | `94e410ed...` / `48e5672c...` / `70678eb2...` / `110520d7...` / `8cd0f4c9...` |
| Stage5h | `car-hood` artifacts | `report.json`, `atlas.json`, `candidate.npz`, `candidate.glb`, `delivered.glb` | 17,904 / 1,770,750 / 8,500,688 / 4,250,856 / 4,250,872 | `9348b22a...` / `bd30aae5...` / `8222f779...` / `93941e47...` / `9d8e06f1...` |
| Stage5i | Profile | `docs/agent/SURFACE_V3_STAGE5I_PROFILE.json` | 1,105 | `c1bc5243ca03a8194c114dd3f79ccd28de2d9461213917371fe736f910b93c26` |
| Stage5i | Fixture manifest | `output/verification/surface-v3-stage5i-fixture-20261113-a/fixture.json` | 28,866 | `50f10c08e2430d87bdefc2f0a753f16bfeef3b4e8aeb97474dd06c2b8040dda1` |
| Stage5i | Final report | `output/verification/surface-v3-stage5i-final-20261113-a/report.json` | 165,704 | `0cb38d9eae6360c9e5ab8698c40963a99ba54818753b05de0c6f0256376ba962` |
| Stage5i | Case reports | `.../panda-body/report.json`, `.../car-hood/report.json` | 38,768 / 31,627 | `8edbb755...` / `95a70c0d...` |
| Stage5j | Clearance profile | `docs/agent/SURFACE_V3_STAGE5J_PROFILE.json` | 585 | `3fb25ef99122178fee8cd015b265707c54f8081547569b3004c7bb9d0fd5b6a0` |
| Stage5j | Controls profile | `docs/agent/SURFACE_V3_STAGE5J_CONTROLS_PROFILE.json` | 1,285 | `84f00efd7de3f607a0e8d92e0722a80ae8eaa372174796d353ca9be5d361d09e` |
| Stage5j | Fresh profile | `docs/agent/SURFACE_V3_STAGE5J_FRESH_PROFILE.json` | 4,729 | `bf1a2420d3651cc847f9b7dd12598cb2e30a596168df1e8ffc2aa6a3424b7665` |
| Stage5j | Fixture-b manifest | `output/verification/surface-v3-stage5j-fixture-20261113-b/fixture.json` | 102,796 | `20cdc3b19a6c69692dbd99d85c658339d3edb862be450d471c2b2f975a9f0bc9` |
| Stage5j | Final-b report | `output/verification/surface-v3-stage5j-final-20261113-b/report.json` | 1,478,033 | `f3a0444736dd21b7dedea2976db9103460dd042fe462ddc8262d15a6f920728d` |
| Stage5j | Controls amendment report | `output/verification/surface-v3-stage5j-controls-20261113-a/results/report.json` | — | `148db68e78b0aca4baf5e65cce8bab924efe1005b8df339a9049ca2cbc1f38c1` |
| Stage5j | `panda-body` edit reports | `identity/report.json`, `translate/report.json`, `rotate/report.json`, `handle/report.json` | 220 / 877,333 / 119,829 / 5,213 | `8be69236...` / `f0f6b9c2...` / `061736b6...` / `8c7bc550...` |
| Stage5j | `car-hood` edit reports | `identity/report.json`, `translate/report.json`, `rotate/report.json`, `handle/report.json` | 218 / 22,749 / 5,210 / 5,204 | `39e0686f...` / `0f789eb1...` / `d51f6aaa...` / `1c581bea...` |

### 1.5 Retained Invalid-Source Fixtures `1103` and `2909`

Held-out seeds `1103` and `2909` were preregistered in `docs/agent/SURFACE_V3_STAGE4B_PROFILE.json` (and documented in `SURFACE_V3_STAGE4B.md` and `SURFACE_V3_STAGE4C.md`). Both noisy inputs fail canonical and Float32 PyMeshLab/VCG self-intersection audits (`4` self-intersecting faces in both `source` and `candidate` at both precisions) and are retained permanently as negative invalid-source controls (never filtered, repaired, or reseeded):

- **Seed `1103`:**
  - `input.glb`: `output/verification/surface-v3-stage4b-final-20261112-a/control-1103/input.glb` (5,465,008 bytes; SHA256 `b815e297628afaa4bd79edb6aa222d17fbed3c6ae8fa4396fada0a7929c05347`)
  - `input.npz`: `output/verification/surface-v3-stage4b-final-20261112-a/control-1103/input.npz` (10,928,864 bytes; SHA256 `ab9aab2f52a9fb0759c979946d8541ad7967680bf98e6b162bb0c6ca0bc4c8e8`)
  - `report.json`: `output/verification/surface-v3-stage4b-final-20261112-a/control-1103/report.json` (211,198 bytes; SHA256 `717b820f826a2a5cf0b73e6c2131ca53fadb159d90cafb9a685f334b98a8e2de`; `source_sha256`: `4b467473909c483b3b59e9a26d4b2fb015bb23686ec55017f92e33c4cb88d508`; `choice`: `"reject-control"`, `structurally_qualified`: `false`)
  - `decision.json`: `output/verification/surface-v3-stage4b-final-20261112-a/control-1103/decision.json` (752 bytes; SHA256 `e1ed53aea7766705959888c6a8fc26c47e48552089d5ec6789763e449d92447b`)
  - `candidate.glb`: `output/verification/surface-v3-stage4b-final-20261112-a/control-1103/candidate.glb` (5,465,008 bytes; SHA256 `42221caef640a77261d2861b549343487a6f3bd505b58f2420590c691fe9d54b`; diagnostic only, never delivered)
- **Seed `2909`:**
  - `input.glb`: `output/verification/surface-v3-stage4b-final-20261112-a/control-2909/input.glb` (5,465,008 bytes; SHA256 `22455c14fe6e82b18d34ac4cdaada4d11061891462a5c34dd7fe70dae8097afa`)
  - `input.npz`: `output/verification/surface-v3-stage4b-final-20261112-a/control-2909/input.npz` (10,928,864 bytes; SHA256 `ffcd9acbe69029c9f4023490cffb4808d8c5891cd23956092a52e71859b7c224`)
  - `report.json`: `output/verification/surface-v3-stage4b-final-20261112-a/control-2909/report.json` (211,263 bytes; SHA256 `d6eaa3bb261dffb1f55c9e2590e1995d740aea8d4a89e6930fbdc4f389e991c0`; `source_sha256`: `2f08fa699f704774665dd4df220ff3133b2c633a1aa8d90678637770b556796b`; `choice`: `"reject-control"`, `structurally_qualified`: `false`)
  - `decision.json`: `output/verification/surface-v3-stage4b-final-20261112-a/control-2909/decision.json` (752 bytes; SHA256 `1a04ad114f5fa88aeeca4b1b48123abf00164893aaa7e5175b055e2b8de394bb`)
  - `candidate.glb`: `output/verification/surface-v3-stage4b-final-20261112-a/control-2909/candidate.glb` (5,465,008 bytes; SHA256 `b55245ae0387f530eba68e8889a6936d92be0bda4ca7112a9d61b9a4b8302073`; diagnostic only, never delivered)

*(Note: Stage5j fresh profile `SURFACE_V3_STAGE5J_FRESH_PROFILE.json` has `"invalid_controls": []`, while the Stage5j fixture also includes the 10 standalone pair clearance controls under `controls/` and 8 clearance receipt tamper negatives.)*

---

## 2. Authority & Limitation Matrix

| Reference Artifact | Authoritative For | Explicitly NOT Authoritative For (Absent / Limited) |
| --- | --- | --- |
| `original.glb` (panda, car) | Source byte identity, ordered vertex/face indices, component topology/Euler, inner negative-volume cavity shells (panda's 3 inward shells), and exact zero-weight hard locks. | **NOT clean-shape 3D ground truth.** Generated meshes contain generator surface bumps/lumps and Float32 quantization. A match to `original.glb` proves preservation, not shape quality. |
| `input.png` + `camera.json` | 2D silhouette foreground alpha mask and 2D appearance **in the single calibrated `silhouette_fit` view** (`width x height`). | **NOT complete 3D ground truth.** Single-view 2D silhouette gives zero depth constraint on unseen back/side/top regions or interior surface ripple. |
| Stage2 GIG (`intent.json`) | Source-bound region supports, hard preservation constraints, and `preserve` decisions. | **NOT semantic recognition** (e.g., detected plane hypotheses have `calibrated_probability: null`) and does not authorize automatic correction. |
| Manual Source Annotations (`Stage4b/5d/5h`) | Explicit source-box region eligibility and hard protection masks (`core`/`collar`/`locked`). | **NOT automatic semantic segmentation**; manually defined boxes cannot justify shrinking scoring denominators. |
| Synthetic Pre-Noise Meshes (`a-dev-73129`, `b-held-429293`, `a-fresh-617381`, `b-fresh-902117`, Stage4b `43`/`20261107`) | Clean 3D ground truth **strictly for their declared synthetic Gaussian noise-recovery experiments**. | **NOT transferable to real objects.** The synthetic 50% RMS noise-recovery gate cannot be applied to real `panda` or `car`. |
| Independent 3D Clean-Truth Reference Mesh | **ABSENT (`none`).** No artist-repaired mesh, CAD master, or multi-view 3D scan exists for `panda` or `car`. | Any quality claim on real `panda`/`car` requires `review_required_no_independent_3d_truth` (K6 field 5) and explicit human visual review (K6 field 7), never automatic approval. |
| User Judgment (Filip) | Explicit visual/intent acceptance or rejection of a reviewed candidate package (K6 field 7). | Separate from structural/path/protection validity; never bypassed by numerical metrics. |

---

## 3. K2 — Frozen Source-Defined Cohorts, Protected ROIs, Fixed Cameras & Neutral Render Settings

### 3.1 Frozen Cohorts & Full Denominator Accounting

All cohorts are frozen from source geometry and Stage2/Stage4b/Stage5d annotations BEFORE inspecting new candidates. **Uncovered, unsupported, and contact-frozen eligible vertices MUST remain in the full cohort denominator** — never shrink denominators to only moved or covered vertices.

| Cohort | Role | Normalized Box (`min` -> `max`) | Frame | Total Mesh V | Allowed V | Weight-0 Erosion Ring V | Eligible Cohort Denominator (Core / Collar) | Contact-Frozen V | Atlas Uncovered V | Solver Unsupported V |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `panda-body` | **Primary** | `[0.28, 0.22, 0.55]` -> `[0.72, 0.52, 1.0]` (intersected with Stage4b body mask) | `I4` | 151,788 | 9,174 | 829 | **8,345** (`6,418` / `1,927`) | 11 (in core) | 11 (in collar) | 413 |
| `car-hood` | **Primary** | `[0.25, 0.56, 0.75]` -> `[0.75, 0.70, 0.94]` | `[[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]]` | 118,046 | 2,644 | 337 | **2,307** (`1,719` / `588`) | 0 | 0 | 7 |
| `panda-central-belly` | **Secondary comparison (Stage5d)** | `[0.38, 0.29, 0.80]` -> `[0.62, 0.43, 1.0]` | `I4` | 151,788 | 1,909 | 271 | **1,638** (`1,073` / `565`) | — | — | — |
| `car-central-hood` | **Secondary comparison (Stage5d)** | `[0.40, 0.60, 0.80]` -> `[0.60, 0.70, 0.88]` | `[[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]]` | 118,046 | 441 | 133 | **308** (`131` / `177`) | — | — | — |

Accounting invariants for primary cohorts:
- **`panda-body`**: `8,345` eligible = `6,418` core + `1,927` collar. `11` contact-frozen (all in core, `0` in collar) + `11` atlas-uncovered (all in collar, `0` in core, disjoint from contact-frozen). Source-only target moved `7,921` vertices (`424` stationary = `413` unsupported + `11` contact-frozen). Protected exterior + erosion ring = `143,443` zero-weight locked vertices (`142,614` annotation-protected + `829` erosion ring).
- **`car-hood`**: `2,307` eligible = `1,719` core + `588` collar. `0` contact-frozen, `0` atlas-uncovered (`100%` coverage). Source-only target moved `2,300` vertices (`7` unsupported stationary). Protected exterior + erosion ring = `115,739` zero-weight locked vertices (`115,402` annotation-protected + `337` erosion ring).

### 3.2 Protected ROIs & Structural Locks

1. **Panda (`panda-body`) Protected Features:**
   - Front orthographic `48 x 48` depth ROIs (`roi_grid_size = 48`):
     - `left_eye`: `[0.34, 0.40, 0.752, 0.798]`
     - `right_eye`: `[0.61, 0.67, 0.752, 0.798]`
     - `nose_mouth`: `[0.40, 0.60, 0.640, 0.750]`
     - `hat_band`: `[0.36, 0.64, 0.938, 0.967]`
     - Requirement: exact array equality (`max_depth_diff == 0.0`, relief response `1.0`).
   - `unowned_first_hit_reference_depth`: exact depth equality on all calibrated-camera pixels whose first-hit triangle has all 3 vertices locked (`weights == 0`).
   - `inner_negative_volume_cavity_shells`: exact vertex preservation, winding, and negative signed volume for all 3 inward cavity components (`16v/28f`, `6v/8f`, `32v/60f` = 54 vertices / 96 faces; Euler `2` each; aggregate Euler `8` with outer shell `151,734v/303,464f`).
   - Exact zero-weight locked exterior + erosion ring (`143,443` vertices).
2. **Car (`car-hood`) Protected Features:**
   - `unowned_first_hit_reference_depth`: exact depth equality on all calibrated-camera pixels whose first-hit triangle has all 3 vertices locked (`weights == 0`).
   - `locked_exterior_and_hood_boundary_ring`: exact vertex equality on all `115,739` zero-weight vertices (`115,402` outside-box/GIG-protected exterior covering wheels, cabin, windows, lights, chassis + `337` erosion boundary ring), plus smooth geodesic transition on the `588` collar vertices, preserving Euler `-18` and 1 connected component (`118,046` vertices / `236,128` faces).

### 3.3 Fixed Multi-View Cameras & Neutral Render Settings

- **Five fixed cameras per object** (`x-right_y-down_z-forward` convention):
  1. `reference`: loaded verbatim from `camera.json` (`512x512` panda; `1057x810` car).
  2. `front`: `look_at_camera(center + extent * [0.0, 0.0, 2.5], center, 640, 640, fov=35.0)`
  3. `threequarter`: `look_at_camera(center + extent * [1.0, 0.7, 2.0], center, 640, 640, fov=35.0)`
  4. `side`: `look_at_camera(center + extent * [2.5, 0.0, 0.0], center, 640, 640, fov=35.0)`
  5. `top`: `look_at_camera(center + extent * [0.1, 2.0, 0.3], center, 640, 640, fov=35.0)`
  *(Where `center = source.bounds.mean(axis=0)` and `extent = max(source.extents)`: panda `center = [-0.004208654165267944, -0.003871142864227295, -0.004969656467437744]`, `extent = 1.9869356155395508`; car `center = [-0.01903533935546875, -0.0068726688623428345, -0.0029369592666625977]`, `extent = 1.9858765602111816`.)*
- **Neutral render settings** (`genie3d_api.materials.observations.render_preview`):
  - Untextured neutral diffuse shading (`albedo = None`, uniform base reflectance `0.72`)
  - Background RGBA `[18, 19, 26, 255]`
  - Camera-relative directional light `[-0.4, -0.6, -0.8]` (normalized)
  - Lambertian factor `0.35 + 0.65 * max(dot(n, l), 0)`, sRGB gamma `2.2`
  - **No camera adjustments between source and candidate renders.**

### 3.4 Silhouette Non-Regression & Local Coherence Metrics + Quantitative Tolerances

Because independent 3D clean truth is absent, Stage5k evaluates:
1. **Reference Silhouette IoU Non-Regression (calibrated `reference` camera against `input.png` alpha > 127):**
   - `panda`: source IoU `0.9668232693104878` -> require `candidate_iou >= source_iou` (tolerance `0.0` regression; necessary, not sufficient).
   - `car`: source IoU `0.9578233970958698` -> require `candidate_iou >= source_iou` (tolerance `0.0` regression; necessary, not sufficient).
2. **Local Defect / Coherence Metrics (computed independently over full frozen `eligible`, `core`, and `collar` cohorts, NEVER shrinking denominators):**
   - `normal_residual_rms`: RMS of `dot(avg_1ring(v) - v, vertex_normal(v))` (same local deviation observable as `organic_v3`, computed independently on the audited mesh).
   - `quadratic_plane_fit_residual_rms`: RMS distance from each eligible vertex to a weighted local quadratic height fit in its PCA tangent frame (captures unintended bumpy/lumpy ripple while respecting smooth curvature).
   - `uniform_laplacian_roughness`: RMS of `||L_uniform(v)||` over cohort vertices (`L_uniform(v) = mean(neighbors(v)) - v`).
   - `cotangent_laplacian_roughness`: RMS of `||L_cot(v) / (2 * A_mixed(v))||` (mean-curvature magnitude proxy, area-normalized, robust to non-uniform triangulation).
   - `dihedral_stability`: p50, p95, max, and RMS absolute edge dihedral angle change `|theta_cand(e) - theta_src(e)|` across all edges incident to eligible vertices.
   - `float32_roundtrip_floor`: exact Float32 export quantization floor `max ||v_canonical - float32(v_canonical)||_2`.
3. **Float32 Quantization Floor Justification & Frozen Quantitative Tolerances:**
   - Both `original.glb` files have max coordinate magnitude ~`0.997` (panda `0.99733895`, car `0.99587524`), so 1/2 ULP of IEEE-754 `float32` at magnitude `1.0` is `2^(-25) = 2.9802322387695312e-08`. In 3D Euclidean norm, `sqrt(3) * 0.5 * ULP = 5.1619e-08`. Measured Stage5h candidate NPZ-to-GLB Float32 roundtrip floors are `3.309682059057927e-08` (panda-body) and `3.0660622676589045e-08` (car-hood).
   - Any claimed coherence delta smaller than `2 * sqrt(3) * half_ulp_f32` (~`1.03e-7`) or `1e-7 * extent` (`~2e-7`) is indistinguishable from Float32 export rounding noise and cannot be claimed as real improvement.
   - Frozen tolerances for `rest_parent` (`source` vs `rest_parent`, evaluated on exported Float32 GLB):
     - Exact preservation of protected ROIs, unowned reference depths, inner shells, Euler, topology, and zero-weight locks (`tolerance = 0.0` exact).
     - Silhouette IoU non-regression: `delta_iou >= 0.0`.
     - Movement bound: `max_displacement <= 0.001 * max_extent` (unchanged Stage4b/5 profile).
     - Maximum dihedral angle shift in `core`: `p95_delta_deg <= 2.0`, `max_delta_deg <= 10.0` (prevents unintended crease destruction or localized fold spikes).
     - Local coherence improvement criterion (source-only necessary condition for `rest_parent`, still insufficient for automatic approval without independent truth): `normal_residual_rms` and `cotangent_laplacian_roughness` non-increasing in `core` and `collar` (improvement margin > `float32_roundtrip_floor`), with no cohort regression exceeding `float32_roundtrip_floor`.

---

## 4. K3 — Frozen Controls & Separation of Correction vs Transport Quality

### 4.1 Explicit Separation: Rest-Parent Correction Quality vs Bounded Single-Edit Transport Quality

Stage5k strictly separates two distinct questions:
1. **Rest-Parent Correction Quality (`source` vs `rest_parent`, Stage5h schema `genie.source-detail-atlas:1`):**
   - Evaluates whether the unchanged source-only kernel (`quadratic-mls-consensus` + `detail_atlas_v3`) improves local coherence of `panda-body` and `car-hood` relative to `original.glb` while preserving every protected ROI, silhouette, inner shell, and lock.
2. **Bounded Single-Edit Transport Quality (`rest_parent` vs `edited_candidate`, Stage5i/5j schema `genie.bounded-edited-source-detail` + `genie.synchronized-clearance`):**
   - Evaluates the 4 registered operations (`identity`, `translate`, `rotate`, `handle`) separately from rest-parent denoising:
     - `identity`: must match `rest_parent` bitwise/canonical exact (`max_diff == 0.0`).
     - `translate` & `rotate` (rigid): local coherence metrics (`normal_residual_rms`, `quadratic_plane_fit_residual_rms`, `uniform_laplacian_roughness`, `cotangent_laplacian_roughness`, `dihedral_stability`) evaluated in the **transported frame** against `rest_parent` must agree within `max_extent * 1e-6` + `float32_roundtrip_floor`; silhouette IoU is evaluated against the independently transformed camera/mask or transported reference rather than conflating pose movement with denoising.
     - `handle` (local chart-1-1 deformation): `rest_parent` correction quality is already fixed at `revision = 0`; the `handle` edit is evaluated on structural/path clearance, exact exterior/ROI preservation, smoothness of the local handle displacement, and absence of unintended crease/foldover artifacts.

### 4.2 Frozen Positive & Negative Controls

1. **Unchanged-Source / Identity Control:** `identity` operation in `Session` + zero-weight `weights == 0` exterior check -> zero accidental geometry or reference drift.
2. **Intentional-Feature Preservation Control:**
   - Panda: exact preservation of `left_eye`, `right_eye`, `nose_mouth`, `hat_band` 48x48 depths, `unowned_first_hit_reference_depth`, and 3 negative-volume cavity shells.
   - Car: exact preservation of `unowned_first_hit_reference_depth`, `locked_exterior_and_hood_boundary_ring`, and Euler `-18` topology.
   - Plus retained Stage5i/5j synthetic controls (`a-dev-73129`, `b-held-429293`, `a-fresh-617381`, `b-fresh-902117`).
3. **Synthetic Broad-Laplacian Over-Smoothing Negative Control:**
   - Construct a deliberate over-smoothing negative by applying unmasked / broad-collar uniform Laplacian smoothing (e.g., 16 iterations, factor `0.5` across an unmasked head/body box covering `[0.30, 0.30, 0.60]` to `[0.70, 0.85, 1.00]`) on `panda`.
   - Expected outcome: **MUST violate** protected `left_eye`, `right_eye`, and `nose_mouth` depth ROIs and/or silhouette IoU, and **MUST be rejected** (`choice = "preserve-source"`, `delivered.glb == original.glb`). Proves the protocol detects broad facial/detail erasure.
4. **Retained Invalid-Source Controls (`1103` and `2909`):**
   - Stage4b held-outs `control-1103` and `control-2909` (each has 4 self-intersecting faces in both canonical and Float32 source/candidate audits). Must reject before proposal qualification and deliver exact source.
5. **Eight Stale-Token / Tamper Session Negatives (`edited_detail_v3.Session`):**
   - `parent-token` (stale `expected_parent_sha256` -> rejects with `parent/revision token`)
   - `revision-token` (stale `expected_revision=1` -> rejects with `parent/revision token`)
   - `parent-rehash` (mutated `parent.detail_receipt.candidate_sha256` + rehashed `parent_sha256` -> rejects with `stale bounded edit parent`)
   - `revision` (mutated `value.revision = 2` -> rejects with `stale bounded edit revision`)
   - `cage` (perturbed `charts[0].surface.points[0][0] += 1e-6` -> rejects with `cage/transport replay mismatch`)
   - `transport` (zeroed `charts[0].receipt.transport_sha256` -> rejects with `cage/transport replay mismatch`)
   - `result` (zeroed `value.result_sha256` -> rejects with `result hash mismatch`)
   - `profile` (doubled `profile.maximum_frame_rotation_radians` -> rejects with `profile/evaluator`)
   - *(Plus 3 retained Session bound negatives `unknown-handle`, `oversized`, `angle`, and 8 retained `path_clearance_v3` receipt tamper negatives `axis`, `hole`, `overlap`, `source`, `profile`, `frontier`, `pairs`, `gap`.)*

---

## 5. K6 — Seven-Field Outcome Classification Rules

Every Stage5k real-object evaluation report records these **seven explicit, non-collapsed fields** per case:

1. `source_valid` (`bool`): canonical and Float32 PyMeshLab/VCG source audits pass with zero self-intersections, zero degenerate faces, valid topology, and intact GIG/source SHA256 bindings.
2. `proposal_reproducible` (`bool`): deterministic replay from immutable `source`, `graph`, `annotation`, `profile`, and `genie-subdivision.exe` matches `candidate_sha256`.
3. `structural_and_path_gates_pass` (`bool`): canonical and Float32 candidate native audits, topology/component signs/Euler, orientation path, and complete Stage5j synchronized dyadic path clearance (`inconclusive_pairs == 0`) all pass.
4. `protected_geometry_and_reference_checks_pass` (`bool`): exact zero-weight locks, export face/index order, inner cavity shells (panda), `unowned_first_hit_reference_depth`, all panda front depth ROIs, and reference silhouette IoU non-regression all pass.
5. `declared_real_quality_criteria` (`enum`: `"pass" | "fail" | "review_required_no_independent_3d_truth"`):
   - `"fail"` if any required structural/protection/ROI/silhouette gate fails, or if local coherence regresses beyond `float32_roundtrip_floor`, or if dihedral stability thresholds fail.
   - `"review_required_no_independent_3d_truth"` when fields 1–4 pass AND local source-only coherence improves (beyond `float32_roundtrip_floor`) without regression, **because no independent 3D clean-truth reference mesh exists for `panda` or `car`**.
   - `"pass"` ONLY when an independent 3D reference/measurement exists and meets predeclared 3D accuracy tolerances (not achievable on current `panda`/`car` without external ground truth).
6. `fresh_session_persistence_and_export_pass` (`bool`): fresh `Session` load/restore matches `candidate.npz` identically, closes cleanly (`session.closed == True`), and exported Float32 `candidate.glb` passes Float32 audits and exact lock checks.
7. `user_approval_state` (`enum`: `"pending_user_review" | "approved" | "rejected"`): defaults to `"pending_user_review"`. **Until `user_approval_state == "approved"` AND `declared_real_quality_criteria == "pass"`, `delivered.glb` MUST remain byte-identical to `original.glb` (`delivered_original_bytes_exact == true`, `product_approved == false`).**
