# 2026-11-21-filmstrip-ux-research — Preserve UI; research filmstrip and responsive UX

- Status: complete (research only; implementation not started)
- Updated: 2026-11-21
- Owner: Codex (/root)
- Goal: research the user's reference-image filmstrip interaction and responsive problems, then recommend narrowly scoped polish preserving current appearance. Plain thumbnail clicks should browse/select references; Send to Preview should be in the right-click menu only for now.
- Authorized scope: source inspection, internet research, read-only desktop observation, and durable research notes. No product implementation, app launch/restart, inference, or UI redesign in this first pass.
- Owned files: this task; concise completion entries in AGENT_UPDATES.md and CHANGELOG.md. Existing shared source edits belong to earlier work and must be preserved.
- Baseline: main; heavily modified working tree predates this task, including GenerationHistoryRail.tsx, SegmentView.tsx, App.tsx and globals.css. No Git mutation performed.

## Checkpoints

- Read project entry/safety/workflow/current state and latest cross-agent notes. Native-menu review freeze remains outside this task. Overview packet returned exit 1; do not treat as a pass.
- Read Computer Use skill and project genie-task workflow. Canvas routing excludes targeted active-development investigation; Creative Production is for visual creative artifacts and is not appropriate for this interaction/CSS task.
- Source confirms GenerationHistoryRail uses ArtifactThumbnail with separate onSelect and DocumentOpenButton actions. Hover/focus-within reveals the preview action over the thumbnail. Investigating rail constraints and adjacent settings/document dock.
- Consulted Microsoft context-menu guidance, W3C listbox guidance, and CSS Flexbox minimum sizing spec. Public documentation only; no private source/image transmission.

## Findings and proposed minimal polish

1. **Preview action interferes with browsing (source-confirmed).** `GenerationHistoryRail.tsx:23` makes the thumbnail a selection button; line 85 adds a separate `DocumentOpenButton`. `documents.css:52` hides that secondary button using opacity alone, so its hit area remains active even when visually hidden. Hover or focus-within reveals it. `DocumentDock.tsx:66` stops propagation and opens the document instead of selecting the reference. This explains why the preview control appears during ordinary clicking. Proposal: remove only the filmstrip overlay and expose **Send to Preview** through a context menu on that artifact. Preserve normal thumbnail selection and existing guarded navigation/mask ownership. Right-click must target the clicked image without activating another reference or starting generation. Keep loading placeholders ineligible.

2. **Rail width is overconstrained (observed and source-confirmed).** The live desktop capture shows a single thumbnail clipped with a horizontal scrollbar. `SegmentView.tsx:2680` sets `maxWidth: calc(100% - 240px)` on the rail; the adjacent settings panel is fixed at 320px and nonshrinking (`SegmentView.tsx:2777`). Opening the right Preview dock reduces the remaining canvas further. A 320px canvas leaves an 80px rail, while one 68px thumbnail plus 24px horizontal padding and 2px border needs 94px. This is illustrative CSS arithmetic, not a live DOM measurement. Proposal: bound the rail to its actual canvas with modest edge clearance and preserve 68px thumbnails, existing glass, borders and position. Retain horizontal scrolling for genuinely overflowing collections; keep the selected/focused item visible.

3. **Responsive behavior needs container-aware checks (source-confirmed risk, broader failures unverified).** `documents.css:58` switches the dock to overlay at a window-wide 1050px breakpoint; above that it reserves 320px for the whole workspace, which also contains the 320px settings panel and tool rail. Thus the remaining image canvas can become very small before the breakpoint. Review sizing against the available workspace rather than assuming window width equals canvas width. No broad `min-width: 0` patch: relevant containers already use overflow hidden, which affects flex automatic minimum sizing. Measure the actual failing containers first. Preserve the present panel arrangement and styling; any change requiring a different layout is outside this first pass.

4. **Shared component scope matters.** This rail is reused for concept history, mesh history, and the 3D viewport's regeneration-source picker. The source picker intentionally calls `regenerate(id)` on selection. Limit any browse/navigation enhancements by context so the requested reference browsing change does not silently alter generation semantics. Batch review uses a separate `.br-filmstrip` in BatchReviewWorkspace.tsx and must be checked separately; it is not the thumbnail strip in the supplied desktop screenshot.

## Research rationale

- [Microsoft: menus and context menus](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/menus-and-context-menus): secondary commands on image/content elements belong in a context menu. This supports the user's requested separation of browsing from Send to Preview; it does not prescribe a new visual design.
- [W3C: menu keyboard interaction](https://www.w3.org/WAI/ARIA/apg/patterns/menubar/): expose the same context menu via ContextMenu/Shift+F10, focus its item when opened, support Escape and restore focus to the invoking thumbnail. Reuse the app's current context-menu surface and dismissal conventions. Keep the menu inside the visible window rather than clipped by the rail scroller.
- [W3C: listbox pattern](https://www.w3.org/WAI/ARIA/apg/patterns/listbox/): focus and selection are distinct; listbox options should not contain interactive buttons. Existing rail is a group of pressed buttons, so do not mechanically relabel it a listbox. Optional Left/Right browsing with Home/End can preserve current button semantics, with scoped behavior and existing navigation guards.
- [W3C: CSS Flexbox automatic minimum size](https://www.w3.org/TR/css-flexbox-1/#min-size-auto): overflow and intrinsic minimums affect shrink behavior. Use computed geometry to identify the actual constraint; a generic flex fix is not evidence of resolution.

## Suggested implementation order and acceptance

- First: filmstrip-only Preview overlay removal plus context command. Plain click selects a reference, adds no preview tab and leaves the Preview panel visibility/content unchanged. Context command opens the correct artifact exactly once. Menu dismissal does not change the active reference; keyboard invocation/Escape works. Other preview entry points retain their behavior.
- Second: correct the verified rail width constraint without changing thumbnail appearance. Test 1/2/6/20 items, dock open/closed, widths around 1050px, short windows and 100/125/150/200% display scaling. No clipped single thumbnail, lost selected item, masked focus indicator or menu clipping.
- Third: inspect settings scroll/footer/long labels at those sizes and dock-resize limits. Fix only demonstrated overlaps/clipping. Keep visual tokens, control order, icons, spacing style and panel arrangement. Preserve reference masks, pending generation and existing mesh navigation behavior.
- Verification should use isolated actual-component fixtures before any live source refresh. Do not launch models or restart the user's desktop to test layout.

## Validation

- Implementation/tests/build: not run; research-only scope.
- Desktop: fresh Computer Use screenshot of the existing Genie3D window; no clicks, resize, launch or restart. Confirmed clipped single-item filmstrip. Hover/focus/hit-area behavior traced in source, not separately exercised against the user's working project. Broader responsive matrix remains unrun.
- `python scripts/agent_context.py check`: exit 1, existing source-fingerprint drift and stale generated index. No broad refresh performed; these are not application test results.

## Recovery / next action

Research complete. Next implementation, if requested: scope the change to the filmstrip action first, preserve pre-existing source edits, re-read shared files, and run focused actual-component interaction/layout checks. No owned process remains. Research notes are the checkpoint; product sources were not edited by this task.

## Handoff / completion

Delivered evidence-backed recommendation preserving current UI. Changed only this task and concise AGENT_UPDATES.md/CHANGELOG.md research entries. No frontend build, application test or comprehensive responsive qualification claimed. Logical implementation checkpoint should follow the first verified product change; this pass contains research notes only.
