# Multi-view paste, generation settings and selection lifecycle

- Owner: Codex root
- Status: complete (implementation; full native/GPU acceptance unverified)
- User request: fix intermittent duplicate pasted pictures in dev mode; restore mouse paste; reuse single-image settings including octree; remove selection controls from generation settings; unload automatic selection models immediately.
- Scope: intake, shared generation controls, multi-view request parameters, segmentation release and focused tests. Preserve pre-existing edits. No unrelated cleanup or model architecture changes.
- Evidence: supplied screenshots show duplicate full images and 2.7 GiB VRAM after selection. Clipboard dedup currently relies on unstable file metadata; context menu suppressed globally outside text inputs; multi-view panel omits real generation controls; noninteractive segmentation skips precache but retains its engine.
- Baseline: recovery/test-tree-candidate-3, extensive existing edits; git status and mandatory rules read. Using existing genie-task workflow.
- Files: DropZone.tsx, multiImageFiles.ts, GenerationSettingsControls.tsx, useGenerationSettings.ts, SegmentView.tsx, MultiImageInput.tsx, App.tsx, server.py; focused tests and maintained docs.
- Decisions: reuse existing control JSX and state/defaults rather than reproduce a subset. Preserve generation memory preflight; actual model unload now precedes selection response. Do not stop the user's dev processes.
- Next: user closes/relaunches dev app to restart Python, then performs GPU acceptance. HMR updates frontend but does not restart the managed Python backend. No GPU success claimed.

## Checkpoints and validation

- Content hashes computed before pure React state append; concurrent duplicate clipboard deliveries with changed names/timestamps collapse to one. Mouse menu reads clipboard and uses the same intake path.
- Shared controls preserve single-image settings layout, hardware defaults, options and persistence; 2mv camera assignment moved to image toolbar and final Generate placed in fixed settings footer. All settings are forwarded to GenerationJob.
- Read engine registry locks, base-engine unload, BiRefNet ownership and interactive-session unload before changing lifecycle. /segment_sam2 with precache_interactive=false force-purges registry/interactive models in finally, including fallback errors; full interactive editor behavior remains separate.
- Frontend tests: 19 pass (`node --test --test-isolation=none tests/multiview-submission.test.mjs tests/generation-history.test.mjs`). Includes simultaneous metadata-changing duplicates, mouse clipboard intake, generation settings fields, failures and cancellation.
- Backend: 4 reconstruction tests pass; 2 selection release tests pass. First cleanup-test run used a wrong endpoint URL (404); corrected to actual /segment_sam2 and reran successfully. Inference mocked, actual endpoint code executed.
- `npm run build` passed after shared hardware-default extraction; existing chunk/external-module warnings only.
- Browser: background localhost:1420 dev page, synthetic clipboard image pasted three times then through actual mouse Paste menu; exactly one staged remove-image control remained, menu appeared and dismissed, no clipboard error. This is browser UI evidence, not native WebView or GPU inference evidence. Repeated the same keyboard and mouse test with a valid generated 64x64 PNG: exactly one rendered image and one Remove control remained after three keyboard pastes plus mouse Paste. Initial tiny fixture was replaced because it did not decode.
- Logical commit checkpoint requested here. Extensive pre-existing shared edits preserved; no Git mutation or process shutdown.

- Final context refresh/check passed: 172 source fingerprints and document links.
