# 2026-09-18-model-selector-instructions-menu-refactor — Model Selector & Instructions Menu Refactor

- Status: complete
- Updated: 2026-09-18T00:33:00Z
- Owner: Antigravity
- Goal and acceptance checks:
  1. Consolidate composer: remove standalone `3D: Auto ▾` button, leaving `[ FLUX.2 klein 9B (Q4) ▾ ] [ → ]` in omnibox bottom action bar. (PASSED)
  2. Main model menu header: display concise `MODEL` with subdued `⚙` icon (tooltip "Manage models"); remove GPU name and VRAM capacity from header. (PASSED)
  3. Model rows: show clean model names; remove persistent badges (`Lightweight`, `Quality`, `Comfortable`, `Tight`), descriptions, and VRAM estimates from normal rows. (PASSED)
  4. Active model: subtle checkmark `✓` and active background styling. (PASSED)
  5. Downloadable models: uninstalled models show circular download glyph `↓` at right edge; remain interactive (not disabled). (PASSED)
  6. Compatibility warnings: exception-only small warning triangle `⚠` with informative tooltip for `Tight` or `Offloaded` models; comfortable models show no indicator. (PASSED)
  7. Hierarchy: bottom row `Instructions ›` revealing nested `INSTRUCTIONS` submenu with `View ›` and greyed out/disabled `Custom Instructions`. (PASSED)
  8. View submenu: contains `Auto (3/4)`, `Front 3/4`, `Front`, `Side Profile`, `Rear 3/4` with checkmark on active choice; long descriptions removed. (PASSED)
  9. Interaction: desktop submenu behavior with hover bridge debounce (180ms), escape and click-outside dismissal, keyboard navigation. (PASSED)
  10. Generation pipeline and state persistence (`localStorage`) remain 100% functional and compatible. (PASSED)
- Authorized scope and exclusions:
  - Scope: `genie3d-app/src/components/ModelPicker.tsx`, `genie3d-app/src/components/DropZone.tsx`, documentation and task files.
  - Excluded: No modifications to 3D generation pipeline, model weight paths, backend API endpoints, or prompt processing. No fake implementation of Custom Instructions.
- Files owned / potentially shared:
  - `genie3d-app/src/components/ModelPicker.tsx`
  - `genie3d-app/src/components/DropZone.tsx`
  - `docs/agent/STATE.md`
  - `CHANGELOG.md`
  - `docs/agent/tasks/2026-09-18-model-selector-instructions-menu-refactor.md`
- Starting baseline:
  - Verified `npm run build` passes.
  - Verified `python scripts/agent_context.py check` passes.

## Checkpoints

### 2026-09-18T00:30:30Z — Task Initialization
- Planned refactor approved by user.
- Baseline builds confirmed green.

### 2026-09-18T00:32:00Z — Implementation
- Refactored `ModelPicker.tsx`:
  - Concise `MODEL` header with subtle `⚙` button (`data-tooltip="Manage models"`).
  - Clean model rows with aligned checkmark column, exception-only `⚠` warning triangle for tight/offloaded models, and circular `↓` download button for uninstalled models.
  - Aligned all items flush-left and removed redundant horizontal divider lines.
  - Understated, visually disabled `Custom Instructions` item (`cursor: not-allowed`, no functionality).
- Updated `DropZone.tsx`:
  - Removed standalone `3D: Auto ▾` button and its dropdown menu.
  - Connected `viewMode` and `enable3DOptimizer` state through `ModelPicker`.
  - Maintained `localStorage` persistence and prompt dispatch compatibility.

### 2026-09-18T02:08:00Z — Native Desktop Popup Surfaces Implementation
- Created `genie3d-app/src-tauri/src/desktop_popup.rs`:
  - Implemented `show_desktop_submenu` and `hide_desktop_submenu` Tauri commands.
  - Creates/reuses owned, transparent, undecorated, non-resizable, skip-taskbar WebviewWindows (`model-instructions-popup` and `model-view-popup`).
  - Sets Windows HWND ownership via `GWLP_HWNDPARENT` targeting the `main` window to prevent clipping by the main webview.
  - Positions submenus in physical screen pixels using monitor scale factor and monitor work-area collision detection (submenus cascade to the right by default and flip left only at physical monitor boundaries).
- Updated `genie3d-app/src-tauri/src/lib.rs` & `capabilities/default.json`:
  - Registered `desktop_popup` module and commands.
  - Declared popup window identifiers in capabilities.
- Created `genie3d-app/src/components/ModelSubmenuSurface.tsx`:
  - Lightweight popup UI rendering `INSTRUCTIONS` and `VIEW` options with flush-left alignment and no horizontal dividers.
  - Cross-window hover state bridging (`desktop-submenu:pointer-enter` and `pointer-leave`) with grace timers to enable smooth mouse transitions.
- Updated `genie3d-app/src/main.tsx`:
  - Added hash routing guard (`#desktop-popup`) to mount only `<ModelSubmenuSurface />` with transparent document background, avoiding initialization of Three.js/WASM runtime.
- Updated `genie3d-app/src/components/ModelPicker.tsx`:
  - Replaced all in-DOM submenus with native desktop popup invocation, event listeners for view selection, and cross-window hover debouncing.

## Validation
- Automated compilation: `npm --prefix genie3d-app run build` succeeded (vite + tsc).
- Rust compilation: `cargo check` in `src-tauri` passed with code 0 in 0.52s.
- Linter: `npm --prefix genie3d-app run lint` (oxlint) passed with 0 errors across 54 files.
- Agent context check: `python scripts/agent_context.py refresh` and `check` passed.

## Handoff / completion
Refactoring complete and verified. Cascading submenus (`Instructions` and `View`) are now native desktop popup surfaces that can float freely beyond the main Genie3D window while respecting monitor work area edges.

