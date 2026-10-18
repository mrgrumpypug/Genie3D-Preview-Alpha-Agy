# Genie Fusion symbiosis — agreed architecture and build-first sprint

October 8 clarification: [adaptive region assembly and close-up plan](ADAPTIVE_PATCH_PLAN.md) specifies the latest user requirement and immediate delivery order: no privileged whole-model base, no fixed contribution quotas, registered close-up geometry and local resolution driven by evidence. The conservative donor implementation below is historical intermediate behavior, not the requested final architecture.

Agreed with the user on 2026-10-07. Status: **approved direction, proposed implementation**. This document does not claim the regional fusion engine already works. [Task and checkpoint record](tasks/2026-10-07-fusion-symbiosis-plan.md). [Existing implementation and measurements](GENIE_FUSION_PLAN.md).

User authorized **Start** on October 8. The first implementation is tracked in [the build task](tasks/2026-10-08-fusion-symbiosis-build.md). The architecture below remains the target; completed slices and limitations belong in that task and the maintained implementation record.

## Read before implementing Fusion

This is the latest user direction for the next sprint. It supersedes earlier suggestions to select a single whole-mesh prior, treat Hunyuan only as unsupported-region completion, revisit Hunyuan 2mv, or require the entire benchmark matrix before delivering a prototype. Existing implementation records remain historical evidence. Future explicit user instructions take precedence.

**Do not reintroduce Hunyuan 2mv.** The user has already tried it and found its results noticeably worse than Hunyuan 2.1 from one photograph. That experience is the reason for building this engine. Do not spend this sprint downloading, benchmarking or proposing 2mv again.

The objective is a working local experimental engine by the end of this week (target October 11, 2026), with a usable build handed to the user for visual testing. This is a delivery target, not a claim of professional-quality acceptance. Implementation starts when the user presses Start; the October 8 01:30 Europe/Prague reminder is not authorization for unattended implementation.

## Core idea

Generate complementary full-shape hypotheses with **Hunyuan 2.1 separately conditioned on informative real photographs**. Retain the best photographically supported regions from different hypotheses, combine them with DA3 and registered photographic evidence, stitch them at high resolution, then refine with bounded stages that each have a defined role.

The user's single-image 2.1 examples visibly retain headlight surrounds, grille and bumper structure that the newer Fusion example loses. Screenshots motivate the design but do not prove dimensional accuracy. The engine must explain why it replaces useful candidate geometry; a smoother whole-object score is insufficient.

Multiview cooperation belongs in our alignment, regional selection and fusion engine. This architecture is a hypothesis to implement and test, not an established guarantee that independent generations will agree.

## Engine roles and order

1. **Candidate collection:** generate sequential, cached 2.1 candidates from distinct informative views. Initially use a small complementary set; do not blindly run every duplicate photograph. Store conditioning identity, seed, actual processing resolution and model revision. Keep candidate geometry available throughout refinement.
2. **Shared frame:** use photographic registration, correspondences and DA3 cameras/depth to constrain orientation, uniform scale and proportions. Retain multiple alignment hypotheses when necessary. Bound any local adjustment so alignment cannot silently warp good detail away. Mark disconnected-view registrations as prior-assisted until independently supported.
3. **Regional selection:** evaluate visible surface patches against all applicable original photographs, reliable depth and adjacent geometry. A front-conditioned candidate can supply the front while another supplies the side. DA3 can contribute useful measured detail or challenge a generative candidate. No method is automatically the winner everywhere.
4. **High-resolution stitching:** select coherent patches, resolve competing surfaces explicitly, reconstruct transition regions and preserve supported boundaries. Use adaptive/local surface resolution rather than averaging entire meshes into a coarse grid. Keep source patches and last valid results recoverable.
5. **Bounded refinement:** first resolve geometric inconsistencies; then propose artifact removal or gap completion; then recover supported fine detail. Use at most two refinement passes initially, retaining only useful changes. Texture baking follows accepted geometry and must not disguise missing shape.

Generated candidate agreement is stability information, not additional independent photographic support. Duplicate photos and rendered/generated views must not inflate confidence. Preserve observed, inferred and conflicting provenance through stitching. Photographic support is not a probability of correctness.

## Resolution is an end-to-end requirement

- Preserve source pixels for projection and detail crops; retain correct crop/resize/intrinsics transforms.
- Inspect actual model input limits before increasing inference resolution; arbitrary upsampling does not create evidence.
- Increase extraction and local fusion resolution where detail exists. Avoid premature decimation. Additional polygons should represent recovered shape, not only subdivision of the same surface.
- Evaluate small internal features at useful image resolution; do not let 48/96-pixel whole-object scores erase details while claiming improvement.
- Use sequential workers, bounded tiles/patches, cached artifacts and model unloading on 8 GB VRAM / 16 GB RAM. Set concrete resolution budgets from a focused run, not an exhaustive search or a promise of unlimited resolution.

