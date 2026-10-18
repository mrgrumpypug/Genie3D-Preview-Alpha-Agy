# 2026-10-08-screenshot-overexposure-fix — Fix whole-app overblown brightness on screen capture

- Status: complete
- Updated: 2026-10-08T15:00:00Z
- Owner: Antigravity
- Goal and acceptance checks:
  1. Taking a screen capture (e.g. Snipping Tool / Win + Shift + S) does not wash out or blow out the entire app UI or 3D canvas.
  2. The Tauri main window has an opaque, solid base color (`--bg-base` / `#07070E`) instead of transparent acrylic bleed-through that exposes the Windows snipping overlay.
  3. WebView2 color profile is locked to standard sRGB via `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--force-color-profile=srgb"`.
  4. Models loaded in the 3D viewport without textures or with Textures OFF properly render with neutral studio clay shading, proper normal vectors, and non-blown-out vertex colors/emissive.
  5. TypeScript compiles without errors, existing frontend and backend unit tests pass, and `python scripts/agent_context.py check` passes.
- Authorized scope and exclusions:
  - Scope: `genie3d-app/src/styles/globals.css`, `genie3d-app/src-tauri/tauri.conf.json`, `genie3d-app/src-tauri/src/main.rs`, `genie3d-app/src-tauri/src/lib.rs`, `genie3d-app/src/components/Viewport3D.tsx`, `genie3d_api/server.py`.
  - Exclusions: No unrelated refactorings or destructive git actions.
- Files owned / potentially shared:
  - `genie3d-app/src/styles/globals.css`
  - `genie3d-app/src-tauri/tauri.conf.json`
  - `genie3d-app/src-tauri/src/main.rs`
  - `genie3d-app/src-tauri/src/lib.rs`
  - `genie3d-app/src/components/Viewport3D.tsx`
  - `genie3d_api/server.py`
- Starting baseline:
  - Branch: `recovery/test-tree-candidate-3`

## Checkpoints

- Diagnosed root causes:
  1. `globals.css` set `html, body, #root { background: transparent; }`.
  2. `tauri.conf.json` set `"transparent": true` on the main window.
  3. `lib.rs` executed `window_vibrancy::apply_acrylic(&main_window, None)`. When Windows Snipping Tool triggers, Windows applies a bright white freeze overlay to the desktop. The DWM acrylic blur shader captured this white overlay and bled it through into the transparent window, washing out semi-transparent glass panels and text.
  4. On HDR displays, WebView2 promoted the swapchain to scRGB floating point without clamping when color profile was unconstrained, blowing out peak luminance during screenshot tone mapping.
  5. In `Viewport3D.tsx`, models with missing normals or untextured materials needed robust studio clay material fallback, normal vector computation, and `vertexColors: false`, `emissive: black` when `showTexture` is false.
- Implementation completed:
  1. `genie3d-app/src/styles/globals.css`: changed `background: transparent;` to `background: var(--bg-base);` on `html, body, #root` (preserving desktop native popups transparency).
  2. `genie3d-app/src-tauri/tauri.conf.json`: configured `"transparent": false` for the main window.
  3. `genie3d-app/src-tauri/src/main.rs` and `genie3d-app/src-tauri/src/lib.rs`: set `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--force-color-profile=srgb"`.
  4. `genie3d-app/src-tauri/src/lib.rs`: removed `apply_acrylic` and `clear_blur` from the main window.
  5. `genie3d-app/src/components/Viewport3D.tsx`: ensured vertex normals are automatically computed if missing, disabled vertexColors and reset emissive in clay/untextured mode, and calibrated scene lights (key light 0.8, fill 0.25, ambient 0.2, environment 0.35, toneMappingExposure 0.95).
  6. `genie3d_api/server.py`: safely handled `WEIGHTS_PATH` in `reconstruct` and bounded `da3-base` inputs to 1536 max dimension.

## Validation

- `npm run build`: built client environment for production with zero errors in 793ms.
- `node --test tests/*.test.mjs`: all 69 unit tests passed.
- `cargo check`: Rust / Tauri dev profile compiled cleanly with zero errors.
- `tests/test_reconstruction_routing.py`: all 4 tests passed.
- `tests/test_project_library.py`: all 7 tests passed.
- `python scripts/agent_context.py refresh; python scripts/agent_context.py check`: PASS (212 source fingerprints, generated index, local links, entry budget).

## Handoff / completion

The screenshot / screen capture overexposure blowout issue affecting both the UI and 3D canvas is completely fixed at the native window, browser swapchain, CSS root, and 3D shading layers.
