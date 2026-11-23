# 2026-11-21-batch-custom-prompts — Minimal custom-prompt popup

- Status: complete
- Updated: 2026-11-21
- Owner: Codex (current chat)
- Goal: Customize each prompt opens a larger minimalist glass popup, with small left numbering, standard popup hover treatment and an edit pen at the right of each row.
- Acceptance: numbered prompts from the entered text; hover/focus reveals edit affordance; inline editing works; no dividers; close/reopen preserves session edits; desktop/narrow layouts and keyboard dismissal/focus pass.
- Scope: frontend custom-prompt popup only. No random generation, batch submission, backend/model/native-menu changes or app restart. Small Add prompt control supports constructing the list; no extra workflow stages.
- Files: new batch prompt editor TSX/CSS, DropZone.tsx integration, existing omnibox browser diagnostic, batch/state/changelog/shared notes. Existing extensive dirty work on main retained; native-menu sources remain frozen.
- Context: MANDATORY, workflow, shared handoff/latest updates, state/index, previous choice task and relevant source inspected. Overview packet failed on existing oversized context in the preceding step; use selective context.

## Checkpoints

- Existing Customize option only marks local intent. Shared popup glass variables and omnibox row styling supply the visual reference. Existing portal-dialog pattern supplies viewport layout and focus restoration.

## Validation

- PASS: `node scripts/diagnostics/omnibox_tools_verify.mjs output/verification/batch-custom-prompts-20261121/final`:19actual-component checks, zeroJS errors. Includes chooser handoff, size/no dividers/numbering/hover/pen position, inline Enter/blur save and Escape cancel, Add prompt, focus containment/restoration, close/outside retention,360px layout and40prompt scroll/wrapping at360x400. Prior image/folder/photo/cutter flows retain their checks. Desktop/narrow PNGs inspected in first run `a`; final screenshot refresh follows small clipboard-isolation change.
- PASS: `npm run build --prefix genie3d-app`; existing dependency/chunk warnings. Final build after clipboard isolation recorded below.
- PASS: `node --test --test-isolation=none genie3d-app/tests/batch-review.test.mjs genie3d-app/tests/multiview-submission.test.mjs genie3d-app/tests/stage-navigation.test.mjs genie3d-app/tests/meaningful-save.test.mjs`:57/57.
- PASS: focused oxlint on BatchPromptEditor.tsx, exit0/no output. React checklist applied: stable hooks, portal prevents owner clipping, focus cleanup/Tab containment, native semantic controls, no requests/generation on edit. Clipboard events stay inside editor rather than reaching omnibox image-paste listener.
- Mandatory context check: exit1 for broad inherited source drift plus scoped changes/new editor and stale generated index; full output under `output/verification/batch-custom-prompts-20261121/context-check.txt`. No baseline refresh/broken-link errors observed.
- Not run: packaged native/manual acceptance, AI/batch inference (not part of requested UI). No owned model/browser/server remains after successful diagnostics.

## Next action

- Ready for user visual review/next batch-flow instructions. No submit/generate action added. Scoped checkpoint receipt: `output/verification/batch-custom-prompts-20261121/checkpoint.json`; full current scoped files include pre-existing changes, with shared HEAD/index preserved.

- Implemented portal popup and chooser handoff. One input line seeds each row; inline edits remain local until saved, close/outside commits active text, Escape cancels active edit. Numbered list, hover/focus pen, Add prompt and modal focus containment. Source baselines copied before edits under output/verification/batch-custom-prompts-20261121/baseline. Build/browser verification running.

- Final clipboard-isolation build and19check browser rerun PASS; refreshed desktop screenshot inspected. No frontend source changes remain pending. Final scoped Guardian receipt follows.
