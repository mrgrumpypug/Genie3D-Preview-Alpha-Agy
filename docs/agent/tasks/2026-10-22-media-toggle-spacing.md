# Media toggle spacing

- Status: complete
- Owner: Codex
- Updated: 2026-10-22
- Goal: move list check toggle into padded left gutter; smaller matching toggle size in list/grid.
- Scope: WorkspaceShell.css and maintained documentation only. Preserve gestures and selection behavior.
- Baseline: main; existing shared documentation/installer/shortcut changes retained. No overlapping source ownership recorded.
- Evidence: .sidebar-submenu .project-list-row padding overrides the lower-specificity .sidebar-media-row padding-left, placing thumbnail beneath toggle.
- Decision: common18px circle and11px glyph; list left padding34px with toggle left8px provides8px clearance before thumbnail. Equal-specificity later rule applies in sidebar and expanded list.
- Validation: frontend production build, diff and context checks. No new tests for this CSS-only reversible change. Native visual acceptance remains user-owned; no UI automation or restart.
- Next: implement CSS, build, document/checkpoint.

## Completion
- PASS npm run build --prefix genie3d-app (existing module/chunk warnings only).
- PASS python scripts/agent_context.py refresh; python scripts/agent_context.py check (269 fingerprints); git diff --check.
- CSS diff reviewed:18px circle shared globally,11px glyph, list gutter34px and inset8px; no behavior changes.
- State/architecture/changelog updated; shared pre-existing documentation edits preserved and excluded from scoped checkpoint.
- Next: user native visual acceptance. No processes running for this task.

## User correction: use existing gutter
- Status: active. User rejects added row indentation. Restore original8px list inset; position18px toggle14px left of row in existing gutter. Extend list scroller18px left with compensating18px padding so controls remain unclipped and thumbnail/text positions stay unchanged. Grid unchanged.
- Next: CSS/build/context check and scoped checkpoint.

- Correction complete: production build PASS (existing warnings),context269 PASS,diff PASS. Native visual acceptance pending. No owned process. Earlier34px padding decision superseded by user correction.

## Center existing gutter
- User requests list toggle centered between app edge and list. Shift toggle8px further left; extend existing scroller compensation equally to avoid clipping. List/grid dimensions and thumbnail/text alignment unchanged. Owner Codex; CSS-only follow-up; validation pending.

- Centering follow-up complete: build PASS (existing warnings),context269 PASS,diff PASS. Toggle left offset now-22px; scroller margin-26px/padding30px preserves row coordinates. No owned process; next user visual acceptance.

## Clipping follow-up
- Status: active; user confirms horizontal alignment but reports half circles. Source identifies navigation overflow-x:hidden and animated folder overflow:hidden outside the compensated inner scroller. Expand both outer clip bounds14px into existing hub padding, compensating with14px left padding; preserve approved row/toggle positions. Scope CSS and folder class marker only. No overflow removal or animation change. Next build/context checks.

- Outer clipping repair complete: production build PASS (existing warnings),context269 PASS,diff PASS. No UI automation/native visual acceptance claim. Scoped source/task/context checkpoint; shared pre-existing docs preserved. No owned process; next user native check.

## Final spacing refinement
- User accepts gutter/clipping fix; requests slightly smaller toggle, few extra sidebar pixels and expanded-view breathing room. Owner Codex; scope shared CSS widths/toggle styling and expanded-only list inset. Decision:16px toggle/10px glyph, preserve sidebar toggle center, sidebar280→288px, expanded list12px further inward. No gesture changes. Next build/context checks.

- Final refinement complete:16px toggles/10px glyph,288px sidebar with reveal target linked to drawer width, expanded list12px inward. Final production build PASS(existing warnings),context269 PASS,diff PASS. No new tests for styling-only change. Native visual acceptance pending; no owned process. Shared docs preserved outside scoped checkpoint.
