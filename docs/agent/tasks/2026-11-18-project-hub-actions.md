# 2026-11-18-project-hub-actions — Compact Project Hub action row

- Status: complete
- Updated: 2026-11-18
- Owner: Codex /root
- Goal and acceptance: New project occupies roughly three quarters of one row; search icon and inert notification bell occupy the right. Search opens the existing expanded Projects browser and focuses its search input; preserve search/filter/actions and keyboard dismissal.
- Authorized scope: ProjectHubContent.tsx and WorkspaceShell.css, maintained docs/changelog. No backend, native menus, model work or app restart.
- Starting baseline: main; extensively dirty shared workspace, including both source files. Read mandatory rules, handoff/latest comments, state/index, task workflow and relevant operations. No narrower AGENTS.md found under genie3d-app. Overview packet attempted but exceeds its 24,000-character budget; used targeted reads instead.
- Preservation: pre-edit source copies in output/verification/project-hub-actions-20261118/.

## Checkpoints

- Before implementation: existing ExpandedLibraryDialog and ExpandedViewToolbar already provide the large Projects search/browser. Reuse them; add originating-button focus restoration for the new search trigger.

## Validation

- PASS: frontend TypeScript/Vite build; existing external-module/chunk warnings only.
- PASS: isolated actual-component synthetic browser fixture, eight checks: 189px/260px New project width (72.7%), aligned search/bell, removed inline input, inert bell, preserved New project callback, popup search focus/filter/clear, Escape and close/keyboard focus, original expand action focus. Zero JS errors. Inspected hub.png; popup screenshot and report.json retained alongside verify.mjs in the evidence directory.
- Initial browser launch denied by sandbox; approved rerun succeeded. First run caught focus targeting the old expand button when toolbar remounted; fixed and all eight checks passed on rerun.
- Context check exits 1 for inherited broad source fingerprint drift/stale generated index. No broad refresh. Native visual acceptance/restart not run.

## Recovery / next action

- Implementation and operation/changelog updates complete. Existing expanded browser/search logic reused; separate origin ref preserves correct keyboard focus for both opening controls. No backend/native/model restart command.
- Final scoped Guardian checkpoint requested using an isolated index; receipt planned at output/verification/project-hub-actions-20261118/checkpoint.json. Shared HEAD/index must remain unchanged. Next: user visual review; no task-owned diagnostic process remains after completed check.
