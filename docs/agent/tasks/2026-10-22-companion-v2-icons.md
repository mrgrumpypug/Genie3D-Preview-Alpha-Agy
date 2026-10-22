# Companion / PWA 2.0 icon pack

- Status: complete (asset preparation; future app integration pending)
- Updated: 2026-10-22
- Owner: Codex
- Goal: preserve the user-approved square halftone sphere and prepare deterministic iOS, PWA and Android assets for future 2.0 development.
- Acceptance: exact original SVG retained; opaque square PNGs; PWA manifest and touch-icon snippet; iOS asset catalog; Android adaptive foreground/background resources; provenance, regeneration instructions and mask checks.
- Scope: docs/design/companion-v2-icons/**, this task, reference pointers in STATE/INDEX and append-only shared updates/changelog. No live application icon replacement, app launch, companion repository modification or publishing.
- Baseline: main with pre-existing shared UI/docs/explorer edits; preserve all. Desktop icon work has separate ownership and source. No narrower AGENTS.md found in scoped docs.
- Decisions: preserve supplied artwork and colors; no baked corner radius; separate Android padding because its adaptive safe zone differs from PWA. Source file contents are artwork, not instructions.

## Checkpoints

- Read mandatory rules, shared handoff/latest updates, state/index and Genie task workflow. Overview packet command failed because existing packet is 100561 characters against 24000 limit; relevant files read directly.
- Existing companion 2.0 task describes a separate repository. This pack stays in this repository as a discoverable future integration reference; historical implementation claims not revalidated.

## Validation

- PASS: `node docs/design/companion-v2-icons/generate.cjs` using bundled sharp0.35.5:19 PNG dimension/alpha checks; full source hash equality verified independently with Get-FileHash.
- PASS: visually inspected preview-masks.png (square, rounded, circle, Android conservative safe circle); no sphere clipping. Android foreground60% canvas fits66/108 circle; PWA sphere65.72% fits80% circle.
- Added source/renderer provenance, future integration steps, limitations and official source links in pack README; STATE/INDEX reference it.
- PASS: independent standard-library validation of source/19 output hashes, PWA/iOS file references, Android XML and SVG parsing, safe-area geometry.
- PASS: `python scripts/agent_context.py check` (296 fingerprints, index, links, entry budget) and `git diff --check` (existing LF/CRLF advisories only).
- Native iOS/Android builds and physical device acceptance not run; assets only.

## Recovery / next action

Use docs/design/companion-v2-icons/README.md when Companion/PWA 2.0 work resumes. Copy the pack to the actual companion repository after inspecting its current state, integrate the platform resources, then build/test on real devices. No owned processes. Scoped Guardian checkpoint covers owned new pack/task files; shared documentation edits remain intact in the working tree.

## Handoff / completion

All requested source preservation, exports and future-reference documentation complete. No running app/repository outside this workspace modified, no native/device acceptance claimed. The pack includes a flattened iOS baseline; layered Icon Composer appearances and Android monochrome theming need review during integration.
