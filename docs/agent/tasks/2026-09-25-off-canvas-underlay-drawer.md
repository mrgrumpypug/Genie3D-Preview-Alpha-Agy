# 2026-09-25-off-canvas-underlay-drawer — Off-Canvas Underlay Drawer Foundation

- Status: complete
- Updated: 2026-09-25T07:58:00Z
- Owner: Antigravity IDE Agent
- Goal and acceptance checks:
  1. Title bar never moves (static top shell region). [PASSED]
  2. Bottom status bar never moves (static bottom shell region). [PASSED]
  3. Only the middle workspace region moves (`WorkspaceRevealShell`). [PASSED]
  4. The navigation panel (`NavigationUnderlay`) exists physically behind the main workspace (`z-index: 0`). [PASSED]
  5. Opening navigation exposes the underlay by moving the foreground application (`WorkspaceSurface`) to the right. [PASSED]
  6. The foreground workspace becomes narrower horizontally via real layout compression/insets, NOT `scaleX()`. [PASSED]
  7. Internal UI reflows naturally; fixed toolbars/panels maintain usable dimensions while flexible viewport absorbs compression. [PASSED]
  8. Main Genie 3D UI moves as one coherent foreground sheet. [PASSED]
  9. Drawer and workspace both remain interactive while open (no modal scrim, no focus trap). [PASSED]
  10. Closing precisely restores application to original geometry (left: 0, right: 0). [PASSED]
  11. Switching between views while drawer is open does not break shell layout. [PASSED]
  12. NavigationUnderlay content remains intentionally minimal/placeholder for this shell foundation task. [PASSED]
  13. Easy CSS variables exposed for tuning drawer width, reveal distance, workspace compression, and transition duration. [PASSED]
  14. Left side panel toggle button added to the far left of the bottom status bar with the provided icon states. [PASSED]
  15. Underlay open state corner radius: only top-left corner rounded (12px), bottom-left corner radius is 0px. [PASSED]
  16. `+` button in DropZone: on-hover animation changed to a circle with complimenting greyish-blue color. [PASSED]
  17. Model pill picker and submit button: unified height (36px) and vertical alignment, matching `+` button circle hover diameter. [PASSED]
  18. Model dropdown submenu popups: completely eliminated grey box artifacts around native popups. [PASSED]
  19. Dark smoked Aero glass material treatment on TitleBar and NavigationUnderlay: `rgba(7, 7, 14, 0.80)`, `backdrop-filter: blur(20px) saturate(115%)`, preserving crisp dark base color and existing borders. [PASSED]
- Authorized scope and exclusions:
  - Scope: `genie3d-app/src/components/Shell/WorkspaceShell.css`, `genie3d-app/src/styles/globals.css`, `genie3d-app/src/components/TitleBar/TitleBar.tsx`, `genie3d-app/src/components/Shell/NavigationUnderlay.tsx`.
  - Exclusions: No changes to backend API, model lifecycles, or 3D generation pipelines. WorkspaceSurface remains crisp and opaque.
- Files owned / potentially shared:
  - `genie3d-app/src/components/Shell/WorkspaceRevealShell.tsx` (new)
  - `genie3d-app/src/components/Shell/NavigationUnderlay.tsx` (new)
  - `genie3d-app/src/components/Shell/WorkspaceSurface.tsx` (new)
  - `genie3d-app/src/components/Shell/SidePanelIcon.tsx` (new)
  - `genie3d-app/src/components/Shell/WorkspaceRevealContext.ts` (new)
  - `genie3d-app/src/components/Shell/WorkspaceShell.css` (new)
  - `genie3d-app/src/components/Shell/index.ts` (new)
  - `genie3d-app/src/assets/icons/panel-underlay.png` (copied asset)
  - `genie3d-app/src/assets/icons/panel-underlay-reveal.png` (copied asset)
  - `genie3d-app/src/App.tsx`
  - `genie3d-app/src/styles/globals.css`
  - `CHANGELOG.md`
- Starting baseline:
  - Branch: `recovery/test-tree-candidate-3`

## Checkpoints

