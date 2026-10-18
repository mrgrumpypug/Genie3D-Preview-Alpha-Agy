# Deleted external dependencies audit

- Status: complete (audit only; restoration not started)
- Updated: 2026-10-17
- Owner: Codex (dependency audit chat)
- Goal: identify external repositories, junction targets, runtimes and weights required by this checkout; verify missing versus surviving assets before proposing downloads.
- Authorized scope: read-only filesystem/runtime inspection and audit documentation. No downloads, installs, app launches, Git repair, source changes or deletion.
- Owned files: this task and a new dependency audit report; append-only shared updates/changelog at completion.
- Baseline: git status and branch both fail: `fatal: not a git repository: (NULL)`. Root .git points to C:/Genie3D hunyuan v2.1/.git/worktrees/Genie3D_TREE3_TEST. No Git mutation attempted.

## Checkpoints

- Follow-up: user identified G:/My Drive/Genie3D-preservation. Actual October14 backup includes missing weights, Python/Node and Git bundle/common metadata. Initial download recommendation superseded. Selected checkpoint objects exist and match sizes; full rehash pending. GitHub API confirms only main at October11 tip04dc2e0. Report corrected; no repair/download performed. Preserve newer October15–17 current files before recovering older history/assets.

- Read mandatory, state, index, operations, shared handoff/latest updates and genie-task skill. Overview packet fails its size limit; selected documents read directly.
- Historical September source audit documents shared junctions for venv, vendor source, weights and node_modules. Treat as historical until checked now.

## Validation

- Runtime inference/build tests: not run; audit only.
- Nine of ten original-directory junction targets are missing; venv target partially survives but cannot start. Main Git metadata unavailable. Four configured external paths are missing.
- Vendor snapshot SHA-256 checks PASS for all 61 Hunyuan and 94 DA3 recorded files. BiRefNet/SAM weights and saved native Fusion project/GLB survive by presence/readability checks.
- Older Claude environment starts; corrected isolated imports of torch, fastapi, numpy, diffusers, transformers, custom_rasterizer and nvdiffrast PASS. bitsandbytes absent by module discovery. CADFit interpreter/module discovery PASS; inference not tested. Initial inline import probe failed shell quoting; corrected stdin probe completed.
- Context check FAIL: ten existing source fingerprint differences plus stale index; no source edits or refresh performed by this audit.
- Report: [dependency audit](../DELETED_DEPENDENCIES_AUDIT_2026-10-17.md). All audit subprocesses exited. No download, recovery, source changes or asset replacement performed.

## Recovery / next action

Present corrected findings before restoration. Preserve current files independently before Git recovery. Verify G-drive backup hashes/bundles, then recover missing assets and history into independent paths; fresh model downloads are not established as necessary. Backup includes the required Hunyuan safetensors. No logical Git checkpoint possible with current workspace metadata unavailable.
