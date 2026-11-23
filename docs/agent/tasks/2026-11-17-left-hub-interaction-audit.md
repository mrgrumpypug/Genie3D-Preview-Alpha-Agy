# 2026-11-17-left-hub-interaction-audit — Media dragging and unified selection

- Status: complete
- Updated: 2026-11-17
- Owner: Codex
- Goal: audit actual left-hub image click/hold/selection/transfer and explain reported broken dragging; assess a consistent mouse/touch/pen model with hold-and-sweep selection instead of Explorer-style marquee/modifiers.
- Scope: source and actual-component synthetic-file investigation; focused diagnostics, audit/recommendation documentation and task records. Repair only a verified bounded drag defect if evidence supports it; do not silently remove selection methods while user is considering the design. No backend/model/native restart or user media mutation.
- Baseline: main, extensively dirty including hub/CSS/omnibox. Prior tool and border work retained. Mandatory/shared rules, latest updates, current state, relevant operations and gesture source read. Older October instructions explicitly requested quick-drag marquee plus hold sweep; today's user direction is reconsidering that design.
- Acceptance: reproduce unselected/selected thumbnail drag and drop; test selection circles, hold/sweep, click/range/clear, expanded/list/grid surfaces and pointer cancellation; separate source evidence/browser verification/physical-device limits; provide concrete cross-device recommendation and identified tradeoffs.
- Owned files: this task; new diagnostic/audit files; any source repair will be named after reproducing it. No concurrent ownership inferred from stale records.

## Starting findings

- Unselected cards are `draggable=false`; quick movement is committed to marquee and default pointerdown is prevented. Plain card clicks preserve selection. Only a preselected card body is intended to start native HTML transfer.
- Thumbnail images have `draggable=false` and pointer-events:none; drag cancellation handlers apply to selection circles, not the image. Parent-card drag must be verified with actual browser events; do not infer a child-image cancellation defect from adjacent source lines.
- Pointer controller does not branch by pointerType. Tablet parity is therefore an implementation claim to test, not established by shared event names alone.

## Validation / next action

- Findings: actual selected mouse transfer works in both sidebar layouts; unselected dragging starts marquee and stages nothing. Hold activation moves tiles down40CSSpx. Scrollable touch surface has touch-action:none; a96px emulated finger swipe leaves scrollTop0 and changes selection. Selected touch movement emits no native dragstart. Expanded modal blocks direct underlying omnibox transfer; its explicit Stage action works.
- No bounded native-drag plumbing defect was demonstrated. Production behavior remains unchanged because fixing these conflicts requires choosing selection/scroll/transfer rules, which the user is considering. [Audit and concrete shared interaction proposal](../LEFT_HUB_INTERACTION_AUDIT.md).
- PASS: `node scripts/diagnostics/left_hub_audit.mjs`:13observed actual-component cases, zero JS errors; source fingerprints/browser version attached to final report. Generated images only, actual mouse events and Chromium touch events. Physical tablet/pen/Tauri qualification unrun.
- PASS: `node --test --test-isolation=none genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/library-browser-controls.test.mjs genie3d-app/tests/project-library.test.mjs`:37tests. Existing tests assert the current arbitration; this is not usability approval.
- Mandatory context check saved under output/verification/left-hub-audit-20261117/context-check.txt; inherited stale fingerprints plus scoped diagnostic drift/index remain. No broad refresh.
- No production code changes, so no frontend rebuild was required. Audit diagnostic, report, source bindings, maintained docs and scoped Guardian receipt retained under output/verification/left-hub-audit-20261117/.
- Next: user review of the explicit shared browse/select/transfer proposal before removing marquee/modifier rules; physical-device acceptance is required in any implementation. No task-owned browser/server/model processes remain.
