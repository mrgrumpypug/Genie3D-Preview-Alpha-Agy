# 2026-10-02-genie3d-link-homescreen-popup — Add to Home Screen liquid glass popup & Journal-style dark icon

- Status: active
- Updated: 2026-10-02T10:55:00Z
- Owner: Antigravity
- Goal and acceptance checks:
  - Create a classic dark style PWA icon inspired by Apple's Journal app background (deep dark slate/navy squircle, soft ambient glow, liquid glass highlights/shades, specular rim) with the provided `Genie3D_lamp_editable.svg` centered within Android adaptive mask safe zone.
  - Add a tiny liquid glass popup / banner in the Genie3D Link web app that enables adding the web app to home screen on both iOS and Android.
  - On iOS: guide the user through the Safari Share -> "Add to Home Screen" action with clear, sleek visual cues in the liquid glass card.
  - On Android: trigger the native PWA install prompt (`beforeinstallprompt`) when clicked, or provide immediate fallback guidance if already installed or unsupported.
  - Maintain strict CSP compliance (`script-src 'self'`, `style-src 'self'`), without any inline scripts or violating existing security rules.
  - Pass frontend tests (`node --test tests/genie-link.test.mjs`) and ensure no regressions in build or lint.
- Authorized scope and exclusions:
  - In scope: `genie3d-app/src-tauri/link-web/`, `genie3d-app/tests/genie-link.test.mjs`, task and documentation updates.
  - Excluded: changes to model generation, FastAPI backend routes, or unrelated Tauri modules.
- Files owned / potentially shared:
  - `genie3d-app/src-tauri/link-web/icon.svg`
  - `genie3d-app/src-tauri/link-web/index.html`
  - `genie3d-app/src-tauri/link-web/app.css`
  - `genie3d-app/src-tauri/link-web/app.js`
  - `genie3d-app/src-tauri/link-web/manifest.webmanifest`
  - `genie3d-app/tests/genie-link.test.mjs`
  - `docs/agent/tasks/2026-10-02-genie3d-link-homescreen-popup.md`
- Starting baseline: `recovery/test-tree-candidate-3` with existing Genie3D Link implementation.

## Checkpoints

- 2026-10-02T10:55:00Z — Initialized task, verified git status, inspected `Genie3D_lamp_editable.svg` and existing Genie3D Link files. Formulated design for Journal-inspired dark squircle icon and mobile liquid glass Add-to-Home-Screen popup.
