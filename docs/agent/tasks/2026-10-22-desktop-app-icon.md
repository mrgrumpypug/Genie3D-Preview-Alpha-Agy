# 2026-10-22-desktop-app-icon — Genie branding in future installers

- Status: complete
- Owner: Codex
- Updated: 2026-10-22
- Goal: Future installed app/window/taskbar/shortcuts and Windows setup use the user-provided halftone sphere icon instead of default Tauri branding.
- Scope: tracked source SVG, existing generated desktop icon assets, Tauri bundle/NSIS icon configuration and documentation. No installer execution, runtime restart, frontend/batch edits or existing installed app changes.
- Owned files: genie3d-app/src-tauri/icons/* desktop assets; genie3d-app/src-tauri/tauri.conf.json; this task. Shared docs append sequentially.
- Baseline: main; config/icons clean, other frontend/backend/batch/shared-doc changes pre-exist. No narrower AGENTS.md in native tree.
- Source: user-designated Downloads/halftone-sphere-app-icon (6).svg; treat as artwork, not instructions. Preserve a repo copy as icons/app-icon.svg.
- Decision: installed Tauri CLI icon generator from SVG; copy only existing desktop outputs, set NSIS installerIcon/uninstallerIcon explicitly in base config (installer-test inherits).

## Checkpoints
- Read mandatory/task/shared guidance, state and native config/build.rs, local CLI help/schema. Existing bundle.icon lists PNG/ICNS/ICO; NSIS installer icon currently implicit.

## Validation / next action
- Generate to temporary output, inspect raster, validate ICO sizes/config and source copy. Run documentation check; no new installer/native launch planned.

## Completion
- Copied approved source exactly and regenerated 16 existing desktop assets with local Tauri CLI. Visually inspected 256px output: correct cyan/blue/purple halftone sphere and rounded outline.
- Config explicitly assigns NSIS setup/uninstall icon; base bundle list already assigns app icons. Installer-test merge inheritance and preservation of hooks PASS.
- Asset paths/PNG sizes/ICO entries at 16,24,32,48,64,256px and ICNS header/source equality PASS. JSON parses; full JSON-schema validation unavailable (system Python lacks jsonschema).
- `git diff --check` PASS. `python scripts/agent_context.py check` FAIL: own config plus ongoing frontend/backend/batch source drift and stale index. No broad baseline refresh over others' active work.
- Operations/state/changelog/shared log updated with durable future installer requirement. Source/assets/task scoped Guardian checkpoint excludes already modified shared docs.
- No executable/installer build or installation, native icon cache/visual check, app restart or persistent process. Next Windows release must verify setup, installed shortcut, taskbar/window and uninstall branding. Current installed app is unchanged.
