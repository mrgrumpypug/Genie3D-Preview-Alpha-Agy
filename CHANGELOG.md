# Changelog

- 12 December 2026: added configurable Windows MSIX manifest names for Microsoft Store submission and documented its zero-cost private audience option.

- 11 December 2026: bundled the original Inter fonts for offline rendering on Windows and macOS. Verified the existing Genie 3D wordmark uses the brand font in the release build.

- 11 December 2026: polished selected primary actions and first-run setup with tinted glass. Moved experimental options into Developer Tools, improved Cookie Cutter tracing, and added isolated MSIX and Apple Silicon packaging paths.

- 23 November 2026: New project preserves background generation and opens a composer. New requests wait in a cancellable Queue, running projects show a small sidebar ring, and results return to their originating projects. Shared glass/menu/editor/save patterns retained; queue is session-only and simultaneous interactive inference remains unavailable. [Task](docs/agent/tasks/2026-11-21-project-generation-queue.md).

- 21 November 2026: replaced redundant horizontal dividers in choosers, settings, small menus, metadata lists and action footers with spacing. Control outlines and functional workspace boundaries retained. Frontend build and existing composer/settings browser checks pass. [Task](docs/agent/tasks/2026-11-21-redundant-horizontal-dividers.md).

- 21 November 2026: removed redundant collapse/close icons from the expanded library toolbars; the main corner cross closes the popup. Sidebar expand controls remain. [Task](docs/agent/tasks/2026-11-21-library-search-popup.md).

- 21 November 2026: aligned the shared library popup's scrollbar with the thumbnail image tops; section controls stay above the scrolling results. Desktop and narrow alignment verified within1px. [Task](docs/agent/tasks/2026-11-21-library-search-popup.md).

- 21 November 2026: Auto now generates editable prompt variations locally, reusing the Manual popup. Subject-derived variation menu, per-row reroll/lock, preserved edits and cancellation; installed pinned CPU text model/runtime. Existing review and reference generation receive one prompt per variation. [Task](docs/agent/tasks/2026-11-21-auto-batch-planner.md).

- 21 November 2026: unified Search, expanded Media Library and expanded Projects into one large popup with upper-left search and a centered All / Media Library / Projects pill. Each entry selects its matching segment; shared search filters both libraries. Existing item actions retained, with Tab containment fixed at item options. [Task](docs/agent/tasks/2026-11-21-library-search-popup.md).

- 21 November 2026: Auto batch prompts now ask “How many iterations?” when no clear count is supplied. Compact shared-glass popup validates the count and opens existing review; explicit counts bypass the question. Build, 25 focused tests and 23 actual-component browser checks pass. [Task](docs/agent/tasks/2026-11-21-auto-batch-iterations.md).

- 21 November 2026: renamed the batch prompt context-menu choices to Auto and Manual, retaining descriptions and existing behavior. [Task](docs/agent/tasks/2026-11-21-batch-mode-labels.md).

- 21 November 2026: reference filmstrip keeps whole 68px thumbnails with Preview open. Image/model editors stop shrinking at the existing 640px workspace minimum so higher panels overlap them; long collections still scroll. Existing appearance and model corner-control clearance retained. [Task](docs/agent/tasks/2026-11-21-filmstrip-responsive.md).

- 21 November 2026: filmstrip loading now uses a centered percentage-only glass pill matching the main viewport. Shared by generation-history/source thumbnails and running batch thumbnails; removed the ring, glowing blue percentage and Drafting caption. Build, 34 focused tests and browser visual/interaction checks pass. [Task](docs/agent/tasks/2026-11-21-filmstrip-loading-pill.md).

- 21 November 2026: filmstrip thumbnails select references without an overlay Preview button. Right-click → Send to Preview uses the existing menu styling with keyboard access and viewport containment.16focused checks, document-dock regression and frontend build pass; real desktop screenshot captured. Responsive layout work remains separate. [Task](docs/agent/tasks/2026-11-21-filmstrip-preview-menu.md).

- 21 November 2026: researched filmstrip browsing/Preview interaction and responsive sizing while preserving the current UI. Identified the opacity-hidden Preview hit area and fixed 240px rail-width deduction; documented scoped recommendations and acceptance checks. Product implementation unchanged. [Research task](docs/agent/tasks/2026-11-21-filmstrip-ux-research.md).

- 21 November 2026: added the normal omnibox-style circular gradient Proceed arrow to the custom-prompt popup's bottom-right corner. It retains edited prompt boundaries and opens batch review; empty placeholders are skipped and processing remains a separate action. [Task](docs/agent/tasks/2026-11-21-batch-prompt-proceed.md).

- 21 November 2026: Customize each prompt now opens a larger minimalist glass popup with small numbered rows, no dividers, the standard hover treatment and a right-side edit pen. Inline editing, Add prompt and session retention work with keyboard/touch and narrow layouts. [Task](docs/agent/tasks/2026-11-21-batch-custom-prompts.md).

- 21 November 2026: Batch-selected prompts now open a glass context chooser with Randomized list of prompts / Customize each prompt before further work. Reuses multi-image chooser styling, retains text and supports keyboard/dismiss/reopen. Subsequent screens await the next UX step. [Task](docs/agent/tasks/2026-11-21-batch-prompt-choice.md).

- 20 November 2026: fixed native cascade snapshots broadcasting View content into Instructions. Updates now target one labeled host, and each popup rejects foreign identities and stale revisions. Six maintained actual-component IPC regression checks pass; native user review remains separate.

- 20 November 2026: integrated selective native frame escape for Model/Instructions/View with shared existing presentation, centralized owner state and clipped rounded material.100native open/dispose observations and user outside-frame View selection pass. Keyboard focus correction and broader desktop/resource qualification remain active; this entry does not certify release completion. [Task](docs/agent/tasks/2026-11-20-native-menu-integration.md).

- 20 November 2026: corrected the isolated popup's remaining gray corner layer using a clipped native composition backdrop. White/black/patterned Computer Use checks retain blur and show rounded material; selection/Escape/reopen pass. Earlier HWND-only clipping was insufficient. Production remains unchanged. [Evidence/task](docs/agent/tasks/2026-11-20-native-popup-realistic.md).

- 20 November 2026: removed the isolated preview's outer backdrop so the native popup crosses the actual desktop window frame; fixed popup caption painting on focus changes. Computer Use verifies move/dismiss/reopen and trusted keyboard selection/Escape. Production remains unchanged. [Task](docs/agent/tasks/2026-11-20-native-popup-realistic.md).

- 20 November 2026: made the isolated native menu preview resemble the Genie3D workspace and clipped legacy Acrylic to the menu's16px corners, removing its rectangular backing in matched captures. Added repeatable reopen/contained/native controls. Production menus remain unchanged. [Task](docs/agent/tasks/2026-11-20-native-popup-realistic.md).

- 18 November 2026: compacted the Project Hub header into one row: New project takes roughly three quarters, followed by search and a placeholder notification bell. Search opens the existing large Projects search popup. [Task](docs/agent/tasks/2026-11-18-project-hub-actions.md).

- 18 November 2026: isolated Computer Use tests verify outside-frame pointer selection, keyboard selection, Escape and reopen in a separate Rust/Tauri window using the existing React/CSS View menu. Owned mode passes keyboard/Escape; appearance and complete production integration remain pending. [Screenshots/results](docs/agent/NATIVE_WINDOW_INTERACTION.md).

- 18 November 2026: added an isolated native menu glass/input probe and comparison evidence for the complete Model/Instructions/View repair. Native crossing is demonstrated; unchanged-glass and real-input gates remain unmet, so production menus remain unchanged. [Report](docs/agent/NATIVE_MENU_CASCADE_FEASIBILITY.md).

- 17 November 2026: reverted the rejected popup redesign, restoring the pre-task pairing implementation and original cascading model menus. [Rollback](docs/agent/tasks/2026-11-17-popup-rollback.md).

- 17 November 2026: softened the bottom-left Projects/sidebar cutoff with the Media Library's matching 44px gradient. Fade responds to scrolling, content and viewport resizing, disappearing when the last items are fully visible. [Task](docs/agent/tasks/2026-11-17-sidebar-bottom-fade.md).

