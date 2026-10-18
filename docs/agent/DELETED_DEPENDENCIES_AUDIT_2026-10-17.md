# External dependency deletion audit — 2026-10-17

Recovery update: the path failures below describe the pre-recovery baseline. Current newer source has been preserved and independent dependencies restored; real Hunyuan/DA3 inference and Fusion2.5 tests pass. See the [recovery record](RECOVERY_2026-10-17.md) and [owned task](tasks/2026-10-17-independent-recovery.md) for completed checks, backup status and limits.

Owner: Codex. Scope: local source, filesystem/link metadata and isolated package-import inspection. No downloads, installs, app launches, Git repairs, source edits or asset replacement. This report supersedes the September report's claim of independence for the current filesystem state.

## Correction after inspecting the user's G-drive preservation folder

The initial audit did not inspect `G:/My Drive/Genie3D-preservation`. Its conclusion that baseline weights need fetching is superseded: October14 backup manifests contain the missing assets. Restore verified backup assets before considering fresh model downloads. Current path failures below remain accurate; they establish broken installation paths, not irrecoverable loss.

- Live authenticated GitHub API confirms private `mrgrumpypug/Genie3D`, only listed branch `main`, tip `04dc2e0c1f108bce571a7e9c6ed118bed928d3d8`, commit October11 09:19:01UTC and latest push October11 09:19:03UTC. This does not cover October14–17 changes. No remote mutations performed.
- G-drive `full-alpha-20261014-b` has a readable `complete-source-all-refs.bundle` header with preserved branches/history including full October14 checkpoint `0243c0e7bb81a3e1a101b57625fd30a611ba2faf`. `git bundle list-heads` succeeds outside the broken workspace. Full pack integrity was not rechecked. Also present: `private-common-git` with historical metadata, and an additive alpha milestone bundle. Do not copy old live worktree paths over current files.
- Main backup summary records complete159130 verified paths, 149384 unique files and189320864224 logical unique bytes. Supplement records complete44203 verified paths. These are original capture records, not a new complete hash verification today.
- Inspected actual manifest-selected object files: DA3-BASE checkpoint541518028 bytes; Hunyuan2.1 FP16 safetensors7365943290 bytes and original CKPT7366389768 bytes; four FLUX4B tensor files (two text-encoder shards, VAE, transformer), tokenizer files; FLUX9B GGUF and text encoder. All selected objects exist and match recorded sizes; capture records mark them hash-verified. Full SHA-256 rereads remain required before restoration; presence/size alone do not certify current content integrity.
- Backup sets include shared Python46911 files/5.78GiB, Node9296 files/0.31GiB, Hunyuan source280 files/0.28GiB, and external models5271 files/97.26GiB. Workspace and external-model sets overlap; do not sum their sizes as unique storage.
- Latest surviving TREE3 source/output includes October15–17 work newer than this backup. Independently preserve current state and merge historical Git recovery deliberately; never replace the working source wholesale with October14 content.

Next: preserve current state, verify selected backup object hashes and source bundle integrity, recover into independent new locations using the documented procedure, then repair runtime/configuration references. No recovery authorized or executed by this inspection.

## Finding

TREE3 contains its own application source, but was not a standalone copy. Its `.git` file and ten directory junctions depend on the original checkout. Nine junction targets are missing; the tenth, `venv`, is a damaged partial environment. A branch name does not provide filesystem independence to a linked worktree or its junction targets.

The original directory still exists but inspection found only a partial `venv` at its top level. The missing assets below prevent normal baseline generation and development builds. This does not mean the surviving application source or saved projects have been destroyed. Presence checks cannot establish complete source history or saved-project integrity.

## Dependencies on the original directory

All relative paths in this table are under TREE3. All junction targets use the same suffix under `C:/Genie3D hunyuan v2.1`, except `.git` as shown.

