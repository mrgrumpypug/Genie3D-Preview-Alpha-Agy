# Title-bar history arrows

- Owner: Codex (current chat)
- Status: complete (native visual acceptance unrun)
- Objective: move history Back/Forward from the workspace corner to small unboxed arrows between the Project Hub toggle and File.
- Allowed scope: TitleBar integration, dedicated lightweight history controls/styles, removal of corner arrows only, focused browser verification and relevant docs.
- Baseline: main with extensive pre-existing dirty work. Document-dock preview drag/clipboard follow-up is independently active; do not change its registry/preview/drag implementation or task record.
- Files: src/components/TitleBar/TitleBar.tsx; src/features/documents/NavigationHistoryControls.{tsx,css}; minimal DocumentDock.tsx removal; new titlebar diagnostic; this task, DOCUMENT_DOCK.md, CHANGELOG.md, AGENT_UPDATES.md.
- Decisions: retain existing experimental flag, history store, disabled states, shortcuts, document reveal and error feedback. Use small SVG arrows with accessible labels and a larger invisible click area; stay outside the native drag region.
- Evidence: current DocumentNavigationControls renders both arrows at bottom right. TitleBar has Project Hub toggle directly before File.
- Next action: normal desktop visual acceptance; logical source commit after shared-baseline review, without broad staging.

## Implementation checkpoint
- Added dedicated NavigationHistoryControls component/CSS; TitleBar renders it before File. Removed corner arrow block only; no preview/registry changes.
- Added isolated actual-titlebar synthetic browser diagnostic. Next: frontend build, diagnostic and existing navigation tests.

## Validation and completion
- npm run build (genie3d-app): PASS; existing manifold browser externalization and bundle-size warnings.
- node scripts/diagnostics/titlebar_navigation_verify.mjs: PASS. Actual TitleBar component renders arrows between Hub and File, 14px SVGs/26px transparent borderless targets, zero corner duplicates. Clicks/Alt shortcuts, endpoints/busy disabled states, default/off/dock-only flags, narrow File menu and disabling pass with zero page errors. Synthetic history only. Screenshot inspected: output/verification/titlebar-navigation-20261029/desktop.png; report.json beside it.
- node --test tests/document-navigation.test.mjs (genie3d-app): PASS5/5.
- npx oxlint src/features/documents/NavigationHistoryControls.tsx: PASS. React checklist reviewed: stable hook ordering, derived primitive subscriptions, explicit button labels/types, decorative SVGs, focus ring, disabled states, no new listeners/dependencies or preview imports in titlebar controls. Existing native drag region remains separate.
- Scoped git diff --check: PASS. Pre-existing TitleBar save-guard edits preserved; independently active preview drag/clipboard work untouched.
- python scripts/agent_context.py check: FAIL for existing broad source-fingerprint drift/stale generated index, including current changes; no missing-link failures, no broad refresh.
- DOCUMENT_DOCK.md and CHANGELOG.md updated. No restart, inference, native rebuild or user-file operations. No owned pending processes.
- Request logical checkpoint through Git Guardian after shared-baseline review; safety snapshot preserves current edits without staging unrelated work.
- Git Guardian safety snapshot created:17508defea20916e511472591c3f3299ab162f4e at refs/autosave/titlebar-navigation-20261029. Working tree/index preserved; no broad source commit.
