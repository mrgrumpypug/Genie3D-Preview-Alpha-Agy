# Batch Processing and group projects

Running generation thumbnails follow the shared filmstrip rule: one centered glass pill containing only the percentage. `ThumbnailProgressPill` shares the main viewport material; batch progress is converted from 0–1 to 0–100. Queue details and non-running status labels retain their existing behavior. [Task and checks](tasks/2026-11-21-filmstrip-loading-pill.md).

The omnibox Batch processing menu item and selected pill use the user's open six-egg carton reference as an SVG, with heavier outlines for menu size and the same inherited foreground color as neighboring icons. [Icon task](tasks/2026-11-16-omnibox-batch-icon.md).

**Current user RAM policy:** [RAM_POLICY.md](RAM_POLICY.md) supersedes older fixed host-RAM safety floors here. Batch RAM-envelope admission and the generic 2 GiB reserve have been removed; [runtime verification](RAM_RUNTIME_FIX_2026-11-11.md). Only explicit reservations for known workloads qualify; GPU admission, worker ownership and chosen concurrency are separate. Earlier blocked-run receipts below are historical.

Titlebar Back/Forward now navigates composer ↔ retained review ↔ existing queue. It never submits or starts a batch. The old review Back button is removed; review entry focuses its workspace container. Returning to the composer retains staging, selections and the draft, and pauses new preparation admissions. Active submissions and unfinished manual/sheet selection block navigation. [Stage-navigation task](tasks/2026-11-08-titlebar-stages.md).

Batch Processing is a separate workspace for independent objects. Each reviewed
subject becomes one Hunyuan3D 2.1 model. Each prompt variation generates one concept,
isolates its subject with the existing BiRefNet path, then generates one model.
Fusion 2.5 continues to reconstruct one object from multiple photographs.

## Character sheets (October 29)

The omnibox Batch review automatically checks uploaded images for multiple subjects
before preparing cutouts. Existing BiRefNet foreground prediction feeds bounded
layout analysis; transparent inputs use their alpha. Separate characters/poses become
individual review items in reading order. Single-subject images keep their full
framing. This targets separated subjects on neutral backgrounds, not arbitrary crowded
scenes or automatic multi-view reconstruction.

**Sheet regions** opens the original with numbered boxes. Adjust bounds numerically,
redraw a box, add a missing subject, exclude/remove regions, or keep the sheet as one
image. Cancel leaves existing selections intact. Apply preserves masks for unchanged
regions; explicitly confirmed **Detect again** replaces them. Crop preparation uses
the existing lasso/Auto Select controls. Empty or incorrectly sized masks are errors,
not ready items. EXIF orientation is normalized when needed. One sheet admits at most
100 proposed regions; the existing collection limit remains 100,000 models.

Detection and preparation are serialized and use existing hardware ownership.
Resource refusal pauses detection for correction/retry or exclusion. Start still
requires all included cutouts. Tandem remains the default, and parallel capacity,
quality settings, cancellation and recovery rules are unchanged.

At Start, each original sheet is stored once by content hash in `sheets/`. Child
inputs contain matched cropped source/prepared PNGs, an integrity receipt, and
`sheet.json` with original hash, bounds and extraction version. Child project mesh
generation metadata retains that provenance; the independent child archive includes
its cropped source, while the whole original remains in the group. Stable upload IDs
make acknowledged and interrupted uploads retryable without duplicate jobs. Drafts
remain session-only. Prompt-created sheets are not implemented, but the image-based
detector can accept them later.

Additive endpoints: `POST /batches/detect-sheet` returns oriented dimensions, EXIF
orientation, region boxes, warnings and version. `POST /batches/{id}/sheets` saves the
immutable original and returns its hash. Existing `/images` accepts optional
`upload_id`, `sheet_id`, `bounds` and `extraction_version`; legacy callers remain valid.

Evidence: four supplied sheets yielded 9/6/6/5 regions using actual foreground masks;
26 real per-region cutouts were inspected. Focused backend/frontend and actual React
browser fixture checks cover correction, source preservation, idempotency and normal
child project packaging (geometry substituted in unit tests). Actual 3D sheet-batch
and parallel qualification remain unrun: live capacity reported zero admitted workers
at 5,887 MiB available RAM against the 6,144 MiB minimum. No guard was lowered.
See [task](tasks/2026-10-29-batch-character-sheets.md). The new routes require a normal
API restart; this task did not restart the running application or rebuild the native
installer. Existing legacy batch popup retains its one-file-per-item intake.

