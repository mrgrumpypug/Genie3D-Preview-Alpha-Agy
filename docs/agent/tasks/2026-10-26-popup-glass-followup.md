# 2026-10-26-popup-glass-followup — Unify model popup surfaces

- Status: complete
- Updated: 2026-10-26
- Owner: Codex (popup glass follow-up)
- Goal and acceptance checks: Model menu, Instructions/View native submenu surfaces and model installer use the same glass background/filter/border/shadow as Add/Connections. Preserve sharp surroundings, layout/actions and existing shared edits. Build and computed-style/browser verification.
- Authorized scope and exclusions: Presentation only in ModelPicker, ModelSubmenuSurface, ModelInstaller, DropZone Add/Connections and shared globals.css. No native window behavior, backend or model changes.
- Starting baseline: main with extensive dirty work preserved; mandatory/shared instructions and latest notes read. Earlier popup-glass task reviewed; shared tokens use translucent gradient, blur24/saturate140, border/shadow.
- Files owned / potentially shared: Four listed TSX components, globals.css, existing model_installer_verify.mjs diagnostic, this task; shared docs/log appended/updated narrowly. Preserve prior modifications.

## Checkpoints

- Add/Connections already use standard tokens. ModelPicker uses 96% opaque independent fill/filter/border/shadow. ModelSubmenuSurface uses solid #0C0D16. New installer uses shared background/filter/border but lacks standard shadow/Webkit filter.
- Apply one shared surface class to those panels, so future token changes propagate. Preserve transparent native root; CSS backdrop filter cannot establish blur of content belonging to a different OS window. Native visual acceptance remains explicit.
- Delivered shared class to all five surfaces (Add/Connections share one renderer), preserving geometry and actions. Installer receives full standard filter/Webkit filter/shadow; previous opaque fills removed. React checklist: presentation-only components, no new application effects/state; diagnostic mocks only native event transport.

## Validation / next action

- Final npm run build PASS (TypeScript/Vite; existing externalization/chunk advisories). Scoped git diff --check PASS.
- node scripts/diagnostics/model_installer_verify.mjs PASS actual components: menu, installer and both submenu modes have identical computed translucent gradient, blur24/saturate1.4, border and shadow; installer backdrop filter none. Existing installer retry/selection/Escape checks retained and pass. Zero page errors. No real downloads. Diagnostic fixture/browser closed.
- Earlier diagnostic attempts failed from fixture-only font-import stripping, root clipping and exiting animation locator overlap. Corrected fixture; final run passes. Application source was not changed to bypass these fixture failures.
- Visually inspected output/verification/popup-glass-20261026/model-menu.png and model-installer.png: matching panels and sharp surrounding grid. Synthetic content only. Add/Connections source consumes the exact same class; final build covers that change.
- Context check FAIL for broad existing source-fingerprint/index drift plus owned edits; no unrelated baseline refresh.
- Architecture/changelog/shared notes updated. No app restart, GPU test or pending owned process. Next: native desktop visual acceptance of separate transparent submenu windows during normal use. Logical commit recommended after shared-file review; no Git mutation performed.
