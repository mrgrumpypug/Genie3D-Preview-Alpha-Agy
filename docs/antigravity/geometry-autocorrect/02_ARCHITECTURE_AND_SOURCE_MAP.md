# Current architecture and source map

This is the implemented experimental architecture through Stage5j. Proposed extensions are in [the later-stage plan](06_STAGE5L_AND_STAGE6_PLAN.md).

## Data flow

    Immutable asset bytes + ordered source mesh + frame/calibration
        -> geometric analysis and source correspondence
        -> source-bound Geometry Intent Graph and evidence artifacts
        -> explicit annotations, permissions, hard locks and reject decisions
        -> bounded source-only correction proposal
        -> source-bound representation / connected native-base atlas + detail
        -> optional bounded single-edit proposal
        -> independently replayed geometry and validation
        -> structural + preservation + independent quality decision
        -> reviewable candidate or exact source fallback

The actual application currently has older Surface routes/jobs/editor infrastructure. Do not infer that this entire v3 chain is wired into those production paths.

## Analysis and identity

[analysis_v3.py](../../../genie3d_api/surfaces/analysis_v3.py) provides AnalysisConfig, geometry_hash, recognize_primitives, edge_features, multiscale_evidence, map_to_source and analyze.

- geometry_hash binds ordered float64 vertices and ordered integer connectivity, including array shapes.
- Plane/cylinder proposal adapters reuse existing v2 detectors as pure proposal functions.
- Connected supports, source refits, residual/tolerance evidence and unknown/risk regions are retained.
- Correspondence uses source face/barycentric references and rejects ambiguous or distant sheet/fan matches.
- Boundary/sharp chains, multiscale normal/PCA evidence and nearby opposing-sheet risks inform protection.
- AnalysisConfig has declared sample/index/cardinality bounds. The analysis guard honors cancellation; host memory does not decide admission.

Read [Stage1](../../agent/SURFACE_V3_STAGE1.md) and [tests](../../../tests/test_surface_v3_analysis.py). A visible wheel is not currently a semantically recognized wheel; derived cylinder circle guides are not recovered design curves.

## Durable intent

[intent.py](../../../genie3d_api/surfaces/intent.py) implements schema genie.geometry-intent, version 1. The Surface v3 product label is separate from the graph schema version.

IntentBundle contains a graph plus hashed evidence artifacts. source_reference, validate, from_analysis, save and load bind independently supplied source geometry to frame, calibration, primitive identity and revision. Saved bundles use canonical intent JSON and content-addressed artifact files.

Supports and anchors are validated rather than trusted. Source regions, unknown/protected regions, evidence, hypotheses, derivation/overlap relationships, hard preservation/position constraints and preserve/reject decisions are represented. The present converter does not supply complete semantic relationships or calibrated confidence probabilities.

The graph never substitutes its own stored triangle coordinates for the authoritative original mesh. Read [Stage2](../../agent/SURFACE_V3_STAGE2.md) and [intent tests](../../../tests/test_surface_intent.py).

## Proposal engines

[autocorrect.py](../../../genie3d_api/surfaces/autocorrect.py) implements bounded mechanical propose/qualify plus shared clearance utilities. It is the cylinder-band proof, not a generic mechanical reconstruction engine.

[organic_v3.py](../../../genie3d_api/surfaces/organic_v3.py) supplies annotation, plan, propose, orientation_path and qualify. Its source-bound allowed/protected sets combine with hard GIG constraints and explicit reject decisions. A geodesic attachment collar yields global correction weights. The source-only local correction uses constrained quadratic MLS consensus; the solver has no anatomy or clean-truth labels.

The original coarse cylinder cases preserve because hard protection/erosion leaves no core. Organic regions use explicit permission provenance. Do not loosen these boundaries just to increase coverage.

## Representation progression

The following modules reflect successive experiments. Do not replace the current chain with an older failed stage because its name sounds more general.

- [representation_v3.py](../../../genie3d_api/surfaces/representation_v3.py): source-bound local native representation, source mapping, basis/matrix/cage tools and evaluator use.
- [fidelity_v3.py](../../../genie3d_api/surfaces/fidelity_v3.py): fidelity/projection follow-up for explicit local charts.
- [assembly_v3.py](../../../genie3d_api/surfaces/assembly_v3.py): typed mixed assembly, source maps and full-assembly checks; the experiment uses separate closed components.
- [refined_atlas_v3.py](../../../genie3d_api/surfaces/refined_atlas_v3.py): original-source chart work.
- [atlas_v3.py](../../../genie3d_api/surfaces/atlas_v3.py): connected source atlas, global permission, local chart planning and normalized field blending.
- [authored_subdivision_v3.py](../../../genie3d_api/surfaces/authored_subdivision_v3.py): native authoring/source-prior receipts and repair of unsupported controls.
- [prior_regularized_v3.py](../../../genie3d_api/surfaces/prior_regularized_v3.py): source-affine-prior fitting and source-only alternatives.
- [regularized_atlas_v3.py](../../../genie3d_api/surfaces/regularized_atlas_v3.py): precision-aware movement/seam segment feasibility.
- [detail_atlas_v3.py](../../../genie3d_api/surfaces/detail_atlas_v3.py): the current rest-fixed native-source-base plus dense source-linked detail parent.

