# 2026-11-08-cookie-cutter-duplicate-intake — Remove repeated first-screen image intake

- Status: complete
- Updated: 2026-11-08 Europe/Prague
- Owner: Codex /root
- Goal and acceptance checks: after composer image/prompt handoff, the editor must not repeat Choose image/Open design/source thumbnail/filename. Keep loaded-image preparation and editing; standalone Open editor still offers initial intake for saved drafts/samples.
- Authorized scope and exclusions: narrow cutter workspace rendering and preview URL lifecycle, existing composer browser diagnostic, required docs. Preserve latest completed curve work, two bars, history, geometry, project state and save/export behavior. No model/API/native rebuild/restart.
- Files owned / potentially shared: cookie-cutter/CookieCutterWorkspace.tsx, scripts/diagnostics/cookie_cutter_composer_verify.mjs; this task, cutter contract/changelog/shared notes.
- Starting baseline: main; extensive unrelated edits retained. Re-read latest shared updates and completed2026-11-08-cookie-cutter-curves task before changes; source now includes smooth-curve controls and shared rendering/geometry, preserved.

## Checkpoints

- Duplicate intake is inside the first settings section; initialInput identifies an explicit first-screen handoff. Hide intake buttons and repeated source preview/name for that route, label remaining controls Image preparation. Keep standalone editor intake/recovery and source data for AI/tracing intact.

## Validation

- PASS `npm run build` in genie3d-app: TypeScript/Vite; existing manifold browser-externalization and chunk-size warnings. Scoped workspace oxlint clean.
- PASS `node scripts/diagnostics/cookie_cutter_composer_verify.mjs output/verification/cutter-duplicate-intake-20261108-a`: five existing Strict Mode browser groups covering file/drop/paste handoff, selected-model prompt, retry/error/late-response, Batch separation and responsive composer. Added absence checks for duplicate picker/design/thumbnail/heading and enabled source extraction after handoff; actual worker produces valid geometry. Zero browser errors; model replies mocked, no inference.
- Visually inspected image-handoff-editor.png: settings begin Image preparation with extraction, without repeated source picker/card. Latest curve controls and history/two bars remain visible/intact.
- Context audit FAIL1 broad pre-existing source fingerprint drift/stale index including intentional edits; no broad refresh. Tracked documentation whitespace PASS. No new unit tests for reversible rendering only; native visual/rebuild/restart unrun.

## Recovery / next action

Complete; no task-owned browser/server process remains after diagnostic cleanup. Guardian private-index checkpoint follows; HEAD/shared index remain unchanged.

## Handoff / completion

Composer-supplied image/prompt now goes directly to Image preparation; redundant intake buttons and source card are omitted. Standalone Open editor retains initial/recovery intake. Original source data and preparation/editing functions remain, with no curve/geometry/model/project changes. Contract/changelog/shared notes updated.

- Guardian checkpoint7b68a6bf10950b553a41056a31b8bff29891a172 verified at refs/autosave/cutter-intake-20261108; HEAD/shared index unchanged. First proposed reference name contained -duplicate, falsely matching Guardian's deletion regex; that update was aborted and independent emergency snapshot20bb90635c0ce3275720b63261d1d891cab27ed9 preserved. The same non-destructive reference update succeeded through Guardian with the unambiguous name above. No destructive command or approval bypass used; append-only shared receipt corrected.
