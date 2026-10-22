# Batch Processing and group projects

Batch Processing is a separate workspace for independent objects. Each image
becomes one Hunyuan3D 2.1 model. Each prompt variation generates one concept,
isolates its subject with the existing BiRefNet path, then generates one model.
Fusion 2.5 continues to reconstruct one object from multiple photographs.

## Use

Choose **Batch processing**, the first option in the start composer's Connections
(plug) menu, or open it from navigation. The plug becomes a selected pill that
reopens the existing popup, with no hover animation or internal divider. Its heavier
cross clears the selection
and restores the round Connections button. Clearing selection does not cancel
processing or discard the selected group. Closing the
popup keeps the selection for the current app session, including composer remounts.
While selected, the existing omnibox shows “One picture, one model” guidance and
directs image/folder selection to Batch processing. Ordinary animated prompt ideas
and their Tab shortcut are paused until the selection is cleared.
The top-right **Batch processing** button also opens the existing popup and stays
available during the UX/UI transition. Name a group,
choose image files/a folder or enter one prompt per line, then choose generation
settings. A common variation count applies to all prompt lines; `3 | A brass
compass` overrides the count for that line. Variations receive distinct recorded
seeds. CADFit and UV textures are optional and default off.

Connections rows have consistent left-aligned wireframe icons. Batch uses three
stacked cubes, also shown in its selected pill, drawn as a small rounded SVG with
a slightly heavier stroke.

Creating a group copies inputs one at a time and starts processing. The app
shows counts and overall/per-item progress, a gallery of source-subject previews,
and 48 items per page. Open a completed child in the normal editor to inspect its
3D result, or download its GLB. Browsing a group preserves the current editor
session; opening a child uses the existing unsaved-changes guard. Closing the
batch browser leaves processing running. Closing the application stops owned
workers; unfinished active groups are rediscovered on the next backend startup.

## Storage and recovery

Groups live in `Documents/Genie 3D/Projects/Groups/<group UUID>/`. The display name
is independent of the UUID directory. Each group contains:

- `group.genie3d-group.json`: atomically published versioned metadata/settings.
- `queue.sqlite3`: transactional, indexed item states, seeds, attempts and result identities.
- `items/<item UUID>/`: copied input and separate `attempt-NNNN/` directories.
- A successful attempt contains `source.png`, `mask.png`, a bounded source preview,
  `model.glb`, `project.genie3d`, and a result/hash record.

Child projects use the existing v2 ZIP64 format with source, concept/mask, mesh,
seed/settings and batch provenance. The saved project is independently editable.
Normal valid edits to it survive batch recovery. The generated GLB remains a
separate artifact; recovery validates it against the recorded hash. Attempts
never overwrite earlier attempt directories. Root Projects lists the group as
one collection instead of flattening every opened child into recents.

An OS-owned `.scheduler.lock` lease admits one backend writer per group; a second
backend may inspect the collection but cannot reclaim or cancel its live work.
The OS releases this lease when the owning process exits.

Individual failures do not discard completed children or stop later items.
**Cancel remaining** cancels active workers and pending items; **Resume unfinished**
restarts interrupted/cancelled items from their beginning. **Retry failed items**
also requeues failures. Completed validated children are skipped. A missing or
invalid completed artifact is requeued; a merely edited valid child archive is
preserved. `COMPLETED` means the queue finished, and may include failed items;
the UI always retains their counts/errors. No mid-diffusion continuation is claimed.

SQLite and the header are local portable collection files. Copy the whole group
folder while it is idle to preserve its children and journal together. No new
combined project archive or group rename/delete operation is introduced.

## Hardware ownership

Tandem completes one item's inference, validates/saves its GLB and project,
exits its disposable process tree, then releases its reservation before the next
item starts. Interactive concept/mesh/segmentation and prewarm work share the
same API arbiter; interactive model work requires an exclusive reservation.
Batch workers use explicit CUDA visibility and bounded CPU pools. Idle queue
inspection uses `nvidia-smi` when Torch is not already imported, avoiding a model
runtime import just to inspect hardware. Only existing model owners are unloaded.