| Path | Current observation | Effect |
| --- | --- | --- |
| `.git` | File points to `C:/Genie3D hunyuan v2.1/.git/worktrees/Genie3D_TREE3_TEST`; metadata unavailable | Git status and branch both fail; history/branch management unavailable here |
| `Hunyuan3D` | Dangling junction | Hunyuan Python vendor source unavailable at configured path |
| `Hunyuan3D-weights` | Dangling junction | Required Hunyuan 2.1 shape weights unavailable |
| `venv` | Junction target partially survives; `pyvenv.cfg` missing | Existing `Scripts/python.exe` fails before running Python code |
| `bin` | Dangling junction | Shared tools unavailable; baseline need depends on selected feature |
| `models/weights` | Dangling junction | DA3-BASE and installed FLUX model store unavailable |
| `models/runtime` | Dangling junction | Optional native adapter runtime files unavailable |
| `models/DepthAnythingV3` | Dangling junction | DA3 source unavailable at runtime search path |
| `models/DepthAnythingV2` | Dangling junction | Older depth source/weights unavailable at this path; not required by current DA3 baseline |
| `models/TripoSR` | Dangling junction | Older alternative model unavailable at this path; not required by current Hunyuan baseline |
| `genie3d-app/node_modules` | Dangling junction | Frontend dependencies unavailable for rebuilds |

Path-only inspection of ignored `config.json` also finds missing absolute targets for `hunyuan3d_path`, `weights_path`, `depth_anything3_path` and `output_dir` under the original directory. Even after recovering dependencies, these paths must be corrected. Do not import `gen_runner` merely to inspect configuration: it creates the configured output directory at import time.

## Surviving assets

- Active `genie3d_api` and `genie3d-app` source directories, package lockfiles, frontend dist and native release `app.exe` exist. No Git baseline remains accessible to prove every source file is complete.
- Captured vendor source at `scripts/distribution/vendor`: all 61 recorded Hunyuan and 94 DA3 files match their recorded SHA-256 values. Recorded upstream commits: Hunyuan `f8db63096c8282cb27354314d896feba5ba6ff8a`; DA3 `3d835ec1a5802d64a8b8b15f817a1ab54809bfe4`. These are selected Python/config snapshots, not complete upstream trees or native binaries.
- `genie3d_api/models/birefnet`: model.safetensors approximately 423.88 MiB, with six cache files total. `models/sam2`: model.safetensors approximately 148.69 MiB plus original PT and configuration. Files are readable; no tensor integrity or inference check performed.
- `output/experiments/cadfit-source` includes its UPSTREAM record. The separate CADFit interpreter starts; module discovery finds numpy, trimesh, manifold3d, rtree and scipy. No fitting run performed.
- `output/verification/fusion25-native-20261016-a/Fusion-2.5-fresh-car.genie3d` exists (178,063,719 bytes), and its GLB exists (5,544,552 bytes). Not reopened during this audit.
- Global Hugging Face cache under the user's profile contains about 53.294 GiB of readable files, including old Hunyuan 2 shape/paint/delight, Marigold, SAM/BiRefNet and other older models. Total is a sum of logical file sizes, not deduplicated physical storage. Presence does not certify a complete working pipeline.
- Global Torch cache retains DINOv2 weights; `.u2net` retains background-removal ONNX models.
- `C:/Genie3d claude` retains Hunyuan/DA3 source, frontend packages, an older Python environment and older DepthAnythingV2/TripoSR weights. Its Hunyuan weight directory contains no usable checkpoint. Do not substitute its older source for the preserved patched source without comparison.
- `C:/Genie3D_ALPHA_20261014` is also dependent on original-folder links; its `models/weights/da3-base` contains no files. It is not an independent fallback for these dependencies.

## What actually needs fetching for the baseline

| Feature | Missing data | Evidence / intended source |
| --- | --- | --- |
| Single-photo Hunyuan and Fusion hypotheses | Hunyuan3D 2.1 shape checkpoint | Current loader requires `tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1/config.yaml` plus `model.fp16.safetensors` or `model.safetensors` |
| Multi-photo Fusion evidence | DA3-BASE config/checkpoint | Manifest points to `depth-anything/DA3-BASE`, revision `f4a6c9b3c95e41c82048423d3493a81ec3fa810e`, stored at `models/weights/da3-base` |
| Text-to-image references | Selected FLUX klein model and supporting components | Default 4B manifest uses `black-forest-labs/FLUX.2-klein-4B`; 9B GGUF is separate and also depends on shared 4B tokenizer/VAE/scheduler |
| Automatic/interactive segmentation | No model redownload established as necessary | Existing BiRefNet and SAM caches survive |

