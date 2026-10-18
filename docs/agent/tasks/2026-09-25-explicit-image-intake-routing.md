# 2026-09-25-explicit-image-intake-routing — Queue images before choosing Hunyuan route

- Status: complete
- Updated: 2026-09-26
- Owner: /root
- Goal and acceptance checks: dropping, pasting, or picking one image adds it exactly once to a thumbnail-only intake tray without navigating; ordinary single-subject images are not falsely split; one image routes to standard Hunyuan; 2–4 images enter a mandatory numbered review sequence styled like the established single-image selection editor, with a correctly fitted preview, numbered bottom thumbnails, and a normal rounded-rectangle Next button centered inside the viewport; only reviewed cutouts are submitted to Hunyuan3D-2mv; focused tests and production build pass.
- Authorized scope and exclusions: active React intake/routing and segmentation-request components, the existing reconstruct lifecycle boundary, focused tests, and maintained docs. Preserve unrelated working-tree changes. Do not alter model weights or implement/download a photogrammetry model in this task. Do not restart or stop an already-running application/backend that this task does not own.
- Files owned / potentially shared: `genie3d-app/src/components/MultiImageInput.tsx`, a narrowly scoped multi-image subject-selection helper if needed, `genie3d_api/server.py` only for segmentation lifecycle release before 2mv, focused tests, generated documentation, `CHANGELOG.md`, `docs/agent/ARCHITECTURE.md`, and `docs/agent/STATE.md`. All contain or coexist with pre-existing edits and must be patched narrowly.
- Starting baseline: branch `recovery/test-tree-candidate-3`; extensive tracked/untracked edits from earlier UI and generation work are present. The immediately preceding stability task is complete and its uncommitted changes must be preserved.

## Checkpoints

- Read mandatory safety rules, current state, workflow skill, operations guidance, branch/status, and current upstream Hunyuan 2mv source. Verified upstream accepts 1–4 fixed canonical views; Genie will keep the ordinary single-image path and use 2mv only after explicit multi-image confirmation.
- Added a bounded four-image intake tray to the home composer. Drop, paste, and file-picker input now accumulate without navigation; users can remove or add views before the explicit arrow action. One image invokes the existing single-image path, while 2–4 open canonical named-view review, whose default engine is Hunyuan3D-2mv.
- Follow-up requested: redesign canonical review as one large image viewport with a bottom filmstrip, automatic unique view labels that can be adjusted image by image, and a floating top-center Next/Generate action.
- Implemented the review follow-up: canonical files receive unique front/left/back/right defaults in reading order; changing a label swaps an occupied label rather than creating duplicates. The selected source is shown large, thumbnails remain in a bottom filmstrip, and the floating action advances image by image before generating on the final source.
- Added local embedded-view extraction before staging. It detects large separated screenshot/card panels and foreground subject clusters on a consistent background, emits at most four JPEG crops in reading order, processes inputs sequentially to bound transient decode memory, and falls back to the untouched file unless at least two regions pass confidence filters. The supplied 1221×837 Grogu screenshot was analyzed at 384×263 and resolved to two non-overlapping view regions.
- Kept arbitrary-photo reconstruction separate from canonical asset generation. Primary-source review found MapAnything the strongest current prototype candidate because it provides multi-image SfM/MVS, metric reconstruction, memory-efficient inference, COLMAP/GLB export, a unified comparison layer, and an Apache-2.0 checkpoint option. Depth Anything 3 is the second candidate because it supports arbitrary-view depth/pose, Gaussian prediction, GLB export, and sub-12GB streaming. VGGT remains a useful baseline but its commercial checkpoint is gated; Fast3R is archived; MUSt3R checkpoints are non-commercial.
- Model distinction: Hunyuan routes synthesize an asset mesh and may infer unseen surfaces. MapAnything, DA3, VGGT, Fast3R, and MUSt3R recover observed scene geometry/cameras from overlapping photos; their point/depth/Gaussian products need confidence filtering, fusion/meshing, cleanup, and texture work before they can replace a watertight export workflow.
- 2026-09-26 follow-up accepted: replace passive multi-image review with a mandatory per-image subject check. Number the thumbnail badges, auto-segment each source sequentially, show the selected RGBA subject in the viewport, allow a user-drawn reselect loop on the original, and gate Next/final 2mv submission until every current file has been reviewed.
- Implemented the numbered review contract in `MultiImageInput`: automatic subject requests run one at a time, previews preserve transparency, Next is gated by current readiness and prior review completion, thumbnail badges always show their 1-based number, and final submission replaces the original file array with reviewed cutout PNGs. Drawn loops are mapped from the bounded review canvas back to source coordinates and sent through the existing lasso segmentation route.
- The multi-image client sets `precache_interactive=false`; `/segment_sam2` keeps its existing default for the single-image editor. `/reconstruct` purges retained segmentation engines before its memory check so the review stage does not consume or falsely fail the 2mv generation budget.
- 2026-09-26 visual-correction follow-up accepted from five native screenshots: remove the explanatory copy, count, extraction notice, and `+ Add` tile from the staged omnibox so it contains only image thumbnails; tighten embedded-view confidence so a normal composed subject is not duplicated; and bring the multi-image review viewport back to the single-image editor's compact toolbar/tool-rail/viewport/settings aesthetic. The only intentional multi-image distinctions are numbered bottom thumbnails and an in-viewport top-center Next action using the app's normal rounded-rectangle button geometry.
- Implemented the visual-correction follow-up. Subject-cluster extraction now requires materially sized, comparably scaled regions and rejects the common single-character-plus-detached-base shape. The omnibox renders only bounded thumbnails (plus the existing remove affordance) and leaves adding files to its established plus control. Multi review now reserves a definite fitted canvas rectangle between a single-editor-style toolbar/tool rail and 320-pixel settings panel, floats numbered thumbnails at the bottom, and uses a 36-pixel-high, 7-pixel-radius Next/Generate button inside the viewport.

