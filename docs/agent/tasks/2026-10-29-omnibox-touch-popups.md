# Omnibox popup touch refinement

- Status: complete
- Updated: 2026-10-29
- Owner: Codex (omnibox popup task)
- Goal: modestly enlarge omnibox Add/Tools/model/Instructions/View menus; clearer icons in soft circles matching the supplied reference, existing Genie glass retained, comfortable touch rows. User chose Tools as the replacement for Connections.
- Acceptance: frontend build; actual-component browser visual/layout checks and existing picker/submenu interaction checks. Native manual acceptance remains separate.
- Scope: presentation and associated popup bounds only. No generation, model lifecycle, API, native window or toolbar redesign.
- Owned/shared files: DropZone.tsx, ModelPicker.tsx, ModelInstructionsMenu.tsx, globals.css; append-only shared updates/changelog and maintained architecture note.
- Baseline: main; extensive pre-existing dirty work including all four source files. Preserve prior changes. Latest shared update is document-dock implementation; no overlapping popup task is recorded as active.

## Checkpoints

- Read mandatory safety, shared handoff/latest updates, state/index, relevant source and Genie task workflow. Overview packet attempted but rejected by existing 109388-character budget overflow; retrieved relevant context selectively.
- Target: 44px menu rows, 32px icon circles with 20px glyphs, slightly larger text/panel radii. Keep existing callbacks and glass tokens.

## Validation

- PASS: final `npm run build` in genie3d-app (TypeScript and Vite); standard pre-existing bundle/externalization warnings only. Sandbox spawn EPERM resolved via approved escalation. One subsequent invocation used repository root by mistake and was rerun successfully from the app directory.
- PASS: `node scripts/diagnostics/model_installer_verify.mjs`: actual model selection, installer progress/retry/verified refresh, Instructions/View selection, layered Escape/outside dismissal, constrained viewport bounds and shared computed glass styles. Synthetic API only; no downloads.
- PASS: `node output/verification/omnibox-touch-20261029/verify.mjs`: actual DropZone Add/Tools/model menus, 32px circles/20px SVGs, 44px rows/actions, single-file chooser, touch Batch selection/check state, Escape/outside dismissals, desktop/540px bounds, zero page errors. Final renamed screenshots inspected in that evidence directory.
- PASS: scoped `git diff --check`; React accessibility/lifecycle checklist reviewed.
- FAIL: `python scripts/agent_context.py check`: existing broad fingerprint/source-index drift, including changed source. No unrelated baseline refresh performed. Overview packet also exceeds its existing context budget.
- Not run: native manual/physical-touch acceptance or packaged native rebuild. No app/API restart or inference requested/performed.

## Recovery / next action

- Implementation and checks complete; next useful action is user visual acceptance during normal development-app use. No owned test/server/browser process remains running.
- Request Git Guardian safety snapshot to preserve shared dirty source without staging unrelated work into a feature commit.

- Implementation checkpoint: enlarged popup families, shared icon/focus/touch styles, measured submenu bounds. Initial build sandbox spawn EPERM; approved npm run build PASS. Corrected an initially misplaced task-log append (temporary nested log removed; root log updated). Next: browser screenshots and interaction/viewport constraints.

- Browser checkpoint: existing model_installer_verify.mjs PASS (model/installer/submenus); actual DropZone verify.mjs PASS including screenshots,44px targets,circles/glyphs,touch Batch state,file chooser,dismissals,bounds,zero page errors. Found/fixed main model popup vertical clipping via available-height scrolling/horizontal clamp. Fixture-only Clear label mismatch and animation measurement timing corrected.
- User explicitly chose Tools; changed visible menu label/tooltip. Reviewed React checklist: no new async work/dependencies,layout listeners cleaned up,decorative icons hidden from accessibility,existing actions/disabled states preserved,keyboard focus outlines added. Final renamed checks pending.

## Completion

