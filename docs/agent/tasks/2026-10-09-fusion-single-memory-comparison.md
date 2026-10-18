# Fusion versus single-image memory investigation

- Status: memory correction implemented; real DA3-to-Hunyuan handoff and candidate export verified October 10
- Owner: Codex /root
- Goal: explain why first Fusion candidate fails while single-image 2.1 succeeds; compare actual loading, inference and surrounding ownership before changing policy.
- Scope: read-only source/runtime inspection, bounded diagnostic using preserved inputs, smallest evidenced correction. Do not lower resolution or emergency reserve; do not stop user's app.
- Baseline: recovery/test-tree-candidate-3; prior memory/intake changes and other existing edits preserved. Mandatory rules and Git status checked.

## Evidence

- Both paths use get_pipeline(2.1), FP16 loading, CPU offload, 512px input formatting and Hunyuan3DDiTFlowMatchingPipeline inference_mode call.
- Fusion adds explicit CUDA generator and seed; single supplies cancellation callback. Fusion has extra API/coordinator processes and a 768 MiB system reserve guard; single-image path has no equivalent in-flight host-RAM guard. Thus a controlled Fusion stop is not equivalent to a single-image crash.
- Previous latest failure: first candidate at resolution 256, 40 steps, after DA3 success; 7.93 GiB available before candidate and 7.80 GiB after teardown.

## Next action / validation

- User authorized necessary probes and memory-cleaner use if needed. Completed the five-photo DA3 → 40-step/256 Hunyuan → GLB export probe and refreshed the supervised idle backend while keeping the desktop open. Remaining acceptance: full multi-candidate native UI run, resolution 512 and visual quality; these are not claimed by the bounded handoff probe. See final checkpoint below.

- Added scripts/diagnostics/hunyuan_memory_compare.py: disposable first-step probe, 120-second timeout, unchanged 768 MiB emergency reserve, process-tree sampling/cleanup, no mesh export or app shutdown. Inputs borrowed read-only from preserved reconstruction.
- Initial probe sampled only Windows venv launcher, so its process memory numbers are invalid; corrected sampler to include descendants. Do not use initial peak numbers.
- Corrected fresh standalone probe stopped during load at the same reserve: peak sampled process-tree RSS 4.05 GiB and private commit 14.37 GiB, starting with about 4.65 GiB available. Private commit is not resident RAM. This is not the native in-process single-image path and does not invalidate the user's successful 512 run.
- Allocation-size audit reads safetensors header only: FP16 conditioner 0.567 GiB, DiT 5.682 GiB, VAE 0.610 GiB. Loader constructs normal parameter tensors then assigns checkpoint tensors. Avoidable initialization allocations are an evidenced optimization target; their exact contribution to peak was not isolated.
- Test-only --empty-dit constructs DiT parameters on meta via accelerate, without changing vendor/application source. Probe started with only 1.66 GiB available and was reserve-stopped at conditioner construction, before reaching DiT. This is inconclusive, NOT a successful fix or fair A/B comparison.
- App health was IDLE before probes; app/API were not stopped. API snapshot held about 3.52 GiB private commit with very low RSS. Existing /memory/clean uses EmptyWorkingSet and reports RSS reduction as released_bytes, which does not establish deallocation. Current OPS claim that no working-set trimming is used applies only to the new worker wait; the older idle endpoint does trim.
- Source comparison: identical FP16 loader/offload, correct self.blocks hookup in HunYuanDiTPlain, identical 512 input framing. Extraction resolution is consumed only by _export after denoising; latest failure occurred before mesh export. Single path lacks Fusion's in-flight physical-RAM guard, and Fusion retains API plus coordinator while worker loads.
- Earlier checkpoint limitation: initial meta probe had insufficient headroom. Subsequent probes below supersede that stop; matched native single/Fusion memory traces remain unrun.

## October 10 implementation checkpoint