## Use

The sidebar has no Batch processing shortcut; use the start composer to enter Batch.

Choose **Batch processing**, the first option in the start composer's Tools
(plug) menu to activate the omnibox batch input. The plug becomes a selected pill
that retains the Tools menu, with no hover animation or internal divider.
Its heavier cross clears the selection and restores the round Tools button.
Clearing selection does not cancel processing or discard a draft/group.
All selected tools use a plain text placeholder. Batch shows “Drop images or
describe the models you want to create”; there is no central “or”/shortcut row.
Use **+ → Pick multiple images** or **+ → Choose a folder** to add files.
Images/folders/drops/paste stage in the omnibox until the original round arrow
or Enter opens batch review. Submitting text with Enter or the arrow first opens
an anchored glass context menu: **Auto** or **Manual**, retaining descriptions of
each choice. Auto uses clear requested quantities such as “Create 5 robots”,
“three variations”, or “iterations: 8”. Missing or conflicting quantities open a
compact centered glass **How many iterations?** popup with an empty focused input.
The input accepts whole numbers from 1–10,000 (the existing per-prompt API limit);
invalid explicit quantities open the same popup for correction. Close, Escape and
outside dismissal retain the count draft for the same source prompt; editing the
prompt resets it. Resolving the count opens the same editable popup as Manual,
prefilled by the new local text planner with distinct subject-derived prompt
combinations. Its Variations menu fixes or randomizes inferred attributes; row
reroll/lock controls and automatic locking of edits keep the list adjustable.
Reopening the same idea retains this Auto draft, including manually added rows.
Proceed opens existing review with one independent prompt per variation; it does
not start reference or mesh generation. Quantity recognition covers common English
request forms; ambiguous requests ask for a count. [Count task](tasks/2026-11-21-auto-batch-iterations.md),
[local planning contract and checks](AUTO_BATCH_PROMPTS.md).
Manual opens a larger centered glass popup with a numbered list,
no dividers, and a right-side pen on row hover/keyboard focus (always visible for
touch). Each input line seeds one prompt; click the row/pen to edit inline. Enter
or blur saves, Shift+Enter adds a line, and Escape cancels the active edit. Add
prompt appends an editable row. Close/Escape/outside retains the session draft;
reopening from the same source text retains edits. Editing the source text seeds a
fresh list the next time Manual opens. This popup does not start a batch.
The bottom-right **Proceed** arrow opens review. It matches
the omnibox's36px gradient/glow/hover, skips empty placeholders, and opens the
existing batch review without starting processing. Edited rows retain literal text,
newlines and duplicates. The arrow is disabled if all rows are blank.
[Editor task](tasks/2026-11-21-batch-custom-prompts.md), [Proceed task](tasks/2026-11-21-batch-prompt-proceed.md).
Escape/outside dismissal of the chooser retains the text, reopening retains the choice,
and editing the text or changing the selected tool resets the choice. Shared icon
rows, glass, keyboard controls and focus styles match the multi-image chooser.
[Task and checks](tasks/2026-11-21-batch-prompt-choice.md). Ordinary animated prompt ideas
and their Tab shortcut are paused until the selection is cleared.

**Advanced photogrammetry** (formerly Multiple image generation) is a selectable
tool with the same pill, menu and clear behavior. Selecting it does not open a file
picker. Its placeholder asks for photos of the same object from different angles;
it needs 2–20 photos and continues to the existing photo-review/reconstruction flow.
It does not accept a text-only generation request or fall back to single-image
generation when only one photo is staged.

Multiple images or a folder added without a tool open an anchored glass Tools menu
asking how to use the inputs: separate models via Batch, or one object via Advanced
photogrammetry. Dismissing the menu retains the files; Continue reopens the choice
without submitting. Choosing Batch transfers unassigned files into its retained
draft. Unassigned collections are not cut down to the photogrammetry limit;
collections over 20 disable that choice and can still proceed through Batch.
An ordinary single-image input keeps its direct route. Tool drafts remain separate.
The + menu and chooser share the existing glass surface, icon rows and focus styles;
keyboard arrows/Home/End navigate, Enter selects, and Escape restores trigger focus.
[Implementation and checks](tasks/2026-11-16-omnibox-tool-selection.md).
The top-right **Batch processing** button also opens the existing popup and stays
available during the UX/UI transition. Name a group,
choose image files/a folder or enter one prompt per line, then choose generation
settings. A common variation count applies to all prompt lines; `3 | A brass
compass` overrides the count for that line. Variations receive distinct recorded
seeds. CADFit and UV textures are optional and default off.