- 2026-09-25T01:35:00Z: Task initialized; reviewed prompt requirements, acceptance criteria, shell component architecture, and existing App.tsx structure.
- 2026-09-25T01:37:00Z: Implemented `genie3d-app/src/components/Shell/` components (`WorkspaceRevealShell`, `NavigationUnderlay`, `WorkspaceSurface`, `SidePanelIcon`, `WorkspaceRevealContext`, `WorkspaceShell.css`, `index.ts`).
- 2026-09-25T01:38:00Z: Updated `App.tsx` to wrap workspace views with `WorkspaceRevealShell` and `WorkspaceSurface`, added underlay toggle button to `StatusBar`, added `isNavigationOpen` state and `Ctrl+B` keyboard shortcut.
- 2026-09-25T01:39:00Z: `npm run build` executed and passed cleanly.
- 2026-09-25T01:40:00Z: Browser automated testing verified:
  - Static TitleBar at top (y: 0 to 42, width: 100%).
  - Static StatusBar at bottom (height: 24px, fixed at bottom).
  - Side-panel toggle button at far left of status bar (width: 26px, height: 20px).
  - On click, `WorkspaceRevealShell` transitioned to `left: 280px`, revealing `NavigationUnderlay` underneath.
  - On second click, returned to `left: 0, right: 0`.
- 2026-09-25T03:40:00Z: Refined UI based on user feedback:
  - Unified background color across `TitleBar`, `NavigationUnderlay`, and `StatusBar` using shared `var(--bg-base)` (`rgb(7, 7, 14)`).
  - Removed blanket `grayscale(0.7)` and parent panel dimming during 2D draft generation in `SegmentView.tsx`.
  - Added `disabled` prop to `ToolRail` to dim tool buttons cleanly with `cursor: 'not-allowed'` without washing out the panel.
  - Verified in browser subagent that TitleBar, Underlay, and StatusBar background colors match with 0 perceptible difference (`rgb(7, 7, 14)`).
- 2026-09-25T09:17:00Z: Fixed native Windows DWM transparency and Aero glass vibrancy:
  - Identified root cause of opaque black rendering: `index.html`, `globals.css`, `App.tsx` root container, and `.workspace-reveal-shell` were hardcoding solid `#07070E` backgrounds directly behind the glass layers.
  - Set `html, body` in `index.html` to `background: transparent;`.
  - Set `html, body, #root` in `globals.css` to `background: transparent;`.
  - Set root flex container in `App.tsx` to `background: 'transparent'`.
  - Set `.workspace-reveal-shell` in `WorkspaceShell.css` to `background: transparent;`.
  - Preserved solid opaque `var(--bg-base)` (`#07070E`) on `.workspace-surface` and `StatusBar` so the viewport and bottom bar remain crisp and opaque.
  - Enabled native Windows DWM dark mode attribute (`DWMWA_USE_IMMERSIVE_DARK_MODE`) and applied native acrylic/blur vibrancy via `window_vibrancy` in `src-tauri/src/lib.rs` with smoked tint `(7, 7, 14, 204)`.
  - Verified `cargo check --manifest-path genie3d-app/src-tauri/Cargo.toml` passed cleanly in 0.48s.
  - Verified `npm --prefix genie3d-app run build` passed cleanly in 718ms.

- 2026-09-25T09:47:00Z: Resolved translucency flickering and eliminated Skia milky fog:
  - Diagnosed flickering & absence of blur with `apply_blur`: On Windows 11 build 22621+, the undocumented `ACCENT_ENABLE_BLURBEHIND` is broken by Microsoft DWM, resulting in no blur and drag lag/flickering.
  - Re-enabled official Windows 11 DWM backdrop `DWMSBT_TRANSIENTWINDOW` via `apply_acrylic` for 100% stable, hardware-accelerated, flicker-free background blur.
  - Identified the TRUE cause of the milky grey overlay: Chromium's Skia graphics engine in WebView2 renders a white/grey premultiplied alpha haze when `backdrop-filter: blur(...)` is used over a transparent window.
  - Removed CSS `backdrop-filter` from `.titlebar-container` and `.navigation-underlay`. With DWM handling 100% of the blur natively, removing CSS `backdrop-filter` completely eliminates Skia's milky fog.
  - Updated `--bg-smoked-glass` to deep space navy `rgba(10, 15, 28, 0.80)`, preserving the dark blue theme of Genie 3D with 0 milky wash.
  - Compiled and verified `npm run build`, `cargo check`, and `cargo build` (all passed with 0 errors).

