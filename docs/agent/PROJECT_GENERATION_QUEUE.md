# Project sessions and held generation

New project retains the current document and opens a composer. While generation
is active, the existing glass menu offers Simultaneous generation and Queue after
all is generated. Queue is the default. The current interactive pipeline is
exclusive, so simultaneous execution has a truthful unavailable explanation;
GPU/RAM utilization is not used to pretend that concurrent execution is supported.

The sidebar shows open unsaved sessions before their first result, a small ring
for running work, and On hold for queued work. Queue appears beneath New project
only while requests wait. Its numbered entries return to the originating project
or cancel that queued request. The visible held workspace has a cancellation
control. Creating a composer alone does not submit a job.

## Ownership and scheduling

- `features/projects/projectSessions.ts` owns independent document stores,
  workflow state, submission epochs, provenance, progress and runtime leases.
  `createProjectStore` creates real per-store action closures. Never copy actions
  from the visible singleton: their closed-over setters would target the wrong
  document. Only document data is synchronized with the visible editor.
- Generation handlers capture their originating session before asynchronous work.
  Mesh results, concept results and errors return there even after project
  switching. The existing editor preservation guard protects edits on session
  navigation. Saved-project library entries return to a matching open session.
- `generationQueue.ts` holds FIFO leases from submission through terminal result
  handoff. Prompt, mesh, photo reconstruction, cached Fusion, reference reroll and
  initial single-image preparation share scheduling. Backend ownership also
  covers existing batch groups between worker stages. Active work is not released
  by queued cancellation or a broken event connection.
- A read-only `GET /generation/availability` checks existing owners/locks without
  initializing models or reading host-RAM capacity. Older installed backends use
  their existing health/batch summaries. Submission locks remain authoritative;
  explicit busy rejections requeue the exact request. Ambiguous transport loss
  does not automatically resubmit a mesh request.
- `ProjectJobObservers` remain mounted independently of the visible editor,
  reconnect explicitly, and distinguish a missing optional identity endpoint from
  a genuinely missing job. ProgressOverlay retains its presentation; the session
  observer owns terminal handoff and lease release.

## Persistence and limitations

Open sessions and held requests are session-only. They do not survive a renderer
crash or reload. Existing generated backend artifacts and explicit project saves
retain their existing disk persistence. Browser unload protection includes all
sessions. Native close reviews unsaved projects with the existing save guard,
then uses its explicit Keep app open / Close and stop variant for unfinished work.
Cancelling either guard leaves the work intact.

True simultaneous interactive inference is not implemented or qualified. Existing
batch parallel qualification does not authorize it. A future implementation must
provide independent model/device ownership before enabling the menu option.
No host-RAM threshold or quality reduction was added. Existing batch/cutter/
material tool internals retain their own processing and recovery contracts.

## Verification

See [owned task](tasks/2026-11-21-project-generation-queue.md) for dated commands,
failed diagnostic attempts and final evidence. The maintained actual-App browser
diagnostic is `scripts/diagnostics/project_generation_queue_verify.mjs`; it uses
synthetic assets and intercepted API/native adapters, with a private Vite cache
and filesystem watching disabled to isolate concurrent development.