- With 7.1 GiB initially available, meta DiT loading succeeded but first diffusion still reached the reserve. Original block offload creates CPU weight copies as blocks leave CUDA. Merely using mapped CPU offload also failed: retained checkpoint pages still consumed headroom during the forward pass.
- App-owned `genie3d_api/hunyuan_memory.py` now initializes the DiT on meta and streams each transformer block from the existing FP16 checkpoint. Between forward calls, block parameters are meta placeholders. Bounded byte reads avoid keeping the full checkpoint mapping per block or copying used GPU weights back to CPU. Conditioner/VAE retain their established lifecycle, including VAE latents2mesh. No vendor edits, quantization, resolution changes, or reserve reductions.
- Integrated loader in shared `gen_runner.get_pipeline(2.1)`. Fresh workers use it immediately; already-imported API processes need a restart for their own singleton loader. Do not claim live standalone reload.
- First-step streaming probe passed with 2.85 GiB available at callback and peak sampled process-tree RSS 3.31 GiB. This version still used a per-block mapping and reached 18.56 GiB private commit; that reader was replaced with bounded tensor-byte reads before the full candidate probe.
- Numeric regression: three repeated forwards through two checkpoint-backed blocks match the original values; parameters return to meta and file reader references clear each time. `venv/Scripts/python.exe tests/test_hunyuan_memory.py` passed after the bounded-reader change (1 test).
- Full 40-step, guidance 6, resolution 256 Fusion candidate completed diffusion and reached 92% of volume decoding, but the diagnostic's 600-second deadline terminated it before export. This is NOT a completed mesh. Peak sampled tree RSS 2.78 GiB, minimum system available 1.58 GiB, device-wide peak 2151 MiB. The emergency memory guard did not fire. Outputs under ignored `output/verification/memory-stream-full-candidate-20261010`.
- Longer follow-up (`memory-stream-handoff-20261010`, DA3 then Hunyuan with a 1200-second candidate deadline) could not launch: system availability was only 0.71 GiB after the previous model process had exited. Windows counters showed about 0.65 GiB standby cache and 0.9 GiB nonpaged pool; total process working sets about 14 GiB. The initial model worker no longer exists. Do not attribute all remaining pressure to a live model or claim the machine baseline recovered.
- User explicitly authorized Windows Memory Cleaner. Located installed version 3.0.8 in Downloads and requested silent working-set/file-cache cleanup. On resumption Windows reported that launch was canceled; no successful cleaner invocation by the agent is claimed. System availability was then 8.94 GiB, so the next probe proceeded without another cleaner request. This changed baseline is not evidence of model deallocation.
- `memory-stream-handoff-20261010b`: five-photo DA3 finished and exited, with 8.02 GiB available before the fresh Hunyuan worker started. The real 40-step/guidance-6/256 candidate completed decoding and export under the longer 1200-second deadline. Production settings unchanged.
- Final source preserves upstream default-dtype restoration before scheduler/image processor construction; inspected scheduler uses explicit float32 and image processor constructor stores size/border settings only. Syntax compilation and context check (225 fingerprints) pass.

## Final verification and deployment checkpoint

- Full handoff probe completed in 536.2 seconds: five DA3 cameras, then unchanged Hunyuan settings (40 steps, guidance 6, extraction 256, image processing 512, seed 0), then a valid 7,283,168-byte GLB with 202,195 vertices and 404,670 faces. Reopened GLB has finite vertices and nonzero bounds. This is one generated candidate, not a complete four-candidate Fusion assembly or print-quality acceptance.
- Sampled peak process-tree RSS: 2,989,854,720 bytes (2.78 GiB). Minimum system available: 3,687,669,760 bytes (3.43 GiB). Device-wide NVIDIA peak: 3804 MiB, including DA3 and other applications. System available after candidate cleanup: 6.15 GiB. Both model worker PIDs were confirmed gone. Whole-machine availability did not return to its initial baseline; no attribution of all global pressure to Genie is made.
- Numeric ownership test rerun on final source: sandbox temporary-file access failed; the same small test passed outside the sandbox (1 test, 3.348 seconds). No GPU inference was part of that numeric test.
- Verified API IDLE, source working directory and ownership under the existing debug desktop; restarted only its Python backend through the native supervisor. New backend PID 39156 reports healthy/IDLE; desktop PID 7896 remains open. Both fresh Fusion workers and the refreshed API singleton loader now use the app-owned streaming implementation. No frontend/native rebuild was needed for this Python-only correction.
- Artifacts: ignored `output/verification/memory-stream-handoff-20261010b/{candidate.glb,result.json,memory.json,validation.json,backend-refresh.json}`. No successful agent-launched Windows Memory Cleaner invocation occurred; the user/system restored headroom before this successful run.
