# Task: Tandem Pipeline RAM Lifecycle & Animation Restoration

- **Date**: 2026-10-12
- **Agent**: Gemini
- **Status**: Implemented & Verified
- **Claimed Files**:
  - `genie3d_api/isolated_worker.py`
  - `genie3d_api/fusion_engine.py`
  - `genie3d_api/gen_runner.py`
  - `genie3d-app/src/App.tsx`
  - `genie3d-app/src/components/ProgressOverlay.tsx`
  - `tests/test_isolated_worker.py`

---

## 1. Problem Statement

1. **False Memory Reserve Aborts**:
   In `genie3d_api/isolated_worker.py`, `_wait_for_memory()` enforced a hard 1.50 GiB system RAM reserve timeout (`timeout_s=15.0`) that raised `ReconstructionResourceError` whenever available host RAM dipped below 1.50 GiB (e.g., at 0.87 GiB available), even though Hunyuan 2.1 single-image inference functions reliably under tight host RAM and Windows virtual memory paging handles transient memory spikes.

2. **Tandem Pipeline Lifecycle**:
   The tandem pipeline contract requires that each candidate prior is generated in isolation, saved immediately to SSD disk cache (`.reconstruction/prior-N.glb`), followed by explicit worker termination and `gc.collect()`, with zero memory carried across iterations.

3. **Erroneous Frontend Animation Removal by Codex**:
   Codex noticed WebView2 commit memory was elevated and mistakenly assumed the `<PrintBuildPreview />` animated component was the culprit, replacing it in `App.tsx` with a static `<img>` for multi-photo reconstruction. This degraded UX without fixing the actual memory cause.

4. **Unbounded SSE Text Accumulation in WebView2**:
   In `genie3d-app/src/components/ProgressOverlay.tsx`, every SSE log event was unconditionally concatenated to `rawText`, causing WebView2's JavaScript string allocation to expand indefinitely across multi-candidate runs.

---

## 2. Changes Made

1. **`genie3d_api/isolated_worker.py`**:
   - Removed the hard-abort `ReconstructionResourceError` on 1.5 GiB launch reserve in `_wait_for_memory`.
   - Replaced with a gentle settling wait: runs `gc.collect()`, waits up to 10 seconds for memory reclamation, and if memory remains tight, logs that it is proceeding under low memory while relying on OS paging/virtual memory management rather than killing the reconstruction.
   - Updated `tests/test_isolated_worker.py` to verify that cancellation raises while low-memory timeout logs and proceeds.

2. **`genie3d_api/fusion_engine.py`**:
   - In the candidate generation loop (`for number, index in enumerate(ranking):`), added explicit `gc.collect()` immediately after persisting each candidate prior and writing `state.json` to disk cache.

3. **`genie3d_api/gen_runner.py`**:
   - Bounded `self.logs` to the latest 1,500 entries when exceeding 2,000 lines so that long-running jobs do not accumulate unbounded memory in the API process.

4. **`genie3d-app/src/App.tsx`**:
   - Restored the `<PrintBuildPreview />` component for all generating states, removing the static `<img>` replacement.
   - Added an explanatory comment detailing why the animated build preview was restored and how WebView2 memory is bounded at the SSE layer.

5. **`genie3d-app/src/components/ProgressOverlay.tsx`**:
   - Bounded `rawText` to 30,000 characters (slicing to the last 20,000 when exceeding 30,000) so WebView2 never retains unbounded text across long multi-candidate reconstructions.

---

## 3. Verification

- **Backend Tests**:
  - `tests.test_isolated_worker`: 12 passed.
  - `tests.test_fusion_buffers`: passed.
  - `tests.test_fusion_resources`: passed.
  - `tests.test_fusion_integration`: 5 passed.
- **Frontend Quality**:
  - `npm run lint --prefix genie3d-app`: 0 errors.
  - `npm run build --prefix genie3d-app`: 0 errors, production build succeeded in 6.2s.
- **Desktop Binary**:
  - Rebuilt via `npx tauri build --no-bundle`.