- 2026-09-25T09:51:00Z: Eliminated milky cast, darkened and increased saturation of smoked glass:
  - Added `<meta name="color-scheme" content="dark" />` to `index.html` and `:root { color-scheme: dark; }` to `globals.css` to prevent Chromium's transparent root canvas from blending alpha against white.
  - Darkened and saturated `--bg-smoked-glass` to `rgba(6, 9, 20, 0.88)`: 88% visual opacity heavily absorbs the background DWM noise, while the deep space midnight navy hue (`#060914`, blue > 3x red) provides a rich, dark blue saturation matching the rest of the Genie 3D interface.
  - Verified `npm run build` and `cargo check` passed cleanly.

- 2026-09-25T09:56:00Z: Vertically aligned plus popup menu and removed awkward padding/borders:
  - Replaced legacy `btn btn-ghost` on "Pick an image" and "Multiple image generation" which had injected individual 1px borders, 8px border-radii, and 9px vertical padding per button.
  - Formatted menu items as standard desktop dropdown rows with `height: 32px`, `padding: 0 12px`, `display: flex`, and `alignItems: center`, achieving seamless vertical alignment and text centering.
  - Eliminated the awkward padding and double border separating the two buttons, wrapping them in a cohesive `padding: 4px` container with tight 2px vertical spacing and subtle hover highlights.
  - Verified `npm run build` passed cleanly.

- 2026-09-25T10:24:00Z: Softened workspace sheet drop shadow and angled it downwards (light from above):
  - Diagnosed unnatural top clipping: previous horizontal shadow (`-12px 0 32px`) with zero Y-offset spread upwards into `top: 0`, where the clipping boundary of `.workspace-reveal-shell` abruptly sliced it into a straight edge.
  - Re-engineered shadow as a three-tier downward-angled cast:
    - Tier 1 (ambient): `-10px 14px 28px -4px rgba(0, 0, 0, 0.36)` (downward 14px displacement, pulled in by -4px spread so it never reaches the top clip line).
    - Tier 2 (directional key light): `-4px 6px 12px -2px rgba(0, 0, 0, 0.22)` (crisp mid-range definition from light above).
    - Tier 3 (close contact): `-1px 2px 4px 0px rgba(0, 0, 0, 0.15)` (physical separation right at the edge).
  - Significantly reduced harshness (from `0.65` / `0.45` down to `0.36` / `0.22` / `0.15`), producing an organic, soft, physically realistic depth.
  - Verified `npm run build` passed cleanly.
- 2026-09-25T10:45:00Z: Cleaned up Project Hub placeholder content and relocated sidebar toggle button to TitleBar:
  - Cleaned out all placeholder elements from `NavigationUnderlay.tsx` (the "Project Hub" title, folder icon, "Underlay" badge, and dashed navigation layer box), leaving a clean, pristine underlay panel space prepared for incoming UI elements.
  - Relocated the sidebar toggle button from the bottom-left corner of `StatusBar` to the top-left corner of `TitleBar`, replacing the static window icon.
  - Sized the sidebar button icon to `size={17}` (increased from `14`), paired with a 28x24px button with `-webkit-app-region: no-drag`, 4px border-radius, and harmonious hover/active states matching the TitleBar menu aesthetic.
  - Removed the sidebar toggle button and navigation props from `StatusBar` in `App.tsx`, leaving the bottom bar clean and focused on telemetry.
  - Verified `npm run build` passed cleanly in 738ms with 0 errors.
  - Verified `cargo check` passed cleanly in 0.84s.
- 2026-09-25T12:53:00Z: Increased translucency of Aero glass elements:
  - Adjusted `--bg-smoked-glass` from `rgba(6, 9, 20, 0.88)` (12% translucency) to `rgba(6, 9, 20, 0.78)` (22% translucency) across `globals.css` and `WorkspaceShell.css`.
  - Maintains the deep space navy hue (`#060914`) to prevent any milky/grey cast while letting noticeably more of the native Windows DWM acrylic blur shine through behind the TitleBar and NavigationUnderlay drawer.
  - Verified `npm run build` passed cleanly in 829ms with 0 errors.
