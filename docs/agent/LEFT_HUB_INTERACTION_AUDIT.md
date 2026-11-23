# Left hub interaction audit — 17 November 2026

The current Media Library makes selection, scrolling and transfer compete for the same movement. The reported broken drag is reproducible for an unselected image. Preselected mouse transfer still works in the isolated actual-component browser fixture. No product interaction rules were changed by this audit.

## Verified findings

### 1. An ordinary image drag is intercepted for selection

Both grid and list cards are `draggable={isSelected}` in [ProjectHubContent.tsx](../../genie3d-app/src/components/Shell/ProjectHubContent.tsx). [mediaSelectionGesture.ts](../../genie3d-app/src/components/mediaSelectionGesture.ts) prevents default pointerdown, then commits movement over4pixels to a rectangle. A350ms stationary hold instead starts sweep selection. Already-selected bodies skip this controller and retain HTML drag-and-drop.

Actual browser mouse results:

- Plain click leaves the selection empty.
- Quick drag from an unselected list image selects5images along the path; grid selects4. Neither emits native dragstart or stages images in the omnibox.
- Preselecting2images and dragging a selected body stages both originals in displayed order, in both list and grid.
- The global browser-drag suppression in main.tsx correctly permits data-allow-drag cards; no global drag blocker or child-image cancellation defect was found. Thumbnail images disable their own browser ghost and pointer targeting, so the card owns the transfer.

This is primarily an interaction-contract conflict, rather than proof that all desktop transfer plumbing failed. Full Tauri/native-window behavior was not exercised.

### 2. Selection activation moves the images under the pointer

In [WorkspaceShell.css](../../genie3d-app/src/components/Shell/WorkspaceShell.css), the selection slot is hidden while empty. First selection inserts an action row above the scroller. The actual first grid tile moved from y166 to y206: **40CSSpixels** during the hold. The gesture's starting coordinates were captured before this shift. This is a verified layout discontinuity; effects on every sweep path are not exhaustively measured.

The follow-up sweep selected m0 and m2 in the fixture. That path followed their actual grid positions; it is not evidence that m1 should also have been selected. Do not mislabel the row transition as a skipped-card algorithm failure without a specific path reproduction.

### 3. Touch scrolling is blocked

The open hub, expanded media dialog and inner media surface set touch-action:none. The gesture controller has no custom normal panning implementation or pointer-type distinction. In Chromium touch-input emulation, the scroller had404pxvisible height and1710pxcontent. A96px upward finger swipe left scrollTop at0 and selected m1/m3 instead. This is actual browser touch-event emulation, not a physical tablet qualification.

