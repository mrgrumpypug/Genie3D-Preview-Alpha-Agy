# Resume DeepSeek repairs

Owner: Codex /root. Status: active. Date: 2026-10-12.

Objective: finish verification of interrupted memory repair and move toward cached-car geometry without unnecessary regeneration.

Scope: fusion_patch_cells.py, focused memory tests/diagnostic, own task and shared documentation. Read geometry source and existing car reports before any geometry change; expand claimed scope explicitly if needed. Preserve sidebar edits and DeepSeek history.

Initial evidence: 0.69 GiB available RAM, below unchanged 768 MiB geometry guard and 1.5 GiB worker launch reserve. Asked user to close unused apps; no processes killed or guards lowered. No heavy measurement launched. Current code restores per-iteration guard and replaces broken string assertions with behavior checks.

Next action: lightweight guard verification, inspect native-array lifetimes and diagnostic validity; run actual geometry comparison only with sufficient headroom. Record blocked measurement instead of polling indefinitely.

## Measured checkpoint and scope expansion
- Five geometry/guard checks pass unchanged. Synthetic union comparison saves ~3 MiB but fails exact-equivalence gates; car comparison saves 13.6 MiB private but area/components differ and both fail seams (~14–15 percent exposed cuts). Not a production quality pass.
- Found fresh geometry imports commit 1292 MiB private with 42 threads; OPENBLAS_NUM_THREADS=2 gives 134 MiB and 6 threads. Scope expanded to isolated_worker.py: geometry-target-only BLAS cap before import, no model-worker change. Diagnostic gains cached-spec and BLAS controls for paired verification.
- Next: compare same cached car with capped pools and actual production worker; confirm output equivalence to the incremental baseline and process exit.

## Completed memory milestone

- Restored guard plus geometry checks: 5 pass with unchanged thresholds. Isolated worker lifecycle suite: 12 pass, including cancellation/crash/resource handling.
- Cached car inherited-BLAS incremental peak private 1502.0 MiB / RSS 269.7 MiB / 4.25 s; two-thread BLAS incremental 347.5 MiB / RSS 270.0 MiB / 4.57 s. About 1154.5 MiB lower private commitment, not lower physical residency. Single paired trials; no broad performance claim.
- Actual application `run_isolated` path completed with the cap and normal admission guards. SHA256 of GLB and assembly report identical in all three executions. No matching comparison/isolated worker left running after completion.
- Reports: output/verification/cells-union-car-codex-20261012, cells-union-car-blas2-20261012, cells-production-blas2-20261012/threading-equivalence.json. Synthetic comparison: cells-union-codex-20261012.
- Incremental-vs-batch memory benefit is small (13.6–20.2 MiB sampled private on car); topology/area comparisons fail. Preserve the source change and reports, but do not claim geometric equivalence or promote it as a quality improvement. Both car outputs remain seam-rejected (old 14.92%, incremental 14.37% exposed cut area).
- No inference run, frontend rebuild or app restart. Updated worker code applies to newly imported coordinators/fresh reconstruction workers. No claim existing long-lived imports refreshed.
- Memory milestone complete; broader RAM retention and visible geometry objective remain active. Next: inspect cached-car alignment and local transition geometry, replacing unacceptable planar boundaries with evidence-selected local joins. Do not rerun this completed measurement or regenerate candidates just to resume. Higher-resolution multi-candidate inference and renderer growth remain unverified.
