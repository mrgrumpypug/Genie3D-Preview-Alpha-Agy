# Surface finish — two-image measured validation

- Status: complete — two fresh image cases measured; Surface quality failed both
- Updated: 2026-11-07
- Owner: Codex /root
- Goal and acceptance checks: fresh production image-to-3D generations from two different objects (panda figurine and car), Surface finish enabled; retain immutable image/original/proposal/delivered GLBs, hashes/settings/timing/resource samples, independently measured topology/deviation and actual model renders. Report rejected fits as failures, never substitute synthetic geometry or claim absolute 3D accuracy without ground truth.
- Authorized scope: bounded diagnostic scripts, local verification artifacts and related documentation. No unrelated source redesign, user project replacement, process termination, lowered guards or external photo upload.
- Files owned: this task, scripts/diagnostics/surface_image_benchmark.py and visualization companion; append-only shared notes/changelog, relevant Surface contract.
- Starting baseline: main, extensive pre-existing dirty tree. November6 experimental implementation and November7 cookie cutter work retained. Live API3172 healthy IDLE, RTX4060 Laptop8GiB at170MiB/0percent utilization; available RAM approximately6.26GiB. Input candidates output/97f060b5_input.png and output/08b01411_input.png visually inspected. No inference started at baseline.

## Checkpoints

- Read MANDATORY, workflow skill, shared latest notes, STATE/INDEX and operations. Overview packet exceeds24000 character budget (120905); kept local diagnostic rather than expanding history. Live OpenAPI exposes generation Surface finish options. Production single-image route owns hardware lock, releases live shape model before native CPU fitting.
- Plan: serial production40-step/256 single-image generation, guidance7.5, no textures or bas-relief; Surface detail.75/strength.3. API does not expose single-image seed; record as unspecified, do not claim seeded inference reproducibility. Deterministic fitting measured separately if accepted.

## Validation

- Fresh production generations:2/2completed; Surface accepted0/2. Exact original vertex/face arrays retained2/2. No source model reuse or relaxed guards. Benchmark root `output/verification/surface-image-benchmark-20261107-a/`.
- Panda:303560triangles/4closed components,578.325s total; Surface1425patches/12915controls,88.843s native fit, proposal1component/372boundary edges/Euler-3 vs8. Independent p95/max deviations0.745783%/7.004789%; fitted original/proposal silhouettes0.966823/0.945716. Peak sampled API treeRSS2.13GiB, minfree4.28GiB, systemVRAM1982MiB.
- Car:236128triangles/1closed component,643.066s total; Surface1396patches/12565controls,71.906s native fit, closed proposalEuler1 vs-18. Independent p95/max0.652856%/3.565450%; original/proposal silhouette0.957823/0.946161. Peak sampled treeRSS2.65GiB/minfree4.72GiB/systemVRAM2084MiB.
- Measurement b PASS44.16s/35.23s (a bootstrap failure retained);16384bidirectional query points per object, saved NPZ/hashes/runtime. Same camera before/after, physical volume undefined for open panda proposal. No absolute3D accuracy or single-image inference seed/repeatability claim.
- Production source hashes unchanged, all recorded artifact hashes match, stored NPZ p95 recomputes exactly, APIhealthyIDLE: `verification.json` PASS. `artifact-hashes.json` records every local artifact except itself.
- Actual offline Three report c PASS20views/0pageerrors; source/delivered/proposal with orbit/download/control-net, fixed original-bounds framing and aspect-correct fitted reference views. Comparison PNG and fitted front PNGs visually inspected: recognizable objects; rough car front details/unseen-side guesses remain. Earlier a/b render passes retained externally; rerender c follows framing/aspect corrections only, no inference rerun.
-18backend Surface tests PASS;40frontend settings/Fusion/intake/history tests PASS. Python compile and JS syntax PASS. No general repository-wide test claim.
- Context check exit1 (broad existing fingerprint/index drift), retained in `output/verification/surface-image-context-check-20261107-final.txt`. Owned diff check PASS excluding shared STATE's unrelated blank EOF also present in prior checkpoint. No global index/fingerprint refresh or unrelated whitespace cleanup.

## Recovery / next action

- Completed; no owned inference/measurement/browser process pending. Live API3172 retained healthyIDLE, desktop retained. Original sources/projects untouched. Report `output/verification/surface-image-benchmark-20261107-a/report.html`, comparison.png, per-object delivered.glb and rejected drafts ready for user review.
- Next engineering task: topology-preserving layout that retains connected components and handles plus detail within existing deviation thresholds. Do not claim real-object finishing accepted based on synthetic fixtures or machine-epsilon evaluator agreement. This benchmark did not redesign the engine.

## Handoff / completion

- Updated Surface contract/STATE/changelog and shared notes with actual failure evidence. Three diagnostic scripts permit fresh serial reruns in a new folder. Initial checkpoint0d77ff3453c8748c96535c0eaac20fa00177741a; final Guardian checkpoint follows. User deliverable includes two actual input images, freshly generated/delivered models, rejected control-net views, measured metrics and inspectable source artifacts. Automatic surface quality remains unqualified.

- Checkpoint:18focused Surface document/finish/routes tests PASS; diagnostic Python compilation and report JS syntax PASS. Production panda c53be41f active, output/verification/surface-image-benchmark-20261107-a, harness exec session26775;21/40steps at230s, no inference error. Serial harness records actual resources and event timings, no cached geometry. Independent measurement and offline Three report scripts prepared but not yet run; wait for both jobs before heavy analysis/rendering.
- Regression milestone:40frontend tests PASS (Fusion/settings/intake/history), log output/verification/surface-image-frontend-20261107.txt. Guardian owned-source checkpoint0d77ff3453c8748c96535c0eaac20fa00177741a saved at refs/autosave/surface-image-benchmark-20261107, main/shared staging retained.

- Panda fresh production c53be41f completed578.325s (shape472.4s, native finish88.843s). Finish REJECTED honestly:1425patches/12915controls; proposal not watertight/Euler-3 versus sourceEuler8; original retained. Native evaluator agreement1.11e-16 and shared-edge gap2.50e-16 do not establish whole-model validity.526resource samples, peak treeRSS2.13GiB/minimum available4.28GiB/systemVRAM1982MiB. Source and proposal copied to benchmark/panda. Car serial job now active, see car/report.json for ID; no heavy analysis/render overlaps inference.

- Both production jobs finished successfully as image-to-3D generations; Surface acceptance0/2. Car f12c2f1e completed643.066s with236128triangles,1396proposed patches/12565controls/native fit71.906s. Car proposal is closed/oriented but Euler1 versus source-18; rejected for holes/handles change. Original retained. Car peak sampled treeRSS2.65GiB, minimum available4.72GiB, systemVRAM2084MiB. API3172 healthyIDLE; no inference child remains.
- Independent measurement a failed before work because direct script lacked repository import path; bootstrap corrected in owned diagnostic only. Retained failure log; retry b/session90013 is measuring real geometry/cameras (no model inference). Distances saved as NPZ; camera outline optimization is explicitly not3D ground truth. Native binary/runtime hashes captured after runs. Visualization still pending.
- Final Guardian source/docs checkpointfd45279599876b9e0cbf137990edccd304c5765d saved at refs/autosave/surface-image-benchmark-20261107; main/shared index hash unchanged. API3172 has no descendants, systemVRAM208MiB/0percent utilization; all owned jobs exited. Completion receipt only appended after snapshot.
