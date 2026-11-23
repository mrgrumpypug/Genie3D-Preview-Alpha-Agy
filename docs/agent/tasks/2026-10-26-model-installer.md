# 2026-10-26-model-installer — Connect model download actions

- Status: complete
- Updated: 2026-10-26
- Owner: Codex (model installer)
- Goal and acceptance checks: Download arrow/gear open functional installer with explicit status/errors, resumable supported-model downloads, required-file verification and refreshed picker. Unsupported Mage explains missing runtime without downloading unusable weights. Mocked backend tests and frontend build.
- Authorized scope and exclusions: ModelPicker and installer UI, local model-download API/service, download CLI consistency, tests/docs. No Mage runtime implementation, model loading, GPU work or automatic large downloads during validation.
- Files owned / potentially shared: ModelPicker.tsx and server.py already modified; preserved prior edits. New ModelInstaller.tsx, model_downloads.py, test_model_downloads.py and diagnostic model_installer_verify.mjs; model_manifest.ts, installation.py, scripts/download_models.py, flux2-klein-9b.yaml. diffusers_adapter.py one shared-storage path correction only; no loading policy/lifecycle change.
- Starting baseline: main, extensive pre-existing changes; mandatory/shared instructions and recent updates read, relevant source inspected. No narrower frontend AGENTS.md. Runtime loading/unload code inspected; no lifecycle changes planned.

## Checkpoints

- Both default picker callbacks dispatch custom events without listeners. Mage manifest UNAVAILABLE and absent runtime adapter; no model manager exists. Existing CLI downloader verifies disk files, but uses source-root storage rather than installed runtime storage.
- Scope boundary: implementing Mage inference requires separate adapter integration/qualification; report limitation while repairing installer plumbing for supported models.
- Implemented local background installation API, shared CLI downloader/runtime paths, explicit unsupported/runtime errors, serialized/idempotent starts and retry with retained files. Required files and indexed shards gate completion; file presence is not GPU readiness or cryptographic model qualification.
- Actual picker arrow/gear open the new accessible modal with phase progress, errors/retry, refresh and preserved selection. No automatic install on opening the dialog.
- 9B dependency repair: manifest explicitly requires/downloads shared 4B tokenizer/scheduler/VAE (only those components), verification includes them; adapter resolves shared files from runtime WEIGHTS rather than source-only storage. Existing GGUF config metadata preserved.

## Validation

- `venv/Scripts/python.exe -m unittest tests.test_model_downloads tests.test_model_installation`: PASS, 10 tests (temporary downloads, missing shards/shared components, 9B metadata/extras, retry/concurrency, API unknown/unsupported/completion). Existing TestClient/httpx deprecation warning only.
- `node scripts/diagnostics/model_installer_verify.mjs`: PASS actual picker/modal in headless Edge, synthetic API: arrow/gear, blocked Mage, progress/failure/retry, completion refresh, unchanged selection until explicit pick, Escape; no page errors. Owned fixture server/browser closed.
- `npm run build`: PASS TypeScript/Vite (existing externalization/chunk warnings). py_compile CLI/service/adapter PASS; scoped git diff --check PASS.
- CLI Mage negative check exits1 without download; uses manifest unavailable guard. No real network download, native interactive or GPU acceptance claimed.
- `python scripts/agent_context.py check`: FAIL for broad existing source fingerprint/index drift plus owned edits. No unrelated baseline refresh.
- Read-only live OpenAPI inspection: running backend does NOT expose new installer route yet. No restart performed. Backend must load updated source during normal restart; old endpoint produces explicit UI status error.
- React checklist/full-flow verification applied; mocked browser and in-process API boundaries covered. Real upstream download and physical/native acceptance remain unrun.

## Recovery / next action

- Source repair delivered, operations/changelog updated. No pending owned processes or downloads. Next: normally restart backend to load installer route, then test an explicitly chosen supported model download with enough disk capacity. Mage runtime implementation is separate work. Logical commit recommended after reviewing pre-existing shared-file changes; no Git mutation performed.