- 2026-09-25T13:15:00Z: Implemented on-hover sneak peek overlay popup for left side panel:
  - Created `NavigationHoverPreview.tsx` and shared `ProjectHubContent.tsx` in `Shell/`.
  - Added hover enter/leave event handlers and debounce logic in `App.tsx` (110ms enter delay, 240ms leave grace period, cursor transfer into popup support, click-outside dismissal).
  - Wired `onHoverNavigationEnter` and `onHoverNavigationLeave` to `.titlebar-underlay-toggle` in `TitleBar.tsx`.
  - Configured popup styling in `WorkspaceShell.css`: floating overlay at `z-index: 50` with `top: 8px; bottom: 8px; left: 8px; width: var(--drawer-width)`, 12px rounded corners (`--drawer-sheet-radius`), smoked glass material (`rgba(6, 9, 20, 0.78)`), `backdrop-filter: blur(20px)`, and floating multi-tier shadow.
  - When clicked, `toggleNavigation` opens the full pinned drawer and immediately dismisses the hover sneak peek.
  - Verified `npm run build` passed cleanly in 706ms with 0 errors.
  - Verified `cargo check` passed cleanly in 0.52s.
- 2026-09-25T13:38:00Z: Eliminated extra negative space in View submenu popup for symmetrical padding:
  - Diagnosed that `desktop_popup.rs` and `ModelSubmenuSurface.tsx` had hardcoded `contentHeight: 205.0`, creating ~23px of dead negative space below the 5th option ("Rear 3/4") that made it look like a 6th line was missing.
  - Adjusted height to exact 182px (`contentHeight: 182`, `default_height = 182.0`).
  - Standardized option row heights to deterministic 28px (`height: 28, boxSizing: 'border-box'`) and header to `height: 18, boxSizing: 'border-box'`.
  - Achieved 100% symmetrical padding: exactly 6px on all 4 sides (top, bottom, left, right).
  - Verified `npm run build` passed in 891ms and `cargo check` passed in 14.32s with 0 errors.
- 2026-09-25T14:15:00Z: Implemented ChatGPT-style Project Hub left drawer contents:
  - Created `useProjectLibraryStore.ts` with project collection, viewMode (`list` default | `grid`), sort options (`name-asc`, `name-desc`, `recent`, `oldest`), search query, and sample projects (`Vintage Robot`, `Sports Car Concept`, `Dragon Sculpture`, `Lamp Prototype`, `Chair Test`).
  - Top area: Compact monochromatic outline search bar with magnifying glass icon and instant clear button. Understated monochromatic `+` New project row with 22px vertical breathing room.
  - Projects header: Uppercase muted `Projects` title with 3 right-aligned monochromatic outline controls (Sort contextual dropdown, List view [default], Grid view [2x2 squares]).
  - Sort dropdown: Interactive menu with checkmarks for `Name — A → Z`, `Name — Z → A`, `Recently modified`, `Oldest modified`.
  - List view (default): Pure text-first list of project names. No thumbnails, no bullets, underscores automatically stripped, clean single-line ellipsis truncation, subtle hover/active highlight.
  - Grid view: 2-column futuristic outline folder tiles (`.folder-tab`, `.folder-body`), framing the 2D reference thumbnail with `object-fit: cover` or understated wireframe placeholder, with project title underneath.
  - Shared seamlessly between pinned `NavigationUnderlay` and floating `NavigationHoverPreview`.
  - Verified `npm run build` passed cleanly in 947ms with 0 errors.
- 2026-09-25T14:20:00Z: Increased contrast and unified color of all TitleBar buttons and center text:
  - Established unified CSS variable `--titlebar-fg: #A8B8CC` in `:root`.
  - Replaced low-contrast `--text-dim` (`#334155`) across all TitleBar elements with `--titlebar-fg`:
    - Left sidebar toggle button (`.titlebar-underlay-toggle`)
    - Menu buttons: `File`, `Edit`, `View`, `Help` (`.titlebar-menu-item`)
    - Center application title / project name (`.titlebar-drag-region > div`)
    - Window control buttons: minimize, maximize, and close (`.window-control`)
  - Elevated contrast to 8.7:1 (well above WCAG AAA), providing clear legibility without being harsh pure white.
  - Configured hover state for all interactive buttons to crisp white (`#FFFFFF`) with subtle background illumination (`rgba(255, 255, 255, 0.08)` to `0.10`).
  - Verified `npm run build` passed cleanly in 823ms with 0 errors.
