# Windows installer proof of concept

- Status: active
- Updated: 2026-10-17
- Owner: Codex
- Goal: private downloadable Genie3D-Installer-Test-0.1.0.exe; independently provisioned Python/CUDA runtime, graphical baseline model setup, installed launch/inference/export/uninstall evidence.
- Scope: distribution scripts/config/workflow, runtime path/bootstrap integration and minimal setup UI. Preserve all pipelines, development data and environments. No public release, weights in installer, architecture rewrite or unrelated cleanup.
- Owned files: new scripts/distribution/, .github/workflows/, distribution docs/tests; minimal backend_manager/runtime/model setup integration as audit establishes.
- Baseline: feature/fusion-2-5 with extensive tracked/untracked experimental source. Guardian snapshot 8d4cfa72e039dfdebe27f7bc9d8ebd0127dcf5bd (refs/autosave/installer-test-before); created installer-test without changing working files. Snapshot uses separate index and intentionally excludes ignored weights/output/environments; originals remain in place.
- Existing remote verified PRIVATE: mrgrumpypug/Genie3D. No public publication authorized.

## Checkpoints

- Read mandatory/shared/state/workflow/operations instructions. No nested AGENTS found in active source inventory.
- Snapshot initially failed under sandbox; approved retry PASS. Branch creation PASS. GitHub privacy read initially sandbox network blocked; approved retry PASS.
- Overview packet FAIL: 78,096 characters exceeds 24,000 limit; read selective source and maintained docs directly instead.
- Audit: Tauri has no backend resources configured; supervisor falls back to workspace venv/PATH. Existing Python requirements are loose and omit runtime dependencies. Model storage/config presently source-relative. These block a genuine fresh install; frontend-only installer is not acceptable.

## Validation

- Safety snapshot / named test branch / repository privacy: PASS.
- Installer compile, private artifact, installed isolated launch, model GUI, GPU inference, export, reopen, uninstall: NOT TESTED.

## Recovery / next action

Audit exact working runtime dependencies, native Hunyuan components, download manager and source provenance before selecting the smallest reproducible runtime. Keep running development app untouched. Report substantial packaging blocker before undertaking a broad redesign.
