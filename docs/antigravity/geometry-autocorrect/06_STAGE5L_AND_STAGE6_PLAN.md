# Stage5l editor and Stage6 product integration

These are proposed remaining stages. They are not claims that the current v3 pipeline is already wired into the app.

## Stage5l — Make the actual hybrid representation editable

### L0: Declare document and evaluator boundaries

Owner: client/document specialist.

Inventory legacy v1 documents, v2 subdivision documents, GIG bundles, source-detail parents and bounded edited-detail proposals. Design explicit representation dispatch and version checks. Keep old loaders working; reject unsupported formats with an understandable message.

Specify where original bytes, ordered mesh identity, graph/frame/calibration, native bases, dense residual/detail arrays, overlap weights, permissions, evaluator identity and parent/revision tokens live. Define ownership and lifetime, rather than duplicating unbounded hidden copies.

The GIG remains an evidence/permission document. It must not be cast into a v1 patch document. A native cage alone does not contain the full hybrid source/detail result.

Deliverable: a versioned document/evaluator contract and representative fixtures.

### L1: Implement full client replay before editor polish

Owner: client evaluator specialist.

Existing TypeScript comparisons exercise coarse SubD cages at two grid scales. Implement and compare the entire hybrid composition: source anchor, native base evaluation, residual/detail transport, local overlap normalization, global collars, exact locks and final export rounding.

Compare client results to independently reconstructed backend arrays on:

- Retained mechanical/organic/mixed fixtures where applicable.
- Real panda/car parents without claiming new real quality from replay.
- Both fresh Stage5j families.
- Zero global weights, tiny positive collar weights, uncovered vertices and overlapping charts.
- Identity, translation, rotation, handle and corruption/stale-version controls.

Declare precision, tolerance and identity requirements explicitly. Do not replace source-exact locks with a global approximate comparison. A visually similar screenshot is not enough for persistence parity.

Deliverable: full hybrid numerical parity and actual worker/browser replay evidence, separately from UI acceptance.

### L2: Define edit trajectories and revisions

Owner: backend edit-contract specialist, reviewed independently.

Stage5j certifies straight source-to-candidate paths. An editor needs the path the user actually invokes. Declare:

- The committed parent and proposed endpoint.
- Whether the preview is sampled, certified or merely provisional.
- Parent-to-candidate straight moves versus rotation trajectories or arbitrary drags.
- Revision sequencing, stale responses, graph/profile changes and source identity.
- Atomic commit after verification, with exact previous state retained on rejection.
- Undo/redo semantics and how the restored state is verified.

Do not silently compose revision 0-to-1 proposal documents into an arbitrary chain. Do not assume source-to-final safety proves parent-to-final or a curved drag path. Choose a bounded supported interaction and certify that contract first.

If a preview cannot be certified at interactive speed, keep it explicitly provisional and run final qualification before commit. This is a proposed UX/architecture choice that needs a concrete contract, not an existing capability.

### L3: Build transactional interactions

Owner: editor specialist after L0/L1/L2 contracts stabilize.

Provide understandable controls for region permission/protection, candidate inspection and bounded edits. Keep source and candidate identity visible to the state machine. Handle:

- Cancel during evaluation, audit, transport, save and export.
- A new user edit arriving before an old worker response.
- Tab/project change while computation is active.
- Stale parent/revision after undo, reopen or another edit.
- Failure after preview but before commit.
- Actual allocator/native worker failure.
- Closing/disposal while a Session owns cached arrays.

No failed or stale result becomes the active model. Closing a Session releases its owned references. Host memory is not an admission or quality threshold.

Deliverable: real interaction tests and a human-inspected workflow, not only isolated evaluator tests.

### L4: Persistence and portable export

Owner: document/persistence specialist.

Round-trip an entire v3 project in a fresh process/session, not just one control JSON file. Verify original source binding, graph, frames, units, parent/revision, protected arrays, bases/detail, operation and exported geometry.

Define the relationship between editable project data and exported triangle/CAD assets. An export can preserve rendered geometry without retaining editability; report that distinction. Do not promise exact CAD/NURBS conversion from a source-linked dense-detail atlas.

Retain compatibility with existing project history and export consumers. Missing dependencies, corrupted arrays, altered source and unsupported evaluator versions must fail safely.

### L5: Editor stage exit

Require full client/backend hybrid replay, declared trajectory certification, transactional history/cancel behavior, fresh reopen/export, explicit cache disposal, stale/corruption negatives and actual browser/editor evidence. Keep real-quality approval inherited only from the exact corresponding Stage5k case/configuration.

## Stage6 — Integrate the qualified capability into Genie3D

### I0: Reuse existing orchestration

Inspect [surface jobs](../../../genie3d_api/surfaces/jobs.py), [routes](../../../genie3d_api/surfaces/routes.py), [finish](../../../genie3d_api/surfaces/finish.py), project state/history/export consumers and the existing generation/Fusion/batch lifecycle before edits.

Add explicit v3 strategy/representation dispatch with capability reporting. Reuse the current ownership/cancellation/job infrastructure. Do not introduce a second unsynchronized scheduler or load competing GPU models to run geometry.

Read [operations](../../agent/OPERATIONS.md) before launches. Launchers can stop processes; they are not documentation checks. A future integration task must define exactly which process may restart.

### I1: User-facing workflow

Proposed flow:

    Inspect original -> identify editable/protected regions
        -> request bounded correction
        -> compute and qualify candidate
        -> compare with original
        -> Keep or Discard
        -> persist history and allow reopening

User-facing language should explain a meaningful choice: which region changes, which details stay protected, whether an improvement is approved or still under review, and why a proposal was rejected. Keep witness/profile hashes and solver diagnostics in optional inspection.

Preserve the original by default. A completed job is not automatically an accepted geometry result. An unapproved real candidate can be available for inspection while the active asset remains unchanged.

### I2: Integration acceptance matrix

Exercise:

- Manual imported mesh and generated mesh.
- Legacy surface feature disabled/enabled.
- The exact qualified v3 strategy.
- Generation output handoff and source ownership.
- Fusion output/reference frames and appearance.
- Batch item isolation, queue lifecycle and cancellation.
- Project switching, save/reopen and history.
- Appearance/material/UV compatibility and export consumption.
- Unsupported geometry, stale source/graph, invalid input and actual OOM/native failure.

Do not infer appearance preservation from unchanged vertex positions alone: topology, UVs, normals, material bindings and coordinate frame also matter. The present prototype mostly establishes geometry contracts, so map these consumers explicitly.

### I3: Deployment and compatibility

Development-backend source changes, app activation and packaged distribution are separate acceptance steps. Verify the actual runtime/native dependencies, capabilities, source preservation and schema handling of the target package. Do not claim an installed release was updated from a source-only check.

Document resource behavior and actual failure handling on the intended hardware. Keep the user's RAM policy. CPU time, bounded algorithmic work, native process ownership and GPU VRAM are legitimate engineering concerns; guessed host-RAM floors are not.

## Product exit criteria

The final feature needs evidence-supported correction, independent quality within the declared supported domain, full preservation/geometry validation, a complete editable document/client contract, transactional review/history/persistence and compatible generation/Fusion/batch/export integration.

Automatic semantic correction, general CAD conversion, arbitrary topology change and unrestricted editing remain separate capability claims. Scope expansion must be explicit, with its own cases and acceptance criteria.
