# 2026-10-29-neutral-thumbnail-background — Visible cutout thumbnails

- Status: active
- Owner: Codex
- Updated: 2026-10-29
- Goal: dark transparent subjects remain readable in generation-history and Project Structure thumbnails.
- Scope: display-only neutral gray background in the two thumbnail surfaces; preserve source alpha, exports, selection indicators and loading states.
- Owned files: `genie3d-app/src/styles/globals.css`, `genie3d-app/src/components/ProjectExplorer.css`; task and append-only shared documentation.
- Baseline: main; extensive pre-existing dirty/untracked work including both stylesheets. Preserve all existing changes. No overlapping thumbnail work identified in latest shared notes.

## Checkpoints

- Read mandatory rules, shared handoff/latest updates, current state, index, workflow, relevant sources and operations. Overview packet failed its existing 24,000-character budget; used selective reads instead.
- Both thumbnail surfaces currently use near-black backgrounds, hiding transparent dark subjects. CSS background behind image pixels will preserve asset bytes.

## Validation

- Pending frontend build and browser visual check. No launcher, backend or model run needed.

## Recovery / next action

- Add shared neutral preview color, apply to image surfaces, build and inspect synthetic dark/light transparent subjects.

## Completion checkpoint
- Status: complete. Added shared neutral gray token to globals.css and applied to generation-history img and Project Structure thumbnail backgrounds. No asset processing or export changes.
- npm run build (genie3d-app): PASS.
- node output/verification/neutral-thumbnail-20261029/verify.cjs: PASS with actual CSS and dark/light transparent fixtures; preview.png visually inspected. Initial fixture failed because its font-import stripping regex truncated a URL at a semicolon; corrected diagnostic and reran PASS.
- python scripts/agent_context.py check: FAIL, broad baseline source fingerprint drift/stale generated index plus changed CSS. No broad refresh performed.
- Native acceptance unrun. No application/API restart or model execution. Shared architecture/state/changelog updated. Next: normal-use visual acceptance; logical safety checkpoint requested pending shared-baseline review.

## 3D preview follow-up — active
- User confirms opaque black 3D previews remain unreadable. Scope extends to meshPreview.ts capture and narrow Viewport3D.tsx capture invocation. Existing material/viewport work preserved; only capture block owned here.
- Evidence: capture uses opaque #151922 scene background and default linear render target; PNG readback encodes linear bytes directly. Existing previews skip capture when previewUrl exists.
- Plan: neutral gray scene backing, sRGB render-target readback, refresh thumbnail on normal model load so old opaque previews are replaced. No geometry/material or main viewport background changes. Validate actual WebGL capture with synthetic black/light geometry and renderer state restoration.

## 3D follow-up completion
- Complete: meshPreview.ts uses #929292 opaque backing and SRGBColorSpace render target before PNG readback. Viewport3D.tsx refreshes on each normal model load, replacing legacy opaque previews without bulk model loads or source edits.
- npm --prefix genie3d-app run build PASS. node --test genie3d-app/tests/generation-history.test.mjs:13/13PASS (expected mocked save errors logged).
- node output/verification/neutral-thumbnail-20261029/mesh-verify.mjs PASS: actual WebGL black/white geometry, exact gray corner146/146/146/255, visible subject contrast, preserved material/geometry, restored target/viewport/scissor. Screenshot mesh-preview.png inspected.
- No app/API restart or real model/inference run. Native current-session regeneration remains unverified; old previews refresh on next model load. Context check rerun below; broad baseline drift remains. Next normal-use visual acceptance and logical checkpoint after shared baseline review.
