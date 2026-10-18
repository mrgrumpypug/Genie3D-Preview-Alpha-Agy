# Omnibox Context Menu Left Gutter and Content Sensitivity

- Owner: Pair programmer
- Status: complete
- Goal: Remove the empty space/gutter on the left side of the omnibox right-click menu, make the menu items content-sensitive (disabling Cut, Copy, and Select All when the box has no content yet, while keeping Paste enabled), and preserve smooth cut/copy/paste/select-all actions.
- Scope: `genie3d-app/src/components/DropZone.tsx`, `genie3d-app/tests/multiview-submission.test.mjs`.
- Baseline: recovery/test-tree-candidate-3 branch.
- Evidence: Previously, right-clicking on the omnibox in desktop mode invoked the Win32 native popup menu via Tauri's Menu API (`desktopEditMenu.ts`). On Windows, Win32 menus render with an unremovable icon/checkmark margin (left gutter), and predefined items (`Cut`, `Copy`, `Paste`, `SelectAll`) could not be dynamically disabled based on textarea state. When opening the app with an empty box (or ghost animated suggestion), all actions remained clickable despite having no user text.
- Next: Documentation update, changelog entry, context refresh, and human review.

## Checkpoints

- Replaced native Win32 popup invocation with an in-app glassmorphic context menu matching Genie 3D aesthetic tokens.
- Removed left-side checkmark/icon gutter by using clean horizontal padding (`padding: 0 10px`) and flush label alignment with right-aligned shortcut badges.
- Made omnibox context menu strictly content-sensitive:
  - Empty omnibox (no text and no dropped pictures): `Cut`, `Copy`, and `Select All` are disabled (`disabled={true}`, dimmed `opacity: 0.38`, `cursor: default`).
  - Text input present: `Select All` selects all text, `Copy` copies selected substring (or full prompt if unselected), `Cut` cuts selected substring (or clears prompt if unselected).
  - Dropped picture(s) present: Context menu recognizes staged images (`prompt.trim().length > 0 || stagedFiles.length > 0`). `Copy` copies the selected/targeted image to clipboard, `Cut` copies and removes the image from the intake tray, and `Select All` selects all image thumbnails in the tray. Thumbnails support active selection styling and direct right-click context menu positioning.
  - `Paste` is always enabled when idle and supports staging clipboard images or pasting text at current cursor position / prompt.
  - Context menu dismisses cleanly on outside clicks or Escape key, and prevents focus-loss during button clicks with `onMouseDown={e => e.preventDefault()}`.
- Added test coverage in `genie3d-app/tests/multiview-submission.test.mjs` verifying content-sensitive copy and cut actions for both text and staged picture intake.

## Validation

- Frontend test suite: 43 of 43 tests passing (`node --test tests/*.test.mjs`).
- Build verification: `npm run build` (`tsc -b && vite build`) passed without errors.
- Linter verification: `npm run lint` (`oxlint`) passed with 0 errors.