## Review workspace

The new review uses a large inspect-only image preview with pan/zoom/Fit, a bottom
Fusion-style centered numbered filmstrip and a collection-grid toggle. Exclude/Include
in the toolbar or grid checkboxes control inclusion; selecting
a grid thumbnail returns to its large preview. Both views page 48 items, with only
visible local thumbnails decoded through a shared two-task queue. File references
remain undecoded until previewed or prepared. Batch intake and prompt typing do not
rename or stage camera views in the single-object project.

Batch and the existing image editor share `ViewportZoomControl`: the compact
percentage dropdown, percentage presets, Fit to View/Width/Height and Actual Pixels.
Percentages reflect image pixels; Fit to View follows viewport size. Batch does
not add a separate minus/plus/Fit control row.

Prompt review uses a composer and prompt-card strip. Add/edit/remove prompts and
set each variation count. Both inputs share Fusion's toolbar/sidebar layout values,
model field, geometry controls, pipeline switches and original global button styles.
All settings apply to the batch. Collection name lives in the settings **Menu**;
Pipeline options and Processing expand for their controls. The count stays on Start,
pagination appears only beyond one page, and setup has no explanatory banner/footer.
The sidebar becomes a keyboard-contained Settings overlay below 900px. Start stays
anchored to its footer. Image review automatically isolates subjects serially using
Fusion's hardware-reserved noninteractive selection endpoint. Existing PNG cutouts
are retained through the same shared helper in both modes. Completed selections
reuse exact source File identity in a session cache capped at 20 cutouts / 32 MiB;
manual Auto Select always requests a fresh selection. Small reviews (at most 20
images and 32 MiB of retained prepared files) avoid serial disk writes. Larger
collections spill cutouts into draft-owned OPFS files. Manual Auto Select and
lasso requests run next after the current serial request, ahead of queued images.
Failed subjects can be retried or
excluded; resource/storage failures pause new preparation starts. Start batch waits
for included subjects and remains a separate explicit action for 3D generation.

Fusion is the reference for shared review UI. Both screens use the same subject
tool rail and status row; Batch has the same grey image backing and neutral numbered
thumbnail badges. Reselect / Circle to select draws on the original image and sends
the existing lasso request, including correct coordinates after zoom/pan. Cancel or
Escape leaves the existing cutout intact. Batch keeps its input tabs, grid,
inclusion controls and processing options. Its overlay hides the underlying editor
so the underlying editor does not overlap the review toolbar. Settings use the same
resolution / Hunyuan generation separation as Fusion.

These changes remove extra preparation work and queue delay; they do not establish
a measured real-GPU speedup. Both modes use the same BiRefNet endpoint and its
existing per-request model release policy. Fusion can also reuse its prepared
reconstruction selection on entry. New File instances are deliberately not cache
hits, even if they share a filename. Real photo timing/native acceptance remains open.

Back to input retains the draft and selection in the current app session; **Return
to batch review** reopens it. Returning to the omnibox retains images; its next
Proceed reconciles the staged image list while preserving prepared subjects. Drafts
are not persisted across application restarts. Starting creates the durable server
group, copies included originals and prepared subjects serially, then starts its
existing queue. The optional `prepared` multipart field is backward compatible;
the updated API validates dimensions/nonempty alpha and records both input hashes.
Workers verify that receipt before reusing the subject, preserving original child
project provenance. Restart the API normally to load this additive intake support.
OPFS draft directories are removed on draft replacement/unmount; an abrupt renderer
termination can leave temporary cache files, but drafts are not recovered from them.
Progress,
item states, cancellation, resume/retry and Open in editor remain in this layout.
The corner button/navigation keep access to the original popup and saved groups.

The unchanged preview endpoint can now serve the current attempt's bounded PNG
before model completion. Prompt concept and isolated-subject previews are published
atomically; each stage changes the preview URL cache key. This backend enhancement
requires the updated API on its next normal start; no backend restart was performed
for the UI implementation.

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
worker needs its GPU envelope plus 512 MiB free GPU memory and an available
explicit worker slot. Outstanding GPU reservations are accounted for, so two
starts cannot spend the same GPU capacity. Host-RAM estimates are informational.
Higher resolution, UV painting and prompt reference models increase GPU demand.
Insufficient GPU capacity or unavailable worker slots leave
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