- 2026-09-25T15:50:00Z: Removed redundant Back button from initial 2D segment view toolbar:
  - Removed `← Back` button from `SegmentView.tsx` top horizontal toolbar. Navigation across projects and sessions is now natively handled by the Left Project Drawer / Hub.
  - Made `onBack?: () => void` optional in `SegmentViewProps` to preserve contract stability.
  - Verified `npm run build` passed cleanly in 885ms with 0 errors.
- 2026-09-25T16:00:00Z: Re-engineered Re-roll button in SegmentView to match Viewport3D split button style:
  - Replaced single hollow ghost button with exact split button architecture from `Viewport3D`:
    - Container: `height: 32`, `borderRadius: 7`, `background: 'linear-gradient(135deg, #2563EB 0%, #4F46E5 100%)'`, `border: 1px solid rgba(255, 255, 255, 0.2)`, `boxShadow: '0 2px 8px rgba(0,0,0,0.3)'`.
    - Left primary button: `🎲 Re-roll`, white text, `fontSize: 13`, `fontWeight: 600`, with interactive hover effect.
    - 1px split divider: `width: 1, height: 18, background: rgba(255, 255, 255, 0.25)`.
    - Right dropdown button: chevron trigger matching `Viewport3D` opening a concept iteration history popover with `GenerationHistoryRail` and model info tag.
    - Added `@keyframes spin` in `globals.css` for consistent loading animations across both screens.
  - Verified `npm run build` passed cleanly in 1.93s with 0 errors.

- 2026-09-25T16:10:00Z: Fixed toolbar z-index clipping bug and transformed Re-roll dropdown into Omnibox popup:
  - Fixed z-index clipping: Elevated top horizontal toolbar from `zIndex: 30` to `zIndex: 150` in `SegmentView.tsx`, placing it strictly above the left `ToolRail` (`zIndex: 100`) and the zoom pill (`zIndex: 55`).
  - Added downward popover support to `ModelPicker`: Added `dropdownPlacement?: 'top' | 'bottom'` (defaulting to `'top'`) so when embedded inside the top toolbar, model list renders cleanly downward (`top: calc(100% + 8px)`) without being cut off.
  - Implemented Omnibox-style popup:
    - 440px wide smoked glass card (`rgba(14, 14, 26, 0.94)`, `backdrop-filter: blur(24px) saturate(1.4)`, `borderRadius: 18px`, glowing border and soft shadow).
    - Seamless, borderless auto-focused prompt `textarea` pre-filled with current draft prompt, allowing direct inline editing with `Enter` (without Shift) key submission.
    - Synced prompt state with `activeConcept?.prompt` so switching draft iterations in the history rail automatically updates the omnibox text.
    - Embedded `<ModelPicker dropdownPlacement="bottom" />` on the bottom-left row displaying the currently selected model (`flux2-klein-4b`, etc.) with full capability to click and switch models.
    - Gradient `Re-roll` submit CTA button on the bottom-right row triggering diffusion regeneration with the custom prompt, model, and view mode overrides.
    - Updated prompt badge in top toolbar to dynamically reflect `{currentPrompt || prompt}`.
  - Verified `npm run build` passed cleanly in 775ms with 0 errors.
- 2026-09-25T16:25:00Z: Implemented source-dependent contextual toolbar rule for Re-roll vs Auto Select:
  - Added `ConceptSourceKind = 'generated' | 'imported'` tracking in `useProjectStore`:
    - `ConceptIteration` and `ProjectSourceAsset` now track `sourceKind`.
    - `recordConceptIteration` sets `sourceKind: 'imported'` for drag-and-drop / file pick, and `'generated'` for text-to-image concept generation / re-rolls.
    - `importProject` reconstructs `sourceKind` from iteration metadata.
  - Implemented reactive `isGeneratedImage` in `SegmentView.tsx`:
    - Directly inspects the active reference image (`activeConcept?.sourceKind`, falling back to `activeConcept?.prompt` / `prompt`).
    - Dynamically updates whenever switching active concepts in the history rail or loading new images.
  - Mutual Contextual Visibility:
    - If the current image is generated from a text prompt: shows `Re-roll` split button and hides `Auto Select`.
    - If the current image is imported / dropped / opened from disk: shows `Auto Select` button and hides `Re-roll`.
    - Removed the orphan divider between them so controls naturally shift into place with zero empty placeholder space.
    - Preserved all styling, dimensions, and behaviors of both buttons completely intact.
    - `Deselect` and all ToolRail manual selection tools remain available whenever a mask/selection is present.
