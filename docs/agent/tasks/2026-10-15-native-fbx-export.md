# 2026-10-15-native-fbx-export — Rust FBX export

- Status: complete
- Updated: 2026-10-15
- Owner: Codex /root
- Goal: enable Save & Export → FBX with a real binary FBX written by Rust from the current frontend mesh.
- Scope: new native FBX module, frontend scene extraction, existing export route/menu/config, focused tests and docs. No model pipeline, app restart, Companion or unrelated cleanup.
- Files: genie3d-app/src-tauri/src/fbx_export.rs; narrow registration in already-dirty lib.rs; src/features/save-export/nativeFbx.ts; useProjectStore.ts; SaveExportHub.tsx; ExportConfigPane.tsx; tests/native-fbx.test.mjs, real-export.test.mjs, verify-fbx-blender.py; maintained docs.
- Starting baseline: recovery/test-tree-candidate-3; substantial pre-existing changes preserved.

## Implementation

Rust owns binary FBX7400 serialization, input validation, unit conversion/metadata and synced temporary-file replacement. It runs off the UI thread and reports actual written path/bytes. Frontend owns a separate parsed snapshot of the current edited GLB, bakes scene placement with reflection correction, splits material groups and supplies normals/UVs/colors/base materials/embedded PNGs. Export bypasses the Python API. Existing FBX files survive failed conversion. Printing controls are hidden for FBX.

Scope: visible static triangle meshes, first UV channel, vertex colors, linear diffuse color/opacity and base-color PNG. Animation/extra PBR channels are excluded; skinning/morphs/instances and mirrored wrapping fail explicitly. Cancellation suppresses stale success, although an already-running native file write may finish on disk.

## Validation

- PASS12 frontend/export tests: `node --test --test-isolation=none tests/native-fbx.test.mjs tests/real-export.test.mjs` from genie3d-app. Includes real GLB parsing/current placement, native-only routing, errors/cancellation, grouped materials/reflection, untouched live geometry, binary round-trip through independent FBXLoader, UV origin/repeat/clamp, normals, colors/opacity and exact embedded PNG bytes.
- PASS2 Rust tests via the above integration's `cargo test fbx_export --lib`: invalid geometry, footer layout and preservation/replacement of an existing file.
- PASS actual Blender5.2.2 headless importer: `blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python genie3d-app/tests/verify-fbx-blender.py` from root (using installed executable). Two meshes/two triangles, custom normals, UVs/vertex colors, original diffuse color/opacity, centimeter-to-meter dimensions and decoded embedded red RGBA pixel verified.
- PASS final `npm run build` and targeted oxlint from genie3d-app. Existing Vite chunk-size/manifold node:module warnings remain.
- PASS context refresh/check:253 source fingerprints, generated index, links/entry budget. Bounded tracked diff whitespace check passes.
- PASS final bundled executable build `cargo build --release --features tauri/custom-protocol` in1m30s; normal launch target src-tauri/target/release/app.exe rebuilt. Plain cargo release builds in this repository target the development URL; use the explicit feature or Tauri CLI for the normal self-contained app.
- Native interactive UI/full user-model import in target DCCs not run. No GPU inference or user-session restart.

## Resolved failures and checkpoints

- Initial overview packet exceeded its pre-existing24k budget; read rules/state/index directly.
- Sandbox blocked Node→cargo and linked TypeScript cache writes; approved escalated runs used. Root-cwd lint could not resolve app-local dependency; corrected cwd and lint passed.
- Real Blender importer caught numeric subtype descriptors accepted by Three; corrected double/Number, int/Integer and property flags. Standardized footer alignment and typed Shading/Cropping. Generated normals before mirrored transforms to preserve winding/normal agreement.
- Replaced a malformed PNG test fixture; actual frontend canvas PNGs were unaffected. Blender may instantiate separate color/alpha images from one embedded PNG. FBX diffuse values are linear for DCCs; Three reader applies its own sRGB interpretation, explicitly accounted for in its test.
- Guardian milestone snapshot6bc429b4ce2539bc88a6d2cd53067d377a0a4bea predates final Blender correction; final snapshot pending.

## Next action

Implementation and verification complete; no owned tests/builds remain running. Final Guardian snapshot is recorded in AGENT_UPDATES.md. Reopen the rebuilt normal executable after saving/closing the user session; no automatic restart was performed. For target acceptance, export a full user mesh and inspect in the chosen DCC.

Final Guardian snapshot: 10a20cb155e35e6c480435dc754ee79c43c38023 at refs/autosave/native-fbx-20261015. Branch and original staging index preserved.
