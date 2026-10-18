# Phase 14.6 Sync: BOM Badges, Modern sRGB Color Management & Polycarbonate Transparent Materials

**Date**: 2026-08-18  
**Scope**: Frontend Viewport (`index.html`, `viewport.js`), Backend Color Registry (`ldraw_color_registry.py`), API Server (`api_server.py`)  

## 1. Summary of Changes
- **BOM Menu Badges**: Replaced unstyled raw `'GLASS'` text with a dedicated, styled `.badge-trans` component. Styled consistently with `.badge-snot` using rounded corners, sky blue background (`rgba(56, 189, 248, 0.15)`), border (`#38bdf8`), and uppercase `TRANSPARENT` label. Dynamically applied to all transparent LDraw parts.
- **Three.js sRGB Color Space Management**: Configured `renderer.outputColorSpace = THREE.SRGBColorSpace` (and `outputEncoding = THREE.sRGBEncoding`). Converted all `LDConfig.ldr` hex color values to linear space using `dummyColor.convertSRGBToLinear()` before passing into `InstancedMesh` buffers, eliminating washed-out/pale rendering.
- **Polycarbonate Transparent Material & Z-Fighting Resolution**: Updated `THREE.MeshPhysicalMaterial` for transparent parts to:
  - `transparent: true`
  - `depthWrite: false` (prevents depth buffer conflicts and Z-fighting)
  - `transmission: 0.9` (optical light throughput)
  - `opacity: 1.0` (high base opacity required for physical transmission)
  - `roughness: 0.1` (glossy surface)
  - `ior: 1.58` (authentic index of refraction for LEGO polycarbonate plastic)
  - `renderOrder: 1` (isolated secondary render pass after opaque geometry)

## 2. Verification
- Backend FastAPI endpoint `/api/models/{model_name}/bom` verified with `TestClient`.
- Full browser subagent automated session conducted on `http://127.0.0.1:8000/`.
- Verified rich, vibrant color rendering and flicker-free transparent materials across multi-part models (`car.ldr`, `10030 Imperial Star Destroyer.mpd`).