Global Hunyuan 2.1 cache has config plus incomplete blobs, no complete checkpoint. Its cached metadata records the official FP16 CKPT as 7,366,389,768 bytes, revision `0b94677654c57bb9a6b6845cd7b704ccf551d327`. This is local cached metadata, not a fresh remote verification. The existing download script requests CKPT, while the current low-memory loader requires safetensors: downloading alone is insufficient without an explicit compatible conversion/verification step. Preserve the original CKPT until a converted checkpoint has been checked.

Global FLUX 4B cache has only a handful of configs, no weights. The inspected 9B GGUF/text-encoder caches also lack usable weights. No DA3-BASE cache was found in inspected locations; DA3MONO-LARGE is a different model and cannot be treated as a replacement.

Generated UV textures are a separate optional qualification: old Hunyuan 2 paint/delight weight files remain globally cached, but completeness and compatible native rasterization must be checked. Current Fusion 2.5 adds no new model family. Do not download TRELLIS, TripoSR, VGGT, legacy SD.cpp or every manifest merely to restore the active baseline.

## Runtime evidence

- TREE3 `venv/Scripts/python.exe -I -c ...` fails: missing `pyvenv.cfg`. Its remaining package directory has only 28 entries. Recreating the config alone is not evidence of a repaired environment.
- Older `C:/Genie3d claude/venv` starts on Python 3.14.6. Isolated `-I -B` import checks PASS for torch 2.13.0+cu126, fastapi 0.141.1, numpy 2.4.4, diffusers 0.39.0, transformers 5.14.1, custom_rasterizer and nvdiffrast 0.4.0. Module discovery also finds torchvision, accelerate, trimesh, safetensors, xatlas and editable DA3; bitsandbytes is missing. Import success is not GPU kernel or inference acceptance.
- Existing native supervisor and isolated worker select TREE3's interpreter by file existence, so the broken executable can be selected despite its inability to start.
- Frontend `package-lock.json` survives. Restore packages from its dependency lock rather than assuming another checkout's node_modules matches.
- No application launch, model load, GPU inference, frontend build, project reopen or Git repair was attempted. All audit probe processes exited.

## Proposed restoration order — not executed

1. Independently preserve current source, local patched vendor snapshots, project/output artifacts and recoverable metadata before any Git recovery. Treat Git reconstruction as a separate explicit procedure; never initialize over or overwrite the broken pointer casually. Previously named safety commits are historical records until their objects are found.
2. Provision this checkout's own dependency directories/runtime without following or deleting broken links. Reuse the verified local vendor snapshot; consider surviving runtime files only after compatibility checks. Correct configured paths into this checkout or a deliberate stable model store.
3. Fetch only Hunyuan 2.1 and DA3-BASE for photo-to-3D/Fusion; recover the compatible safetensors format. Add FLUX 4B for text-to-image. Verify exact remote artifacts/sizes/hashes before downloading; no authoritative current total was established here.
4. Reuse surviving segmentation caches, CADFit and eligible texture assets. Restore frontend packages only when development/building is needed. Verify native texture kernels separately.
5. Run startup, segmentation, single-photo/Fusion generation and export/reopen checks after restoration. Validate optional text/UV/CADFit features individually. Prior successful runs do not certify today's damaged setup.

## Documentation validation

`python scripts/agent_context.py check` FAILS on ten pre-existing source fingerprint differences and a stale generated source index, covering runtime/distribution integration. No source files changed in this audit and no refresh was run to hide the drift. Git status/branch FAIL because shared metadata is missing. Initial package-import probe had a shell-quoting SyntaxError; corrected stdin-based probe passed as recorded above.
