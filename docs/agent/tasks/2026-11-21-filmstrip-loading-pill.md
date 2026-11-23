# 2026-11-21-filmstrip-loading-pill — Shared thumbnail loading appearance

- Status: complete
- Updated: 2026-11-21
- Owner: Codex (/root), loading-pill task
- Goal: every generating filmstrip thumbnail displays one centered glass pill with only its loading percentage, matching the main viewport material and typography.
- Scope: shared history thumbnail, batch generation thumbnail, compact reusable pill, focused verification and documentation. Preserve selection/context-menu behavior and progress sources. No backend, model, native-menu or layout redesign.
- Owned files: GenerationHistoryRail.tsx loading branch; ThumbnailProgressPill.tsx/CSS; BatchReviewWorkspace.tsx generating thumbnail branch; batchReview.css thumbnail positioning/fallback label selector. Shared documentation: AGENT_UPDATES.md, CHANGELOG.md, DOCUMENT_DOCK.md, BATCH_PROCESSING.md.
- Baseline: branch main; extensive existing uncommitted work including history rail, batch workspace and globals. Latest filmstrip context-menu work is complete. Native-menu review freeze remains outside scope.
- Acceptance: percentage-only centered pill, no radial/conic loader or Drafting text, shared viewport glass style, live progress and 0–100 display, completed previews/selection/context menu retained, batch RUNNING thumbnail follows same rule.

## Checkpoints

- Inspected mandatory rules, shared handoff/latest updates, state/index, task workflow, operations and current source. Overview packet command fails because maintained packet exceeds its 24,000-character limit (172,575 characters); selectively read relevant files instead.
- Found inline conic ring, large blue percentage and Drafting label in shared ArtifactThumbnail. Main viewport ReferenceGenerationVisualizer.css defines the reference glass material. Batch review has a separate filmstrip and currently displays RUNNING status text.
- Added compact reusable ThumbnailProgressPill importing the existing viewport glass CSS. No state/effects/timers or progress estimation; display uses finite rounded/clamped 0–100 values. History selection/context menu retained and optional loading preview can remain underneath. Batch RUNNING cards use the same pill; batchReview.css provides a positioned thumbnail container and excludes the pill from fallback-label styling.
- Browser inspection found batch fallback text color overriding the base pill color; corrected the selector and added computed-style parity checks for actual batch thumbnails. Initial diagnostic incorrectly counted the retained selected checkmark as loading text; corrected the harness assertion only. Initial esbuild launch was sandbox-blocked; approved isolated browser invocation completed successfully.

## Validation

- `npm run build` in genie3d-app: PASS, existing browser externalization/chunk-size warnings. Final build repeated after the batch selector fix.
- `node --test genie3d-app/tests/generation-history.test.mjs genie3d-app/tests/batch-review.test.mjs`: PASS 34/34; expected save-failure fixture messages only.
- `node scripts/diagnostics/filmstrip_preview_verify.mjs`: PASS 16 actual-component checks, zero JS errors; selection/context-menu/source callbacks retained.
- `node output/verification/filmstrip-loading-pill-20261121/verify.mjs`: PASS 11 actual-component checks, zero JS errors/API writes. 0/intermediate/100 display, centering, live changes, finite/clamped input, completed/optional previews, narrow layout, actual batch polling conversion and exact computed glass/type parity checked. Visually inspected history-900.png, history-360.png and batch-900.png in that directory.
- Focused oxlint: exit 0; four existing set-state-in-effect warnings in untouched history/batch effects. New pure component and changed branches reviewed with React best-practices checklist: direct imports, no new hooks or subscriptions, inherited font, pointer-transparent indicator, semantic progressbar and existing thumbnail labels/click handling retained.
- `python scripts/agent_context.py check`: exit 1, broad inherited source drift plus scoped changes and stale generated index. No broad refresh. Maintained contracts/changelog updated.
- Native desktop and real inference not exercised; isolated browser uses actual components and mocked read-only batch responses. No app/model restart.

## Recovery / next action

No owned browser/server processes remain. Shared rule is documented in DOCUMENT_DOCK.md and BATCH_PROCESSING.md. Scoped Guardian checkpoint requested after final build/docs check; receipt saved beside the browser report. Preserve native-menu review freeze and other existing edits. User visual review is the next optional step.