Parallel supports up to eight requested workers, including multiple workers on
one GPU. Manual override changes the requested count, not admission. Each new
worker needs its conservative RAM/VRAM envelope plus 2 GiB free system RAM and
512 MiB free GPU memory. Outstanding reservations are also accounted for, so two
starts cannot spend the same free capacity. Higher resolution, UV painting and
prompt reference models increase the envelope. Insufficient resources leave
items queued with a reason/toast. Resource failures reduce that run to tandem
without lowering quality settings. Missing model/dependency preflight pauses
the group before it repeats the same setup failure across the dataset.

Automatic parallel recommendations remain one worker without a successful real
concurrent qualification for the exact settings, hardware and runtime code. The diagnostic's
explicit `--qualify` flag can record a matching successful measured profile; no
synthetic test enables it. Live admission still applies to qualified hardware.

## API

- `POST /batches`: create a draft group from name, `input_kind`, settings, mode,
  requested workers/manual override, and optional `{prompt,count}` definitions.
- `POST /batches/{id}/images`: one bounded image upload into a draft image group.
- `GET /batches`: recent group summaries. `GET /batches/{id}?offset=0&limit=48`:
  summary and a bounded item page (maximum 100).
- `POST /batches/{id}/start`, `/resume`, `/cancel`, `/retry`: queue controls.
- `GET /batches/capacity`: setting-specific recommendation and live memory snapshot.
- `GET /batches/{id}/items/{item_id}/{preview|glb|project}`: controlled artifacts.

PNG/JPEG/WebP intake is limited to 32 MiB and 32 megapixels per image. Inputs
are copied through bounded uploads rather than decoded as a dataset. Prompt
definitions allow 1–10,000 variations each and up to 100,000 total items per group.
The SQLite journal/paged UI support thousands of items without loading all model
or image payloads. Existing generation/reconstruction APIs stay compatible.

## Verification and limits

Focused checks cover a 5,005-item queue, distinct seeds, atomic claims, restart,
edited/missing artifacts, failures/retry, cancellation, concurrent reservations,
single/multiple GPU assignment, dependency pauses, standard-project packaging,
HTTP intake/assets, and existing Fusion/library behavior. Real subprocess tests
exercise the allowlist, environment and process cleanup; inference substitutions
are explicitly labelled in tests.

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_batch_processing tests.test_generation_lock_ownership tests.test_generation_lifecycle tests.test_isolated_worker tests.test_fusion_routes tests.test_memory_cleanup
node --test --test-isolation=none genie3d-app/tests/batch-processing.test.mjs genie3d-app/tests/project-library.test.mjs genie3d-app/tests/library-browser-controls.test.mjs
npm run build --prefix genie3d-app
.\venv\Scripts\python.exe scripts/diagnostics/batch_smoke.py --output output/verification/batch-NEW-ID --mode tandem --steps 10 --resolution 128
```

The smoke diagnostic creates two fresh synthetic masked block inputs and real
Hunyuan inference, saves memory/artifact reports, and never lowers guards. A
resource-blocked run exits nonzero. Real prompt/segmentation/optional finishing
quality and native visual acceptance require separate qualification; injected
tests do not certify those. Current reduced-run evidence and remaining limits
are recorded in the [owned task](tasks/2026-10-22-batch-group-project.md).

October22 reduced real tandem trial `batch-real-20261022-b` passed two items in
349.59 seconds at10 steps/128 resolution. Peak sampled process-tree RSS3.07GiB,
minimum free system RAM3.18GiB and GPU memory5.71GiB. Both saved projects passed
normal HTTP project loading and artifact hash readback. The parallel diagnostic
could not admit two workers on current headroom and started no inference; it
enabled no qualification profile. These are geometry/packaging checks on two
synthetic masked inputs, not production-quality or real prompt acceptance.

Frontend build is separate from rebuilding the packaged native application.
Existing API processes must restart normally before they serve new routes. No
launcher or user-app restart is part of the batch source implementation.
