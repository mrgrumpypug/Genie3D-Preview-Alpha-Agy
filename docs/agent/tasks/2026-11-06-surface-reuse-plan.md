# Surface reconstruction: generation toggle and upstream reuse

- Status: complete (source audit and revised proposal only)
- Updated: 2026-11-06
- Owner: Codex /root
- Goal: refine the accepted surface reconstruction/editing proposal around a generation-settings toggle and inspect reusable GitHub implementations, especially ArtCraft/Rust CAD projects.
- Acceptance: concrete settings/pipeline contract; verified source modules and limitations; reuse-first implementation sequence with no claim that a CAD viewport solves mesh reconstruction.
- Scope: repository/source inspection, public upstream research, and durable proposal documentation. No placeholder UI, generation/model runs, application restart or production engine changes in this research pass.
- Owned files: this task and docs/agent/SURFACE_RECONSTRUCTION_PLAN.md; narrow append/update entries in shared index/state/changelog/updates and previous research pointer.
- Baseline: main; extensive existing edits retained, including all generation-settings components. Mandatory/handoff/workflow read previously in this session; latest shared updates and relevant settings/source inspected. Existing context drift documented by prior task.

## Confirmed product decisions

- Shaded surface with editable sparse control wireframe; hard and organic models.
- Numeric transforms, snapping, measurement, symmetry and recognized plane/circle/cylinder controls.
- Adjustable correction with preview and detail protection; editable native project, existing mesh exports first.
- Latest steering: primary entry is a toggle in 3D generation settings alongside other finishing options. On-demand processing remains secondary for existing/imported models.
- Prefer reuse/adaptation of existing source over writing a CAD stack from scratch. ArtCraft was identified as storytold/artcraft and its CADCraft project; module verification underway.

## Evidence / validation

- Current React controls share useGenerationSettings; Fusion has PipelineToggle; old CADFit flag exists in generation and batch paths. No new switch has been added without an engine.
- Source audit complete: CADCraft snap/geometry/constraints/LM modules at a655cee0c1399ca1629675605074897e2cb6850e; Truck NURBS/manifest at55548a27de0af3e87cceeb677b809aa110a87028; Instant Meshes batch/deterministic interface at7b3160864a2e1025af498c84cfed91cbfb613698; quadfit fitting/interface/build/continuity notes ata886dacb1b56d46b6d949418d012b0689d8498ec. Primary links and boundaries in the plan.
- CADCraft inspected snapping/residuals are predominantly2D; its dense local solver caps800rows. quadfit needs a prepared chart network and has approximate internalG1, dense solve allocations and Windows build work. Truck evaluates controls but does not discover surfaces. These correct the prior custom-stack/exact-continuity assumptions.
- CADmium verified archived/inactive; Fidget is an implicit-field alternative, not a NURBS control network. Tri2NURBS/NURBSFit remain README/search-only secondary candidates. Four Exa searches/20result slots used for discovery; direct GitHub source tools provided primary verification. Initial GitHub argument error corrected; one search429 succeeded after independent work; guessed Fornjot path404 was not treated as evidence of project absence.
- Revised plan saved with shared STATE/INDEX/changelog entries and deferred notices. No upstream execution/compilation, application source change or benchmark claimed.
- `python scripts/agent_context.py check`: exit1, broad existing source-fingerprint drift and stale generated index; no local-link/entry-budget errors reported. No broad refresh. Source audit is not runtime qualification.

## Next action

- Next implementation step: isolated pinned-source qualification of Truck document/evaluation roundtrip and quadfit known multipatch fit, followed by deterministic Instant Meshes layout-to-fit adapter. Only expose the production toggle with a real capability-backed stage. No task-owned process remains.
