# 2026-10-26-submenu-backdrop — Frost composer border behind submenus

- Status: complete
- Updated: 2026-10-26
- Owner: Codex (submenu backdrop)
- Goal: Blur the composer border visible behind Instructions/View while retaining shared glass, menu choices, hover traversal, dismissals and viewport bounds.
- Scope: ModelPicker submenu rendering and a same-document portal component; browser diagnostic/docs. No model/backend/native-window architecture changes. Old native submenu implementation retained for other callers/recovery.
- Baseline: main with prior shared edits preserved. Mandatory/shared instructions and latest updates reviewed; previous glass task anticipated native cross-window limitation.
- Evidence: ModelPicker invokes separate transparent WebviewWindows for Instructions/View. CSS backdrop blur samples each popup's own document and cannot frost composer pixels in a different OS window.
- Decision: Render these two model submenus as sibling body portals in main document, outside ancestor backdrop roots. Preserve native cleanup calls for pre-existing popup windows; no native show call from this menu.
- Validation planned: frontend build, actual menu hover/selection/Escape/outside dismissal and edge placement browser checks; screenshot containing a bright composer border behind menu. Native manual acceptance explicit.
- Next: implement and verify; append results/checkpoint. No restart/Git mutation planned.

## Implementation checkpoint

- ModelInstructionsMenu.tsx renders Instructions and View as separate body portal panels. DOM geometry anchors and viewport flip/clamp replace native coordinates. ModelPicker native show/listeners removed; native hide cleanup retained for previously open legacy windows. Source changes limited to this UI path.
- Mouse grace across portals, outside clicks, menu selection, disabled Custom Instructions and layered Escape/ArrowLeft preserved. Keyboard Instructions trigger opens/focuses the menu.
- React checklist reviewed: layout effects measure geometry, stable close callback, event listener/timer cleanup, labeled menu/menuitemradio buttons, portal-aware outside detection. Type-only ViewOption import does not introduce runtime circular dependency.
- Browser actual-menu fixture PASS: sibling portal parents, matching glass, Side Profile callback, hover traversal, layered Escape/outside dismissals and bounds at540x420. Synthetic bright border crosses panels; inspected submenu-border.png and confirmed it is frosted beneath them. Old native fixture remains as style regression only. All installer checks still pass; no page errors or downloads. Fixture/browser closed.
- Final frontend build PASS including keyboard focus adjustment (TypeScript/Vite; existing externalization/chunk warnings). Scoped diff check PASS. Context check FAIL for broad source-fingerprint/index drift, including owned changes; no unrelated baseline refresh.
- Architecture/changelog updated. No native manual acceptance or runtime restart. No pending owned processes. Next: inspect the actual desktop menu during normal use. Scoped logical commit recommended after reviewing shared ModelPicker changes; no Git mutation performed.