The main architectural lesson is that approximating the entire corrected source with a coarse cage lost too much fidelity or required unstable extrapolation. Keeping the native source base and its source residual separates editable structure from retained detail.

## Rest-fixed source/detail parent

detail_atlas_v3 uses distinct rest and authored schemas: genie.source-detail-rest-atlas and genie.source-detail-atlas. build_rest selects source-only chart frames/fits; replay_rest rederives their native data. author invokes the unchanged source-only organic kernel, stores source-bound detail fields and checks the target contract. restore replays the source/kernel/native dependencies.

Conceptually, for source sample s, rest native base n0 and permitted correction q, retain a residual s - n0. At rest, n0 + (s - n0) reconstructs the source exactly. The permitted correction is introduced through declared global/local weights while zero global weight remains exact source.

The implementation anchors output arithmetic to the original source, rather than claiming that independently evaluating and adding floating components guarantees bitwise cancellation. Local and global collar weights have different roles. Detail is explicitly zero at global weight zero; never divide a zero global weight.

The parent is source-bound, dense and rest-fixed. It does not prove arbitrary free-form editing, automatic semantic correction, compression or a new topology.

## Bounded edits and lifetime

[edited_detail_v3.py](../../../genie3d_api/surfaces/edited_detail_v3.py) implements genie.bounded-edited-source-detail and Session. Its operations are identity, translate, rotate and one chart control handle. Current documents bind parent revision 0 and proposal revision 1.

A Session deep-copies the immutable parent and profile, performs fresh parent replay, caches source-verified native positions/du/dv, binds source/GIG/frame/profile/native/basis-file hashes and checks them on every operation. Stale parent/revision tokens reject. close/context exit releases owned references; source audits are reused only inside that verified Session. Actual allocation/cancellation failures propagate.

Native tangent frames define a corotational transport T between rest and edited base samples. The declared field logic is approximately:

    g = global permission weight
    fine = (parent - source) / g where g > 0, zero otherwise
    detail = source - rest_native_position + fine
    edit_delta = edited_native_position - rest_native_position + (T - I) * detail
    candidate = parent + globally permitted, locally normalized edit_delta

This is a conceptual guide. Preserve the actual source/parent-anchored arithmetic, overlap normalization and exact zero-weight branches in source. Reordering algebra can change Float32 feasibility or exact identity.

Limits include control displacement, native frame rotation, tangent stretch, minimum area and visible mapped effect. Full requested operations are required: an edit that only passes after damping is rejected under this profile. These are geometry/domain constraints, not RAM admission.

## Whole-path qualification

[synchronized_edit_v3.py](../../../genie3d_api/surfaces/synchronized_edit_v3.py) is the explicit Stage5j qualifier. Existing qualifiers remain unchanged. It retains typed replay, topology, vertex fans, component signs, both-precision orientation, endpoint audits and protection requirements, replacing only its clearance call.

[path_clearance_v3.py](../../../genie3d_api/surfaces/path_clearance_v3.py) first invokes the unchanged legacy source-distance/motion and endpoint swept-axis tests. Only inconclusive nonincident triangle pairs receive stronger witnesses:

1. Subtract the same linearly moving origin from both triangles.
2. Bound each relative path over a dyadic time interval by its endpoint hull.
3. Search floating separating axes, then verify the proposed axis with exact rational endpoint projections.
4. Require strict separation beyond the unchanged extent-based margin times axis L1 norm.
5. Accept only a complete interval cover and a complete recomputed legacy frontier.
6. Repeat for canonical and actual rounded Float32 paths.

Typed receipts bind source, candidate, profile, precision, frontier and witnesses. Unproven intervals reject; they are not reported as detected collisions.

The trajectory certified here is **source to candidate linear interpolation**. This does not establish parent-to-candidate movement, arbitrary drag paths or sequential edit history. Exact witnesses refine the legacy floating frontier; they do not turn the whole application into an exact solid certifier.

## Native and application boundaries

[subdivision.py](../../../genie3d_api/surfaces/subdivision.py) invokes the existing OpenSubdiv worker and stores native basis/position/derivative data. [validity_v2.py](../../../genie3d_api/surfaces/validity_v2.py) runs isolated finite-mesh native audits. The current pinned executable is documented in the evidence runbook. Do not casually rebuild it and keep old evaluator hashes.

Existing app entry points are [routes.py](../../../genie3d_api/surfaces/routes.py), [jobs.py](../../../genie3d_api/surfaces/jobs.py), [finish.py](../../../genie3d_api/surfaces/finish.py), [SurfaceEditor.tsx](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx), [client.ts](../../../genie3d-app/src/features/surfaces/client.ts) and [TypeScript SubD evaluation](../../../genie3d-app/src/features/surfaces/subdivision/evaluate.ts).

Routes still import the legacy document operations; jobs invoke finish_mesh. Numerical TypeScript coarse-cage comparisons do not establish complete hybrid/detail/browser replay. Stage5l and Stage6 need explicit representation dispatch and compatibility work, rather than feeding a v3 graph or atlas into v1 validation.