- 17 November 2026 (Stage F2-CAD Scope A Backend-First): Implemented [Declarative CAD & Hybrid-Mesh Remodeling Harness and 7th Function `pattern_unfolding`](docs/agent/SURFACE_V3_STAGE_F2CAD.md) in [__init__.py](genie3d_api/cad/__init__.py) and [cad_harness_v1.py](genie3d_api/cad/cad_harness_v1.py) (`SCHEMA = 'genie.cad-harness-v1'`, `RECIPE_SCHEMA = 'genie.cad-recipe-v1'`, `PATTERN_SCHEMA = 'genie.pattern-unfolding-v1'`, `HOST_RAM_RESERVE_BYTES = 0`, deterministic, `check_cancel`, non-mutating; [architecture #13](docs/antigravity/geometry-autocorrect/13_STAGE_F2CAD_HARNESS_AND_PATTERN_ARCHITECTURE.md), [profile](docs/agent/SURFACE_V3_STAGE_F2CAD_PROFILE.json)), with backward-compatible extension of [semantic_parts_v3.py](genie3d_api/surfaces/semantic_parts_v3.py) (`APP_FUNCTION_KEYS` `6` keys preserved; `ALL_APP_FUNCTION_KEYS` `7` keys + `remodel_with_cad_harness`). Diagnosed Stage F2's headlight clay-stamp issue (`27.5%` unmoved `1.05..1.60R` annulus vertices + `68–76` diagonal rim-straddling triangles) and replaced vertex displacement with `10`-command CAD recipes (`solid.excavate_pocket`, `4x solid.revolve_headlight_assembly` `48x10` concentric rings, `solid.fit_sheet_patch`, `mesh.boolean_stitch_remodel`): on frozen `car` (`118,046v -> 119,667v`, `watertight = true`, `0` boundary/non-manifold/inverted seam faces), `outer_overhang_bulge_reduction = 90.26%` (indep `88.86%`), `circularity_rms_error = 1.298e-17` (indep `< 1.31e-15`), `mean_radius_error_reduction = 93.34%`, deepened L/R saddle valleys (`-0.00306` / `-0.00305`), mirror blister reduction `99.47%` peak / `99.81%` RMS indep (`100.0%` harness), `0.0` drift on wipers/A-pillars/license plate/roof; `verify_recipe_with_ocp_runtime` exports valid `CadQuery`/`OCP` + `Manifold3D` `.step` ([car-fascia-headlights.step](output/verification/cad-harness-f2cad-20261117-checkpoint/car-fascia-headlights.step), `volume = 0.00179643`, `genus = 0`); `build_pattern_unfolding` passes `clo_garment` (`2` panda hat panels), `plushify_plushie` (`14` panda panels, `27` darts, `42` notches), and `pepakura_papercraft` (`29` car panels, `378` M / `173` V folds, `324` tabs). Verified via [test_cad_harness_v1.py](tests/test_cad_harness_v1.py) (`37/37` 5-module `unittest` in `142.974s`), [cad-harness-report.json](output/verification/cad-harness-f2cad-20261117-checkpoint/cad-harness-report.json) (`all_passed: true`), and `2` inspected proof PNGs (`output/verification/cad-harness-f2cad-review-20261117-a/`); interactive `genie3d-app` CAD UI & gizmos explicitly deferred to **Stage F2-CAD-UI**; `58/58` unapproved `delivered.glb == original.glb`, `product_approved = false`, desktop processes untouched.

- 17 November 2026 (Stage F1–F2): Completed [Stage F1 Photogrammetry & Segmentation Deep Audit](docs/antigravity/geometry-autocorrect/12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md) ([audit JSON](output/verification/fusion-semantic-f1f2-20261117-checkpoint/fusion-and-segmentation-audit.json), `9` findings, `18` P0–P2 Stage F3 remediation items) and implemented Stage F2 [semantic_parts_v3.py](genie3d_api/surfaces/semantic_parts_v3.py) (`SCHEMA = 'genie.semantic-part-graph-v3'`, `HOST_RAM_RESERVE_BYTES = 0`, deterministic, `check_cancel`, non-mutating; [Stage F1–F2 report](docs/agent/SURFACE_V3_STAGE_F1F2.md), [profile](docs/agent/SURFACE_V3_STAGE_F1F2_PROFILE.json)). Combines calibrated 2D+3D segmentation (`build_semantic_part_graph`, `from_photogrammetry_evidence`, `apply_semantic_redraw`) with unified `6`-function specs (`geometry_autocorrect`, `photogrammetry_fusion`, `material_painting`, `model_segmentation`, `cad_capabilities`, `rigging`) across `100%` of parts: on frozen `car` (`18` parts, `3.62s`), removes through-glass `rearview_mirror_blister` (`-98.80%` peak / `-98.83%` RMS, `0.0` wiper/A-pillar drift, `epipolar_weight = 0.0` on `windshield` & blister) and separates/sizes all `4` circular headlights (`-84.33%` mean radius error, left/right saddle valleys deepened `0.0165`/`0.0282`); on frozen `panda` (`12` parts, `3.94s`), segments organic features with `4` bilateral symmetry pairs, `12` rigging joints, and `0.0` protected contour displacement. Verified via [test_semantic_parts_v3.py](tests/test_semantic_parts_v3.py) (`28/28` 4-module `unittest` in `78.247s`), [semantic-parts-report.json](output/verification/fusion-semantic-f1f2-20261117-checkpoint/semantic-parts-report.json) (`all_passed: true`), and `2` inspected proof PNGs (`output/verification/fusion-semantic-f1f2-review-20261117-a/`); `23/23` Stage5k & `33/33` Stage5k-R `delivered.glb == original.glb`, `product_approved = false`, desktop processes untouched.

- 17 November 2026: audited left-hub media selection, drag transfer, hold layout and touch scrolling using actual components. Recorded conflicting gestures and a proposed shared-device selection model; production interaction rules are unchanged. [Audit](docs/agent/LEFT_HUB_INTERACTION_AUDIT.md).

- 16 November 2026 (Stage5k-R): Implemented and verified [Surface v3 Stage5k-R](docs/agent/SURFACE_V3_STAGE5KR.md) (`host_ram_reserve_bytes == 0`, existing Stage1–5j/5k modules untouched): froze [Stage5k-R profile](docs/agent/SURFACE_V3_STAGE5KR_PROFILE.json) and declaration checkpoint `refs/autosave/surface-v3-stage5kr-20261116_declaration` (`c028bfdb`); added [reference_confidence_v3.py](genie3d_api/surfaces/reference_confidence_v3.py) (`genie.reference-confidence-v3`, single-view + `EvidenceBundle` photogrammetry bridge) and [guided_redraw_v3.py](genie3d_api/surfaces/guided_redraw_v3.py). Candidate (a) `sliver_safe_baseline` resolves Stage5k's `panda-body` sliver-triangle failure (`47.716° -> 4.2630°`, core cotangent `+36.77% -> -1.09%`), passes all 5 coherence & dihedral tolerances on both `panda-body` and `car-hood` in Float64+Float32, and passes `8/8` `SliverSafeEditSession` bounded edits (`16/16` stale/tamper negatives rejected). Candidate (b) `reference_artist_redraw` (quality-weighted guided bilateral normal filtering + Sobolev/Nehab normal integration with contour detail boost + sliver conditioning + exact `path_clearance_v3`) reaches `7x–20x` fairing amplitude (`1.7278e-03` panda / `1.2168e-03` car), clamps max dihedral (`3.3900°` / `0.6869°`), improves `car-hood` quad (`-39.91%`) and cotangent (`-12.07%`), passes all structural/path/ROI/shell/lock/silhouette checks, and visibly straightens Zebra reflection bands (`max pixel diff 226` panda / `184` car). Verification: `75/75` checks in [surface_v3_stage5kr_verify.py](scripts/diagnostics/surface_v3_stage5kr_verify.py), `0` discrepancies across `673` independent recomputed fields (`max_numeric_abs_diff = 5.42e-20`), `4` inspected review PNGs, and `33/33` `delivered.glb == original.glb` (`review_required_no_independent_3d_truth`, `product_approved = false`).

- 16 November 2026: unified omnibox tool selection with plain placeholders and a selectable **Advanced photogrammetry** tool. Multiple images/folders added without a tool now ask for an explicit Batch/photo route in the shared glass Tools popup; files remain staged until chosen. File/folder actions and cutter editor recovery live in the + menu. [Task](docs/agent/tasks/2026-11-16-omnibox-tool-selection.md).

- 16 November 2026: fixed the brief rectangular border when clearing an omnibox tool by limiting button transitions to hover effects. Preserved visible keyboard focus; actual-component frame sampling and frontend build pass. [Task](docs/agent/tasks/2026-11-16-tools-dismiss-flash.md).

- 16 November 2026 final icon revision: restored the reference carton's six eggs, detailed lid and tray after user rejected the simplified version. Increased stroke weight while retaining the shared foreground color. [Task](docs/agent/tasks/2026-11-16-omnibox-batch-icon.md).

- 16 November 2026 follow-up: simplified the omnibox egg-carton icon and matched neighboring icons' shared viewBox, stroke weight, dimensions and inherited color. Actual-component side-by-side render and frontend build pass. [Task](docs/agent/tasks/2026-11-16-omnibox-batch-icon.md).

- 16 November 2026: replaced the omnibox Batch processing boxes icon with the supplied open egg-carton design, recreated as an SVG with approximately 10% thicker outlines. Menu and selected pill share the new icon; frontend build and isolated rendered preview pass. [Task](docs/agent/tasks/2026-11-16-omnibox-batch-icon.md).

- 13 November 2026 (Semantic Material Topology Rebuild): Upgraded the experimental **Semantic Materials** and **Rebuild materials** pipeline ([task](docs/agent/tasks/2026-11-13-semantic-material-topology-rebuild.md), [pipeline doc](docs/agent/MATERIAL_PIPELINE.md)) with [topology_rebuilder.py](genie3d_api/materials/topology_rebuilder.py): semantic material classification across `9` classes (`fur`, `metal`, `painted_metal`, `plastic`, `glass`, `rubber`, `wood`, `fabric`, `skin`), illumination-clean reference color extraction, fleck-free procedural PBR synthesis + `BLEND` alpha GLB output (`opacity < 0.99`), topological region propagation, and 3D material topology rebuilding (crease-aligned boundaries, volume-preserving Taubin smoothing, 3D normal-aligned micro-relief) across [reconstruction.py](genie3d_api/materials/reconstruction.py), [material_seg3d_provider.py](genie3d_api/materials/material_seg3d_provider.py), [routes.py](genie3d_api/materials/routes.py), [jobs.py](genie3d_api/materials/jobs.py), and [reconstruction_provider.py](genie3d_api/materials/reconstruction_provider.py), plus semantic presets, `Rebuild 3D topology`, `Clean reference color`, `Surface relief`, and translucent textured viewport/export support in [materialClient.ts](genie3d-app/src/features/materials/materialClient.ts), [MaterialEditor.tsx](genie3d-app/src/features/materials/MaterialEditor.tsx), [Viewport3D.tsx](genie3d-app/src/components/Viewport3D.tsx), and [SettingsTipPopup.tsx](genie3d-app/src/components/SettingsTipPopup.tsx). Verified with `68/68` Python unit tests, `7/7` Node tests, `tsc -b && vite build`, and Playwright `material_editor_verify.mjs` (`passed`); live desktop GPU inference on a new photo remains untested in this session.
- 13 November 2026 (Stage5k): Executed [Surface v3 Stage5k](docs/agent/SURFACE_V3_STAGE5K.md) independent real-object quality qualification on the unchanged Stage5j baseline (`host_ram_reserve_bytes == 0`): froze [reference provenance](docs/antigravity/geometry-autocorrect/10_STAGE5K_REFERENCE_PROVENANCE.md) & [Stage5k profile](docs/agent/SURFACE_V3_STAGE5K_PROFILE.json); classified `car-hood` as `review_required_no_independent_3d_truth` and `panda-body` as `fail` (localized cotangent Laplacian `+36.77%` and `max 47.716°` dihedral delta on `20/25,623` skinny sliver-triangle edges, while locks/ROIs/shells/silhouettes/`8/8` edits and all controls pass); overall `fail`; `0` independent recomputation discrepancies (`max_numeric_abs_diff = 5.42e-20`); `4` inspected review figures; `23/23` `delivered.glb == original.glb`; parallel [Stage5l client/editor gap analysis](docs/antigravity/geometry-autocorrect/11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md) and clean RAM/lifecycle audit recorded. No app/model launch or unapproved delivery activation (`product_approved = false`).

- 13 November 2026: added the [Antigravity Geometry Autocorrect handoff](docs/antigravity/geometry-autocorrect/README.md), with a root starting file, architecture/source map, stage history, evidence runbook, detailed Stage5k–Stage6 plans, swarm coordination, proposed ideas and continuation assignment. Documentation only; no runtime or quality-approval change.

- Surface v3 Stage5j: Stage5j resolves all three prior swept-clearance abstentions without changing candidates or gates: 12/12 retained edited proposals now pass structure, protection and export. Both preregistered fresh shape/pose/noise cases qualify all 6 edits and 2 exact identity controls; saved handles reopen exactly in fresh Sessions. 251 tests pass across 247+4 runs. Independent checks pass for 60 precision paths, 72 fresh native fields, 20 new final native audits and 12 new coarse-cage comparisons; retained 32 audits/24 comparisons are explicit reuse. The original 6/8 control registration result and first serialization failure are preserved; amended 10 controls and 8 tamper negatives pass. Real quality, general client/editor behavior and product approval remain false. Next: Stage5k independent real-object quality, Stage5l client/editor, then Stage6 integration. No app/model restart, inference or host-RAM admission. [Report](docs/agent/SURFACE_V3_STAGE5J.md).

- Surface v3 Stage5i: Bounded native cage/detail transport implemented and measured: 9/12 edited proposals pass complete structural/protection/export gates; 6/6 analytic edits qualify. Four identity controls are exact; all four persisted handles reopen in fresh Sessions. 233 tests, 32 new full-mesh native audits, 24 numeric evaluator comparisons and 11 specific measured negatives pass. Original real assets retained; real quality/unrestricted editing/editor/product approval remain false. Conservative swept-clearance abstentions are retained; next investigate/certify those paths without weakening gates, then fresh/real/editor qualification and Stage6. No app/model restart or arbitrary host-RAM admission. [Report](docs/agent/SURFACE_V3_STAGE5I.md).

- 2026-11-12 — Surface v3 Stage5h: rest-fixed native-base/source-detail schema; panda99.87%structure/protection/export proof, car/analytic results in [report](docs/agent/SURFACE_V3_STAGE5H.md).221tests/16new native audits/16numeric cage comparisons/8specific negatives;36native fields/72source fits independently verified. v1zero-global-field failure preserved/fixed in profilev2. Real-quality/editing/product approval open; no app/model/RAMadmission.

## 2026-11-12

- Added Surface v3 Stage5g prior-regularized cages and native-replayed canonical/Float32 segment feasibility. Source-affine-prior fitting stabilizes weak controls; both retained analytic source-mapped meshes qualify(99.84/99.47%coverage,78.51/75.19%core recovery), car100%coverage passes structure. Version2 source-segment feasibility checks canonical and actual exported Float32 limits; first-run rounding failure/source snapshots retained. Panda74.06%coverage fails95%, below prior79.41%partial result; all cohorts/failures retained.211tests,12new+8reused native audits,12numeric evaluator comparisons and6specific negatives pass;33native fields/all4final hashes and90source choices independently verified. Real quality/unrestricted editing/product approval remain open. Next5h source-bound surface-plus-detail representation, then fresh/real/editor qualification and Stage6. No app activation or host-RAM cutoff.

- Added Surface v3 Stage5f separate source-affine null-column authoring/native receipts and source-self-fit support refinement. Source-guided exact-zero-column repair/native authoring replay and source-only adaptive supports delivered.201tests pass. Car100%coverage remains structurally valid; analyticA99.84%coverage qualifies source-mapped mesh(78.42%core recovery). Panda79.41%coverage fails95%; analyticB99.47%coverage fails unchanged seam limit.36native fields/all4hashes independently verified,8new+8reused native audits/8numeric evaluator comparisons/6specific negatives pass. Weak nonzero columns retain extreme extrapolated cage controls; unrestricted editable cages, real quality and product approval remain false. Next5g source-prior stabilization/fit capacity/seam repair, then fresh/real/editor qualification and Stage6. No app activation or host-RAM cutoff.

- Added Surface v3 Stage5e connected source atlas with global permissions, subordinate local masks, normalized native fields and strict source retention/persistence. Car hood9/9fields/100%coverage passes structure; panda74.06% and analytic94.75%/94.10%coverages miss unchanged95%gate, all four originals retained.192tests,12native audits,4representative evaluator comparisons and3specific negatives pass;31native fields/all4atlas hashes verified independently. Frozen-system diagnosis identifies unobserved-control collapse in analytic cages and excessive fitted movement in panda upper patches. Next Stage5f source-guided cage priors/feature-adaptive fidelity repairs, then real/editor acceptance and Stage6. No real-quality approval, app activation or RAM cutoff.

- Added Surface v3 Stage5d frozen original panda/car chart diagnostic and complete source component maps. Three local charts pass structural/protection/reference/native replay checks; broad panda body rejects two reversed projected triangles. 180 tests, 16 new native audits and six evaluator comparisons pass; independent native-position reconstruction verifies all three proposals. Every delivered GLB remains byte-identical original; real-shape quality is unapproved. Panda inward inner shells are retained. Next Stage5e connected multi-chart/global protection and real quality/browser qualification, then Stage6. No fitting/gate tuning, app activation or RAM cutoff.

- Added Surface v3 Stage5c typed mixed-region assembly, embedded evidence/parent maps, disjoint ownership, global GIG/annotation protection and aggregate native rejection/persistence. All 3 mixed arrangements qualify (mechanical core 78.20–78.74%, organic 84.02–84.93%); all 7 negatives retain source, including a valid-source induced contact with 28 intersecting candidate faces per precision. 171 tests pass; final 24 audit records include 22 passes/2 expected failures, six evaluator comparisons pass. Annotation protection review tightened the contract and reran identical inputs; old results retained. Next Stage5d original panda/car qualification, then product integration. No RAM cutoff or app activation.

- Added Surface v3 Stage5b bounded native-tangent source projection and separate strict native-replayed envelope.8/8analytic controls including2preregistered fresh held-outs qualify79.75–88.55percent core recovery; protected details/topology/source locks exact.161tests,32final native audits and16native/TypeScript comparisons pass; fresh input/target audits add16positive passes/4expected invalid-panda failures. No parameter/gate tuning after selection. Earlier fixed-parameter hashes/failures retained. Next Stage5c mixed-region/real-mesh qualification; no product activation or RAM cutoff.

- Added Surface v3 Stage5 offline source-bound OpenSubdiv fitting/persistence with exact source/GIG locks and native replay.153tests,24native audits and12native/TypeScript comparisons pass. All6regressions preserve details/topology but34.36–46.72percent core recovery misses50gate, so quality0/6 and originals retained. First solver failures retained; objective-preserving numerical scaling repaired convergence. Report/outline recommend Stage5b fidelity/fresh held-outs before product integration. No arbitrary RAM guard or production activation.

- Completed Surface v3 Stage4c within a preregistered valid-source analytic organic family: unchanged solver6/6controls/4fresh held-outs qualify with57.97–66.88percent core RMS recovery and exact protected detail/export.141tests pass;48positive native audits pass and4retained invalid-panda input audits reject as expected. No solver tuning/failed-case exclusion; previous panda limits and production defaults remain unchanged. Next isolated feature-guided representation.

- Added Surface v3 Stage4b source-only polynomial consensus and canonical/Float32 orientation constraints;131regressions pass. Original panda passes structural checks/details exact, real-body quality unapproved. Final1/4noise controls qualifies at50.394percent; other valid development control48.398percent misses50gate; both fresh held-outs reject invalid noisy source geometry.20native audits12pass/8fail. Report/outline recommend preregistered valid-source organic qualification before representation/product integration; source/GIG/default app and no-arbitrary-RAM-guard policy retained.

- Added Surface v3 Stage4 source-bound organic annotations, general candidates and full panda protection/control evaluation.125regressions pass; all protected detail/source data remain exact. Final0/4noise controls qualify: insufficient recovery and orientation rejection; original preserved. Report/updated outline retain failed evidence and recommend constraint-aware organic improvement before representation/product integration. No host-RAM guard or production activation.

- Added Surface v3 Stage3 bounded cylinder proposals and separate versioned experimental decision receipts, preserving all graph locks/source/exterior/connectivity. Frozen dense/low-noise development and held-out cases6/6qualify with78.2–78.7percent core truth-error reduction; original coarse cases2/2preserve.109checks, native/Float32/clearance audits, retained legacy comparisons and matched views support the scoped proof. Production defaults/editor/API remain unchanged; protected organic experiment is next.

## 2026-11-11

- Completed Surface v3 Stage2: versioned source-bound Geometry Intent Graph, hashed supports/evidence, explicit protection and preserve/reject decisions, strict reader and atomic graph-only persistence.19graph tests plus75existing surface/RAM checks pass; four fixture/real-source graph roundtrips preserve all originals. Stage3 bounded local-correction proof is recommended next.

- Removed audited arbitrary host-RAM admission, wait, abort and quality cutoffs across surfaces/CADFit, model preflight, batch, materials, Fusion, workers and diagnostics. GPU/correctness/cancellation/actual-allocation handling retained; 211 focused checks and frontend build pass. Managed idle development backend refreshed with the desktop retained.
- Completed Surface v3 Stage1 preserve-only geometric recognition/source maps/protection overlays. Fresh mechanical/organic/panda/car analysis preserves every source array and real input GLB; updated results/outline recommend durable GIG as Stage2 before local correction.

- Recorded the user's standing no-arbitrary-host-RAM-guards policy in global/project instructions, a reusable skill, architecture/decision/workflow and IDE guidance; audited blocking/wait/abort/quality thresholds before the runtime repairs above. Stage1 was paused for that audit and resumed after the authorized repairs/report.

## 2026-11-09

- Added a source-grounded Surface v3 Geometry Autocorrect proposal: component reuse, intent graph interfaces, feature recognition, selective attached-cylinder proof and regression-gated migration. Design only; existing v1/v2 paths retained.

- Smoothed remaining Cookie cutter detail wiggles with bounded stroke-wide fairing, regular curve controls and supported oval fitting; real corners, endpoints, gaps and the outer outline are retained.

## 2026-11-08

- Titlebar Back/Forward now navigates available project stages by default, with guarded edit preservation. Removed seven duplicate workspace navigation buttons and added the matching cutter Project panel; editing Undo/Redo remains separate.

- Cookie cutters automatically join narrow wall gaps and fit boundary detail strokes, with amber affected areas and stroke-specific receipts. Clean cartoons trace directly with color-fill rejection, retained transparency, less raster noise and preserved corners.

- Cookie cutters now save as regular .genie3d projects with images, editable curves/impressions and settings; Save/Save As, Projects reopening and shared unsaved-change protection are connected. JSON remains an export.

- Hid the Cookie cutter toolbar scrollbar and rendered editing instructions directly in the Tip toast, removing hint portal routing.

- Aligned Cookie cutter controls in one toolbar row and moved the tutorial/status into separate floating viewport cards.

- Removed repeated Cookie cutter image/design pickers and source thumbnail after first-screen handoff; the editor opens directly into image preparation.

- Cookie cutters now support smooth cubic outlines and impression strokes, adjustable smoothing, explicit sharp points and curved-edge point insertion. Editor/SVG/print geometry share the curves; old saved designs retain straight geometry until Smooth curves is enabled.

- Added working Cookie cutter Redo beside Undo, with matching toolbar arrow icons, bounded design history and redo invalidation after new edits.

- Matched Cookie cutter Undo to the existing toolbar history icon buttons.

- Corrected Cookie cutter's two-bar workspace layout: navigation/save above a separate editing toolbar with Undo, point/detail actions, hints and status. Removed the bottom panel and rounded viewport frame.

- Moved Cookie cutter saving, exports and slicer controls into the shared Save & Export dialog, opened from its toolbar. Valid editable designs can be saved while printable geometry still needs correction.

- Aligned Cookie cutter with the other workspaces: one compact toolbar, Back on the left, shared button/panel styling and no standalone title banner.

- Fixed New project in Cookie cutter mode: it now exits the editor and clears temporary cutter intake while retaining the saved cutter draft.

- Removed the redundant Batch processing sidebar button; Batch remains available from the start composer.

- Preserved imported/analytic surface normals through mesh readback and node transforms. Added experimental dense-source QuadriFlow comparisons, source slope constraints, native rejected-attempt replay and fixed-region relief measurements.53focused checks and TypeScript pass; panda detail/collisions and car topology remain unaccepted. No v2 generation integration or user-app restart.

## 2026-11-07

- Fixed experimental Surface v2 supported-rim dimensions, preserved native target topology through field import, and added collision-safe target/limit fitting plus valence-two surface triangulation correction. Both synthetic seeds pass dimensions/noise/full-mesh audits; saved panda preserves4parts with0intersections, while car intersections and feature detail remain rejected. Added actual shaded wireframe/image diagnostics; production behavior remains unchanged.

- Repeated Surface v2 diagnostics into a fresh offline review: mechanical/organic RMS results and control geometry reproduce exactly; the height gate still fails. No engine or production behavior changed.

- Added experimental Surface v2 connected subdivision/evaluated-wireframe and loop-editing proofs, pinned OpenSubdiv/ReQuad reuse, regional geometric recovery and bounded reconstruction diagnostics. Two noise seeds pass RMS reduction; one dimension trial and both whole car/panda topology trials fail. Originals and existing generation paths remain protected; no v2 production promotion.

- Replanned Surface reconstruction after real-object failures and user wireframe clarification: regional geometric features, regularized quad/SubD surfaces, separate evaluated wireframe/cage, bounded dependency qualification and measured acceptance. Planning only; no new engine or improved model claimed.

- Ran fresh production panda/car image-to-3D Surface benchmarks, with inspectable GLBs, shaded/control-net previews, independent distances/silhouettes, timings and sampled memory. Both generations succeed; both Surface proposals fail preservation criteria and retain exact originals. Added reproducible local diagnostics; no quality gate relaxed.

- Cookie cutters now support reference-aware local AI line drawings, editable inner impression strokes, recessed combined cutters and separate fitted stamps. Added connected backing, adjustable detail width/setback/relief, compatible saved designs and detailed SVG/STL/3MF exports; qualified the supplied pug through actual inference and independent mesh checks.

- Cookie cutter now works as a selectable first-screen composer tool, with a removable pill, independent image drop/paste/picker intake and prompt generation using the selected local image model. Continue opens the prepared image in the cutter editor; normal 3D and Batch inputs remain separate.

## 2026-11-06

- Implemented experimental Surface finish for single/Fusion/batch settings, native reconstructed geometry, shaded editable controls, precision, history and calibrated exports, reusing Truck/quadfit/Instant Meshes/CADCraft. Hard/organic and editor/project flow qualified; complex-car topology remains rejected with original retained. See `docs/agent/SURFACE_FINISH.md`.

- Refined Surface finish as a generation-settings toggle with editable shaded controls and precision tools; documented source-level reuse of CADCraft, Truck, Instant Meshes and quadfit, their limitations and implementation gates. Proposal only; no new application behavior shipped.

- Documented CADFit alternatives for whole-model surface reconstruction, including analytic/freeform fitting, deterministic processing, continuity and concrete qualification criteria. Research/proposal only; application behavior unchanged.

- Added Tools → Cookie cutter: local AI subject extraction or direct silhouette tracing, editable outlines, millimetre dimensions, reinforced printable cutter preview, portable designs/SVG and STL/3MF/slicer export. Cutter work stays independent of the current reconstruction project.

## 2026-11-05

- Fusion materials now refine photographic camera alignment against the completed surface before baking, recovering more multi-photo detail while preserving geometry and existing depth/visibility checks. Added per-photo contribution diagnostics; the exact saved car's observed atlas coverage improves from16percent to29percent, with material quality still requiring review.

- Material reconstruction/revision previews now turn textures on immediately when starting from clay mode. Verified the repaired six-photo Fusion result in the viewport and packaged a separate project preserving the original geometry, textured version and saved photos.

## 2026-11-03

- Fusion materials now wait safely for memory instead of immediately skipping admission. Added persistent missing-material feedback and a material-only retry using the completed mesh's saved Fusion photos/cameras, with exact-surface validation and no geometry regeneration.

- Added Semantic Materials to Genie Fusion with shared readiness/settings behavior and texture display. Improved general-subject camera fitting, fixing the saved frontal car's alignment rejection; Fusion material preparation failures now display their reason while retaining geometry.

- Materials reference images can now be chosen from Media Library or files, or dropped from the library sidebar, Explorer and browser. Added preview/filename, image validation and camera reset; blocked browser URLs offer a saved-file fallback.

## 2026-11-02

- Semantic Materials now reconstructs editable albedo/roughness/metallic from calibrated references, generates labeled unseen-side proposals, and preserves the original geometry. Added saved-mesh rebuild/alignment, reference and surface-region corrections, property edits, comparison/history and keep-version. Local bounded model loading, scene normals/node metadata and source-frame GLB persistence verified; the real panda result restores markings, with inferred-surface quality still requiring review. See `docs/agent/MATERIAL_PIPELINE.md` and its owned reconstruction task.

## 2026-10-29

- Batch review now splits character sheets into separate subjects, supports editable/addable/excludable regions, preserves original-sheet provenance, and retries uploads without duplicate jobs. Existing tandem/guarded parallel scheduling is reused; prompt-to-sheet generation remains future work.

- Integrated trained MaterialSeg3D SAMvit weights in an isolated CUDA runtime with deterministic inference, explicit class mapping and exported semantic slots. Added live readiness controls; full SUPRA still needs Linux/camera integration and quality acceptance. Hardened bounded UV work/color preservation and dense background topology/DPR1/demand rendering. Reopened models enable embedded textures; clay exports retain original materials. Original dog color defects remain unaccepted.

- Provisioned complete SUPRA/Qwen/TRELLIS/MoGe artifacts and a separate native2D runtime. Bounded checkpoint streaming lets actual1024 Qwen inference run on the16GB RAM/8GB GPU host; physical metallic output remains unaccepted, so full PBR stays unavailable. Missing trained stages reject requests before geometry work.

- Project image preview tabs now remain usable across project switches without opening their source project, including when reopened or restored through navigation history.

- Renamed document opening actions to Preview and replaced Project Structure's side-panel icon with a Project Hub-style Options menu, also available by right-click and keyboard.

- Polished Project Structure rows to match Project Hub: SVG chevrons and icons, slate text, consistent indentation and thumbnail columns, count badges, and quieter selection styling.

- Matched Project Structure search to Project Hub using the shared search surface, typography, spacing and hover/focus states, with matching search/clear icons and placeholder.

- Document-to-omnibox dragging now uses an in-app captured pointer with the compact preview, avoiding native WebView drag cancellation. The omnibox highlights as the pointer enters and stages only on release over it.

- Kept the mesh generation progress container glow above its top edge only, removing side spill in expanded and collapsed views.

- Documented a non-interrupting live PBR investigation: active CPU work, fixed93percent status, silent UV/atlas operations and local heuristic execution modes; running job and application source preserved.

- Removed forced viewport focus from document image presses, added explicit native drag opt-in and kept image dragging separate from background panning. Pointer clicks no longer show the browser's whole-viewport outline; keyboard focus stays visible.

- Simplified model selector and Instructions/View submenus to text-only rows, with smaller settings/download controls and aligned labels, warnings and right-side actions. Kept comfortable row spacing and selection highlighting.

- Replaced full-size document drag ghosts with compact rounded thumbnails whose masks follow the image proportions, plus subtle source fading. Matched the right dock toggle to Project Hub using the shared button states and mirrored panel icon.

- Fixed expanded-document shortcut ownership in the running desktop app: Escape/Back dismissal now belongs to the mounted dock and reads its current state; focus loss clears incomplete input sequences.

- Moved document dock hide/show to a small title-bar control immediately left of Minimize/Maximize/Close; removed the separate dock-header and corner controls while retaining tabs and expanded state.

- Escape or mouse Back now exits full-workspace document mode first, restoring the previous dock width without navigating history or closing tabs. Works independently of the navigation-history flag.

- Expanded document dock now fills the entire main workspace instead of leaving a strip of the editor visible. Restore keeps the previous split width; underlying project/tab state is retained.

- Document image previews can now drag their source into the omnibox for temporary staging. Added right-click/keyboard image actions for PNG clipboard copying and Stage in Omnibox; background/touch panning and batch selection retained, with shared clipboard encoding cleanup.

- Moved navigation Back/Forward to small unboxed arrows between the title-bar Project Hub toggle and File; existing history, shortcuts and experiment flag retained.

- Centered the phone pairing dialog within the main workflow container, accounting for dock/explorer space and retaining scrolling in short windows.

- Media Library now exposes Open in Side Panel through its Options menu and identical right-click/keyboard context menu. Removed the separate item side-panel button; kept existing selection and double-click staging.

- Rounded document tabs into separate button-like rectangles. Dock now expands beyond the old 640px/45% cap, with viewport-bounded dragging and a header Expand/Restore control; narrow overlays also support resizing.

- Made omnibox popups roomier for touch, with larger icons in soft circles, clearer labels and 44px targets. Renamed Connections to Tools; retained Genie glass and bounded larger menus within the viewport.

- Added independent default-off, persisted Document Dock and Navigation History experiments in Developer Tools. Read-only image/model tabs support separate hide/close/all, closed-tab restoration, resizing and narrow overlays; guarded browser-style navigation stays separate from editing history. See docs/agent/DOCUMENT_DOCK.md for tests and native/VRAM qualification limits.

- Added an isolated reference-animation playground with 25 live controls, original-settings comparison, pause/step/scrub, responsive preview sizes, saved presets, JSON import/export and PNG snapshots. Run `node tools/reference-animation-lab/server.mjs`; production animation and build are unchanged.

## 2026-10-26

- Fixed the sharp composer border showing through Instructions/View glass: model submenus now render as sibling body portals so blur samples the main scene. Kept shared glass, choices, hover grace, viewport clamping and dismissals; native legacy renderer retained.

- Unified Add/Connections, model picker, Instructions/View and model installer popup panels on one shared glass surface class; removed opaque model-menu/submenu fills and aligned installer blur, border and shadow. Surrounding content stays sharp.

- Connected model-picker download/manager controls to a background installer with resumable supported-model downloads, component/shard verification, status/errors/retry and picker refresh. Unsupported Mage explains its missing runtime before any download. CLI uses the same installer and installed-app model storage; model loading remains separate.

- Hid the corner Batch processing shortcut by default; Developer Tools > UI toggles can show it for the session. The Connections menu entry remains available.

- Hid Placeholder 3 from Connections and enabled legacy generation architectures/candidate inspection by default for now; the Developer Tools checkbox remains available for session overrides.

- Follow-up: the green phone button now says “Phone online” and follows the existing Companion live connection status as well as local-link heartbeat; remembered pairing stays neutral.

- Clarified the desktop phone button: remembered pairing shows neutral “Phone paired” with an explanatory tooltip; green “Phone connected” requires the existing local-link heartbeat. Frontend build passes; native visual acceptance pending.

## 2026-10-23

- Planned Companion direct setup for every installation, including automatic routing/mapping, certificate lifecycle, existing pairing UI and real second-computer/cellular qualification. Planning only; automatic setup remains unimplemented. See docs/agent/tasks/2026-10-23-companion-product-setup-plan.md.

- Replaced automatic Companion relay discovery with a direct-only desktop HTTPS endpoint and addressed QR/public-key/uppercase-code pairing. Existing SAS, encrypted image/command protocol and generation adapter retained; previous relay records preserved without automatic reconnect. Local tests/builds pass; internet activation still requires a reachable computer address/trusted TLS and physical qualification. See docs/agent/tasks/2026-10-23-companion-direct.md.

- Completed default desktop peer startup using the existing RTC/STUN groundwork: locally generated QR/code/SAS, encrypted public discovery, direct photos/commands and remembered reconnect/revoke. Native engine bundled, Windows/native/PWA builds and27 checks pass. Hosted Genie HTTP prerequisite superseded; legacy modes preserved. Physical cellular/native/GPU acceptance and restrictive-NAT relay fallback remain unproven. See docs/agent/tasks/2026-10-23-companion-peer.md.

- Adapted existing Companion iOS/PWA for verified encrypted pairing, multiple photos and real desktop generation/status. Preserved WebRTC and reconstruction code; removed success/progress/P2P claims without evidence. PWA follows existing SwiftUI tabs/tokens; native gallery/QR controls and approved icons reused. GitHub builds prepared/published; public pairing endpoint and private-repo Pages plan remain blockers. Local/browser evidence and native artifact outcomes: docs/agent/tasks/2026-10-23-companion-light.md.

## 2026-10-22

- Implemented Companion/PWA 2.0 temporary uppercase pairing code beneath the QR, matching-number approval, bounded encrypted photo relay and remembered devices/revocation. Added managed Node hosting configuration; public deployment and mobile device qualification pending. Simplified the legacy footer to connection status and a secondary copy-link action, removing port/API/temporary-connection copy.

- Added picture/phone wireframe icons to plus and moved stacked-picture Multiple image generation to Connections in place of Placeholder 2. Both menus use shared glass styling and blur the scene behind them; the composer glass lives on a separate background layer.

- Audited hardware status meters: direct NVIDIA activity sampling, first-adapter coverage, stale/unknown presentation gaps and GiB labels documented. Five live driver samples also report 0%; generation-time accuracy remains untested. Application behavior unchanged.


- Unified popup panels with shared translucent glass styling and sharp surroundings. Removed the save confirmation divider, centered equal-height buttons and repaired the warning triangle.

- Fixed remaining Fusion/Batch subject-review drift with shared tools/status, grey preview backing, neutral badges and lasso reselection; fixed Project/Back overlap. Shared bounded selection reuse, prioritized manual requests and small-review disk bypass remove avoidable preparation work. Real GPU timing remains unmeasured.

- Aligned batch review with Fusion's shared toolbar/sidebar/model/toggle styles and base button typography. Removed redundant setup banners, explanatory copy, repeated counts and single-page navigation; collection naming stays in Settings Menu.

- Batch preview now reuses the image editor's compact zoom dropdown and fit modes through a shared control, replacing the separate minus/plus/Fit row.

- Restored the original circular arrow CTA for staged batch images; removed the added visible Proceed label. Explicit click/Enter intake behavior is unchanged.

- Batch images now stage until Proceed/Enter, then automatically prepare subjects before explicit Start batch. Added Fusion-style numbered thumbnails, disk-backed cutouts, per-image retry and integrity-checked reuse while preserving original sources.

- Added batch review with large image inspection, paged filmstrip/grid, prompt composer/variation cards, shared generation sidebar and queue actions. Session drafts stay outside the one-object project. The corner popup remains available; running prompt previews use atomic bounded PNG publication through the existing API.

- Removed the project explorer header from the first screen. Fresh projects show no Project button; returning home within an existing project shows only a floating toggle without reducing usable height.

- Added Project beside Back: a searchable project explorer with sources/prompts, image/model versions, saved masks, generation settings and Save & Export. Desktop sidebar reflows the editor; narrow windows use a drawer. Navigation preserves mesh/camera or mask before switching.

- Polished single/batch composer placeholders without ellipses; placed one centered “or” above the batch image/folder buttons.

- Added left-aligned wireframe icons to Connections, with a slightly heavier stacked-cubes SVG for Batch processing and its selected pill.

- Reset the former dropdown's retained border when live-updating the Batch clear action; verified a seamless pill in the running browser preview through clear/reselect.

- Unified the Batch pill by removing its internal divider and thickening the clear cross. Selected Batch now shows “One picture, one model” omnibox guidance with the existing styling and pauses ordinary prompt ideas.

- Removed the selected Batch pill's hover animation and replaced its dropdown arrow with a cross to clear selection and restore the round Connections button.

- Made Batch processing the first Connections option. Selecting it opens the existing popup and expands the plug into a selected pill that reopens it. The top-right button and popup remain available during the UX/UI transition.

- Added Batch Processing group projects: independent image/prompt models, variation counts, durable tandem/guarded parallel queue, automatic child project/GLB saves, paged collection gallery and cancellation/recovery/retry. Shared hardware reservations cover interactive generation, segmentation and prewarming; automatic parallel requires matching real qualification.

- Replaced desktop bundle icons with the approved halftone sphere artwork and explicitly branded Windows NSIS setup/uninstall icons for future app installers.

- Refined Send from phone QR icon with iOS-inspired rounded finder squares, filled centers and clearer 18px sizing.

- Added a matching electrical plug button beside the composer plus, opening three single-line placeholder connections. Both controls share styling and hover transitions.

- Shared expand control switches to inward arrows in expanded views to indicate exit.

- Added shared sidebar-styled search at the far left of expanded Media Library/Projects toolbars,with working name filtering and clear search; actions/view icons stay at right.

- Expanded Media Library, Projects and Save & Export now share temporary sidebar collapse,restoring its prior requested state on close/back. Nested expanded views and hover-preview dialog lifetime are handled centrally.

- Expanded Media Library list fills responsive columns before scrolling vertically; column count adapts to window width and file count. Sidebar remains a single column.

- Media selection toggles now share a smaller16px size in list/grid; list toggles sit centrally in the existing left gutter without adding thumbnail/text indentation; outer navigation/disclosure clips now include the complete toggles. Sidebar widened8px and expanded list inset increased12px for more breathing room.

## 2026-10-21

- Restored media selection pill above Import images and view controls. Plain media card clicks preserve selection; explicit selection gestures and keyboard activation remain available.

- Created Desktop `Genie 3D Dev` shortcut for this repository's existing `launch.ps1 -Dev` command; properties verified without launching or restarting the app.

- Recorded installer acceptance feedback: modern branded setup, dependency downloads during installation, and empty first launch unless explicit data migration. User observed pre-existing projects/media; cause unverified. Documentation only; existing data preserved.

## 2026-10-20

- Omnibox images stay temporary until Continue,preventing accidental drops cleared from intake from appearing in Media Library. Media/Projects share sort,list,grid,expand controls; added expanded Projects. Expanded windows use translucent glass panels with an unblurred surrounding backdrop.49 internal checks/build pass; visual acceptance pending.

- Enlarged media box-selection start/overlay region from narrow inner-list gutters to full hub/dialog background. Restored quick thumbnail drag→rectangle and stationary hold→sweep timing; kept mode locked after activation, real inner-list scrolling, control/scrollbar exclusions and Clear cleanup.30 internal checks/build pass; user visual acceptance pending.

- Clear now cancels media gestures, resets stale Omnibox drag-hover feedback, and hides inactive image toggles. Added drag termination/Escape/blur/pointer cleanup. Kept outside-image box and on-image hold/sweep independent of input device; no gesture-routing change in this repair.27 internal checks/build pass; user visual acceptance pending.

- Separated working blank-space rectangle selection from thumbnail hold-and-sweep after user clarification. Thumbnail350ms hold activates visited-photo sweeping without a box; early movement cancels arming. Deferred card capture preserves ordinary clicks. Internal24 checks/build pass; user visual acceptance pending.

- Rechecked active workspace independence after old Genie folders moved to desktop contingency. Verified no reverse links/runtime use; local RAR integrity and27 unique assets pass. Cloud backup presence user-confirmed; further checking stopped at user request. Nothing deleted.

- Media selection follow-up: removed empty38px selection-toolbar gap and held-thumbnail switch to invisible sweep; selection actions now use the import/view toolbar row and selection captures pointers immediately.24 internal checks/build pass; native visual acceptance remains with the user.

- Media library now draws an Explorer-style selection rectangle when dragging an unselected card as well as blank space. Hold-and-sweep and selected-group transfer remain available. Widened sidebar list rows and grid tiles by reducing horizontal padding.

## 2026-10-18

- Audited the remaining old Genie folders read-only: active Preview Alpha has no observed runtime references to them. Found27 old-Alpha mesh/project assets without identical active-output copies; retained all old folders and documented recovery-backup/deletion constraints.

- Established private Genie3D-Preview-Alpha source repository and independent main branch, preserving old local history and a legacy remote checkpoint. Renamed desktop/frontend labels; documented model/runtime storage, download requirements, optional dependency gaps and installer qualification status. Added read-only storage/path audit and provenance-checked fresh-checkout vendor preparation.

- Verified fresh full Hunyuan inference/GLB reopen, DA3 evidence, cached real Fusion2.5 replay and required model hashes before removing14.73GB of redundant original checkpoint containers. Retained all converted weights, user data, runtimes, installer evidence and old/protected folders. Bulk cache removal was blocked by automatic approval review; those caches remain. Fixed exact vendor-byte preservation and source-context portability for Windows clones.

- Media-library long press now selects/checkmarks the starting image after 350 ms, visibly confirming sweep activation before dragging.

- Repaired media-library hold-and-sweep selection and desktop-style marquee in sidebar/expanded list/grid. Added usable blank gutters, stable selection toolbar, fast-pointer/scroll hit testing and cancellation cleanup; selected groups still drag into the Omnibox.

- Matched Genie Fusion settings to the single-image right panel; moved generation controls out of the top bar. Separated mesh-resolution segments/custom octree from generation presets and hidden inference sliders. Added per-photo Hunyuan steps/guidance, source-bound persistence/cache matching, and pipeline/menu disclosures.

- Added native editor recovery page and OS fallback for WebView failure, plus confirmed close when React is unavailable. Replaced the captured Hunyuan PyTorch storage-slicing read path with owned checkpoint buffer views. Latest seven-photo Fusion run completed in the background and retained its model despite the earlier renderer failure. RAM policy unchanged.

- Added bounded recovery for native Hunyuan candidate crashes: two-thread CPU pools, one fresh single-thread retry with unchanged quality settings, retained completed candidates and local native fault logs. Repeated crashes identify the failed candidate and saved progress. RAM safeguards/paging unchanged.

- Removed six obsolete LLaDA download/compatibility/spike diagnostics to streamline the retired integration. Renewed model deletion was again blocked before execution; dedicated files remain on disk.

- Retired LLaDA Image Turbo from the model catalog and picker; saved LLaDA selections switch to FLUX.2 4B. Dedicated local files measured 67.62 GB (62.98 GiB); automatic approval review blocked disk deletion, so they remain installed.

## 2026-10-17

- Added pinned, resumable Windows AI setup and small MSI/NSIS test installers, with separate user-data storage, distinct test executable and guards against terminating running apps. Independent runtime segmentation/Hunyuan export and eight-camera DA3 tests pass; native release qualification remains active.
- Generated and saved a plausible Fusion2.5 Lancia Fulvia from eight new website photos. Corrected false save prompts on project hydration/version browsing and kept legacy generation/candidate controls in Developer Tools. The busy laptop still failed the fresh Fusion memory target; preflight now honors its declared free-RAM minimum.

- Media Library adds circular selection toggles, Windows-style marquee and an expanded selection dialog; removes brush/drag collisions. Photo metadata deduplicates originals across projects, excludes known masks/cutouts and preserves distinct same-name uploads. Title separator/spacing tightened and dirty dot removed.

- PWA 2.0 remembers phone pairing and its port across desktop restarts, reconnects on Wi-Fi return/foreground, reports authenticated connection state, and supports explicit Forget/reset.

- Checkpointed the latest recovered source, including Media Library selection/drag/scroll styling and pinned installer model metadata, for local Git and private GitHub backup.

- Centered the phone popup title and description above its QR code.

- Added one line of space above the phone popup title to separate it from the corner close control.

- Moved phone popup close cross into the top-right corner; clicking the QR code now refreshes pairing using the existing reset action.

- Simplified phone pairing popup header to one large unboxed close cross, removing its reload button.

- Removed the GENIE3D LINK eyebrow from the phone pairing popup and collapsed its heading gap.

- Removed the three emoji tips below the home omnibox; replacement tip card deferred.

- Simplified the home screen: moved photo/prompt guidance into the omnibox, removed the standalone perex, and enlarged the Genie 3D title from 42px to 48px.

- Preserved current Fusion2.5/UI/native work before restoring independent Git history and local runtime/vendor/model dependencies. Added bounded recovery, verification and private backup helpers; guarded the unfinished installer router for local startup. Source checkpoint is verified on private GitHub; runtime/data backup and real inference qualification are recorded separately.

- Audited deleted external dependencies: documented broken worktree metadata/shared junctions, missing baseline weights/runtime, surviving source/cache/project assets and a proposed restoration order. No application changes or downloads.
- Corrected restoration recommendation after inspecting G-drive preservation: missing weights/runtime and October14 Git history have backup records and present objects; GitHub latest push is October11. Verify backup integrity before recovering newer current files alongside older history.

## 2026-10-16

- Gave the phone-pairing popup a translucent frosted-glass background; confined blur to the card and reduced surrounding dimming.

- Kept Send from phone in its normal appearance until a phone connects, removing the waiting label and blue status indicator.

- Removed the waiting-state Cancel pairing button and empty footer spacing; retained Close and connected-phone Disconnect.

- Replaced the Send from phone square glyph with a basic QR-code SVG icon.

- Added quick 180ms ease-in-out roll animations to sidebar folder expansion/collapse and chevrons, respecting reduced-motion preferences.

- Made left-sidebar folders mutually exclusive: opening a folder collapses the previously open one; clicking the open folder closes it.

- Kept the bottom status bar background stationary and opaque during startup while preserving the content entrance animation.

- Updated the 3D Smooth icon to a finger touching a rounded surface, matching the user's sketch and existing outline icon style.

## 2026-10-15

- Added opt-in CADFit beside UV textures in generation options and photo settings. Runs local mesh-only CAD fitting before textures, preserves originals, and rejects topology/shape/detail regressions or photo evidence regressions. One CPU worker, ten-minute deadline and 2 GiB free-RAM reserve; real-car acceptance remains unverified.

- Enabled FBX in Save & Export with a native Rust binary FBX 7.4 writer connected to the current edited frontend mesh. Preserves baked scene placement, normals, UVs, vertex colors, base-color materials and embedded PNG textures, with unit metadata and safe file replacement. Static mesh export does not require the Python API; animation and extra PBR channels are excluded.

## 2026-10-14

- Replaced desktop composer mouse-paste browser clipboard reads with native image/text access, avoiding origin permission prompts. Centered every multi-photo action label. Added a source-grounded candidates Q&A; reconstruction behavior unchanged.

- Made the registered, automatically selected Hunyuan 2.1 source the default multi-photo result, preserving original topology instead of requiring Poisson assembly. Recorded selected source provenance and distinct preserved-result metadata. Experimental assembly remains explicit in Developer Tools with existing rejection safeguards. New photo defaults match the recovered 40-step/guidance-6/256 profile, with separate photo preferences and project overrides. Preserved previous experimental source and checksum-verified artifacts before changes; no new model inference or desktop restart.

- Exported the user's last six conversational messages verbatim with the actual GLB, audit image, reports and a portable ZIP. Preserved and selectively corrected artifacts are explicitly distinguished.

## 2026-10-13

- Fixed experimental region-growth hash overhead and suspended source-mesh retention. Exact collar pruning and bounded zipper costs retain geometry/gates; completed real cached replay remains rejected. Added a hash-verified camera-correction diagnostic preserving source shape/projection; its real run stopped at the existing RAM reserve before joining. Current model and production default remain unchanged; CADFit/material completion is not claimed.

- Added immutable cached join replay, consistent floor-based ownership lookup and compact geodesic source regions. Fixed foreground SIFT budgets being consumed by background features. Independent camera diagnostics now separate image-only pose, predicted depth and held-out agreement: a rear-pair hypothesis passes, while whole-object calibration and real Fusion acceptance remain unfinished. No production default switch, tolerance relaxation or object-specific recipe.

- Added experimental automatic photographic region ownership with SSD fields, unchanged-resolution fine surface sampling and exact original-triangle interiors joined by constrained collars. Versioned automatic validation avoids a manual-review prerequisite while preserving truthful visual-review status. Twenty core/seam/promotion tests pass, including synthetic four/twenty-view evidence; actual car acceptance remains pending and the production assembler has not switched. Labelled optional source recovery as Advanced inspection.

- Recovered an intact cached car original and added **Use this surface** to save selected candidates without inference. Shared backend promotion decisions and frontend completion checks prevent rejected/unreviewed Fusion from replacing better geometry; saved proposals remain inspectable. Live cached candidate export verified with the desktop kept open. Restricted triangle-preserving patch experiment passes synthetic checks, but real car verification remains blocked by memory reserve; no claim of completed regional Fusion.

- Added depth agreement, self-visibility and independent-view free-space rejection to seamless Fusion; restricted inferred completion to hidden regions and replaced unconditional success with actual topology/component checks. Preserved the duplicate-hull correction and tandem/preview work. Cached comparison improves depth fit but remains visually rough and fails acceptance; no claim of a finished car repair. Added focused regressions and a reproducible same-input CPU comparison diagnostic.

## 2026-10-11

- Repaired the user-facing localhost `ERR_CONNECTION_REFUSED` startup failure and verified it on this machine. Development launches now run a bounded frontend readiness preflight before creating any WebView or backend and show a native Retry/Close recovery dialog when the dev server is unavailable; bundled production builds bypass the check and use embedded assets. Runtime checks: 15 focused Rust tests pass, the dialog was reproduced on the real no-Vite failure path with no WebView/backend spawned, and a rebuilt release executable launched to a healthy IDLE backend in ~13 s with port 1420 empty throughout. Media Library duplicate audit remains open.

- Recorded the user-reported localhost `ERR_CONNECTION_REFUSED` page as an open startup/recovery bug with future acceptance checks. Documentation only; cause and fix remain unverified.

- Fixed stitching RAM exhaustion being misclassified as geometry quality and silently falling back. Synthetic five/twenty-photo interruption/reuse flow now passes with explicitly modeled headroom; real-host RAM and seam-quality acceptance remain open.

- Added root shared-agent handoff, append-only change comments, AGENTS discovery link and Gemini pointer. Recorded user priorities and evening car-result target, verified buffer evidence, incomplete simulation and unresolved memory/recovery work. Checkpointed the synthetic pipeline simulation script and failed-run evidence; no production behavior change.

- Added and twice completed a deterministic CPU disk-buffer verification runner with fresh-process 3/5/10/20-candidate comparisons, geometry hashes, memory gates, saved reports and twelve focused regressions. Measured lower retained private commit with matching geometry; full GPU/UI acceptance remains separate.

- Moved completed aligned candidate geometry to lossless disk buffers in normal Fusion and cached re-fusion. Assembly preparation now loads candidates on demand and releases parent geometry before launching the existing stitching worker. Geometry/settings preserved; focused equivalence/ownership checks pass. Final Boolean memory, full pause/resume and native multi-candidate acceptance remain open.

- Audited Fusion memory ownership, SSD artifacts and pause/resume: documented accumulated geometry in alignment/assembly, joint evidence limits, partial cache validity and recovery gaps. Defined controlled attribution and restart acceptance gates; no production changes or claim of 20-photo acceptance from this audit.

- Released cached photographic evidence/detail arrays before sequential Fusion model inference, reloading evidence for alignment. Persisted stage-boundary process memory attribution, including desktop WebView when observable. Seven focused tests pass. Investigation confirms declining available RAM across angles and large renderer private commit, but its cause and full multi-candidate acceptance remain open; emergency reserve and geometry quality are unchanged.

## 2026-10-10

- Replaced Hunyuan 2.1 transformer initialization/offload with app-owned meta initialization and bounded streaming of unchanged checkpoint weights. Blocks return to meta placeholders rather than retaining CPU weight copies. Numeric ownership regression and real five-photo DA3 → 40-step/256 Hunyuan → GLB export pass: 2.78 GiB peak sampled process-tree RSS, at least 3.43 GiB available, model workers confirmed exited. Refreshed the idle backend with the desktop kept open. No reserve or geometry-quality setting was reduced; full multi-candidate UI/512 acceptance remains unrun.

## 2026-10-09

- Investigated Fusion versus single-image RAM behaviour and added a bounded first-step diagnostic. Confirmed shared model loader/offload, extra Fusion process overhead and differing reserve enforcement; measured a cold standalone loading spike and audited checkpoint component sizes. No memory-policy/model changes shipped from this investigation; meta-initialization experiment remains inconclusive.

- Fixed restored JPEG/WebP photos disappearing between the omnibox and multi-photo review: project import now returns correct image MIME types, intake repairs missing/generic MIME metadata for recognized image extensions, and initial review exposes validation errors. Added restored-JPEG handoff and import MIME regressions.

- Removed unused viewport boundary/component allocations and made smoothing adjacency lazy, reducing editing-table memory while simply inspecting dense meshes.

- Reconstruction now releases idle API model owners before launching, generates candidates before retaining aligned meshes, and waits up to 15 seconds for a measured 1.5 GiB launch reserve. Resource failures no longer trigger quality fallback generation; emergency RAM errors include post-cleanup availability. The reserve is not a model peak estimate. Candidate previews no longer use a persistent global GLTF cache; viewport teardown disposes geometry/textures and clears editing arrays. Focused checks/build pass; native/GPU memory acceptance is pending.

- Fusion workers now stop at a 768 MiB RAM reserve, preserve cleanup under Windows paging-file errors, and release derived mesh caches between candidate runs. Windows error 1455 receives a specific memory message. Full 384 multiview memory acceptance remains unverified.

- Fixed a final-edit indentation regression in Fusion's seam print gate that prevented the isolated reconstruction engine from importing. Rechecked final-source syntax and 11 focused engine/API tests.

- Added persistent High (384) default geometry settings, lower-resolution choices in multi-photo review, original-photo preservation and consistent candidate/result lighting. Cached candidates keep their actual saved resolution.
- Added experimental direct region assembly, provenance overlays, sparse photographic detail verification and seam rejection. Real car output remains rejected; dense close-up refinement is not complete. Failed seams withhold printable export.
- CADFit now supports validated analysis resumption and Windows-safe generated paths; a bounded synthetic ring produced a closed fit. Photographic regional fitting remains unverified.

## 2026-10-08

- Planning update: added CADFit regional structure fitting, validated intermediate reuse, bounded runtime and detail-preservation gates to the adaptive assembly plan. Existing CADFit timeout remains unresolved; no runtime changes.

- Planning only: recorded coverage-driven patch assembly, close-up registration/detail, adaptive-resolution equations and ordered delivery gates in `docs/agent/ADAPTIVE_PATCH_PLAN.md`; supersedes base-preserving donor correction as the target. No application code changed.

- Implemented smooth gradient fade and interactive news ticker marquee for long project names in Project Hub list view: overflowing project names now softly fade out on the right edge via a CSS gradient mask instead of using hard ellipsis dots; on hover, the name smoothly scrolls to the left to reveal the complete name, pauses, glides back to the start, pauses, and loops as long as the user hovers, resetting gracefully on mouse leave. The row options ellipses (`⋯`) button is now hidden by default and smoothly reveals only on hover or when the options menu is open.
- Fixed cached Fusion submission failing on a missing orchestrator import and protected saved source photos from temporary-upload cleanup. Restored missing photos from a verified completed refinement after preserving the affected folder.


- Deployed saved Fusion candidate previews and preferred-base cached re-fusion with new mesh versions and optional photo rebaking. Local donor distortion/conflict limiting replaces whole-patch rejection; live five-photo API run retains one closed component. CADFit remains experimental and unavailable as a quality toggle.


- Corrected multi-image project navigation and intake: opening a multiple-image-to-mesh project and clicking Back in the 3D viewport returns to the home Omnibox with all original source files staged. Prevented Omnibox from wiping staged files on transition to multiview subject selection, guarded state synchronization so staged images are retained, enabled live Media Library intake inside MultiImageInput, and eliminated the zero-image hang at "Preparing subject selection...".
- Maintained full transparent acrylic vibrancy glass effect across the application window: preserved native Windows acrylic blur and transparent root in `globals.css`, `tauri.conf.json`, and `lib.rs`, locked WebView2 to standard sRGB via `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--force-color-profile=srgb"`, ensured vertex normals are calculated on loaded meshes in `Viewport3D.tsx`, and calibrated 3D studio lighting and neutral clay shading to prevent clipping on untextured meshes.
- Fixed overblown/overexposed 3D viewport and screen capture for untextured models: calibrated Viewport3D lighting and tone mapping exposure (reduced excessive environment and key light intensity), applied neutral studio clay shading (`#9ca3af`, roughness 0.65) to untextured meshes and "Textures OFF" toggle to reveal geometric contours, and assigned standard studio PBR material in multi-image reconstruction exports.
- Added experimental preferred-base donor correction with fixed topology, independent-view checks, triangle-altitude displacement limits and source-identity preference through reconstruction jobs. Cached van correction preserves one closed component; large-scale detail improvement remains open.
- Added an isolated mesh-only CADFit adapter, pinned source/dependencies, recorded Windows compatibility edits and RAM/deadline cancellation. Deferred licensing follow-up to `docs/licensing/README.md` at the user's request. CADFit quality acceptance remains open.


- Began the authorized Fusion symbiosis sprint: complementary 2.1 candidates, persisted aligned meshes and regional ownership maps, native-evidence-resolution regional selection, and memory-bounded 384–512-cell stitching replace whole-prior selection in the default experimental path. Added focused regional checks and a cached-candidate CPU smoke diagnostic. Learned inference resolution and broader quality acceptance remain unchanged/unverified; see the build task.

## 2026-10-07

- Recorded the user's Fusion symbiosis architecture and build-first sprint contract: complementary Hunyuan 2.1 single-image candidates, DA3/photographic alignment, high-resolution regional selection/stitching, explicit exclusion of 2mv, focused checks and user-led visual acceptance. This is a planning checkpoint, not an engine implementation or quality claim.

- Repaired Media Library intake end to end: development media downloads now use the existing same-origin API proxy, filenames are URL-encoded, failed loads no longer show false success, and selected groups work through both drag/drop and “Stage in Omnibox”. Added library drop feedback and busy-state protection, and moved the phone action below the omnibox tips with clear spacing.
- Recorded a user-requested local WIP checkpoint of accumulated Fusion, DA3 and Media Library source work; existing experimental and native acceptance limitations remain documented in their task records.
- Completed desktop-style Media Library intake: the omnibox `+` menu now opens Genie3D Link through “Send from phone”, library cards support ordinary, Ctrl/Cmd-toggle, and Shift-range selection, and a selected group can be dragged directly into the omnibox without duplicating already-persisted media.
- Added experimental evidence-driven Genie Fusion with reproducible artifacts, two shape priors, object-independent registration, bounded SDF proposals, per-view acceptance, regularized surface refinement and independent support/conflict provenance. Preserved the historical baseline and existing work through Git Guardian snapshots.
- Corrected backend reporting and unsupported options, retained source pixels for 2048 photo texture baking, validated embedded GLB textures, separated printable geometry, added versioned project reconstruction state and incremental photo intake/support viewing.
- Added varied synthetic benchmarks and real van diagnostics. Visual checks rejected a jagged refinement version; generated painting failed the system-RAM reserve and now uses an explicit neutral-fill fallback when insufficient RAM is available. RoMa/COLMAP/MoGe remains in a separate experimental environment: only two of four van cameras currently register. These changes do not claim professional-quality or release acceptance; see `docs/agent/GENIE_FUSION_PLAN.md`.

## 2026-10-02

- Repaired multi-photo car reconstruction: original RGB views now drive DA3 camera/depth estimation while reviewed cutouts supply aligned object masks, and projective signed-distance fusion replaces sparse point occupancy. The preserved four-photo car set now produces one watertight zero-handle mesh (81,317 vertices/162,630 faces) at resolution 192 instead of the prior 942-handle shredded shell; GPU allocation returns from 1,692.6 MiB peak to 16.3 MiB after model release.

## 2026-10-01

- Added Genie3D Link, an explicitly enabled same-Wi-Fi phone intake for the desktop app. Genie 3D now creates a 15-minute QR pairing session backed by a separate least-privilege Rust HTTP surface; the existing FastAPI model/project/export API remains loopback-only. The mobile-first web app captures or selects up to 20 images, normalizes them to bounded JPEGs, previews and transfers them with progress, and stages validated uploads in the existing desktop omnibox without automatically starting generation. The desktop QR dialog dismisses as soon as the first photo is successfully staged, while the active session continues receiving the rest of the batch in the background. Pairing uses a 256-bit random bearer secret held in the QR URL fragment, bounded pending storage, content-signature and dimension checks, restrictive browser headers, explicit disconnect, and automatic expiry.

## 2026-09-30

- Replaced Hunyuan3D-2mv and its canonical front/back/left/right contract with a 2–20 unordered-photo DA3-BASE reconstruction path. DA3 estimates cameras and consistent depth; Genie3D masks and fuses confident geometry, extracts a watertight triangle mesh, reload-verifies the GLB, and passes it through the existing mesh/download/export path. Ordinary Hunyuan3D 2.1 single-image generation remains available.
- Removed the 2mv manifest/runtime/UI assumptions and deleted the precisely verified app-owned `models/weights/hunyuan3d-2mv` directory (15 files, 9,856,797,318 bytes) while preserving the shared single-image weights at `C:\Genie3D hunyuan v2.1\Hunyuan3D-weights`.
- Added reproducible model and mesh diagnostics. A two-view 504 px RTX 4060 Laptop run at voxel resolution 128 produced a watertight 28,273-vertex/58,354-face GLB in 6.39 seconds at 1,113.7 MiB peak allocated VRAM and 1,754.0 MiB peak process RAM; only 12.1 MiB remained allocated after releasing the model, and the existing exporter converted it to a 2.78 MiB watertight STL. This does not claim car-photo, native UI, or 20-photo validation.

## 2026-09-29

- Stabilized low-memory 2D regeneration: model teardown now has one owner-release path instead of repeatedly invoking overlapping orchestrator/mesh cleanup, automatic generation transitions no longer trim the Python working set, and FLUX briefly rechecks host availability after a multi-gigabyte unload settles. A transport failure now waits for the supervised backend to become healthy and retries the same seeded reroll once, while HTTP/preflight errors remain visible without retry.
- Removed a dense-mesh viewport interaction bottleneck: the React Three Fiber scene no longer registers the full model for triangle raycasting during ordinary cursor movement/orbiting, and texture/wireframe synchronization now runs only when its inputs change instead of traversing the scene every frame. High-octree geometry remains unchanged for editing and export.
- Repaired UV texture generation on the 8 GB laptop baseline: shape weights are now released before paint loads, sub-12 GiB GPUs use sequential CPU offload with a bounded 1024 px atlas, the incompatible Python/nvdiffrast rasterizer fallback is patched at the app boundary, and requested texture jobs verify embedded UV/base-color data before succeeding. A cached-weight synthetic RTX 4060 run exported and reloaded a real self-contained textured GLB.
- Corrected Send to Slicer orientation after the initial auto-level attempt: glTF input now receives a deterministic Y-up to slicer Z-up conversion, then is centered and grounded without convex-hull facet alignment. This preserves the authored viewport pose and prevents organic models with sloped or irregular contact surfaces from being tipped by up to 10° during export.
- Fixed auto-level build plate alignment in export service and 3D viewport: restricted convex hull normal search from an overly permissive 53° (`dot > 0.6`) to near-vertical alignment (`dot >= 0.985`, ~10°), eliminating false tilts onto rump/tail bridge facets and ensuring models stand upright with lowest contact points grounded at Z=0 and centered in XY.
- Added independent `slicerUnits` configuration ('cm' default) in `useProjectStore` and `SendToSlicerPane`, enabling models sent directly to slicers (Creality Print, Bambu Studio, PrusaSlicer, OrcaSlicer) to fit naturally on standard 220×220 mm build plates without triggering oversized model alerts.
- Made the Export Settings section in Send to Slicer collapsible with smooth framer-motion folding, a live status pill badge displaying active format and units (e.g. `STL • CM`), and an interactive rotating chevron toggle, saving vertical space and keeping primary actions uncluttered.

- Integrated official vector logos and authentic brand identity color coding for 3D slicer integration (Bambu Studio, PrusaSlicer, Creality Print, and OrcaSlicer):
  - Replaced generic/makeshift slicer icons with official vector logos: Bambu Studio 4-stalk bamboo columns (`#00AE42`), PrusaSlicer sliced circle desktop icon (`#ED6B21`/`#363636`), Creality Print 7.0 green gradient delta/arrowhead (`#8AB033`/`#329740`), and OrcaSlicer official whale with teal wave (`#009789`/`#292826`).
  - Color-coded slicer selection cards with rich brand tokens (subtle ambient background gradients, responsive hover states, brand-accented borders, custom radio indicators, and glowing drop-shadows).
  - Dynamically styled the primary "Open in [Slicer]" action button and the post-export slicer launch button to adopt the active slicer's official brand gradient and colored glow.

- Updated Save & Export Hub sidebar 3D export items: removed arbitrary left-side geometric icons and replaced each format label with a crisp muted rounded rectangle containing its file extension prefixed with a period (e.g., `.OBJ`, `.GLB`, `.STL`, `.3MF`, `.FBX`, `.PLY`), preserving clear type distinction and clean layout alignment.

- Updated Save & Export Hub sidebar navigation: styled the "EXPERIMENTAL" section label above "Send to Printer" as a tight yellow rounded rectangle badge with amber outline and background, keeping it aligned above the navigation item while clearly designating its experimental status.

- Fixed 3D viewport skooching orientation to be camera-relative across all 360-degree orbit angles: previously, the offset was hardcoded along world -X, which only matched screen-left when viewing from the front; viewing the model from the back or sides caused the model to shift to the right behind the Save menu or along the depth axis. Skooch translation is now computed along the camera's local horizontal right vector (-rightVec), ensuring the model always glides to the visible left of the screen regardless of orbit perspective.

- Fixed 3D viewport floor seating so models sit flush on the ground plane rather than floating in mid-air. Previously, the floor grid had a hardcoded elevation of y = -1.05, which only matched tall/upright objects whose height was their maximum dimension (normalized to 2.0, placing bottom at ~ -1.0). Low, horizontal, or flat meshes (e.g. cars like Lightning McQueen, animals on all fours, dishes, or vehicles) had much lower heights (~0.6), placing their bottom at -0.3 and causing them to hover 0.75 units above the plane. The floor grid is now dynamically anchored to the model's actual lowest vertex (loorY = -height / 2), ensuring all models sit squarely on the plane from any angle.

- Refined Save Project menu aesthetics and viewport layout: eliminated outer backdrop blur and dimming so background content stays crisp; added smooth 3D model offset in Viewport3D (ModelSkoochGroup) to glide the model to the open left area when the hub opens and center it on close; removed horizontal divider lines above the Cancel and Save Project action buttons; and cleaned up the Estimated Size row by removing technical deterministic/heuristic disclaimer text and styling the metric in an accent pill badge.

## 2026-09-28

- Refined omnibox right-click context menu: eliminated the native Win32 icon/gutter left indentation in favor of a sleek in-app glassmorphic menu flush with item labels. Made actions content-sensitive so Cut, Copy, and Select All are disabled when the box has no content, while Paste remains active for text and clipboard images.

- Replaced the desktop composer's browser/custom menu split with native Cut, Copy, Paste and Select All. Replaced simulated exports with actual current-mesh conversion, atomic disk writes and verified receipts; folder/slicer actions use the saved path and show in-app errors. Added dependency-free geometry 3MF output and disabled unsupported FBX. Removed intake shape prewarm; single-image selection releases engines, and completed mesh jobs release shape/depth/normal model owners on all hardware tiers. Real cached BiRefNet selection returned CUDA allocation to 8.1 MiB after a 1612.8 MiB peak.

- Follow-up to actual dev-mode feedback: clipboard image identity now uses content hashes so changed filenames/timestamps cannot duplicate a paste; added a composer mouse Paste menu. Extracted the real single-image settings and hardware defaults into shared components used by 2mv, forwarding every option to the backend instead of hardcoding steps/octree. Camera assignment stays with image review. Noninteractive automatic/lasso selection force-unloads segmentation models before returning, including failure paths.

- Stopped automatic picture splitting during drop/paste/picker intake: each file remains one view and duplicate deliveries are deduplicated. Hunyuan3D-2mv now enters the shared mesh loading viewport before upload/preflight completes, attaches job progress after acceptance, and restores original review inputs with a visible error on failed or malformed submissions.

## 2026-09-26

- Corrected the staged multi-image UX from native screenshot feedback: the home omnibox now shows thumbnails only, single objects with disconnected bases/props no longer qualify as multiple embedded views, and Hunyuan3D-2mv review now uses the single-image editor's toolbar/tool-rail/fitted-viewport/settings-panel proportions. Its bottom thumbnails are numbered and the in-viewport Next/Generate action uses the standard rounded-rectangle button shape.
- Made Hunyuan3D-2mv intake a mandatory numbered subject-review sequence: each source is auto-segmented sequentially, the transparent cutout is shown over a checkerboard, users can draw a replacement subject loop, numbered filmstrip badges retain review state, and only reviewed cutout PNGs can be submitted. Multi-image segmentation skips unnecessary interactive-session pre-caching and its retained engines are purged before 2mv memory preflight.

## 2026-09-25

- Changed home-screen image intake to an explicit preview tray: dropping, pasting, or picking images no longer advances immediately; embedded panels or separated sketch poses can be expanded into up to four views; one confirmed image follows standard Hunyuan, while 2–4 confirmed images open a large-image review viewport with automatic named-view labels, a bottom filmstrip, and a floating Next/Generate action for Hunyuan3D-2mv.
- Stabilized first 2D rerolls and multi-image 3D intake: FLUX and Hunyuan now share one process-wide hardware reservation, unsafe low-memory starts fail without killing the backend, reroll errors remain visible, WebView previews are bounded, and uploaded canonical sources are normalized before Hunyuan3D-2mv execution.
- Implemented Off-Canvas Underlay Drawer Foundation: established the permanent 3-region shell (`TitleBar` static top, `WorkspaceRevealShell` middle clipping boundary, and `StatusBar` static bottom). Created `NavigationUnderlay` underneath at `z-index: 0` with calm structural placeholder foundation, and `WorkspaceSurface` foreground sheet at `z-index: 1`. Main application reflows and compresses horizontally via CSS bounds (`left: var(--drawer-reveal)`, `right: var(--workspace-right-inset)`), strictly avoiding visual `scaleX()` distortion. Added the left side panel toggle button to the far left of the bottom status bar with pixel-accurate SVG vector states matching the user-supplied icon assets, tooltips, and `Ctrl+B` keyboard shortcut.
- Unified outer shell background fill across `TitleBar`, `NavigationUnderlay`, and `StatusBar` using the shared design token `var(--bg-base)` (`#07070E`), forming one seamless outer frame while preserving subtle dividing borders.
- Replaced blanket grayscale desaturation on menus during 2D concept generation in `SegmentView.tsx` with clean inactive control styling: eliminated `grayscale(0.7)` and parent panel dimming, added `disabled` state handling to `ToolRail`, dimmed active interactive controls naturally without washing out panel backgrounds and borders.
- Added animated rounded corners to `WorkspaceSurface` (`border-top-left-radius` and `border-bottom-left-radius` smoothly transitioning from `0px` to `12px` / `var(--drawer-sheet-radius)` on reveal, with `border-top` and `border-bottom` continuous arc accents and hardware layer isolation).

## 2026-09-19

- Repaired desktop lifecycle ownership: terminal asynchronous shutdown, cancellable probes/backoff, frontend polling/request cancellation, bounded private worker shutdown and owned process-tree cleanup; removed normal launcher process sweeps and implicit rebuild delays. Added native toolbar tooltips through the existing detached popup system, Windows single-owner backend lease, lifecycle diagnostics and regression tests. Native acceptance evidence and remaining limits are recorded in the desktop lifecycle task.

## 2026-09-18

- Refactored Model Selector & Instructions Menu in `DropZone.tsx` (`ModelPicker.tsx`): consolidated the composer to eliminate the separate `3D: Auto ▾` button; established desktop-native progressive disclosure hierarchy with concise `MODEL` header and subdued `⚙` gear action ("Manage models"); simplified model rows to clean names with checkmark indicators and circular download glyphs (`↓`) for uninstalled options; transitioned hardware compatibility to an exception-only amber warning triangle (`⚠`) with contextual VRAM tooltips; and added nested `Instructions ›` submenu with 5 `View` options (`Auto (3/4)`, `Front 3/4`, `Front`, `Side Profile`, `Rear 3/4`) and visually disabled `Custom Instructions`.
- Implemented native desktop popup surfaces for `Instructions` and `View` cascading submenus: elevated submenus to owned, transparent, undecorated native Tauri desktop windows (`WebviewWindow`) with `GWLP_HWNDPARENT` assignment to eliminate main window DOM boundary clipping; implemented physical monitor work-area collision detection so submenus cascade to the right by default and flip left only at monitor boundaries; established cross-window hover bridging with grace timers to enable seamless pointer movement between windows; aligned all menu elements flush-left and removed redundant horizontal divider lines; and added route isolation (`#desktop-popup`) in `main.tsx` to render lightweight surfaces without booting the main 3D application runtime.

## 2026-09-15

- Implemented Genie3D Architecture Overhaul: state-driven Save & Export Hub matching the 5 design mockups, versioned `.genie3d` ZIP64 project persistence with atomic writes, centralized dirty-state tracking with titlebar revision indicators (`*`), segmented `[💾 Save Project | ▾]` toolbar control with quick save (`Ctrl+S`) and `✓ Saved` feedback, centralized `CloseGuard` unsaved changes protection, native Windows dialogs and explorer highlight via Tauri (`rfd`, `explorer.exe /select`), and Slicer integration supporting Bambu Studio, PrusaSlicer, Creality Print, and OrcaSlicer with 3MF handoff.
- Improved Fluid eraser targeting and stroke flow: bounded footprint acquisition catches small remnants, presses in empty viewport space arm drag-in strokes, and rapid clicks are queued against the newly committed mesh with separate undo steps. Preserved engine toggles and added subpixel-targeting and browser interaction regressions. Added a separate, unimplemented Smooth brush repair plan focused on predictable polishing and reduced shape shrinkage.

- Polished desktop UI interaction feel: disabled browser-like text selection app-wide (`user-select: none`) while keeping text inputs and textareas selectable with a refined electric blue highlight; suppressed native browser context menus ("Save image as...", "Copy image") across viewports, canvases, images, and controls while preserving them in textareas; prevented browser image ghost-dragging; and added right-click dragging for smooth 2D viewport panning in `SegmentView`.
- Added a preview-only UX mockup for a segmented Save Project control and expanded professional save/export panel covering resumable project contents, additional 3D formats, branded slicer choices with default memory, experimental printer handoff, estimated file size, and collision-safe duplicate naming. No application behavior was implemented.
- Replaced ordinary PowerShell Python/watchdog orchestration with a Tauri/Tokio backend supervisor: async health and log handling, bounded crash restart, Windows kill-on-close process-tree cleanup, safe handling of unowned port listeners, `GENIE_EXTERNAL_BACKEND`/`GENIE_PYTHON` development controls, and native startup status in React. Launch scripts no longer sweep unrelated processes during normal startup; HTTP/SSE and mesh IPC remain compatible.
- Fixed supervised Windows mesh generation failing with `[Errno 22] Invalid argument`: managed Python now emits UTF-8 and Tokio drains stdout/stderr as bounded raw bytes with lossy decoding, preventing a legacy-encoded progress character from closing the pipe and aborting Hunyuan model construction.
- Established a reviewed local Git baseline on `main` for source, tests, manifests, lockfiles, small application assets, and durable documentation. Added root ignore/attribute policy, excluded runtime/private/generated/vendor state, replaced a plaintext API credential with environment lookup, and added a safe local configuration template. No remote was configured.
- Polished Fluid eraser cursor: persistent viewport ring including empty space, matched screen-size diameter, normal UI cursors, and capture-phase tracking during strokes. Preserved surface projection and all engine toggles. Frontend build, 11 eraser tests and browser empty-space/UI checks passed.

## 2026-09-14

- Implemented Model Orchestration subsystem (`genie3d_api/orchestrator/`), establishing sequential GPU occupation, YAML/JSON manifest registry, and real-time VRAM/RAM pre-flight checking (`check_memory_availability()`) targeting the baseline RTX 4060 Laptop (8GB VRAM + 16GB RAM).
- Added Model Picker UI in `DropZone.tsx` (`ModelPicker.tsx`) positioned immediately to the left of the main CTA button inside the omnibox, featuring dynamic status badges (Comfortable, Tight, Offloaded, Unsupported), glassmorphic styling, and model parameter handoff.
- Added model manifests for base lineup: Sana 0.6B (Lightweight), Sana 1.6B (Balanced), FLUX.2 [klein] 4B (Quality), and Z-Image-Turbo (Experimental) with TypeScript definitions.
- Added model downloader and verification CLI (`scripts/download_models.py`, `scripts/download_models.ps1`) with HuggingFace Hub support and local integrity verification.
- Added graceful OOM degradation in `ModelOrchestrator` to catch CUDA allocations and automatically fall back along the model chain, releasing tensors and cache explicitly.
- Fixed prompt Reroll model tracking in `SegmentView.tsx` and `App.tsx`: active and last-used model ID is now persisted and explicitly passed to `POST /text2image` during re-roll operations.
- Fixed post-generation Hunyuan3D GPU retention: added `unload_pipeline()` in `gen_runner.py` with automatic eviction on low-memory profiles (<= 8.5GB VRAM) and wired `POST /pipeline/unload` on Start New and Back flows to immediately restore full VRAM for text-to-image concept generation.
- Deprecated and removed Z-Image-Turbo (`stabilityai/sd-turbo`) from the manifest catalog, model downloader, UI picker, and storage after evaluation proved it produced unacceptable, distorted generations unsuitable for 3D reference reconstruction.
- Integrated FLUX.2 klein 9B (Q4 Quantized) as the Maximum Quality / Experimental tier: added manifest (`models/manifests/flux2-klein-9b.yaml`), downloader support for `unsloth/FLUX.2-klein-9B-GGUF` (5.63GB Q4_K_M) and `OzzyGT/flux2_klein_9B_bnb_4bit_text_encoder` (5.96GB NF4 4-bit Qwen3), preflight GGUF weight detection, `ModelPicker.tsx` integration, and single-occupant GPU lifecycle execution in `ModelOrchestrator` reaching only ~6.8GB peak VRAM on RTX 4060 Laptop (8GB VRAM).
- Removed Magic Wand tool from `SegmentView.tsx`: cleaned up BFS flood-fill logic, tolerance state/controls, and toolbar button to streamline the manual segmentation workflow to semantic tools (Circle to Select Lasso, Smart Brush, Add Brush, and Erase Brush).

## 2026-09-13

- Implemented opt-in Method A Fluid eraser beta: projected surface brush, screen-space size, optional bounded hold-to-deepen, worker Boolean batches, cancellation rollback and UV/material-aware history. Kept Legacy A/B/C; fixed swept-hull API use, geometry ownership, and display toggles resetting edits. Added focused tests and synthetic browser/benchmark fixtures; dense-mesh performance remains a documented beta limitation.
- Added source-grounded fluid eraser proposal: preserve A/B/C toggles, improve stroke lifecycle/preview/history, move Method A to a worker, and separately evaluate a genuine volumetric engine. No application changes or runtime benchmarks.
- Extended optimizer proposal with source/alpha preservation, independent high-detail projection, reversible operations and future project data requirements. Corrected projection notes against current DA3 depth and Marigold normal branches; no application changes.
- Added source-to-Hunyuan input audit and minimal optimizer proposal, with CPU evidence for mask mutation, alpha attenuation, and crop endpoint loss. Documented 512 canvas / 518 DINO input and duplicated framing. No application code changed.

## 2026-09-12

- Added provider-neutral agent instructions, topic documentation, architecture audit, decisions, goals, and a per-task recovery workflow.
- Added an offline context packet tool and source fingerprint/route inventory checks.
- Replaced the obsolete root orientation and labeled historical handoff material; retained original root README in the documentation archive.
- Application runtime code and provider integrations were not changed. Earlier historical milestones remain in `_CODEX_HANDOFF/09_CHANGELOG_AND_ROADMAP.md`.

## 2026-09-20 — Generation/editor upgrade, first checkpoint (ongoing)
- Stabilized 2D ingestion File identity; restored saved concept masks and registered uploaded concepts.
- Extracted shared history thumbnails and replaced collision-prone timestamp IDs with UUIDs.
- Added shared horizontal tool settings and globally routed native/portal tooltips.
- Added immediate reference-generation viewport with responsive square-wave loading animation.
- Production frontend build and two targeted regression tests passed; native/GPU verification and remaining architecture phases pending.
- Model catalog/CLI now share YAML metadata; installation checks reject config-only/partial-shard models and preflight no longer unloads pipelines.
- Removed SANA runtime and app-owned weights, plus silent model/synthetic-art fallback. Downloaded official Hunyuan3D-2mv and LLaDA snapshots; adapter integration remains ongoing. VGGT needs access approval; Mage official repository unavailable.
- Added plus popup, automatic multi-file review stage, explicit canonical view assignments, strict reconstruction routing, and local Hunyuan3D-2mv execution path. Real low-resolution GPU smoke produced a GLB; higher-resolution verification in progress.
- Reset requests cancellation without releasing live GPU ownership; added per-job cancellation action and regression coverage for stale lock release.

## 2026-09-20 — Generation architecture persistence checkpoint
- Project v2 preserves mesh history, concept IDs/masks and selected artifacts; v1 loading remains supported.
- Failed/incompatible backend saves no longer report success; concurrent edits remain dirty.
- Hunyuan 2mv 20-step/octree192 GPU verification exported 103,984 vertices / 207,964 faces at 2,639.42 MiB peak allocated VRAM and released the pipeline.
- Full architecture goal remains active; adapter and native UI acceptance work is incomplete.

## 2026-09-20 — Mesh history UI checkpoint
- Connected shared mesh thumbnails with one static render per result.
- Preserve per-version sculpt snapshots when selecting history or returning to the image editor; save snapshots and previews in the project container.
- Snapshot the image mask before Back/Forward navigation. Interactive desktop acceptance remains pending.

## 2026-09-20 — Mesh regeneration checkpoint
- Added segmented Regenerate with concept-history source picker and saved-cutout reuse.
- Keep existing viewport/results during rerolls and errors; store submitted source/settings with results.
- Ignore stale mesh-job callbacks and replace global busy-reset retry with owned-job cancellation.

## 2026-09-21 — Project reopening checkpoint
- Added File > Open Project / Ctrl+O with unsaved-change protection and complete artifact hydration.
- Stream project archive assets and restore masks, previews, mesh versions and active sculpt snapshot; reject failed imports without replacing the current document.

## 2026-09-21 — Selection race repair
- Cancel stale tiered requests and correlate worker replies; prevent delayed image decoding from replacing newer masks.
- Guard smart-brush responses/fallbacks against source changes; painting cancels background ingestion.

## 2026-09-21 — Camera instruction compilation
- Fixed top-down becoming frontal and explicit views receiving conflicting three-quarter guidance.
- Validate view modes, honor explicit 45-degree three-quarter selection, and retain compiled prompt/inference metadata with references.

## 2026-09-21 — Runtime availability and preflight
- Separate runtime-adapter availability from downloaded weights in the catalog.
- Select explicit manifest adapters, enforce installation/memory checks before loading, and retain underlying failure messages.

## 2026-09-21 — Generation job construction repair
- Fixed canonical_paths constructor mismatch missed by isolated pipeline tests.
- Remove synthetic prompt-failure placeholder and prepare references before loading shape weights.

## 2026-09-21 — Per-mesh camera restoration
- Preserve camera position, orbit target and zoom on mesh navigation and project persistence; reject invalid numeric state.


## 2026-09-29

- Refined Save Project menu aesthetics and viewport layout: eliminated outer backdrop blur and dimming so background content stays crisp; added smooth 3D model offset in Viewport3D (ModelSkoochGroup) to glide the model to the open left area when the hub opens and center it on close; removed horizontal divider lines above the Cancel and Save Project action buttons; and cleaned up the Estimated Size row by removing technical deterministic/heuristic disclaimer text and styling the metric in an accent pill badge.

## 2026-09-28 — Real project library and controlled RAM cleanup
- Removed seeded/name-only project placeholders; discover and reopen actual saved project containers.
- Added per-project three-dot Rename/Delete actions with collision protection, preserved assets, and recoverable `.trash` deletion.
- New projects start as Untitled project; image/prompt titles remain readable and ordinary saves retain the actual file identity.
- RAM meter opens a guarded cleanup action for idle Genie models and the backend's own Windows working set, with measured feedback.


## 2026-09-29

- Refined Save Project menu aesthetics and viewport layout: eliminated outer backdrop blur and dimming so background content stays crisp; added smooth 3D model offset in Viewport3D (ModelSkoochGroup) to glide the model to the open left area when the hub opens and center it on close; removed horizontal divider lines above the Cancel and Save Project action buttons; and cleaned up the Estimated Size row by removing technical deterministic/heuristic disclaimer text and styling the metric in an accent pill badge.

## 2026-09-28 — Slicer discovery and preference repair
- Detect versioned Creality Print installations from Windows registration and bounded installation directories.
- Add native Browse and Rescan, validated custom executable paths, and persisted preferred slicer choice.
- Show actual export format/path and accurate Not detected state; restrict export-success handoff to available slicers and compatible formats.


## 2026-09-29

- Refined Save Project menu aesthetics and viewport layout: eliminated outer backdrop blur and dimming so background content stays crisp; added smooth 3D model offset in Viewport3D (ModelSkoochGroup) to glide the model to the open left area when the hub opens and center it on close; removed horizontal divider lines above the Cancel and Save Project action buttons; and cleaned up the Estimated Size row by removing technical deterministic/heuristic disclaimer text and styling the metric in an accent pill badge.

## 2026-09-28 — Full-color folder subjects
- Project icon view now displays the saved subject in original color with selection-mask transparency, cropped to its bounds and fitted inside the folder.
- Older image-only projects use stored previews; thumbnail generation is bounded, cached and requires no AI models.


## 2026-10-01 — Reject invalid multi-photo reconstruction results
- Reject highly perforated voxel artifacts and severely fragmented geometry previously accepted merely because a component was watertight.
- Record DA3 provenance for multi-photo jobs and remove the unconditional Hunyuan viewport label.
- This is a failure-detection safeguard; the car reconstruction quality issue remains under investigation.

- Reconstruction-error follow-up: surface the intentional geometry rejection reason and reuse prepared subject selections instead of rerunning segmentation after a failed mesh job.

- 2026-10-08 audit only: recorded candidate/main rendering mismatch, hidden hardware-selected Fusion resolution, and topology-preserving multi-angle donor limitations in docs/agent/tasks/2026-10-08-fusion-resolution-audit.md. No application changes.

## 2026-10-11 — Post-Mistral continuation planning
- Preserved interrupted work and documented source/test discrepancies, bounded delivery order and context-cutoff recovery in docs/agent/tasks/2026-10-11-post-mistral-plan.md. No application changes.

## 2026-10-12 — Sidebar submenus
- Media Library and Recently deleted now expand independently in place, with left disclosure chevrons, indented child rows and a shared scrollbar. Projects remain below; media selection, import, drag and trash restore controls are retained.

## 2026-10-12 — DeepSeek delegation brief
- Added actionable memory/recovery implementation handoff and corrected role assignment; no application changes.

## 2026-10-12 — Geometry worker committed-memory reduction
- Cap isolated region-assembly BLAS pools at two threads: cached-car peak private commit 1502 to 348 MiB with byte-identical GLB/report. Preserved resolution and memory guards; model workers unchanged. Added cached-input/thread controls to the comparison diagnostic. Car seams and full inference acceptance remain open.

## 2026-10-12 — Experimental local assembly transitions
- Added constrained local seam proposal and cached photo-evaluated comparison diagnostic. Source interiors remain pinned; no default enablement or verified car-quality improvement. Real trial awaiting sufficient host RAM.

- Local-transition real-car evaluation completed: conditioned solver converges, photo gates pass but visible seams remain unacceptable. Proposal retained experimentally and not deployed; solver failure now preserves original geometry.

## 2026-10-12 — Reconstruction routing and pressure repair
- Fixed stale backend selection and duplicate multipart model_id on first photo reconstruction. Multi-photo loading uses a static preview. Active workers tolerate transient physical pressure; Windows job ownership closes descendant cleanup gaps. Fresh-launch and geometry allocation reserves remain. Full generation memory acceptance pending.
# 2026-10-16 — Fusion 2.5 experimental surface transfer

- Added separate opt-in multi-photo geometry transfer with uncertain DA3 viewing directions, complementary hypotheses, local donor projection, smooth displacement weights and geometric/photo regression checks. Preserved existing generation and experimental engines.
- Added immutable real-car replay, contribution visualization, geometry/export hashes, explicit no-fusion reasons and CADFit change attribution. Existing candidate geometry is preserved; visible quality/native acceptance remains open.
- Allowed the new Fusion 2.5 entry point through the real isolated-worker boundary, with an actual subprocess regression. Fresh native four-photo generation, three-donor blending, project save/reopen and GLB export passed; different-object visual acceptance remains open.


- Release work in progress: normal Hunyuan3D2.1/Fusion2.5 modes with developer-only legacy controls, corrected multi-photo restore/version-browsing save prompts, and reproducible public Lancia qualification helpers. New-object inference and independent installer qualification remain pending.

- 2026-10-18 follow-up: user manually removed all four LLaDA directories; read-only absence checks pass, both FLUX directories preserved. Previously measured67.62GB installation removed.

## 2026-10-22 — Desktop icon
- Updated native app, installer/uninstaller and Windows/macOS desktop icon assets from the user's final halftone-sphere SVG. Refreshed Desktop Dev shortcut icon reference; separate Link companion branding retained. See docs/agent/tasks/2026-10-22-desktop-icon.md for build/validation evidence.

## 2026-10-22 — Companion / PWA 2.0 icon reference
- Preserved the approved square halftone sphere master and prepared iOS, PWA and Android icon exports with platform padding, configuration snippets, hashes and regeneration instructions in docs/design/companion-v2-icons/README.md. Future integration only; existing app branding unchanged.19 PNG checks/source hash/mask preview pass; native/device acceptance unrun.

## 2026-10-22 — Meaningful save warnings
- Removed import-only, initial automatic-mask, failed-generation and unchanged-navigation save warnings. Actual mask/geometry edits and effective undo/redo remain protected; Save & Close retains newer/failed edits. Continue awaits original-photo retention without changing temporary omnibox staging or explicit Media Library Import. Multi-photo selections now save/reopen in optional v2 review assets with capability gating and distinct duplicate-filename paths.

- 2026-10-23 CADFit audit: confirmed saved input rejected before fitting (four nonmanifold edges); verified runtime and ten focused checks, documented completion-reporting/install-readiness gaps and unqualified full-car fitting. Audit only; source and meshes unchanged. See docs/agent/tasks/2026-10-23-cadfit-audit.md.


### 2026-10-25 — Companion PWA connection recovery
- Fix approved peer pairings being rejected by PWA heartbeat/upload/generation wrappers, leaving the browser paired but offline. Preserve saved devices, reject unsupported old service records, and add regression coverage for offline/reconnect behavior.


### 2026-10-25 — Companion photo transfer controls
- PWA adds per-file pause/resume and stop with circular progress, plus Cancel all. Active cancellation stops retry work and releases matching desktop buffers where acknowledged; completed receipts stay intact. Stable queue rows preserve touch targets during progress; long idle resume restarts uncommitted bytes safely.

## 2026-10-25 — Companion authoritative workspace
PWA, SwiftUI and Compose Home now consume a revisioned desktop workspace contract, distinguish receipt from staging, and reuse desktop proposal/mask/generation/batch/result handlers. Added guarded operations, direct-only workspace/current-client data paths, real job states, bounded previews, verified GLB phone downloads, native transfer controls and current-project views. Existing uncommitted work archived first; no new network services or pipeline replacement. Device/cellular/real-generation acceptance and installable Apple signing remain pending; see docs/agent/tasks/2026-10-25-companion-authoritative-workspace.md.

- 2026-10-26: Made Companion native test downloads public and checksum-verifiable; clarified PWA workspace hierarchy and stable-root link to the current workspace preview. Unsigned IPA requires signing; native binaries unchanged.

- 2026-10-26: Replaced Companion's administrative Home list with coordinated SwiftUI/Compose/PWA Workspace, five consistent tabs, visual intake and stage-focused actions; iOS now builds with SDK26 while retaining iOS17 compatibility. Added received-photo previews, dirty-prompt launch guard and actual job Activity. Native navigation tested on current and older simulator systems; physical pairing/workflow qualification remains pending.

- Companion compact workspace: align input-stage thumbnail/composer hierarchy across iOS, Android and web; expose actual iOS bundle build in Settings. Test-build and physical-device qualification remain separate.

- 2026-10-29: Added neutral gray backing to transparent generation-history and Project Structure thumbnails so dark subjects remain visible; source transparency and exports preserved.

- 2026-10-29: Extended neutral thumbnail backing to captured 3D previews; corrected PNG color encoding and refresh legacy dark previews on normal model load.

- 2026-10-29: Source prompt now expands inline in Project Structure, preserving the current main view; original multiline text wraps and can be selected.

## 2026-10-29 — Minimal settings tips
- Simplified help cards to neutral glass, clear headings and short everyday explanations. Removed technical placeholder artwork, badges and glow; retained material setup/experimental limitations. Improved close, keyboard and viewport behavior. Five matching soft 3D illustrations briefed for the next step.

## 2026-11-18 - Windows popup investigation
- Verified native frame crossing and Acrylic activation in an isolated popup probe. Visual matching of the View submenu remains pending. See docs/agent/tasks/2026-11-18-selective-popup-boundary.md.