## Splatting and GenCAD have specific roles

LichtFeld is a reference for the photographic/splatting workflow. A surface-oriented splatting branch may contribute depth, normals or candidate surfaces when it solves an observed reconstruction gap. Do not equate a convincing splat rendering with a validated mesh, and do not make a large new integration a prerequisite for the first usable build.

Keep GenCAD and GenCAD-3D in the structural proposal roadmap: editable/parametric interpretations of suitable manufactured regions, such as rings, planar panels or cylindrical parts. Their integration is **proposed**, not verified here. Fit any structured replacement to real evidence; avoid forcing a complete organic or complex object into a CAD template. Symmetry is an optional, evidence-tested local constraint, never automatic global mirroring. Preserve genuine asymmetry.

Research references:
- [LichtFeld Studio](https://github.com/MrNeRF/LichtFeld-Studio)
- [2D Gaussian Splatting](https://arxiv.org/abs/2403.17888)
- [GenCAD](https://gencad.github.io/)
- [GenCAD-3D](https://arxiv.org/abs/2509.15246)

## Build-first execution contract

The user explicitly requests less agent testing and more implementation. Broad benchmark matrices, repeated full-suite runs, new evaluation infrastructure and theoretical exploration must not consume the sprint before a usable engine exists. The user owns visual evaluation across their photo sets.

Keep verification proportional: inspect changed paths, run focused syntax/type or relevant unit checks, and perform one practical end-to-end smoke when the path is ready. Use the existing van inputs and strongest single-image 2.1 result for a concise comparison; add tests only for demonstrated fragile math, failure handling or regressions. Do not rerun expensive checks without new changes or a concrete unresolved failure. Record deferred tests as deferred. Do not turn diagnostic quality scores into a blanket ban on letting the user inspect an experimental result.

Preserve recoverable versions, source images, explicit failure reporting, model lifecycle cleanup and basic resource limits. Failed alignment or stitching must leave the last usable mesh available. These are implementation requirements, not an invitation to build a separate testing project. User inspection does not justify claims that unseen checks passed.

## Delivery slices

1. **Candidate/alignment slice:** reuse the working 2.1 path and DA3 artifacts; make complementary candidates and their alignments inspectable. Save a checkpoint and tell the user what runs.
2. **First complete fusion slice:** implement coherent regional choice and high-resolution stitching, connected to the existing reconstruction job and viewport. Ship an experimental result even while some regions remain explicitly inferred. Compare front detail and overall proportions with the existing baselines.
3. **Refinement and usability slice:** address the user's observed defects, add bounded repair/detail refinement, preserve project recovery and texture/export behavior. Separate viewport brightness from geometry quality. Prioritize fixes that improve the usable result.
4. **Conditional specialist slice:** add splatting or CAD-derived proposals only when a concrete remaining failure calls for that role and the integration fits the delivery window. Otherwise retain them as documented follow-up work.

At each slice: a runnable artifact or UI path, brief known limitations, focused check results, recoverable Git Guardian checkpoint and `python scripts/agent_context.py check`. A documentation check is not engine acceptance.

## Avoid architectural drift

No 2mv detour, wholesale replacement with a familiar pipeline, vehicle-specific geometry patches, unconditional symmetry, RGB-edge-to-relief sharpening, or repeated generation treated as truth. Do not silently collapse the design back to choosing one whole mesh and slightly deforming it.

If a component cannot support the intended role, state the demonstrated blocker and propose the smallest adaptation that preserves the architecture. Distinguish proposed research, implemented code and user-accepted results. Resume from this document and actual current source, not an earlier conversational proposal.


## October 8 implementation checkpoint: conservative patch path

The later user Fusion + CADFit brief permits constrained donor surface projection while preserving preferred candidate 1. `symbiosis-selective-v1` now provides that intermediate path: bounded donor corrections supported by distinct photographs, unchanged anchor connectivity, per-view bounds, and explicit fallback. It is **not completion of the regional topology-changing architecture**. The earlier implicit stitch remains available through the diagnostic `--method implicit`; its fragmented van output is not accepted. Larger coherent part transfers and higher-resolution generation remain unfinished. Do not describe small corrections as professional reconstruction or close the sprint on this basis.

Preferred bases use source identities (`preferred_source_id` in `/reconstruct`), inherited by incremental runs. No vehicle-specific index is hardcoded. CADFit is an isolated mesh-only experiment with pinned code, separately recorded compatibility edits, a one-worker setting, a parent process-tree deadline and a free-RAM guard. Licensing investigation is deferred in `docs/licensing/README.md` per the user.
