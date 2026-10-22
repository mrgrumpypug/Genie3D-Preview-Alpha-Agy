# Fusion / Batch subject review parity

- Status: complete (implementation/model-free validation; real GPU timing acceptance open)
- Owner: Codex
- Updated: 2026-10-22
- Objective: Fusion is the UI/UX reference; align shared Batch review interactions and remove avoidable Auto Select work/delay.
- Scope: shared subject selection/review presentation, Batch preparation/preview/workspace, focused tests and documentation. No model loading, hardware admission or generation architecture changes.
- Baseline: main, existing uncommitted App/DropZone/explorer/docs integrations preserved. Previous batch presentation checkpoint 6c3ef15; no other writer indicated in latest shared updates.
- Findings: same segmentation endpoint/options; Batch adds PNG decode/alpha scan and synchronous OPFS persistence; manual retry waits behind unrelated queued photos. Separate preview/checkerboard/status/tool implementations explain drift. Fusion may reuse reconstructionSelection on entry; Batch only reuses its own draft.
- Acceptance: shared review chrome/background/badges; Batch manual lasso available; manual requests prioritized without concurrent GPU calls; reusable completed selections bounded; focused behavioral tests/build/context checks. Live model speed/native acceptance separately reported.

## Checkpoints
- Read safety/handoff/latest updates/state/index/workflow/operations and relevant source. Overview packet failed its existing size budget (99,608 > 24,000 characters); no packet shared externally.

## Next action
- Implement bounded shared selection reuse, queue priority and Fusion-based review presentation; test without starting inference.

## Final implementation / evidence
- Shared SubjectReviewChrome is used by Fusion and Batch. Batch adds Fusion lasso, image grey backing/dark viewport, neutral badge state, settings divider/title. App hides underlying editor while Batch is open to stop Project/Back overlap.
- Shared auto selection preserves existing transparent PNGs, caches completed exact-File results (20 / 32 MiB maximum) and bypasses cache on explicit Auto Select. Cache does not compare filenames or claim reuse for newly created File objects.
- Batch manual retries/lasso are next after current selection, with no concurrent model calls. Small reviews retain bounded Files without serial OPFS writes; larger collections still use owned OPFS. Generated GPU code/locks/unload policy unchanged.
- Build PASS (existing externalization/chunk warnings). Final focused suite: batch-review, batch-processing, generation-history, fusion-settings-controls, multiview-submission. Earlier 51 PASS, added OPFS/lasso checks PASS; final combined run recorded in AGENT_UPDATES.
- Targeted oxlint: zero errors, five existing set-state-in-effect advisories. React checklist reviewed: bounded buffers, cleanup, focus/escape, original-pixel coordinates and disabled Start during lasso.
- Browser: transparent two-image intake reaches ready without inference; Fusion chrome/background/badges visually verified, Reselect/Cancel and Start interlock pass. Clean load has zero console errors. Initial HMR dependency-array-size warning came from editing hook dependencies while mounted; clean startup resolves it. Proof: output/verification/fusion-batch-parity-20261022/review.jpg. Temporary tabs closed.
- Initial new priority regression fixture re-enabled its queue during shutdown and hung; stopped only its identified node test process, corrected fixture, final tests pass. No inference/Start/native app or API restart; no owned process remains.
- Documentation updated: BATCH_PROCESSING, STATE, CHANGELOG; source baseline refresh and context295 PASS. Existing unrelated shared edits remain preserved.

## Remaining qualification / recovery
- Real opaque-photo cold/warm segmentation and native visual acceptance are unrun. Same endpoint/options/release policy does not prove equal end-to-end latency; Fusion may enter with prepared reconstructionSelection, whereas a new Batch draft had to prepare each original.
- Development Vite1420 reflects source changes; frontend dist rebuilt. Packaged native executable was not rebuilt/restarted.
- Owned sources/task are scoped for a Guardian checkpoint, with only own MultiImageInput hunks. App overlay visibility depends on pre-existing uncommitted explorer/batch integration and stays in shared working tree. Do not discard it or other shared integrations.
- Next: measure matching real input paths (fresh vs prepared) with actual timings if speed remains unequal; do not change segmentation model lifetime or weaken reservations without a separate ownership review.
