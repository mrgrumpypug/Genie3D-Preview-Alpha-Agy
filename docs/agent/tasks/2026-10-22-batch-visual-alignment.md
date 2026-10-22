# Batch review visual alignment

- Owner: Codex
- Status: complete
- Objective: Remove unsolicited explanatory copy and align batch review directly with Fusion 2.5/base editor presentation.
- Scope: BatchReviewWorkspace/preview/CSS; extract shared Fusion sidebar/model/toggle and layout style primitives used by both batch and Fusion. Preserve independent batch state, automatic preparation, shared zoom, prompt editing, pagination/resource rules and original popup.
- Decisions: Existing global btn styles and exact Fusion toolbar/sidebar spacing; no separate batch-wide button/font reset. One toolbar; no ready banner, explanatory slogans, duplicate counts/name/footer copy or single-page pagination. Name in settings Menu, progress only while active, concise hardware recommendation for parallel mode with details available.
- Files: GenerationSettingsLayout.tsx/generationLayout.ts shared presentation; FusionSettingsControls/MultiImageInput presentation; BatchReviewWorkspace/CSS, subject retry and focused regression assertion; usage/STATE/architecture/changelog.
- Verification: final frontend build and42 focused frontend checks PASS. Browser verifies grid/exclude/include, name via Menu, CADFit toggle, parallel override, prompt edits/3 variations and retained2-image draft. Narrow800px Settings dialog/Start/close pass; viewport reset and tab8 closed. No Start/model run or app/backend restart.
- Typography evidence: shared toolbar48px/8px gap/0x16px padding; shared fieldset14px gap; CTA46px/14px font/650 weight; root/control font Inter via existing btn classes. Model/geometry/toggle presentation is shared code, not CSS approximations. Original Fusion values preserved. Screenshot output/verification/batch-intake-20261022/fusion-aligned-review.png uses synthetic transparent PNGs, with0 browser errors.
- Auto Select uses the existing serial preparation queue; ready-item retry now clears its prior cutout before preparing again. Focused test covers it. Existing failure/resource/persistence rules remain unchanged. No backend modifications.
- Final context294/diff PASS. Targeted lint0 errors/3 existing effect advisories; split layout constants from components to retain Fast Refresh boundaries. Removed a trailing EOF blank caught by diff check, then refreshed/rechecked. Shared prior App/DropZone/explorer/doc edits preserved; only layout hunks staged in shared MultiImageInput.
- Next: user native visual acceptance; no model rerun needed for this UI change. Scoped Guardian checkpoint captures owned presentation/test/task changes.