- Final renamed browser check and build PASS. Add and Tools panels are 232/272px at normal width, with bounded wrapping at narrow sizes; labels14px, rows44px, icon discs32px, glyphs20px, panel radius16px. Download/manage targets44px. Model panels scroll within available anchor space; sibling submenus use measured bounds.
- Architecture, STATE and changelog updated; shared notes append-only. Existing dirty source preserved. Native visual acceptance remains unrun.

- Recoverability: Git Guardian snapshot84ec410d59301916bd1dc7bf35904e0f73b6819e saved at refs/autosave/omnibox-touch-20261029. Existing working-tree/index edits retained; no broad feature staging.

## Model selector follow-up — 2026-10-29

- Owner: same Codex task. User requests no decorative icons in the model selector, smaller settings/download controls, and cleaner alignment. Scope: ModelPicker.tsx and relevant docs only; other omnibox/submenu styling retained.
- Plan: remove leading icon discs/check glyphs including Instructions; keep selected-row highlight and essential hardware warnings. Use 28px settings/download controls with16px glyphs, common left text edge and fixed right warning/action columns. Keep comfortable44px model rows and existing callbacks/glass.
- Starting baseline: main with extensive prior dirty work; latest shared updates concern document dock thumbnail/panel controls. ModelPicker source inspected; no active overlap recorded. Validation: frontend build plus existing actual-component picker/installer/submenu regression and screenshot review. Context overview remains oversized; retrieve selectively.
- Next: implement and inspect aligned model selector; no app/API restart.

- Follow-up implementation checkpoint: ModelPicker icon import/leading discs removed;28px controls/16px glyphs,aligned text/warning/action columns. Existing output verifier updated for explicit selector exception and alignment checks. Next build/browser checks.

- Follow-up complete: `npm run build` PASS; `node scripts/diagnostics/model_installer_verify.mjs` PASS (selection, install/manage, retry/refresh, nested submenu interactions/dismissal/bounds). Updated temporary actual-component `verify.mjs` PASS: no selector icon discs,44px rows,28px settings/download, equal label left edges/warning columns/action centers, other Add/Tools interactions unchanged,zero page errors. Synthetic API only/no downloads. Final models-desktop.png inspected in output/verification/omnibox-touch-20261029.
- Source scope remained ModelPicker.tsx; docs corrected to describe this selector exception. Selected-model background/bold type and hardware warnings retained; nested menus unchanged. Scoped diff check PASS. No app/API restart/native qualification or pending owned process. Next: user visual acceptance and safety checkpoint.

- User follow-up extends text-only treatment to Instructions and View submenus. Owner unchanged; additional source scope ModelInstructionsMenu.tsx only. Remove decorative cubes/layers/check discs,retain selected highlight,44px rows,existing positioning/callbacks/disabled state. Next build and nested-menu browser regression/screenshot review. Model selector follow-up build/browser checks remain passed; context check still broad existing source/index drift FAIL.

- Nested-menu checkpoint: removed icon import/discs/check glyphs; selected view gets semibold text with prior highlight/aria-checked. Existing rows/positioning/callbacks/disabled state retained. Main-selector safety snapshot c794edbe9827ddc4cbdde3f03a00d5f115e4122f confirmed. Next build/browser checks.

- Nested follow-up complete: final frontend build PASS; actual picker/installer/Instructions/View browser regression PASS (selection,disabled status,hover,Escape,outside dismissal,constrained viewport and matching computed glass). Screenshot submenu-border.png inspected: text aligned with no leading icons/checkmarks. No new dependencies/listeners; React accessibility semantics retained. Architecture/STATE/changelog corrected. No app/API restart or pending owned processes; native visual acceptance unrun. Context check remains broad existing source/index drift FAIL; no unrelated refresh. Next user visual acceptance and Git Guardian safety snapshot.

- Final follow-up safety checkpoint: Git Guardian8d06fe7adeff310df08ed1d3488ad122ff6f5e3a at refs/autosave/omnibox-touch-20261029. Existing dirty source preserved; no feature-only broad staging.
