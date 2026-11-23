# Project generation activity and New project scheduling

- Status: complete for session-only held-generation workflow; simultaneous inference remains unavailable
- Updated: 23 November 2026
- Owner: Codex
- Goal: Clicking New project during generation preserves the running project, shows a small activity circle by its name, and offers Simultaneous generation / Queue after all is generated. Unavailable simultaneous execution needs a truthful red explanation and queue default. Show a Queue entry below New project only when relevant.
- Authorized scope: project hub and project generation workflow; preserve existing changes, generation settings, artifacts and host-RAM policy. No model execution or native/backend restart.
- Files: App.tsx, useProjectStore.ts, features/projects modules, SegmentView.tsx, DropZone.tsx, CloseGuardModal.tsx, ProjectHubContent.tsx, WorkspaceShell.css, server.py, generation_availability.py, batch_scheduler.py, focused tests/diagnostic and maintained docs. Existing native menu sources untouched. Shared Auto planner/library/divider changes preserved.
- Baseline: main; substantial inherited tracked/untracked changes. No Git recovery or destructive operation. Source observations below describe the pre-change implementation.

## Inspected implementation

- App.tsx handleStartNew calls resetWorkspace through the dirty-project guard. resetWorkspace increments generation epochs, cancels activeMeshJobRef and clears the singleton project session.
- Mesh completion and prompt completion write into useProjectStore.getState(), rather than an immutable originating project session. Opening a different project without isolating ownership could associate results with the wrong document.
- server.py /generate rejects additional work while gen_runner.is_busy(); /reconstruct also checks orchestrator/lifecycle ownership. hardware_arbiter.py uses exclusive reservations for interactive work. Existing batch parallel admission does not confer concurrent interactive support.
- ProjectHubContent only shows an unsaved project after meshVersionsCount becomes positive. The initial running project therefore also needs a visible row before its first result.
- Existing RAM policy allows no guessed free-RAM cutoff. Do not imply a hardware shortage when the actual blocker is unsupported pipeline concurrency.

## Implemented behavior

1. Keep each originating session and its job/output ownership independent of the visible project; preserve unsaved results, composer drafts and dirty-project handling. Existing editor guards preserve masks/sculpts before switching.
2. New project opens its composer immediately while old work continues. Actual submitted inputs/settings, rather than an empty project, become queued work.
3. Show a small spinner by running projects; queued projects show position/status. Queue appears beneath New project only while pending work exists, with return-to-project and cancellation controls.
4. Chooser offers the requested two options. Simultaneous is unavailable with a truthful red reason because interactive inference is exclusive; queue is default. A raw utilization/free-RAM snapshot cannot establish eligibility.
5. Queue dispatch waits for relevant interactive/batch ownership to release. Explicit busy rejections retry the captured request; ambiguous mesh submission loss does not resubmit. Terminal observers remain mounted across navigation and reconnect without releasing ownership. Source/session identity and request provenance are preserved.
6. Session-only persistence is explicit. Browser unload covers background work; native close reviews all unsaved documents and presents explicit stop/keep controls for unfinished computation. A saved result's submitted prompt is not mistaken for an unsaved composer draft.

The maintained [feature/ownership contract](../PROJECT_GENERATION_QUEUE.md) describes extension points and limitations. No viewport source change was retained; the model-return diagnostic needed to wait for an actually loaded synthetic model.

## Validation

- 23 November: 84 focused frontend tests PASS: `node --test tests/project-generation-queue.test.mjs tests/project-library.test.mjs tests/generation-history.test.mjs tests/fusion-completion.test.mjs tests/multiview-submission.test.mjs tests/batch-review.test.mjs tests/auto-batch-iterations.test.mjs` from genie3d-app. Existing callback fixtures were updated for captured sessions and asynchronous admission.
- 23 November: `venv/Scripts/python.exe -m unittest discover -s tests -p test_generation_availability.py`: 5 PASS, including actual availability/job-identity API contracts with substituted owners and no model startup.
- `venv/Scripts/python.exe -m unittest discover -s tests -p test_fusion_routes.py`: 12 PASS after elevated rerun. First sandbox run had seven temporary-directory permission errors, not model failures.
- Actual App browser diagnostic: 10 checks PASS, zero page errors, inspected desktop/narrow/close PNGs at `output/verification/project-generation-queue-20261123/`. Covers originating mesh/reference handoff, automatic queue dispatch, queued cancellation, stream reconnect, session/draft return, menu containment/focus and stop/keep guard. Synthetic cube/image and intercepted API/native adapters; no GPU inference/native qualification claim.
- Initial Edge sandbox launch EPERM resolved through escalation. Early diagnostic attempts used a nonexistent textarea selector, sampled an unloaded viewport, and encountered shared Vite watch/cache changes. Final diagnostic uses explicit loaded-state polling, disabled watching and a private cache. A genuine permanently closed EventSource case was fixed with explicit reconnect while retaining the lease.
- Broader viewport-performance static source test exposed the inherited pointer-handler assertion failure; no task viewport change retained. Focused task tests above pass.
- Final 23 November frontend build PASS (elevated rerun after sandbox blocked Vite's Windows path helper); existing manifold externalization/chunk-size warnings remain. `npm run lint -- --quiet` exit 0. Earlier transient shared search-ref TypeScript error was corrected by its owning chat; no overlapping search implementation changed here.
- Overview context packet attempted: rejected as over its 24,000-character limit (172,734 characters). Selective source/docs used instead.
- `python scripts/agent_context.py check`: exit 1, inherited broad source-fingerprint drift and stale generated index. No broad refresh performed.

## Completion / next action

Source implementation and synthetic user-flow verification complete; ready for user review. Final context check exit 1 retains broad inherited fingerprints/index drift; no broad refresh. Scoped Guardian ref will be `refs/autosave/project-generation-queue-20261123`; receipt at `output/verification/project-generation-queue-20261123/checkpoint.json`. It preserves named files including inherited/shared edits without moving main or the shared index. No task-owned model, browser, server or worker remains after diagnostics. No task-triggered backend/native restart; compatibility summaries allow existing backends to schedule. Native/GPU real-generation matrix, durable cross-restart queue storage and simultaneous interactive workers remain separate unqualified work, not claimed as completed.

Guardian receipt confirmed: `d3625c62fe34344f96fe7beb20b40212e8e4ac47`, ref above, 26 named files. Shared HEAD `95886d34963308a02ea9a70dd15aa0dedfef06c7` and shared index unchanged. First checkpoint helper invocation stopped at PowerShell's ambiguous `-p` binding before creating a commit/ref; argument-array invocation corrected it. This is a scoped preservation receipt, not a claim to snapshot all unrelated working-tree modules.
