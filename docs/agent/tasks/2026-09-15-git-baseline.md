# 2026-09-15-git-baseline — Establish reviewed local Git baseline

- Status: complete
- Updated: 2026-09-15 Europe/Prague
- Owner: Codex `/root`
- Goal and acceptance checks: initialize a root Git repository; preserve the active Genie 3D source and durable project documentation in an initial commit; exclude model weights, environments, generated output, logs, backups, credentials, user images, and nested third-party repositories; verify the staged inventory before committing; leave recovery and remote-publication policy explicit.
- Authorized scope and exclusions: Git metadata, root ignore/attributes files, maintained agent documentation, and the initial local commit. No remote creation, push, destructive cleanup, launcher execution, model testing, or edits inside nested repositories.
- Files owned / potentially shared: `.gitignore`, optional `.gitattributes`, `docs/agent/tasks/2026-09-15-git-baseline.md`, `docs/agent/STATE.md`, `docs/agent/GOALS.md`, `CHANGELOG.md`; Git index and root `.git/` metadata.
- Starting baseline: no root Git repository (`git status --short --branch` returned “not a git repository”); global Git identity is configured; nested `.git` directories were detected in `Hunyuan3D/`, `TRELLIS/`, and `TripoSR/`.

## Checkpoints

- 2026-09-15: Read `AGENTS.md`, current state, context index, goals, task workflow skill, task template, and changelog. Confirmed active code is `genie3d-app/` plus `genie3d_api/` and that the versioning goal requires a reviewed narrow baseline rather than indiscriminate `git add .`.
- 2026-09-15: Inventoried root source candidates and existing frontend ignore rules. Confirmed nested repositories at `Hunyuan3D` (`f8db630`), `TRELLIS` (`75fbf01`), and `TripoSR` (`107cefd`) all have pre-existing local changes; they remain ignored and are not represented by root commits.
- 2026-09-15: Found a plaintext third-party API credential in `config.py`, removed the embedded value, and replaced it with `REBRICKABLE_API_KEY` environment lookup. Added `config.example.json`; retained the machine-local `config.json` only as an ignored file. The credential value is intentionally absent from this record and must be rotated by the owner.
- 2026-09-15: Initialized root Git on `main`, added source-focused ignore and attribute rules, and staged an explicit reviewed path list. The candidate baseline contains 268 files; the largest is 277,003 bytes. Ignore checks passed for local config, weights, environments, downloads, generated output, logs, backups, user projects, and nested worktrees.
- 2026-09-15: Created root commit `66c7910` (`chore: establish initial Genie 3D baseline`). The post-commit worktree was clean, `git fsck --full` completed without integrity errors (unreachable staging blobs only), the packed repository size was 1.08 MiB, and `git remote -v` confirmed that no remote is configured.

## Validation

- Passed: configured author identity; explicit staged inventory review; ignored-path spot checks; staged maximum-file-size review; focused common-secret/private-key/credential-URL scans; `config.example.json` parse; `python -m compileall -q config.py`; `python scripts/agent_context.py check`; `python tests/test_agent_context.py` (4 tests).
- Expected initial-baseline warning: `git diff --cached --check` reports pre-existing trailing whitespace throughout legacy files. The baseline task does not mechanically rewrite unrelated historical/source content.
- Passed: post-commit clean status; `git fsck --full`; repository size/remote checks.
- Not run: frontend/app/GPU tests because Git policy and the environment-only credential lookup do not alter active app behavior.

## Recovery / next action

Before destructive maintenance, separately review and baseline intentional changes in `Hunyuan3D/`, `TRELLIS/`, and `TripoSR/`. If disk-loss recovery is desired, choose a private Git host, perform another credential/visibility review, configure a remote, and push. Do not assume the local repository is an off-machine backup.

## Handoff / completion

Complete. The active Genie 3D source and durable records have a reviewed local baseline on `main`; ignored runtime/private/generated paths remain on disk but outside history. Nested vendor worktrees remain separate and dirty. No remote was configured or contacted.
