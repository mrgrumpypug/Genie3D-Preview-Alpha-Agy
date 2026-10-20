# Genie3D Preview Alpha

## Repository ownership

The active application is **Genie3D Preview Alpha**. Its private source repository is
[mrgrumpypug/Genie3D-Preview-Alpha](https://github.com/mrgrumpypug/Genie3D-Preview-Alpha),
with local/remote development on `main`. The working folder remains
`C:/Genie3D_TREE3_TEST`: changing its name while interpreters, build watchers and the
desktop are using it would require a separate relocation/rebinding step.

This checkout has a physical `.git`, no shared Git common directory, and no linked
runtime/model directories in the October 18 full inventory. All four configured
application dependency/output paths resolve inside this workspace. The old repository
is retained as remote `legacy`; its old branches and the local preservation history
remain intact. The new `main` starts from the reviewed current source tree, without
importing the 864 MiB historical preservation pack. Never push `--all` or `--mirror`:
those options would publish local recovery/snapshot branches too.

Git mirrors **source**, not every byte on this computer. Configuration, model weights,
Python/Node/Rust installations, personal projects/photos and generated assets are
deliberately excluded. They need separate recovery/download paths below.

## Storage contract

| Path | Purpose | Git / removal policy |
| --- | --- | --- |
| `genie3d-app/src`, `src-tauri/src` | React UI and native Rust shell | Tracked, authoritative |
| `genie3d_api` | API, model orchestration, memory lifecycle | Tracked except model caches |
| `scripts/distribution/vendor` | Reviewed Hunyuan/DA3 source snapshots, provenance and two native wheels | Tracked; restore code from here, not another checkout |
| `scripts/distribution/{model-lock,runtime-lock}.json` | Pinned download URLs/revisions, lengths and hashes | Tracked; install dependencies using these |
| `models/manifests` | Optional model catalog and installation definitions | Tracked; catalog entries are not qualified features |
| `Hunyuan3D` | Development Hunyuan source/native extensions | Local physical directory; reviewed source is preserved in vendor snapshot |
| `Hunyuan3D-weights/tencent/Hunyuan3D-2.1` | Required Hunyuan shape checkpoint | Local download; never delete as a build cache |
| `models/DepthAnythingV3` | Development DA3 source | Local physical source; reviewed snapshot tracked |
| `models/weights/da3-base` | Required photo camera/depth weights | Local download |
| `models/weights/*` | Optional concept-generation/other model weights | Preserve until individually classified and recoverable |
| `genie3d_api/models/birefnet`, `models/sam2` | Segmentation caches | Local download; verify pinned files before reuse |
| `venv` | Development Python packages | Local; base Python 3.14.6 remains an external prerequisite |
| `genie3d-app/node_modules`, `src-tauri/target` | JS dependencies and native build output | Regenerable, but inspect active process/build ownership before cleanup |
| `distribution/stage*` | Weight-free sealed installer input snapshots | Generated; keep the qualified current stage, never reuse a dirty stage |
| `distribution/qualification-20261017-a` | Independent installer runtime, downloaded models and test output | 23.07 GiB; qualification evidence, not yet approved for deletion |
| `output`, `Genie3D-Companion` | Projects/media/generated meshes and companion data | Personal data; not a disposable cache |
| `output/verification` | Saved verification outputs and evidence | Preserve unique results/project inputs |
| `output/experiments/cadfit-{source,runtime}` | Live optional CADFit dependencies | **Not temporary**; currently not restored by baseline installer |
| `output/experiments/fusion-{runtime,weights}`, `uv-cache` | Experimental geometry/UV dependencies | Preserve until dependency-specific recovery is documented |
| `logs`, `.test-tmp`, `scratch` | Diagnostic/scratch material | Review before removing; not automatically disposable |

The current layout is documented rather than bulk-renamed. In particular, moving all
of `output` or all model directories would break live optional paths. Future relocation
must update every consumer and pass the same acceptance gates before old paths go away.
BrickGenius, Concierge, unrelated folders and `C:/Genie3d claude` are excluded from this work.

## What a fresh clone must download

The baseline Windows installer includes reviewed inference code, embedded Python and
bootstrap packages. On first run it downloads pinned Windows CUDA/Python wheels plus
Hunyuan 2.1, DA3-BASE, BiRefNet and SAM2; optional FLUX downloads are explicit.
The exact file list/revisions/digests are in `scripts/distribution/model-lock.json`.
The 97-wheel runtime lock totals 2,960,126,438 download bytes. The NVIDIA driver,
Windows WebView2 and development Node/Rust/MSVC tools are machine prerequisites.
The baseline installer excludes optional CADFit, generated UV texture dependencies,
alternative adapters and training tools; do not claim it reproduces every experiment.

Hunyuan's official `.ckpt` is converted in a disposable CPU process to
`model.fp16.safetensors` (7,365,943,290 bytes; SHA256
`5f21e98a6cb99b13b5e224abaee33929570fff7af2b6a0060001559a04ba9d72`).
That converted shape is required by the current memory-efficient loader. The old
`scripts/download_hunyuan21.py` alone does not complete this conversion.
After exact converted-weight verification and successful real inference, the original
`.ckpt` download container is redundant. October18 cleanup removed that container
from the development and installer-qualification roots; both converted checkpoints
remain intact. Re-downloading the official container is only needed to repeat conversion.
Use the installer setup path for the pinned download/conversion process; it validates
existing files, retains partial downloads and offers retry. No heavyweight files or
personal media are uploaded to GitHub. Separate recovery backups are described in
[the recovery record](RECOVERY_2026-10-17.md).

To recover reviewed model **source** into a fresh development checkout:

```powershell
python scripts/distribution/prepare_checkout.py --check
python scripts/distribution/prepare_checkout.py
```

The helper checks the complete provenance manifest before writing and refuses to
overwrite differing local files. It does not download weights or install packages.
For an independent packaged runtime/build, follow
[the split-installer procedure](../../scripts/distribution/README.md). Use a new stage
name and point the installer overlay at that stage. Its native qualification remains
open; see [the installer status report](INSTALLER_STATUS_2026-10-18.md).

## Storage audit and deletion gate

October 18 initial workspace inventory: 133,503,967,486 logical bytes (**124.33 GiB**),
zero links/junctions, zero unreadable entries, no tracked files over 50 MiB.
Logical bytes are not guaranteed physical bytes reclaimed: compression, sparse files
and hard links affect allocation. Raw local report:
`output/verification/preview-alpha-20261018/storage-before.json`.

Largest groups: optional/general weights31.11 GiB; installer qualification23.07 GiB;
native source/build storage17.75 GiB; Hunyuan weights13.72 GiB;
verification results12.07 GiB; experimental dependencies7.66 GiB; venv5.56 GiB.

### Completed verification and cleanup

- Private GitHub source mirrored and a real fresh clone passed vendor hydration and
  the267-source context check. Vendor bytes are preserved across Windows clones.
- All13 mandatory model files match pinned hashes. Fresh Hunyuan40step/256 generation
  exported/reopened153516vertices/307084faces in748.06s. Fresh DA3 two-camera504px
  evidence passed in27.97s. Cached real Lancia Fusion2.5 replay passed in9.745s,
  retained input hashes and exported/reopened with identical faces.
- Removed exactly two original `model.fp16.ckpt` containers: one under
  `Hunyuan3D-weights/tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1`, one under the same
  relative path in `distribution/qualification-20261017-a`. Each was7,366,389,768bytes:
  **14,732,779,536bytes (14.73GB /13.72GiB)** of redundant files removed. Both retained
  safetensors files passed the qualified SHA256 immediately before deletion.
- Automatic approval review rejected the bulk four-target deletion command before
  execution, reporting only blocked by policy. Narrow explicit non-recursive file
  deletion was allowed. Rust `target/debug/incremental` and `target/multiview-fix`
  remain (about7.04GiB logical combined). No permission override or alternate bulk
  deletion method was used.
- All old checkouts/recovery archives, installer runtime/stages, projects and optional
  dependencies remain. No protected/unrelated folder was modified. Live API was
  healthy/IDLE after cleanup; no model worker remains.

Local detailed evidence: `output/verification/preview-alpha-20261018/cleanup-result.json`,
`model-hashes.json`, `redundant-checkpoint-verification.json`, fresh shape/DA3/Fusion
reports in their named sibling verification directories. The baseline checks do not
certify every optional feature, resolve prior renderer/memory-quality limitations,
or complete the separate native installer qualification.

Final inventory:118,880,991,605logical bytes, zero links/junctions/errors and all
four configured paths still inside the workspace. The before/after difference also
includes new verification outputs and fresh source clones; the exact removed-file
total above is the cleanup accounting.

Cleanup requires current source committed/pushed to the verified private repo,
independent runtime and weight paths, passing real shape/evidence checks, and a
per-target decision that preserves user data, unique dependencies and installer
evidence. A good source build alone is not generation acceptance. Do not delete old
Genie checkouts or recovery archives merely because this inventory found no links.

Rerun the read-only inventory with:

```powershell
python scripts/diagnostics/preview_alpha_audit.py --output output/verification/preview-alpha-NEW/storage.json
```

Current work/evidence and next actions: [Preview Alpha task](tasks/2026-10-18-preview-alpha.md).

## Other Genie folders: deletion assessment

Follow-up read-only inspection on October18; no old folder was renamed/deleted.

| Folder | Observed contents / size | Effect and recommendation |
| --- | --- | --- |
| `C:/Genie3D hunyuan v2.1` | Only old `venv` remnants,4.20GiB | No active Preview Alpha dependency found. Candidate for eventual removal after any other consumers are accounted for. |
| `C:/Genie3D_ALPHA_20261014` | Older source/build/output snapshot,3.23GiB physical-file logical total plus links | Active Preview Alpha does not source it. Preserve27 unmatched mesh/project assets before removal; links inside this old folder point into the active checkout and must never be traversed for deletion. |
| `C:/Genie3D-recovery-20261017-a` |45.43GiB of source/runtime/weight/user-data backups, intermediate recovery files and old preserved links | Not needed for normal active runtime. Deletion removes local recovery insurance; keep until the required independent backup copies are rechecked. |
| `C:/Genie3D_TREE3_TEST` | Active Preview Alpha source/runtime/models/projects | Keep. |
| `C:/Genie3d claude` | Excluded from cleanup | No changes. Only root link metadata and old-folder references in its config were checked; neither showed such a reference. This was not a full audit of Claude's runtime. |

Current app/source path checks found no references to the three old roots in active
API/frontend/native/launcher code, no running executables under them, and no Python
import paths under them. Python base is `C:/Python314`; Torch/FastAPI/trimesh resolve
inside the active venv, Hunyuan inside active `Hunyuan3D`, and DA3 namespace inside
active `models/DepthAnythingV3/src`. The old BrickGenius path in `pyvenv.cfg` is the
historical venv creation command; the executable/base interpreter uses `C:/Python314`.

Content comparison checked126 old-Alpha user-facing output assets.99 have identical
content somewhere in active output;27 do not:19GLB,6FBX,2Genie3D projects,
716,949,742bytes total. This does not prove they lack copies in recovery archives,
but it means a blanket deletion recommendation would risk losing saved work.
Detailed comparison stays local in
`output/verification/preview-alpha-20261018/old-alpha-output-parity.json`.

Recovery inventory found no runtime use of its paths. Its16.03GB output/Documents
ZIP and runtime/source archives have recorded October17 Drive upload/readback
evidence; this follow-up did not repeat archive hashes or establish fresh server-side
backup verification. Do not treat the folder name or GitHub source upload as proof
that all of its user data and runtime backups can be discarded.

## Current relocation audit — October20

The three old directories now reside under Desktop/Genie3D contigency. A fresh read-only audit of current TREE3 found zero links/junctions and zero inventory errors; its four configured source/model/output paths all exist inside TREE3. The running native app, Vite server and API use TREE3 (with system Python C:/Python314); loaded-module checks found no old-folder modules. Active UI/API/native/launcher source has no old-root dependency. Historical manual recovery scripts still have old default paths, but the normal application does not invoke them. This establishes independence from the old versions, not portability without system Python/Node/WebView/GPU prerequisites. The missing selection rectangle remains unresolved and no old-folder cause was found; no selection code changed during this audit.

Old Alpha still contains27 mesh/project assets (716949742bytes) without matching files in current output. Its links point into current TREE3 or obsolete old locations; TREE3 has no reverse link. Never traverse old junction targets during removal. Nothing was deleted or renamed.

The local Desktop/Genie3D contigency.rar (49577472546bytes) passed the full UnRAR integrity test (exit0). All16512 regular old files match archive member names/sizes; all27 unique assets were streamed from the RAR and match original SHA256+size. This verifies local archive integrity and those unique assets, not byte-for-byte parity of every old file. Keep this archive if removing the extracted old folders. User subsequently confirmed the RAR on Google Drive with a screenshot and requested no further checking. Cloud presence is user-confirmed; no independent cloud checksum/readback claim. No direct link is needed.

Detailed task: [contingency independence audit](tasks/2026-10-20-contingency-independence-audit.md). Local reports: output/verification/contingency-audit-20261020/ (current/old inventories, archive member parity, unique-asset SHA256 verification, integrity result).