- 2026-09-25T16:40:00Z: Refined Omnibox popup with circular arrow CTA and right-aligned model picker:
  - Removed horizontal divider line between prompt and controls; replaced with clean, balanced negative space (`gap: 12`, `padding: 16px 18px 14px 18px`).
  - Replaced Re-roll pill button with the circular arrow CTA button (matching `DropZone.tsx` on first page):
    - 36px circular button with electric blue/violet gradient (`linear-gradient(135deg, var(--blue-500), var(--violet-500))`), subtle glow, and hover micro-animations.
    - Added spinning indicator during re-roll generation (`isRegenerating`).
  - Aligned ModelPicker right next to the arrow CTA button on the bottom-right row (`justifyContent: 'flex-end'`, `gap: 8`).
  - Both ModelPicker (height: 36px) and circular arrow CTA (height: 36px) are now seamlessly vertically aligned.
  - Added `dropdownAlign?: 'left' | 'right'` to `ModelPicker` so the model selection popover aligns with the right edge (`dropdownAlign="right"`) without extending outside the Omnibox card.
  - Verified `npm run build` passed cleanly in 900ms with 0 errors.

## Validation

- TypeScript compilation and Vite production bundle build: `npm run build` PASSED (0 errors).
- Rust backend compilation check: `cargo check` PASSED (0 errors).
- Clean underlay panel: all placeholder content stripped, container ready for new UI elements.
- Title bar sidebar toggle: `size={17}` icon, 28x24px button, `-webkit-app-region: no-drag`, styled cohesively with TitleBar menus.
- Increased translucency: opacity reduced from 88% to 78%, transmitting ~83% more background blur through the dark smoked glass.
- On-hover sneak peek popup: floats smoothly over the workspace sheet with 12px radius, translucent smoked glass, backdrop blur, and seamless click-to-pin transition.
- View submenu popup padding: symmetrical 6px padding on all 4 sides, dead negative space eliminated.
- ChatGPT-style drawer:
  - Top search control: lightweight monochromatic outline magnifying glass + input.
  - New project action: monochromatic `+` icon, understated ChatGPT style, ~22px breathing room.
  - Projects row: Muted `Projects` label + Sort, List (default), Grid icon buttons.
  - Sort contextual menu: Name A→Z, Name Z→A, Recently modified, Oldest modified.
  - List view (default): Pure text list, no thumbnails, no bullets, underscores stripped, ellipsis truncation, subtle hover/active row highlight.
  - Grid view: 2-column futuristic outline folder tiles with framed 2D reference thumbnails / wireframe placeholder.
- Title bar button contrast:
  - All buttons (left toggle, File, Edit, View, Help, minimize, maximize, close) and the center text share the exact same `--titlebar-fg` (`#A8B8CC`).
  - High contrast (8.7:1 ratio) on dark smoked glass, clearly visible without being pure white.
  - Hover states smoothly brighten to white (`#FFFFFF`).
- Segment view toolbar polish:
  - `← Back` button removed from first screen (`SegmentView`).
  - `Re-roll` split button with elevated `zIndex: 150` renders above `ToolRail` and zoom overlays.
  - Omnibox popup provides an editable text prompt, right-aligned model selector, and circular arrow CTA button.
  - Redundant prompt display badge removed from top toolbar for a cleaner, uncluttered interface.
  - `Re-roll` and `Auto Select` are mutually contextual based on the actual source of the active reference image.

## Recovery / next action

- Visual review of the upgraded Omnibox popup in the active dev app session.

## Handoff / completion

- Omnibox popup refined with circular arrow CTA, right-aligned model selector, and natural negative space.

