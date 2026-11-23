# 2026-10-22-batch-omnibox-context — Batch Omnibox context placeholder & quick actions

- Status: complete
- Updated: 2026-10-22
- Owner: Gemini
- Goal: Upgrade the Batch-selected Omnibox placeholder from a plain text string into a context-driven interactive placeholder featuring basic text explaining batch processing ("Generate multiple 3D models in a batch…") and two centered, capitalized buttons matching the "Tab" badge aesthetic: "Select Images" (tiny image icon) and "Select Folder" (tiny open folder icon).
- Authorized scope: DropZone.tsx, App.tsx, BatchWorkspace.tsx, task docs, changelog, and AGENT_UPDATES.md. Suppress ordinary prompt ideas while Batch is selected; hide placeholder when text is entered; allow direct click-to-type anywhere on the textarea; trigger file/folder selection from the tiny buttons.
- Starting baseline: 280 source fingerprints check passing, git status clean of unexpected edits, 25 frontend tests pass, npm run build passes.

## Implementation Details

- **DropZone.tsx**:
  - Replaced the previous heavy multi-line header ("One picture, one model" + long subtitle) with a clean, single-line basic text placeholder:
    `Generate multiple models in a batch…`
    (Using standard Omnibox typography: `fontSize: 15`, `lineHeight: 1.45`, `color: rgba(148, 163, 184, 0.65)`).
  - Placed the action buttons centered horizontally (`justifyContent: 'center'`) and positioned with `marginTop: 10` in-between the placeholder line and the bottom pill bar.
  - Added a muted lowercase `or` separator (`color: rgba(148, 163, 184, 0.55)`, `fontSize: 11`) between the buttons.
  - Button labels:
    - `[Select images]` with a 11x11px SVG picture frame icon.
    - `[Choose a folder]` with a 11x11px SVG open folder icon.
    - Keycap styling: `background: rgba(255, 255, 255, 0.07)`, `border: 1px solid rgba(255, 255, 255, 0.14)`, `boxShadow: 0 1px 2px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.08)`, `borderRadius: 4`, `fontSize: 11`, `fontWeight: 600`.
    - Keycap hover: `rgba(59, 130, 246, 0.16)` background and `rgba(96, 165, 250, 0.35)` border.
    - Keycap press: `transform: translateY(1px)`, `rgba(59, 130, 246, 0.22)` background.
  - Click-through behavior: The overlay container has `pointerEvents: 'none'` so clicks on text or empty area focus the underlying textarea. The action buttons have `pointerEvents: 'auto'` with `e.stopPropagation()` to trigger file inputs directly without moving focus.
  - Dynamic display: When the user types any prompt (`hasText === true`), the batch placeholder overlay hides immediately. Clearing the prompt brings it back.
  - File picker integration: Hidden inputs for images (`.png,.jpg,.jpeg,.webp`) and folder (`webkitdirectory`) trigger `onOpenBatch(files)`.
  - Drag-and-drop: Dropping files onto DropZone while `batchSelected` is true forwards files directly to `onOpenBatch(files)`.
  - Connections dropdown decoupled from the temporary popup window: selecting Batch in the menu activates the Omnibox batch mode without launching the popup dialog; clicking the pill toggles the connections menu.
- **App.tsx**:
  - `selectBatch` callback sets `batchSelected = true` without opening the popup dialog (`batchOpen` remains false).
  - `openBatch` accepts optional `(files?: unknown)`. When an array of files is provided, it stores them in `batchInitialFiles` and resets `batchGroupId`.
  - Clears `batchInitialFiles` when the batch dialog closes.
  - Forwards `initialFiles={batchInitialFiles}` into `<BatchWorkspace />`.
- **BatchWorkspace.tsx**:
  - Accepts `initialFiles?: File[]` prop.
  - Automatically initializes `files` state, switches `kind` to `'images'`, and resets `groupId` to `null` so the user is immediately on the new group creation form with their chosen images staged.

## Verification

- `npm run build`: PASS (0 errors, 1085 modules transformed).
- `node --test --test-isolation=none tests/batch-processing.test.mjs tests/multiview-submission.test.mjs tests/library-browser-controls.test.mjs`: PASS (25/25 checks).
- `python scripts/agent_context.py check`: PASS (280 source fingerprints, generated index, local document links, entry budget).
- `git diff --check`: PASS (no whitespace or git diff issues).
- Per user instruction: Visual inspection left to the user; browser subagent stopped.
