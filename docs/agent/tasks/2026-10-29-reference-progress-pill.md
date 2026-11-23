# 2026-10-29-reference-progress-pill — Centered reference generation progress

- Status: active
- Owner: Codex (reference progress task)
- Goal: small neutral liquid-glass percentage pill exactly centered over the reference skeleton; approximate overall progress grounded in real generation milestones.
- Scope: reference image progress transport, Diffusers step reporting, initial prompt/reroll UI, focused tests and notes. No model loading policy, weights, GPU admission or animation redesign.
- Files: ReferenceGenerationVisualizer.tsx/new CSS/progress hook; narrow shared App.tsx and SegmentView.tsx integration; server.py, concept_generator.py, orchestrator/model_orchestrator.py and diffusers_adapter.py; new progress registry and tests.
- Baseline: main, extensive pre-existing dirty work including App/SegmentView/server/diffusers adapter. Preserve all existing edits. No narrower AGENTS.md found in app/API trees.

## Evidence and decisions
- Actual initial prompt enters SegmentView loading overlay; reroll uses the same visualizer. The legacy reference view is not the primary path.
- Existing /text2image holds its HTTP response until completion. Add optional request-scoped progress polling, preserving response and callers without progress IDs.
- Research: https://huggingface.co/docs/diffusers/en/using-diffusers/callback documents callback_on_step_end for completed denoising steps. Reserve ranges for preparation/decoding/cleanup; overall percentage is an estimate, never elapsed-time fiction or 100 before delivery.
- Overview context packet attempted: FAIL because existing packet exceeds 24,000-character budget (116,729 chars). Read targeted state/index/source instead.

## Validation
- Pending implementation, focused backend/frontend checks, build and isolated visual verification. No real GPU run or app/API restart planned.

## Next action
- Implement request-isolated bounded progress records and actual stage/step reporting, then wire both loading paths and verify.

## Implementation checkpoint
- Added reference_progress.py ContextVar/thread-safe bounded registry; /text2image optional progress_id + GET status; actual lifecycle/step milestones. concept_generator API unchanged.
- Initial prompt and reroll supply unique IDs; single SegmentView poll subscription feeds pill and history; removed simulated reroll timer. Neutral96x52px glass pill centered with CSS transform.
- npm run build --prefix genie3d-app PASS. Focused tests next; no model/app restart.

