# First-intake routing and worker pressure failures

Owner: Codex /root. Status: active.
User request: multi-photo default must select the actual Fusion backend on first try; diagnose staging/candidate RAM growth and emergency abort/cleanup. Brief physical RAM pressure is not sufficient reason to cancel productive work.
Scope: App.tsx/multi-photo routing helper and focused frontend test; isolated worker pressure/cleanup and focused tests; runtime stage evidence and docs. Preserve all unrelated sidebar and geometry changes. No model quality reduction, no arbitrary removal of all safeguards, no killing unrelated processes.
Initial source findings: App handleMultipleImages accepts arbitrary modelId or stored multiview choice. MultiImageInput labels every non-VGGT ID as Genie Fusion and submits it unchanged. Monitor kills Fusion workers on a single <768 MiB availability sample, regardless of commit capacity or duration. Cleanup relies on polled descendants, can miss children, and reports incomplete after bounded waits. Latest failed state preserved three prior meshes.
Next: normalize multi-photo route before screen and submission, inspect actual stage memory, replace transient-pressure kill with sustained-pressure handling, strengthen owned-tree cleanup and verify focused failures. Snapshot before edits.

## Implementation and evidence
- Multi-photo intake canonicalizes stale single-image IDs; submission sends exactly one canonical model_id (settings no longer appends a second override). Callback tests exercise stale Hunyuan input and multipart contents.
- App's multi-photo generation preview changed from animated SVG/filter composition to a single static source image. Source quality untouched. Suspected renderer workload mitigated; exact native allocation cause not proven.
- Saved job 685d6c25: evidence begins with 5.65 GiB available, candidates 1/2/3/4 begin with 5.38/4.84/3.94/2.10 GiB. WebView PID47296 private commitment is 1.29/4.13/9.64 GiB before candidates 2/3/4; three 256 priors persisted. This supports renderer accumulation, not a claim Hunyuan alone exceeds capacity. Physical RSS and private commit differ.
- Active worker monitor now tolerates brief low physical RAM and low physical RAM with adequate Windows commitment. Ten-second sustained combined pressure triggers cancellation; Windows commit exhaustion remains an error; fresh-launch admission remains 1.5 GiB. Algorithm-specific allocation checks unchanged.
- WorkerJob kernel ownership terminates all descendants, including ones not enumerated. Fifteen worker/pressure tests pass including actual Windows unenumerated-child cleanup; 13 initial frontend checks pass, then 11 final routing callbacks pass. Production frontend build passes.
- New native build underway; running debug app PID34540 untouched. Requested permission to restart because visible project is unsaved. Do not restart without response. Existing worker code inside long-lived API may still be stale until restart. No full multi-candidate quality/RAM success claimed.

## Deployed checkpoint
- User explicitly authorized restart as-is. Verified old PID34540 executable belonged to this workspace, suspended it before child cleanup, stopped all 13 observed owned processes and verified exit. No unrelated apps touched.
- Native release build passed and launched new app PID31380. /health returns ok / IDLE. Largest observed fresh WebView private commit ~238 MiB; backend ~1680 MiB private. This is startup evidence, not a sustained-generation leak pass.
- Frontend production and native release builds pass; focused routing callbacks 11 pass, generation-settings pair passed earlier, backend pressure/worker tests 15 pass. Documentation check passes 236 fingerprints. Scoped diff whitespace check passes.
- Source repair/deployment complete. Remaining acceptance: fresh first-drop native submission and real long multi-candidate run with renderer/private-commit trace. Three completed source priors from failed job remain intact. No claim the final visualizer mitigation has yet proven sustained-memory recovery.
