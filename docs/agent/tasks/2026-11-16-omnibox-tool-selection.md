# 2026-11-16-omnibox-tool-selection — Consistent tools and deliberate multi-image routing

- Status: complete
- Updated: 2026-11-16
- Owner: Codex
- Goal: tool-selected omnibox uses text-only prompt guidance; rename Multiple image generation to Advanced photogrammetry and give it selection/clear behavior matching Batch/Cookie cutter. Multi-image/folder intake without a selected tool asks for an explicit choice in a unified anchored glass menu before proceeding.
- Acceptance: all three tools select/clear consistently; no prompt-area quick-action buttons; + menu supports files/folders; neutral multiple images never silently route to photogrammetry; selection retains files; batch/photo routes remain distinct; native keyboard/pointer flows, responsive glass UI, frontend build and focused regressions pass.
- Scope: App and DropZone UI selection/staging, scoped shared CSS, relevant frontend tests/diagnostics and documentation. Preserve current icon and border-flash repair. No backend reconstruction changes, model inference, native restart or unrelated refactoring.
- Baseline: main, extensive pre-existing dirty work. Relevant mandatory/shared notes and source inspected; no narrower AGENTS.md. Previous multi-image entry invokes file picker directly and routes any staged count >=2 to multiview automatically.
- User clarification: refers specifically to placeholder text inside the omnibox. Removed central 'or' / quick-action controls, retained tool pill and file actions in + menu. Cutter's existing draft/sample Open editor action moves into + menu.

## Checkpoints

- Read Genie task workflow (already applied in this conversation), relevant current state/batch contract; applying React best-practices checklist to changed components. Tool drafts must remain independent, and unassigned staged files must survive explicit route choice.
- Implemented App-owned Advanced photogrammetry selection/clear and mutual exclusion with other tools. DropZone uses plain native placeholders and a selected photo pill; no automatic picker on tool selection. Existing reconstruction callback remains unchanged.
- Neutral multiple images/folders open the shared Tools glass menu with route descriptions. Dismissal is reversible; Continue reopens choice without submission. Neutral files transfer to Batch explicitly, with original names/bytes and independent drafts retained. Neutral staging retains up to the existing batch collection limit (100,000); photogrammetry's separate API limit (20) disables that choice without truncating files. Single selected photo cannot fall back to standard single-image generation.
- Actual-component fixture initial PASS: all three tool selections/clear, chooser/Continue/Escape, explicit photo and batch callbacks, 25-file transfer, single-photo refusal, direct ordinary single-image route, folder + menu (including one-image folder), shared glass and 760px fit; zero JS errors. Existing 34 focused multi/save/stage tests PASS after updating VM contexts for new state. Three-tool border flash regression PASS (zero border frames), preserving pointer and keyboard focus.
- Reviewed actual menu and plain-placeholder PNGs. Added Arrow/Home/End keyboard menu navigation and moved cutter editor recovery into + menu. Next: final integration, narrow layout and refreshed build/validation.

## Validation / next action

- PASS: `npm run build --prefix genie3d-app` (TypeScript/Vite; existing dependency/chunk warnings only).
- PASS: `node --test --test-isolation=none genie3d-app/tests/multiview-submission.test.mjs genie3d-app/tests/stage-navigation.test.mjs genie3d-app/tests/meaningful-save.test.mjs`: 37 tests, including explicit route gating and 1/21-photo refusals. VM contexts updated for the new state; existing retention/save/navigation behavior passes.
- PASS: `node scripts/diagnostics/omnibox_tools_verify.mjs`: 12 actual-component checks covering three tool pills/plain placeholders/clear, + editor recovery, prompt/image callbacks, neutral chooser/dismissal/reopen, explicit photo and Batch handoff, intact 25-file neutral transfer, direct single route, folder picker including single-image folder, shared glass/760px bounds, complete keyboard navigation, 360px selected-tool/action layout. Zero JS errors. Final `report.json` and inspected screenshots in `output/verification/omnibox-tools-20261116/`.
- PASS: `node scripts/diagnostics/omnibox_focus_verify.mjs output/verification/omnibox-tools-20261116/focus`: all three tool clears have zero visible-border samples; outside/Escape and keyboard focus/menu activation pass.
- PASS: `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/omnibox-tools-20261116/cutter-layout --layout-only`: actual + → Open editor entry and existing 320px cutter layout pass, no real AI/API work. Updated old diagnostic entry/reopen steps to use the relocated action. Full cutter geometry/export/AI suite not rerun for this composer change.
- React checklist reviewed: derived selection state, stable hook order/dependencies, listener/preview cleanup, disabled intake controls, semantic native buttons/labels, focus restoration, keyboard navigation and deferred model work. Existing reconstruction/backend behavior unchanged.
- Mandatory `python scripts/agent_context.py check`: exit 1 for the inherited stale source baseline plus scoped source changes/new diagnostics and stale generated index; no broad refresh. `context-check.txt` retains exact disposition. No broken-link errors observed.
- Final scoped Guardian receipt: `output/verification/omnibox-tools-20261116/checkpoint.json`. Main HEAD/shared index preserved. No remaining task-owned browser/server/model processes.
- Next: user visual review in the normal application. No native app/backend restart or model inference performed.
