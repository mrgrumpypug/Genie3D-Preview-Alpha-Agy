# Context index

Auto batch local prompt variations and modular editor: [contract and runtime](AUTO_BATCH_PROMPTS.md).

Left hub selection/drag/scroll: [interaction audit, verified defects and proposed shared-device contract](LEFT_HUB_INTERACTION_AUDIT.md).

Companion direct-only server: [implementation, reachability and qualification](REMOTE_PAIRING.md).

Future Companion / PWA 2.0 branding: [approved icon pack and integration reference](../design/companion-v2-icons/README.md).

The maintained starting point is [AGENTS.md](../../AGENTS.md) plus [STATE.md](STATE.md). Evidence was inspected on 2026-09-12; source changes require review, not blind trust in this date.

| Need | Read | Source entry points |
| --- | --- | --- |
| Antigravity swarm takeover / Geometry Autocorrect | [Start here](../../ANTIGRAVITY_GEOMETRY_AUTOCORRECT_START_HERE.md), [detailed handoff](../antigravity/geometry-autocorrect/README.md), [Stage5k plan](../antigravity/geometry-autocorrect/05_STAGE5K_REAL_OBJECT_QUALITY_PLAN.md) | Product intent, implemented architecture, failed/successful experiments, evidence, swarm ownership, remaining stages and ready-to-use assignment |
| Preview Alpha repository, weights, storage and installer status | [PREVIEW_ALPHA.md](PREVIEW_ALPHA.md), [installer report](INSTALLER_STATUS_2026-10-18.md) | Private source mirror, local independence, downloads and deletion gates |
| System boundaries | [ARCHITECTURE.md](ARCHITECTURE.md) | `genie3d-app/src/App.tsx`, `genie3d_api/server.py` |
| Host-RAM policy / runtime repairs | [RAM policy](RAM_POLICY.md), [runtime fix report](RAM_RUNTIME_FIX_2026-11-11.md), [historical audit](RAM_GUARD_AUDIT_2026-11-11.md) | Audited cutoffs removed; 211 checks/build and development-backend activation; documented known-workload reservations only |
| Genie Fusion reconstruction | [GENIE_FUSION_PLAN.md](GENIE_FUSION_PLAN.md), [Stage F1 Fusion & Segmentation Audit](../antigravity/geometry-autocorrect/12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md), [Stage F1–F2 report](SURFACE_V3_STAGE_F1F2.md) | Current engine, benchmark evidence, Stage F1 root-cause diagnosis (`RoMa -> COLMAP -> MoGe-3`, `DA3`, `40`-component regional stitcher), and Stage F3 `semantic_parts_v3` `epipolar_weight=0.0` + BA + manifold repair architecture |
| CADFit alternatives / surface reconstruction | [Research and proposal](CADFIT_ALTERNATIVES.md) | Research comparison and qualification plan; the implemented experimental branch is described below |
| Declarative CAD Harness & 7th Function Pattern Unfolding (Stage F2-CAD) | [Stage F2-CAD report](SURFACE_V3_STAGE_F2CAD.md), [Architecture #13](../antigravity/geometry-autocorrect/13_STAGE_F2CAD_HARNESS_AND_PATTERN_ARCHITECTURE.md), [Stage F2-CAD profile](SURFACE_V3_STAGE_F2CAD_PROFILE.json), [Stage F2-CAD task](tasks/2026-11-17-cad-harness-f2cad.md) | `genie3d_api/cad/cad_harness_v1.py` (`genie.cad-harness-v1`, `genie.cad-recipe-v1`, `genie.pattern-unfolding-v1`, `HOST_RAM_RESERVE_BYTES = 0`), pocket-excavated & `48x10` loop-aligned headlight CAD remodeling on `car` (`-90.26%` overhang, `1.298e-17` circularity RMS, `-93.34%` radius err, `.step` B-Rep + `Manifold3D`), `clo_garment`/`plushify_plushie`/`pepakura_papercraft` `pattern_unfolding` (`7`th function in `semantic_parts_v3.py`), and deferred `Stage F2-CAD-UI` note |
| Geometry Autocorrect / Surface v3 | [Stage F2-CAD CAD Harness](SURFACE_V3_STAGE_F2CAD.md), [Stage F1–F2 Semantic Part Graph v3](SURFACE_V3_STAGE_F1F2.md), [Stage5k-R sliver-safe & reference artist redraw](SURFACE_V3_STAGE5KR.md), [Stage5k real-object quality](SURFACE_V3_STAGE5K.md), [Stage5l client/editor gaps](../antigravity/geometry-autocorrect/11_STAGE5L_CLIENT_EDITOR_GAP_ANALYSIS.md), [Stage5j clearance/fresh edit](SURFACE_V3_STAGE5J.md), [Stage5i bounded edit](SURFACE_V3_STAGE5I.md), [Stage5h source detail](SURFACE_V3_STAGE5H.md), [Stage5g source-prior/seam repair](SURFACE_V3_STAGE5G.md), [Stage5f source-guided repair](SURFACE_V3_STAGE5F.md), [Stage5e connected atlas](SURFACE_V3_STAGE5E.md), [Stage5d original charts](SURFACE_V3_STAGE5D.md), [Stage5c mixed assembly](SURFACE_V3_STAGE5C.md), [Stage5b fidelity](SURFACE_V3_STAGE5B.md), [Stage5 failed baseline](SURFACE_V3_STAGE5.md), [Stage4c organic proof](SURFACE_V3_STAGE4C.md), [Stage3 local proof](SURFACE_V3_STAGE3.md), [Stage2 GIG](SURFACE_V3_STAGE2.md), [Stage1 evidence](SURFACE_V3_STAGE1.md), [proposal](SURFACE_V3_AUTOCORRECT_PROPOSAL.md), [Stage F2-CAD task](tasks/2026-11-17-cad-harness-f2cad.md), [Stage F1–F2 task](tasks/2026-11-17-fusion-and-semantic-parts-f1f2.md), [Stage5k-R task](tasks/2026-11-16-surface-v3-stage5kr.md) | Stage F2-CAD adds [cad_harness_v1.py](../../genie3d_api/cad/cad_harness_v1.py) (`genie.cad-harness-v1`, `pattern_unfolding` 7th function) and backward-compatible `ALL_APP_FUNCTION_KEYS` in [semantic_parts_v3.py](../../genie3d_api/surfaces/semantic_parts_v3.py) (`37/37` `unittest`, `.step` B-Rep verified); Stage F1–F2 delivers `genie.semantic-part-graph-v3` (`6` functions, windshield blister `-98.80%`, `4` headlights `-84.33%`, panda `12` parts); Stage5k-R fixes `panda-body` slivers (`33/33` `delivered.glb == original.glb`, `product_approved = false`). |
| Surface finish / geometric reconstruction / editable wireframe | [Revised v2 plan/status](SURFACE_VECTOR_REBUILD_PLAN.md), [implementation task](tasks/2026-11-07-surface-v2-implementation.md), [experimental v1 contract](SURFACE_FINISH.md) | Connected SubD/evaluated wireframe prototype; synthetic noise/dimension/full-mesh audits pass; panda geometry audits pass, car intersections/detail gates remain open; production v1 retained |
| Batch Processing / group projects | [BATCH_PROCESSING.md](BATCH_PROCESSING.md) | Independent image/prompt items, durable folder queue, shared hardware admission and paged workspace |
| Fusion next sprint / architectural commitment | [FUSION_SYMBIOSIS_SPRINT.md](FUSION_SYMBIOSIS_SPRINT.md) | Latest user direction: 2.1 candidates, regional fusion, high resolution, no 2mv, build-first delivery |
| Deferred licensing questions | [Licensing README](../licensing/README.md) | User requested engineering-first local experiments; record unresolved notices without repeating licensing detours |
| Fluid watertight eraser | [FLUID_ERASER_BETA.md](FLUID_ERASER_BETA.md), [proposal](ERASER_PROPOSAL.md) | Implemented opt-in Method A beta, usage, worker/brush/history contracts, test evidence and remaining roadmap |
| Smooth brush repair | [SMOOTH_BRUSH_PLAN.md](SMOOTH_BRUSH_PLAN.md) | Source-grounded plan for event-independent, constrained polishing; not implemented |
| Image input / optimizer proposal | [INPUT_OPTIMIZER_AUDIT.md](INPUT_OPTIMIZER_AUDIT.md) | Source-to-DINO trace, mask risks, resolution defaults, staged proposal; not implemented |
| Source preservation / frontal projection | [PROJECTION_PRESERVATION.md](PROJECTION_PRESERVATION.md) | High-detail source branch, alpha provenance, reversible stencil and future project contract; not implemented |
| Start/build/test | [OPERATIONS.md](OPERATIONS.md) | `launch.ps1`, `start_services.ps1`, `genie3d-app/package.json` |
| Cookie cutter tool | [Cookie cutter contract](COOKIE_CUTTER.md) | `genie3d-app/src/features/cookie-cutter/`, first-screen image/prompt intake, AI line drawings, editable impressions, cutter/stamp and mm print export; `genie3d_api/cookie_cutter*.py` |
| Editable reference-driven materials & 2D/3D segmentation | [Material pipeline](MATERIAL_PIPELINE.md), [Stage F1 audit](../antigravity/geometry-autocorrect/12_STAGE_F1_PHOTOGRAMMETRY_AND_SEGMENTATION_AUDIT.md), [Stage F1–F2 Semantic Part Graph v3](SURFACE_V3_STAGE_F1F2.md), [reconstruction task](tasks/2026-11-02-material-reconstruction.md) | `genie3d_api/materials/reconstruction.py`, `genie3d_api/surfaces/semantic_parts_v3.py`, `genie3d_api/segmentation/`, material routes/workers and viewport Materials editor; Stage F1 exposes stubbed 2D engines, AABB projection & `min_island_ratio=0.008` small-feature deletion, and Stage F2 delivers unified `6`-function 2D+3D part graph (`glass`, `emissive_glass`, `matte_fur`, etc.) |
| Risks and discrepancies | [AUDIT.md](AUDIT.md) | Source references within each finding |
| Priorities and strategy | [GOALS.md](GOALS.md) | Proposals, not authorization for unrelated changes |
| Durable decisions | [DECISIONS.md](DECISIONS.md) | Append a decision when a tradeoff changes |
| Resume or hand off | [workflow skill](../skills/genie-task/SKILL.md), [task template](tasks/TEMPLATE.md) | `tasks/<id>.md` |
| API route lookup | [generated inventory](generated/source-index.md) | AST-derived routes; inspect handlers for schemas |
| Older design reasoning | [historical handoff](../../_CODEX_HANDOFF/README.md) | Read only the relevant numbered document |
| Changes | [CHANGELOG.md](../../CHANGELOG.md) | New entries only; old history stays in handoff |

Experimental right document dock and navigation: [contract, architecture, tests and extension points](DOCUMENT_DOCK.md).

## Portable context tool

Run from the workspace root with Python 3.10+ (standard library only):

```powershell
python scripts/agent_context.py packet --topic backend
python scripts/agent_context.py packet --topic frontend --task 2026-09-12-context-foundation
python scripts/agent_context.py check
python scripts/agent_context.py refresh
```

Topics: `overview`, `backend`, `frontend`, `operations`, `providers`. Packets print curated text to stdout, with a default 24,000-character ceiling. Oversized packets fail rather than silently omit instructions. A character count is not an exact model token count. Redirect to a local temporary file when useful; avoid saving duplicate packets as maintained documentation.

`refresh` rebuilds route/file inventory and SHA-256 fingerprints of active source/configuration code, normalizing CRLF to LF for Windows clone portability. Downloaded `genie3d_api/models` code is excluded; model/vendor integrity checks separately require exact bytes. It does not import the app or record configuration values. Review affected docs **before** refreshing: a new fingerprint only acknowledges a baseline, not correctness. `check` detects drift, missing local links in maintained docs, and excessive entry-point size. It does not audit runtime behavior.

## Moving between IDEs and providers

Open the same workspace and explicitly supply `AGENTS.md` if the tool does not discover it. For an API-only or offline model, provide the selected packet with your task request, then supply narrowly requested source excerpts. The skill is stored as plain Markdown at a portable project path; this does not install it in any IDE's automatic skill registry. Configure a host's project instruction field to read `AGENTS.md` if available; avoid copies of the full rules in multiple formats.

Task notes persist independently of chat history once saved. They cannot recover unsaved buffers, guarantee disk durability during power loss, or replace source backups/version control. This workspace root had no Git repository at audit time. See [GOALS.md](GOALS.md) for the versioning prerequisite.