### Research sources

- MapAnything official repository: https://github.com/facebookresearch/map-anything
- Depth Anything 3 official repository: https://github.com/ByteDance-Seed/Depth-Anything-3
- VGGT official repository: https://github.com/facebookresearch/vggt
- Fast3R official repository: https://github.com/facebookresearch/fast3r
- MUSt3R official repository: https://github.com/naver/must3r

## Validation

- `npx tsc --noEmit`: passed.
- `npm run lint`: passed with the repository's existing warnings only.
- `node --test --test-isolation=none tests/generation-history.test.mjs`: 11/11 passed, including four-image intake cap, route selection, two-panel extraction, separated-subject extraction, and single-subject no-split behavior.
- `npm run build`: passed; Vite retained its existing large-chunk and `node:module` externalization warnings.
- After the viewport/extraction follow-up, the focused Node suite passes 11/11, including two-panel, two-subject sketch-sheet, and single-subject no-split cases. The production build passes. Lint passes with repository warnings; the initially introduced selection-clamping effect warning was removed before final validation.
- `python scripts/agent_context.py refresh` and `python scripts/agent_context.py check`: passed with 168 source fingerprints and valid generated index/document links.
- Native visual acceptance and a real Hunyuan run were not performed because this task did not restart or take ownership of the already-running app/backend.
- 2026-09-26 follow-up validation: `node --test --test-isolation=none tests/generation-history.test.mjs` passes 13/13, including ordered review gating and request/cutout behavior; `python tests/test_reconstruction_routing.py` passes 4/4 outside the sandbox after the sandbox denied its temporary-directory ACL; `npm run lint` passes with pre-existing warnings and no new `MultiImageInput` warnings; `npm run build` passes with the existing bundle-size and `node:module` externalization warnings.
- Final `python scripts/agent_context.py refresh` and `check` pass with 169 source fingerprints and valid generated index/document links; this is repository consistency evidence, not runtime acceptance.
- Visual-correction validation: `npx tsc --noEmit` passed; the focused Node suite passed 13/13 with a new disconnected-base no-split regression; `npm run lint` passed with only the repository's pre-existing warnings; `npm run build` passed with its existing bundle-size and `node:module` externalization warnings. `git diff --check` reported only a pre-existing trailing-space line in unrelated `Viewport3D.tsx`.
- Post-documentation `python scripts/agent_context.py refresh` and `python scripts/agent_context.py check` passed with 169 source fingerprints and valid generated index/document links.

## Recovery / next action

Restart the owned app/backend to load the accumulated stability and intake changes, then manually verify paste/drop/add/remove/Continue. If arbitrary-photo reconstruction becomes a committed product feature, prototype MapAnything's Apache checkpoint behind a distinct `Photogrammetry` route and benchmark VRAM, latency, capture count, GLB contents, and mesh-conversion quality on the target RTX 4060 Laptop.

## Handoff / completion

Complete through the numbered per-image subject-review visual-correction follow-up. The prior collage extraction, route selection, and segmentation lifecycle work remains intact. Live segmentation quality, post-change native visual acceptance, and a real 2mv GPU run were not performed. Source edits coexist with the pre-existing dirty worktree and are not committed.
