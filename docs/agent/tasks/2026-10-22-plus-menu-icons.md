# 2026-10-22-plus-menu-icons — Match plus menu to Connections

- Status: complete
- Updated: 2026-10-22
- Owner: Codex
- Goal and acceptance checks: Match Connections row spacing/wireframe icons; picture for Pick an image, two stacked pictures for Multiple image generation, phone for Send from phone. Preserve callbacks.
- User follow-up: Apply the app's existing popup glass surface to both menus, including blur, translucent gradient, border and shadow.
- Authorized scope and exclusions: Composer menu presentation only; no intake, pairing, model or backend changes.
- Files owned / potentially shared: ConnectionIcon.tsx; narrow DropZone.tsx menu hunks (existing uncommitted changes preserved); task and append-only shared documentation.
- Starting baseline: main; multiple unrelated source/docs changes present. No narrower src AGENTS.md found. Overview packet fails existing size limit (101474/24000 characters); read maintained entry docs directly.

## Checkpoints

- Read mandatory rules, shared handoff/latest updates, state/index, workflow and relevant source. Both menus already share styles; plus lacks icon/gap. No active overlapping edit claim found in latest notes.
- Icons implemented and browser visually checked. Reusing existing global popup glass tokens for follow-up; concurrent remote-pairing source drift is outside this task and will not be baseline-refreshed.

## Validation

- `npm run build`: PASS (existing manifold externalization/chunk advisories).
- `npx oxlint src/components/ConnectionIcon.tsx src/components/DropZone.tsx`: PASS, zero errors; ten existing warnings outside changed lines. React checklist reviewed: decorative aria-hidden SVGs, required typed variant, no new state/effects/dependencies, existing callbacks preserved.
- Browser preview on existing1420: both menu surfaces inspected; computed blur24/saturate1.4 and shared translucent gradient. All three plus icons/spacing visible; zero console errors. Proof: output/verification/plus-menu-20261022/menu.png. Temporary tab closed.
- `git diff --check`: PASS. `python scripts/agent_context.py check`: FAIL due own two source hashes plus concurrent phone/native/App source drift and stale index. Full refresh intentionally deferred to active remote-pairing owner; no unrelated baseline acknowledged.
- Native rebuild/restart and model tests unrun for this presentation-only change.

## Recovery / next action

- Complete; optional native visual acceptance during normal use. No owned processes. Scoped Guardian checkpoint prepared; preserve unrelated DropZone integration and shared docs.
