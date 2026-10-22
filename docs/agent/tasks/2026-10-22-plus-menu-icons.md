# 2026-10-22-plus-menu-icons — Match plus menu to Connections

- Status: complete
- Updated: 2026-10-22
- Owner: Codex
- Goal and acceptance checks: Match Connections row spacing/wireframe icons; picture for Pick an image, two stacked pictures for Multiple image generation, phone for Send from phone. Preserve callbacks.
- User follow-up: Apply the app's existing popup glass surface to both menus, including blur, translucent gradient, border and shadow.
- Latest follow-up: make backdrop blur effective; move Multiple image generation with its stacked-picture icon from plus to Connections, replacing Placeholder 2 and retaining multiple-file picker behavior.
- Authorized scope and exclusions: Composer menu presentation only; no intake, pairing, model or backend changes.
- Files owned / potentially shared: ConnectionIcon.tsx; narrow DropZone.tsx menu hunks (existing uncommitted changes preserved); task and append-only shared documentation.
- Starting baseline: main; multiple unrelated source/docs changes present. No narrower src AGENTS.md found. Overview packet fails existing size limit (101474/24000 characters); read maintained entry docs directly.

## Checkpoints

- Follow-up blur repair: user reports popup backgrounds remain sharp. Composer's ancestor backdrop filter creates a backdrop root; move its existing background/filter to a decorative sibling layer so both nested menus can sample the full scene. Scope stays DropZone presentation; preserve shared intake edits. Pending build/browser proof.
- Browser confirms both menus now blur underlying composer border/text, with zero filtered ancestors. Routing move implemented; verify actual filechooser multiple flag without uploading a file. Full build currently blocked by concurrent CloseGuard handler type errors and temporary Uint8ArrayBufferPlaceholder in useProjectStore; unrelated work preserved.

- Read mandatory rules, shared handoff/latest updates, state/index, workflow and relevant source. Both menus already share styles; plus lacks icon/gap. No active overlapping edit claim found in latest notes.
- Icons implemented and browser visually checked. Reusing existing global popup glass tokens for follow-up; concurrent remote-pairing source drift is outside this task and will not be baseline-refreshed.

## Validation

- Follow-up final: browser shows effective blur over composer border/text in both menus (computed24px, zero filtered ancestors). Connections replaces Placeholder2 with Multiple image generation; filechooser multiple=true, then plus Pick an image multiple=false. Plus has only image/phone. No upload. Zero browser errors; temporary tab closed. Proofs: output/verification/plus-menu-20261022/blur-plus.png and blur-connections.png.
- Follow-up `npx oxlint src/components/DropZone.tsx`: zero errors/10 existing warnings; `node --test --test-isolation=none tests/multiview-submission.test.mjs tests/genie-link.test.mjs`:21 PASS. `git diff --check`: PASS.
- Follow-up full build NOT PASS: initial concurrent CloseGuard/store errors changed during work; final retry stops at unrelated SegmentView.tsx1888 unused sourceId. No unrelated repair. Context check still reports active shared source/index drift; no full refresh during parallel edits.

- `npm run build`: PASS (existing manifold externalization/chunk advisories).
- `npx oxlint src/components/ConnectionIcon.tsx src/components/DropZone.tsx`: PASS, zero errors; ten existing warnings outside changed lines. React checklist reviewed: decorative aria-hidden SVGs, required typed variant, no new state/effects/dependencies, existing callbacks preserved.
- Browser preview on existing1420: both menu surfaces inspected; computed blur24/saturate1.4 and shared translucent gradient. All three plus icons/spacing visible; zero console errors. Proof: output/verification/plus-menu-20261022/menu.png. Temporary tab closed.
- `git diff --check`: PASS. `python scripts/agent_context.py check`: FAIL due own two source hashes plus concurrent phone/native/App source drift and stale index. Full refresh intentionally deferred to active remote-pairing owner; no unrelated baseline acknowledged.
- Native rebuild/restart and model tests unrun for this presentation-only change.

## Recovery / next action

- Complete; optional native visual acceptance during normal use. No owned processes. Scoped Guardian checkpoint prepared for blur/routing follow-up; preserve unrelated DropZone integration and shared docs. Build/context must be rerun after concurrent editor/phone tasks settle.
