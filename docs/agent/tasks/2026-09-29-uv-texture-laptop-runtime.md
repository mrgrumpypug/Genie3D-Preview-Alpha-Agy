# 2026-09-29-uv-texture-laptop-runtime — Repair UV texture generation and bound laptop memory

- Status: complete
- Updated: 2026-09-29T14:39:01Z
- Owner: Codex `/root`
- Goal and acceptance checks: make the existing UV Textures option produce a genuinely textured, self-contained GLB; keep geometry and texture model ownership sequential so the path can run on laptop-class hardware; fail with useful diagnostics instead of silently returning an untextured mesh; add focused tests that do not require CUDA. Record, but do not implement, a source-grounded follow-up plan for the user's observation that octree 448/512 adds little wall time.
- Authorized scope and exclusions: generation backend, its request/UI contract only if required, focused tests, maintained architecture/state/changelog documentation. Do not change the octree default in this task, launch the app, download models, modify vendor weights, or rewrite unrelated dirty files.
- Files owned / potentially shared: `genie3d_api/gen_runner.py`, focused generation tests, `docs/agent/STATE.md`, `docs/agent/ARCHITECTURE.md`, `CHANGELOG.md`. `gen_runner.py`, `STATE.md`, `ARCHITECTURE.md`, and `CHANGELOG.md` already contain pre-existing edits and must be re-read immediately before patching.
- Starting baseline: branch `recovery/test-tree-candidate-3`; working tree is extensively dirty from prior tasks. Relevant pre-existing `gen_runner.py` edits add canonical multi-view input formatting and unconditional post-job `release_generation_models()` cleanup. No existing UV-texture task record was found by the initial narrow search.

## Checkpoints

- 2026-09-29T14:24:47Z: Read `MANDATORY.md`, current state, index, the complete `genie-task` skill, task template, and curated overview/backend context (overview required UTF-8; backend required a raised explicit size limit). Ran `git status --short` and `git branch --show-current`. Narrow search found that `GenerationJob.run` kept both the global and local shape pipeline owners live while loading Hunyuan Paint and did not enable the vendor's low-VRAM paint mode.
- 2026-09-29T14:32Z: Implemented sequential shape→paint ownership, sub-12 GiB sequential CPU offload, a bounded 1024 px atlas, explicit CUDA/model-load errors, and post-export GLB validation for UVs, referenced base-color texture, and an embedded image. Added six isolated regressions plus an offline synthetic CUDA verifier.
- 2026-09-29T14:36Z: First real cached-weight RTX 4060 Laptop smoke loaded both paint stages but reproduced the actual non-memory failure: the installed Python `custom_rasterizer` fallback treats current utils3d's mapping result as the legacy raw tensor and raises `KeyError: 0` before painting.
- 2026-09-29T14:38Z: Added an app-owned compatibility hook that replaces only the Python fallback with direct nvdiffrast face/barycentric output; native Tencent rasterizer builds remain unchanged. The repeated offline CUDA smoke passed and produced `output/verification/uv-texture/synthetic-textured.glb` (288,640 bytes), one textured primitive, one embedded image, texture visual kind, 234×2 UV coordinates and a 1024×1024 RGB atlas. `nvidia-smi` showed no remaining compute process after exit.
- Octree follow-up remains intentionally unimplemented. Source inspection confirms octree resolution is consumed only during VAE volume decoding/mesh extraction after fixed-step diffusion. Hierarchical decoding also uses halved near-surface levels (for example 448→112/224/448 and 512→64/128/256/512), so wall time need not scale like a dense cube and fixed model-load/diffusion/texture costs can dominate. Benchmark 256/384/448/512 with the same inputs and record stage timings, peak allocated/reserved VRAM, host RSS, face count, GLB size, visual defects and OOM/failure rate on 8 GiB and a higher-memory tier before changing presets/defaults.

## Validation

- Passed: `python -m py_compile genie3d_api/gen_runner.py tests/test_uv_texture_runtime.py scripts/verify_uv_texture_runtime.py`.
- Passed: `.\\venv\\Scripts\\python.exe tests/test_uv_texture_runtime.py` — 6 tests, including real Trimesh embedded-texture export compatibility.
- Passed: `python tests/test_idle_model_release.py` — 1 test.
- Passed: `.\\venv\\Scripts\\python.exe tests/test_generation_lifecycle.py` — 3 tests.
- Passed after compatibility repair: `.\\venv\\Scripts\\python.exe scripts/verify_uv_texture_runtime.py` outside the filesystem sandbox because Diffusers creates its standard module cache — real cached-weight CUDA paint/raster/bake/export on RTX 4060 Laptop, exit 0, GLB validation passed.
- Passed: `git diff --check` for task-owned source/test/script/task files (line-ending warning only).
- Passed after reviewed fingerprint refresh: `python -X utf8 scripts/agent_context.py check` — 181 fingerprints, generated index, local links, and entry budget.
- Not run: full Hunyuan shape→paint job with a real user image, packaged/native UI interaction, frontend build (no frontend source changed), texture-quality comparison, octree benchmark matrix.

## Recovery / next action

Restart the backend so it loads the changed generation code, then run one ordinary app generation with UV Textures enabled and inspect the result from multiple angles. If that passes, benchmark the separate octree matrix before changing the Low/Medium/default preset.

## Handoff / completion

Implemented and GPU-smoke-verified on the 8 GB laptop baseline. Remaining risk is full app/user-image acceptance and subjective texture quality. No octree default was changed.