The [Pointer Events specification](https://www.w3.org/TR/pointerevents/latest/#the-touch-action-css-property) defines none as disabling browser panning/zooming. Its [gesture handling rules](https://www.w3.org/TR/pointerevents/latest/#determining-supported-direct-manipulation-behavior) also mean a late touch-action change cannot reliably take over an already-started gesture. A timer-only CSS toggle after a hold is insufficient to preserve both native scrolling and continuous custom sweep.

### 4. Touch transfer has no verified equivalent to mouse transfer

Dragging preselected images toward the omnibox with Chromium-emulated touch emitted no native dragstart and staged nothing. The source relies on native HTML drag-and-drop for selected-body transfer; no matching application-owned pointer transfer was found. A physical iPad/Android/Windows-touch test is still required; this result does not prove every native touch implementation fails.

Apple's [iPad drag-and-drop guide](https://support.apple.com/en-ca/guide/ipad/ipadaa83b207/27/ipados/27) assigns touch-and-hold to lifting items for transfer. Giving the same hold gesture sweep-selection semantics requires an explicit application rule so the two intents do not compete. Platform sameness cannot be inferred from using PointerEvent handlers.

### 5. Expanded view cannot drop through its modal layer

The expanded dialog/backdrop covers the underlying omnibox. A selected mouse drag from the expanded grid did not stage files, although sidebar transfer with the same IDs succeeded. The existing **Stage in Omnibox** action did work and closed the expanded dialog. Expanded and sidebar therefore offer different effective transfer paths today.

### 6. Selection is difficult to discover and keyboard semantics differ

With no selection, the circles are opacity0/pointer-events:none, with16x16pxbounds; they appear only after selection or keyboard focus. A plain click is inert, Enter/Space toggles selection, double-click stages an item, and Ctrl/Command/Shift use separate toggle/range rules. The thumbnail advertises a pointer cursor before it can be dragged. These are source-verified interaction differences.

Projects are different objects: one click/Enter/Space opens a project, and the media gesture explicitly excludes project cards. Search, sort, list/grid controls and expand controls are shared in places; that does not mean image selection rules should be applied to project opening/deletion. Project open/delete/native-window flows were not audited end-to-end here.

## Recommended shared interaction contract — proposal

Keep hold-and-sweep as a convenient selection gesture, supported by a visible Select command. Remove rectangle selection and modifier-dependent selection from the primary experience. Basic keyboard access and a visible non-drag action remain available.

- **Browse:** ordinary touch movement scrolls; desktop wheel/trackpad scrolling works. A click/tap has a useful, non-destructive preview behavior rather than silently doing nothing. A normal mouse thumbnail drag can transfer that image, with visible drop feedback.
- **Select:** Select or a stationary hold enters an explicit selection state, reveals comfortably sized selection targets, and shows the count/actions without moving thumbnails. In that state, taps/clicks toggle, sweeping adds/removes consistently, and edge scrolling works. No rectangle or modifier knowledge is required.
- **Transfer:** Add to omnibox is always visible for the selected set and works in sidebar and expanded view. Optional group dragging uses a distinct selected-stack/drag handle, so it cannot be confused with painting a selection. Clear/Escape cancels selection without deleting library files or clearing already-staged omnibox inputs.
- **Keyboard:** focus navigation plus Space to select, an explicit add command, Escape to exit/cancel, and visible focus. Native desktop shortcuts may remain optional accelerators; they are not required to access any action.

Keep the same selection state, selected IDs, toolbar and add command across mouse/touch/pen. Recognize mouse drag and finger scrolling according to their input semantics. If exact hold-and-continuous-sweep is required on touch, implement deliberate pan-versus-hold arbitration with actual scrolling, cancellation and multi-pointer handling. Another bounded option is entering selection mode before a new sweep starts, preserving native pan in browse mode. Do not make a hidden hold the only route or blanket-disable scrolling.

The visible Select command and fixed-position toolbar make this model reviewable before changing product behavior. The proposed preview click, direct single-image mouse drag and dedicated transfer handle are design recommendations, not implemented or user-approved decisions.

## Suggested implementation order

1. Agree the browse/select/transfer contract, including whether selection-mode body dragging paints or transfers. The recommendation above assigns it to painting and keeps transfer separate.
2. Make selection controls discoverable and replace toolbar content within a stable footprint instead of inserting a row under a held pointer.
3. Remove marquee arbitration from image bodies; implement scrolling/hold/sweep/transfer as explicit gesture states with cancellation. Scope changes to image interactions; preserve project save/open guards and omnibox staging/choice logic.
4. Make expanded and sidebar add/transfer semantics equivalent. Add cancellation, autoscroll, original-file identity/order and no-duplicate-submission checks.
5. Qualify real mouse/trackpad, Windows touch/pen, Safari on iPad and Android touch before claiming tablet parity.

## Evidence and limits

- [Owned task](tasks/2026-11-17-left-hub-interaction-audit.md).
- Diagnostic: [left_hub_audit.mjs](../../scripts/diagnostics/left_hub_audit.mjs), actual ProjectHubContent/store/CSS plus actual DropZone, synthetic generated images only. Includes the main.tsx global drag allow-list behavior. Native shell/layout and user library are not loaded.
- Browser receipt: output/verification/left-hub-audit-20261117/report.json; held-selection.png inspected. Thirteen observed cases; zero browser JavaScript errors. Passing audit execution means findings were recorded, not that UX is accepted.
- Existing focused media/gesture/control/project tests:37pass. Several tests explicitly assert quick-drag marquee and inert plain clicks; they preserve the current contract and cannot establish good usability.
- No production source edits, live user-library actions, app/backend restarts or model work were performed. This audit identifies design conflicts and evidence; removing selection methods remains a separate implementation change.
