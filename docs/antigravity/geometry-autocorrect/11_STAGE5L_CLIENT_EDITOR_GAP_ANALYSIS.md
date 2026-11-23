# Stage5l Client, Editor, Persistence & Export Gap Analysis (L0–L4)

> **Scope & Status:** Read-only architecture and wiring audit of `C:\Genie3D_TREE3_TEST` as of Stage5j. No source code, configs, tests, or assets were modified.
> **Critical Finding:** `genie3d_api/surfaces/session_v3.py` **does not exist** in the workspace. The experimental v3 `Session` class currently lives only in [`genie3d_api/surfaces/edited_detail_v3.py`](../../../genie3d_api/surfaces/edited_detail_v3.py#L151-L294) and is **not wired** to any FastAPI route, job runner, project container, or frontend component. All live app and API surface paths run the legacy v1 B-spline/analytic pipeline ([`document.py`](../../../genie3d_api/surfaces/document.py), [`reconstruction.py`](../../../genie3d_api/surfaces/reconstruction.py), [`routes.py`](../../../genie3d_api/surfaces/routes.py), [`finish.py`](../../../genie3d_api/surfaces/finish.py), [`jobs.py`](../../../genie3d_api/surfaces/jobs.py)).

---

## 1. Current Inventory: Loaders, UI, Client Evaluators, Jobs & Routes

### 1.1 Document Schemas & Loaders

| Representation | Schema / Metadata Key | Authoritative Source / Loader | Current App / API Status |
| :--- | :--- | :--- | :--- |
| **v1 B-spline / Analytic** | `version: 1`, GLB extras `METADATA_KEY = 'genie_surface'` | [`document.py:validate`](../../../genie3d_api/surfaces/document.py#L52-L95), [`document.py:load_mesh`](../../../genie3d_api/surfaces/document.py#L167-L212); frontend [`portability.ts:surfaceDocumentOf`](../../../genie3d-app/src/features/surfaces/portability.ts#L4-L8), [`Viewport3D.tsx`](../../../genie3d-app/src/components/Viewport3D.tsx#L363) | **Active production/experimental path.** Carried in `mesh.metadata['genie_surface']` / Three.js `object.userData.genie_surface`. |
| **v2 Catmull-Clark Proof** | `version: 2`, `representation: 'catmull-clark'`, `METADATA_KEY = 'genie_surface_v2'` | [`subdivision.py:validate`](../../../genie3d_api/surfaces/subdivision.py#L45-L106), [`subdivision.py:build_basis`](../../../genie3d_api/surfaces/subdivision.py#L117-L175); frontend [`subdivision/evaluate.ts:evaluateSubdivision`](../../../genie3d-app/src/features/surfaces/subdivision/evaluate.ts#L4-L46), [`subdivision/worker.ts`](../../../genie3d-app/src/features/surfaces/subdivision/worker.ts#L5-L18) | **Isolated proof only.** `subdivision/worker.ts` and `evaluateSubdivision` have **zero callers** in `genie3d-app/src/` outside `subdivision/`. |
| **v3 Geometry Intent Graph (GIG)** | `schema: 'genie.geometry-intent'`, `version: 1` | [`intent.py`](../../../genie3d_api/surfaces/intent.py#L16-L17) (`source_reference`, `validate`, `save`, `load`) | **Offline/diagnostic only.** Never read or written by `routes.py`, `finish.py`, `project_service.py`, or `genie3d-app`. |
| **v3 Rest / Parent Atlas** | `genie.source-detail-rest-atlas` v1, `genie.source-detail-atlas` v1 | [`detail_atlas_v3.py`](../../../genie3d_api/surfaces/detail_atlas_v3.py#L17-L18) (`build_rest`, `author`, `restore`, `qualify`) | **Offline/diagnostic only.** Not serialized into GLB or `.genie3d` project containers. |
| **v3 Bounded Edited Detail** | `genie.bounded-edited-source-detail` v1 | [`edited_detail_v3.py`](../../../genie3d_api/surfaces/edited_detail_v3.py#L21) (`Session`, `author`, `restore`, `qualify`), [`synchronized_edit_v3.py:qualify`](../../../genie3d_api/surfaces/synchronized_edit_v3.py#L7-L40) | **Offline/diagnostic only.** Not exposed by any route or frontend client. |

### 1.2 Backend Routes, Jobs & Orchestration

- **Surface router** ([`genie3d_api/surfaces/routes.py`](../../../genie3d_api/surfaces/routes.py#L29-L139), mounted in [`server.py`](../../../genie3d_api/server.py#L81-L82)):
  - `GET /surfaces/capabilities` (`readiness`, [`routes.py`](../../../genie3d_api/surfaces/routes.py#L50-L51)) -> [`runtime.py:capabilities`](../../../genie3d_api/surfaces/runtime.py#L54-L61). Reports only v1 tools (`kernel`, `fit`, `precision`, `python`, `layout` via Instant Meshes or Blender QuadriFlow) and `supports: ['analytic', 'freeform', 'control_editing', 'precision']`. Does **not** check or report `genie-subdivision.exe`, v3 schemas, or Stage5k/5l capability flags.
  - `POST /surfaces/inspect` ([`routes.py`](../../../genie3d_api/surfaces/routes.py#L60-L70)) -> `load_mesh`, extracts `METADATA_KEY` (`'genie_surface'`), seeds in-memory `_revisions[(session, doc['id'])]`.
  - `POST /surfaces/reconstruct` ([`routes.py`](../../../genie3d_api/surfaces/routes.py#L73-L85)) -> `validate_request(True, False, ...)`, writes `input.glb`, submits [`jobs.py:SurfaceJob`](../../../genie3d_api/surfaces/jobs.py#L7-L39).
  - `POST /surfaces/bake` ([`routes.py`](../../../genie3d_api/surfaces/routes.py#L88-L100)) -> `load_mesh`, applies `calibration_meters(doc)`, pops `METADATA_KEY`, exports GLB.
  - `POST /surfaces/revise` ([`routes.py`](../../../genie3d_api/surfaces/routes.py#L103-L126)) -> checks `_revisions[key] == base_revision`, calls `document.apply_edit` + `document.tessellate`, checks vertex budget (`<= 300_000`), face collapse, and `solid -> is_volume`, exports GLB.
  - `GET /surfaces/{identity}/{asset}` ([`routes.py`](../../../genie3d_api/surfaces/routes.py#L129-L139)) -> serves `original.glb`, `fit/proposal.glb`, `finish.json` from `{identity}-surface/work` or `{identity}.reconstruction/surface-finish`.
- **Job lifecycle**:
  - Standalone surface rebuild: [`jobs.py:SurfaceJob`](../../../genie3d_api/surfaces/jobs.py#L7-L39) + `submit` ([#L42-L51](../../../genie3d_api/surfaces/jobs.py#L42-L51)) -> shares `gen_runner` hardware lock & `_jobs` dict; streams SSE via [`server.py:/status/{job_id}`](../../../genie3d_api/server.py#L1080-L1135) (including `surface_report`, [#L1124](../../../genie3d_api/server.py#L1124)) and downloads via [`server.py:/download/{job_id}`](../../../genie3d_api/server.py#L1140-L1160) (`job.output_path`).
  - Single-image & multi-view generation: [`server.py:/generate`](../../../genie3d_api/server.py#L792-L893) and [`server.py:/reconstruct`](../../../genie3d_api/server.py#L895-L1053) -> `validate_request(surface_finish, cadfit, ...)` -> [`gen_runner.py`](../../../genie3d_api/gen_runner.py#L641-L651, L878-L888) -> [`finish.py:finish_mesh`](../../../genie3d_api/surfaces/finish.py#L9-L45).
  - Batch pipeline: [`batch_routes.py`](../../../genie3d_api/batch_routes.py#L47-L48, L96), [`batch_scheduler.py`](../../../genie3d_api/batch_scheduler.py#L116-L118), [`batch_worker.py`](../../../genie3d_api/batch_worker.py#L103-L105, L145-L149).
  - Fusion & cached re-fusion: [`fusion_engine.py`](../../../genie3d_api/fusion_engine.py#L96-L98, L493-L505), [`fusion_cached.py`](../../../genie3d_api/fusion_cached.py#L136-L140). *(Note: [`fusion_cached.py:140`](../../../genie3d_api/fusion_cached.py#L140) references an undefined `canonical` variable when `surface_finish=True`.)*

### 1.3 Frontend Surface UI & Client Evaluators

- **Settings toggle**: [`SurfaceFinishToggle.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceFinishToggle.tsx#L5-L37) polls `GET /surfaces/capabilities`, toggles `surfaceFinish` (default `false` in [`useGenerationSettings.ts`](../../../genie3d-app/src/components/useGenerationSettings.ts#L47)), and exposes only v1 `SurfaceOptions` (`{ version: 1, strength, detail }`). Used in `GenerationSettingsControls.tsx`, `FusionSettingsControls.tsx`, and `BatchWorkspace.tsx`.
- **Editor modal & canvas**:
  - Launched from [`Viewport3D.tsx:openSurface`](../../../genie3d-app/src/components/Viewport3D.tsx#L1256-L1267) (button at [#L1706-L1707](../../../genie3d-app/src/components/Viewport3D.tsx#L1706-L1707)), which exports the current viewport mesh as GLB (`exportMesh('glb', true)`), snapshots it, and mounts `<SurfaceEditor modelUrl originalUrl onKeep onClose />` ([#L1554-L1565](../../../genie3d-app/src/components/Viewport3D.tsx#L1554-L1565)).
  - [`SurfaceEditor.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L12-L190) manages `SurfaceDocument` (v1), `selected`, `tool` (`move` | `rotate` | `scale`), `axis`, `snap`, `symmetry`, `history`/`cursor` (up to 33 entries / 128 MiB), `session = crypto.randomUUID()`, and calls [`client.ts`](../../../genie3d-app/src/features/surfaces/client.ts#L4-L45) (`inspectSurface`, `rebuildSurface`, `surfaceRequest('revise'|'bake')`).
  - [`SurfaceView.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceView.tsx#L44-L191) renders v1 `SurfaceDocument` via a Web Worker ([`evaluate.worker.ts`](../../../genie3d-app/src/features/surfaces/evaluate.worker.ts#L1-L11) -> [`incremental.ts:IncrementalSurface`](../../../genie3d-app/src/features/surfaces/incremental.ts#L10-L49) -> [`evaluate.ts:surfaceMesh`](../../../genie3d-app/src/features/surfaces/evaluate.ts#L13-L68) using Three.js `NURBSSurface`). On `TransformControls` drag, `onObjectChange` calls `previewTransform` at `resolution: 2`; on `onMouseUp`, it clears `draft` and fires `onOperation(next)` -> `POST /surfaces/revise`.
- **v2 Subdivision client evaluator** (unused by UI): [`subdivision/evaluate.ts:evaluateSubdivision`](../../../genie3d-app/src/features/surfaces/subdivision/evaluate.ts#L4-L46) evaluates a single `SubdivisionDocument` (v2 Catmull-Clark) against a precomputed `SubdivisionBasis` (`offsets`, `indices`, `weights`, `du`, `dv`) and `SubdivisionLayout`, returning `Float32Array` `positions`/`normals`/`wire`/`cage` and `Float64Array` `precisePositions`.

---

## 2. L0–L4 Gap Analysis

### L0 — Explicit Flags, Opt-In State & Document/Evaluator Boundaries

**Requirement:** Explicit project-level & asset-level feature flags/opt-in state confirming unapproved real deliveries cannot be silently activated; explicit representation dispatch across v1, v2, GIG, v3 parent, and v3 edited-detail contracts.

1. **Missing `session_v3.py` and v3 Capability Gate**
   - *Current:* [`runtime.py:capabilities`](../../../genie3d_api/surfaces/runtime.py#L54-L61) returns `version: 1` and only validates v1 binaries (`kernel`, `fit`, `precision`, `python`, `instant`/`blender`). [`SurfaceFinishToggle.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceFinishToggle.tsx#L21-L26) gates only on `readiness?.available`.
   - *Gap:* There is no v3 capability block (e.g., `v3_detail_atlas`, pinned `genie-subdivision.exe` hash check, `host_ram_reserve_bytes: 0` policy declaration) and no separate opt-in flag distinguishing legacy v1 `surface_finish` from experimental v3 surface correction/editing.
2. **Absence of Explicit `product_approved` / `real_quality_approved` Enforcement at App Activation Boundaries**
   - *Current:* All v3 qualifiers hardcode `product_approved=False` and `choice='review-atlas' if passed else 'preserve-source'` ([`detail_atlas_v3.py`](../../../genie3d_api/surfaces/detail_atlas_v3.py#L280), [`edited_detail_v3.py`](../../../genie3d_api/surfaces/edited_detail_v3.py#L324), [`synchronized_edit_v3.py`](../../../genie3d_api/surfaces/synchronized_edit_v3.py#L36), [`path_clearance_v3.py`](../../../genie3d_api/surfaces/path_clearance_v3.py#L139, L156, L178)). Meanwhile, [`finish.py:finish_mesh`](../../../genie3d_api/surfaces/finish.py#L23-L36) and [`App.tsx:handleGenerationComplete`](../../../genie3d-app/src/App.tsx#L915-L968) activate a surface result purely on `report['accepted'] === True` (automatically recording it as the active `MeshVersion` in `useProjectStore`).
   - *Gap:* No project-level or asset-level schema field encodes `{ structural_qualified, real_quality_approved, product_approved, active_review_opt_in }`. Without an explicit opt-in flag (`allow_unapproved_preview_inspection` vs `active_asset_committed`), wiring v3 into `finish_mesh` / `handleGenerationComplete` would either block review completely or risk silently promoting an unapproved `review-atlas` candidate into `activeMeshId` / `job.output_path`.
3. **Single-Representation Loaders & Metadata Dispatch**
   - *Current:* [`document.py:load_mesh`](../../../genie3d_api/surfaces/document.py#L167-L212) and [`portability.ts:surfaceDocumentOf`](../../../genie3d-app/src/features/surfaces/portability.ts#L4-L8) only recognize `METADATA_KEY = 'genie_surface'` (v1) and immediately call `document.validate(metadata)` (which rejects any `version != 1` at [`document.py`](../../../genie3d_api/surfaces/document.py#L53-L54)). [`subdivision.py`](../../../genie3d_api/surfaces/subdivision.py#L20) uses `'genie_surface_v2'`, which `load_mesh` ignores, and v3 has no GLB metadata or sidecar bundle dispatch at all.
   - *Gap:* Need explicit representation dispatcher inspecting schema/version (`v1` NURBS, `v2` Catmull-Clark, `v3` GIG + `source-detail-atlas` + `bounded-edited-source-detail`) and rejecting unsupported formats cleanly rather than silently treating a v3 mesh as a plain triangle mesh or throwing generic v1 validation errors.
4. **Evaluator Ownership & Source/GIG Immutability**
   - *Current:* [`intent.py:source_reference`](../../../genie3d_api/surfaces/intent.py#L93-L113) binds immutable ordered source vertices/faces (`geometry_hash`), byte SHA-256, frame, and calibration. In contrast, [`SurfaceEditor.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L147) passes `originalUrl` only for `"Show original"` and `"Rebuild surface"`, and `gen_runner.py` / `Viewport3D.tsx` freely re-export GLBs via `trimesh.export` / `GLTFExporter` (re-quantizing Float32 positions and potentially altering vertex ordering or scene transforms).
   - *Gap:* No client/backend contract preserves the **ordered** immutable `original.glb` bytes + `geometry_sha256` + `IntentBundle` alongside a v3 editable document; `GLTFExporter` cannot be treated as the source-of-truth container for v3.

---

### L1 — Transport, Revision & Edit-Handle Protocol (`SurfaceEditor` <-> `session_v3` / `synchronized_edit_v3`)

**Requirement:** Synchronized protocol between `SurfaceEditor` and backend v3 `Session` / `synchronized_edit_v3`, plus complete client-side hybrid replay parity.

1. **Missing `session_v3.py` HTTP/Session Bridge**
   - *Current:* `genie3d_api/surfaces/session_v3.py` does not exist. [`edited_detail_v3.py:Session`](../../../genie3d_api/surfaces/edited_detail_v3.py#L151-L294) is an in-process Python class holding `self._source`, `self._bundle`, `self._binding`, `self._parent`, `self._profile`, `self._charts`, `self._base_mesh`, and `self._audits`, keyed by `self.parent_sha256` and `revision == 0 -> 1`. Meanwhile, [`routes.py`](../../../genie3d_api/surfaces/routes.py#L30-L42, L103-L126) is stateless per-request except for `_revisions: OrderedDict[(session, doc['id']), int]` and transfers the entire JSON `SurfaceDocument` + full GLB bytes on every `POST /surfaces/revise`.
   - *Gap:* No backend session registry/lifecycle manager maps frontend `session` UUIDs (plus `parent_sha256`, `source_sha256`, `graph_sha256`) to a verified `edited_detail_v3.Session`, exposes endpoints for session open/inspect/propose/qualify/close, or avoids re-replaying the entire Stage5h parent on every edit.
2. **Operation & Handle Schema Mismatch**
   - *Current:*
     - Frontend [`SurfaceOperation`](../../../genie3d-app/src/features/surfaces/types.ts#L18) (`SurfaceEditor.tsx` / `SurfaceView.tsx`) emits `{ kind: 'move' | 'rotate' | 'scale' | 'pin' | 'refine' | 'planarize' | 'convert' | 'radius' | 'calibrate' | 'restore', ids?: number[], value?: Vec3, symmetry?: string }`.
     - Backend [`edited_detail_v3.py:validate_operation`](../../../genie3d_api/surfaces/edited_detail_v3.py#L99-L113) accepts **only** `['identity', 'translate', 'rotate', 'handle']`:
       - `translate`: `{ kind: 'translate', vector: [x,y,z] }`
       - `rotate`: `{ kind: 'rotate', axis: [ux,uy,uz], angle: rad, pivot: [px,py,pz] }` (Euler XYZ degrees in UI vs unit axis-angle in radians in v3)
       - `handle`: `{ kind: 'handle', chart_id: string, control_index: int, vector: [dx,dy,dz] }` (single chart control index; no multi-point `ids`, no `scale`, no `symmetry`, no `refine`/`planarize`/`pin`).
   - *Gap:* `SurfaceEditor.tsx` and `SurfaceView.tsx` have no concept of chart-scoped handles (`chart_id`, `control_index`), bounded domain limits (`maximum_control_displacement_extent_fraction = 0.0005`, `maximum_rotation_radians = 0.0001` in [`edited_detail_v3.py`](../../../genie3d_api/surfaces/edited_detail_v3.py#L40-L44)), or unit-axis+radian rotation payloads. Furthermore, `SurfaceEditor.tsx` lines 158–175 expose `pin`, `refine`, `planarize`, `scale`, `symmetry`, and `radius` controls that are invalid for v3 bounded-edited-detail documents and must be gated out by representation dispatch.
3. **Incomplete Client Evaluator (No Hybrid Source/Detail Composition)**
   - *Current:* [`SurfaceView.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceView.tsx#L66) runs [`evaluate.worker.ts`](../../../genie3d-app/src/features/surfaces/evaluate.worker.ts) -> `NURBSSurface` on v1 `SurfacePatch[]`. Separately, [`subdivision/evaluate.ts:evaluateSubdivision`](../../../genie3d-app/src/features/surfaces/subdivision/evaluate.ts#L4-L46) evaluates a single v2 `SubdivisionDocument` cage (`positions`, `du`, `dv`, `normals`) from a `SubdivisionBasis`—and is not even wired into `SurfaceView.tsx`.
   - *Gap:* Neither client evaluator implements the Stage5h/5i hybrid composition ([`edited_detail_v3.py:_evaluate`](../../../genie3d_api/surfaces/edited_detail_v3.py#L200-L239)):
     - Immutable `source` anchor + `parent` base mesh (`_base_mesh`)
     - Per-chart native base evaluation (`positions`, `du`, `dv`) and rest->edited corotational frame transport `T` (`frames()`)
     - `fine = (parent - source) / g` (with exact `g == 0` zero-branch) and `detail = source - rest_native + fine`
     - `edit_delta = edited_native - rest_native + (T - I) * detail`
     - Local overlap normalization + global permission collar (`weights`) + source-locked exactness + `Float32` rounding parity check.
   - *Gap:* `SurfaceEditor.tsx` receives an entire baked GLB from `/surfaces/revise` and re-runs `inspectSurface` (`POST /surfaces/inspect`, [`SurfaceEditor.tsx:71-72`](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L71-L72)), which is incompatible with v3's immutable-parent + compact proposal document (`genie.bounded-edited-source-detail`) + basis/delta replay architecture.
4. **Revision Token Mismatch (`revision` int vs `parent_sha256` + `parent_revision=0` + `revision=1`)**
   - *Current:* Frontend sends only `base_revision: current.revision` (`number`) and `session` UUID ([`SurfaceEditor.tsx:69-70`](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L69-L70)).
   - *Gap:* [`edited_detail_v3.py:_tokens`](../../../genie3d_api/surfaces/edited_detail_v3.py#L196-L198) and [`synchronized_edit_v3.py:qualify`](../../../genie3d_api/surfaces/synchronized_edit_v3.py#L7-L14) require `(expected_parent_sha256, expected_revision)` plus verified `source_sha256`, `graph_sha256`, `binding_sha`, `profile_sha`, and `native_sha256`.

---

### L2 — Trajectory, Continuous Path-Clearance Preview & Rejection Feedback

**Requirement:** Honest provisional vs certified trajectory previews, Stage5j `synchronized_edit_v3` / `path_clearance_v3` integration, and clear UI rejection diagnostics.

1. **Unqualified Optimistic Drag Preview in `SurfaceView.tsx`**
   - *Current:* During gizmo drag, [`SurfaceView.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceView.tsx#L164-L168) calls `previewTransform(baseline.current, next)` and renders at `resolution: 2` (`#L62`) with zero domain bounds, zero frame-rotation/strain checks, and zero clearance/topology indicators. On `onMouseUp` (`#L169-L173`), `setDraft(undefined)` snaps the display **back** to the old `document` while `POST /surfaces/revise` runs synchronously (`busy = true`), showing only a generic spinner (`message` at `#L149`).
   - *Gap:* For v3, interactive drag preview cannot evaluate exact rational co-moving path clearance ([`path_clearance_v3.py:both`](../../../genie3d_api/surfaces/path_clearance_v3.py#L169-L178)) at 60 fps. As planned in [`06_STAGE5L_AND_STAGE6_PLAN.md`](06_STAGE5L_AND_STAGE6_PLAN.md#L41-L52), the UI lacks:
     - Explicit **"Provisional preview (unverified)"** state badge/overlay during drag and before qualification completes;
     - Client-side domain pre-checks (e.g., `maximum_control_displacement_extent_fraction`, `maximum_rotation_radians`) to visually clamp or flag out-of-domain handles before submission;
     - Candidate-vs-original comparison view after qualification (`Keep` / `Discard`) rather than snapping back or auto-committing.
2. **Trajectory Scope Boundary (Source-to-Candidate vs Parent-to-Candidate / Curved Drag)**
   - *Current:* [`synchronized_edit_v3.py:qualify`](../../../genie3d_api/surfaces/synchronized_edit_v3.py#L33-L34) certifies **linear interpolation from `source` to `candidate`** (`organic_v3.orientation_path(source, candidate)` and `path_clearance_v3.both(source, candidate, clearance_profile)`), and [`edited_detail_v3.py:validate_profile`](../../../genie3d_api/surfaces/edited_detail_v3.py#L38-L39) enforces `parent_revision == 0`, `revision == 1`, and `segment_policy == 'require-full-edit-no-damping'` (rejecting partial/damped edits).
   - *Gap:* Neither the frontend nor `routes.py` declares which trajectory is being certified, prevents chaining `0 -> 1 -> 2` proposals without re-certification, or exposes a trajectory contract selector/declaration. An arbitrary drag path from `parent` to `candidate` is **not** certified by `synchronized_edit_v3`.
3. **Opaque Rejection Feedback**
   - *Current:*
     - Backend [`routes.py:revise`](../../../genie3d_api/surfaces/routes.py#L126) collapses all `ValueError`/`KeyError`/`TypeError` into HTTP `409` (if `'revision changed'` in message) or `422` plain-text `detail`.
     - [`SurfaceEditor.tsx:77`](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L77) dumps `String(reason)` into a single `<p className="surface-error" role="alert">{error}</p>` (`#L187`).
     - [`client.ts:37`](../../../genie3d-app/src/features/surfaces/client.ts#L37) throws a string error on `!data.surface_report?.accepted`.
   - *Gap:* Structured v3 qualification failures from [`synchronized_edit_v3.py:qualify`](../../../genie3d_api/surfaces/synchronized_edit_v3.py#L35-L38) and [`path_clearance_v3.py`](../../../genie3d_api/surfaces/path_clearance_v3.py#L83, L99, L139) — such as unproven dyadic intervals (`unresolved.reason`: `'node-format-limit'` vs `'unproven-interval'`), Float32-only failures (`orientation_float32` / `receipts['float32']`), `visible_edit_extent_fraction` below floor, `maximum_tangent_stretch_deviation` / `maximum_frame_rotation_radians` domain exceeded, or protected ROI violations — have no structured error payload, face/region highlight, or user-meaningful explanation in the UI.

---

### L3 — History, Undo/Redo, Save/Reopen Persistence & Stale-Token Handling

**Requirement:** Transactional undo/redo, save/reopen round-trip of v3 projects/sessions, cancellation & disposal of cached arrays, and strict stale-token rejection.

1. **In-Memory Ephemeral `Session` & `_revisions` Do Not Survive Save/Reopen or Backend Restart**
   - *Current:*
     - [`routes.py`](../../../genie3d_api/surfaces/routes.py#L30-L42) stores `_revisions` only in process RAM (LRU capped at 1024 entries) keyed by `(session_uuid, doc['id'])`. `SurfaceEditor.tsx:25` generates a fresh `crypto.randomUUID()` on every modal mount.
     - `edited_detail_v3.Session` caches `self._charts`, `self._base_mesh`, `self._audits`, and disk artifacts under `self.root` (`output_dir`) in a single Python instance and requires explicit `.close()` ([`edited_detail_v3.py:180-182`](../../../genie3d_api/surfaces/edited_detail_v3.py#L180-L182)).
     - [`project_service.py`](../../../genie3d_api/project_service.py#L13, L299-L300, L352-L354) checks `PROJECT_CAPABILITIES['surface_controls'] = 1` and stores only `meshes[]` GLBs (`mesh_01.glb`, `edited_01.glb`) + optional `reconstructions/{id}/` folders (for Fusion). It has **zero support** for persisting GIG `IntentBundle`, `genie.source-detail-rest-atlas`, `genie.source-detail-atlas`, `genie.bounded-edited-source-detail`, `clearance` witnesses, or `source_audits` receipts.
     - [`useProjectStore.ts:saveProject`](../../../genie3d-app/src/store/useProjectStore.ts#L1053-L1110) and [`importProject`](../../../genie3d-app/src/store/useProjectStore.ts#L820-L833) only serialize/restore `mesh.blob` / `mesh.editedBlob` and `mesh.generation` JSON.
   - *Gap:* Saving and reopening a `.genie3d` project in a fresh session/process loses all v3 parent/graph/profile/witness provenance, making `Session.restore()` and stale-token validation impossible after reopen.
2. **Undo/Redo Semantics Mismatch (`restore` Document Replacement vs Single-Edit `0 -> 1` Contract)**
   - *Current:*
     - [`SurfaceEditor.tsx:32-38, 80-83`](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L32-L38, L80-L83) keeps a client array `history.current: SurfaceDocument[]` and implements `undo`/`redo` by calling `POST /surfaces/revise` with `{ kind: 'restore', state: history.current[target] }`. [`document.py:227-233`](../../../genie3d_api/surfaces/document.py#L227-L233) checks `state['id']` and `source_sha256`, copies `state`, and increments `revision` monotonically.
     - Outside `SurfaceEditor`, [`Viewport3D.tsx`](../../../genie3d-app/src/components/Viewport3D.tsx#L145-L150, L282-L285) uses `SceneHistory` (Three.js buffer snapshots) for sculpt/orientation edits, while `Keep version` (`Viewport3D.tsx:1555-1564`) appends a new `MeshVersion` to `useProjectStore.meshVersions` (where switching versions or navigating requires closing `SurfaceEditor` via `useProjectNavigationGuard` at [#L1292-L1308](../../../genie3d-app/src/components/Viewport3D.tsx#L1292-L1308)).
     - Meanwhile, `edited_detail_v3` only defines `parent_revision == 0 -> revision == 1` (`validate_profile` [#L39](../../../genie3d_api/surfaces/edited_detail_v3.py#L39)) and has no `restore` operation or multi-step undo/redo state machine.
   - *Gap:* Need a defined v3 undo/redo model: either revert to immutable verified `parent` (`revision = 0`) + store prior qualified `genie.bounded-edited-source-detail` proposal receipts for redo (re-verified via `Session.restore` + `synchronized_edit_v3` token checks), or explicitly bind monotonic session revision tokens so stale proposals from before an undo/reopen/project-switch cannot be re-applied.
3. **Stale-Token, Concurrency, Cancellation & Resource Disposal Gaps**
   - *Current:*
     - `SurfaceEditor.tsx` blocks concurrent requests only via React state `busy` (`if (busy || !current) return;`, [#L66](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L66)), and aborts `pending.current` on Close or unmount ([#L61, #L143](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L61, L143)).
     - However, in [`routes.py:revise`](../../../genie3d_api/surfaces/routes.py#L109-L125), `asyncio.to_thread(execute)` does **not** receive HTTP client disconnect / cancellation tokens; once `execute()` enters `_revision_lock`, it runs to completion and updates `_revisions` even if the client aborted (`pending.current?.abort()`) or switched projects!
     - On `rebuildSurface` abort, [`client.ts:24-27`](../../../genie3d-app/src/features/surfaces/client.ts#L24-L27) posts `/jobs/{job}/cancel` and `SurfaceJob.check_cancel` raises `RuntimeError`, releasing the hardware lock in `finally`.
     - If a backend `edited_detail_v3.Session` is created over HTTP, there is currently **no** session-close endpoint, idle/project-switch teardown hook, or `MemoryError`/allocation-failure propagation contract wired to `Session.close()` and frontend cleanup.
     - Additionally, `SurfaceEditor.tsx` does not check `documentSessionId` (from `useProjectStore`) on async responses, risking stale-project state pollution if a user switches projects or triggers `openProjectFile`.

---

### L4 — Export & Fallback Guarantees (`delivered.glb` Byte Identity & Portable Export)

**Requirement:** Unapproved real deliveries must guarantee `delivered.glb == original.glb` byte-for-byte; portable geometry exports must clearly distinguish baked triangle/CAD output from editable v3 projects.

1. **`delivered.glb` Byte Identity Is Not Preserved by Current GLB Re-Export Paths**
   - *Current:*
     - In [`finish.py:finish_mesh`](../../../genie3d_api/surfaces/finish.py#L14, L38, L43), when `report['accepted']` is `False`, `finish_mesh` returns the in-memory `mesh` object passed in (while saving `root / 'original.glb'` via `mesh.export(original)`).
     - However, callers immediately re-export that `mesh` through `trimesh`: [`jobs.py:30-31`](../../../genie3d_api/surfaces/jobs.py#L30-L31) runs `result.export(temporary); temporary.replace(target)`, [`batch_worker.py:120`](../../../genie3d_api/batch_worker.py#L120) runs `mesh.export(output)`, [`gen_runner.py:920+`](../../../genie3d_api/gen_runner.py) exports `mesh` to `out_path`, and [`fusion_engine.py:515`](../../../genie3d_api/fusion_engine.py#L515) exports `result_mesh.export(canonical)`.
     - Even worse, in [`jobs.py:24`](../../../genie3d_api/surfaces/jobs.py#L24), `source = load_mesh((self.directory/'input.glb').read_bytes())` parses and merges scenes via `trimesh`, and `result.export()` serializes a **new** GLB binary (different glTF JSON header/accessor layout/metadata -> **not byte-identical** to `input.glb` / `original.glb`).
     - Similarly, [`Viewport3D.tsx:openSurface`](../../../genie3d-app/src/components/Viewport3D.tsx#L1260) exports the live Three.js scene with `GLTFExporter` (`exportMesh('glb', true)`), which produces a brand-new GLB byte stream rather than the original `delivered.glb` bytes.
   - *Gap:* To guarantee `delivered.glb` byte identity when a v3 proposal is rejected or unapproved (`product_approved == False`), the job/pipeline layer must bypass `trimesh.export` and **atomically copy/serve the exact raw `original.glb` bytes** (verified by SHA-256), matching the Stage5d–5j diagnostic invariant (`sha256(delivered.glb) == sha256(original.glb)`).
2. **Export Pipeline Strips/Ignores v3 Data & Performs Unchecked Mutation on Non-GLB Formats**
   - *Current:*
     - [`export_service.py:ExportService.export_geometry`](../../../genie3d_api/export_service.py#L79-L144) checks only for `METADATA_KEY = 'genie_surface'` in GLB JSON extras (`#L84-L87`). For `fmt != 'glb'`, it pops `genie_surface`, multiplies by `calibration_meters(surface)` (`#L111-L114`), optionally runs `auto_level_to_bed` (`#L98-L100`) and `trimesh.repair` (`fix_normals`, `fill_holes`, `fix_inversion`, `#L117-L123`), and writes atomically (`tempfile.mkstemp` + `os.replace`, `#L130-L140`).
     - [`routes.py:bake`](../../../genie3d_api/surfaces/routes.py#L88-L100) pops `genie_surface` and exports a baked GLB.
     - [`Viewport3D.tsx:exportMesh`](../../../genie3d-app/src/components/Viewport3D.tsx#L289-L348) and [`nativeFbx.ts:collectFbxMeshes`](../../../genie3d-app/src/features/save-export/nativeFbx.ts#L37-L52) check only `object.userData.genie_surface`.
   - *Gap:*
     - None of `ExportService`, `/surfaces/bake`, `Viewport3D.exportMesh`, or `nativeFbx.collectFbxMeshes` recognize v3 (`edited_detail_v3` / `detail_atlas_v3`), read v3 `units.meters_per_unit` / `local_to_document` calibration, or guard against `trimesh.repair` silently altering a qualified v3 candidate mesh before export.
     - Export UI ([`SaveExportDialog.tsx`](../../../genie3d-app/src/features/save-export/SaveExportDialog.tsx), [`useProjectStore.ts:runExport`](../../../genie3d-app/src/store/useProjectStore.ts#L1155-L1223)) does not inform the user that exporting `.stl`/`.obj`/`.3mf`/`.ply`/`.fbx` or baked `.glb` produces a **non-editable** triangle mesh (no source-linked detail atlas or CAD/NURBS editability retained), nor does it block unapproved candidates from being exported as if they were final approved geometry without explicit user acknowledgment.

---

## 3. Concrete Stage5l Wiring Checklist (Summary by Layer)

| Layer | Existing Anchor | Concrete Gap to Close for Stage5l |
| :--- | :--- | :--- |
| **L0** | [`runtime.py:capabilities`](../../../genie3d_api/surfaces/runtime.py#L54), [`document.py:load_mesh`](../../../genie3d_api/surfaces/document.py#L167), [`SurfaceFinishToggle.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceFinishToggle.tsx) | Create explicit versioned representation dispatcher (`v1`, `v2`, `v3`), v3 capability & pinned `genie-subdivision.exe` SHA-256 reporting, and explicit project/asset opt-in + `product_approved` guard so unapproved real deliveries never auto-activate. |
| **L1** | [`edited_detail_v3.py:Session`](../../../genie3d_api/surfaces/edited_detail_v3.py#L151), [`routes.py`](../../../genie3d_api/surfaces/routes.py), [`subdivision/evaluate.ts`](../../../genie3d-app/src/features/surfaces/subdivision/evaluate.ts) | Implement `genie3d_api/surfaces/session_v3.py` bridging `Session` + `synchronized_edit_v3.qualify`; implement full client hybrid evaluator (source anchor + native basis + corotational transport + overlap/collar weights + locks + Float32 parity); align `SurfaceEditor` operations to `identity`/`translate`/`rotate`/`handle`. |
| **L2** | [`SurfaceView.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceView.tsx#L164), [`synchronized_edit_v3.py`](../../../genie3d_api/surfaces/synchronized_edit_v3.py#L7), [`path_clearance_v3.py`](../../../genie3d_api/surfaces/path_clearance_v3.py#L169) | Mark drag previews explicitly **provisional**; declare supported trajectory contract (`source -> candidate` linear vs parent/drag); surface structured rejection reasons (`unresolved` dyadic clearance, Float32 failure, frame/stretch domain, protected ROI) in `SurfaceEditor`. |
| **L3** | [`SurfaceEditor.tsx`](../../../genie3d-app/src/features/surfaces/SurfaceEditor.tsx#L22), [`useProjectStore.ts`](../../../genie3d-app/src/store/useProjectStore.ts#L794, L988), [`project_service.py`](../../../genie3d_api/project_service.py#L30) | Persist GIG + rest/parent atlas + bounded edit receipts in `.genie3d`; define v3 undo/redo over immutable parent + verified proposals; enforce `(parent_sha256, revision, source_sha256, graph_sha256)` stale-token rejection; wire HTTP cancel, project-switch guard, and `Session.close()`. |
| **L4** | [`finish.py`](../../../genie3d_api/surfaces/finish.py#L9), [`jobs.py`](../../../genie3d_api/surfaces/jobs.py#L17), [`export_service.py`](../../../genie3d_api/export_service.py#L54), [`nativeFbx.ts`](../../../genie3d-app/src/features/save-export/nativeFbx.ts#L37) | Guarantee raw byte copy `delivered.glb == original.glb` when unapproved/rejected (no `trimesh.export` round-trip); add v3 calibration/bypass-repair handling in `ExportService` & `nativeFbx`; report baked triangle export vs editable v3 project distinction in export UI. |
