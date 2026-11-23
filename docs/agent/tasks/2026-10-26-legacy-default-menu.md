# 2026-10-26-legacy-default-menu — Hide placeholder and show legacy options

- Status: complete
- Updated: 2026-10-26
- Owner: Codex (legacy default/menu task)
- Goal and acceptance checks: Connections contains Batch processing and Multiple image generation without Placeholder 3; legacy architectures/candidate inspection visible by default, checkbox remains usable. Frontend build.
- Authorized scope and exclusions: DropZone menu, useDevStore legacy default, matching DevTools description, task/changelog. User follow-up adds App corner batch button visibility and a Developer Tools UI toggles checkbox (off by default, session override). No backend/model lifecycle changes.
- Files owned / potentially shared: genie3d-app/src/components/DropZone.tsx and genie3d-app/src/App.tsx (pre-existing modifications), genie3d-app/src/store/useDevStore.ts, genie3d-app/src/components/DevTools/DevToolsModal.tsx; shared notes appended only.
- Starting baseline: main with extensive unrelated changes. Mandatory rules, shared handoff, latest updates and relevant source inspected. No narrower frontend AGENTS.md. Earlier phone task complete.

## Checkpoints

- Source confirms one Placeholder 3 entry in Connections array, and nonpersisted legacyGeneration false store default. Change default to true; retain session checkbox and experimental assembly default false.
- React checklist applied to bounded edits: no hooks/effects/imports/render lifecycle changes; menu and checkbox semantics retained.
- Initial frontend build PASS. Follow-up: add showBatchCornerButton store flag (false), consume in App, expose in a semantic UI toggles fieldset. Preserve separate Return to batch review action and Connections entry. Build again after follow-up.

## Validation

- Initial and combined npm run build: PASS (TypeScript/Vite, existing externalization/chunk warnings). Context check FAIL for broad source-fingerprint drift/stale generated index; no unrelated baseline refresh. No new tests for reversible menu/copy/default change; native visual acceptance unrun. React checklist reviewed: labeled controlled checkbox in fieldset/legend, primitive App subscription, no effects or pipeline changes.

## Recovery / next action

- Delivered all three requests; no pending processes, restarts or Git mutations. Next: inspect Connections, legacy options and UI toggle during normal desktop use. Scoped logical commit recommended after shared-file review.
