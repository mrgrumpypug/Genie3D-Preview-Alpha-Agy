# Minimal tip cards

- Status: complete (UI/copy); illustration generation is the next user-facing step
- Owner: Codex
- Updated: 2026-10-29
- Goal: simplify the settings tips using the user's quiet glass-card references, plain language and a future consistent soft 3D illustration set.
- Scope: SettingsTipPopup.tsx, dedicated CSS, illustration brief, isolated browser verification and documentation. No backend/settings behavior changes or app restart.
- Baseline: main, extensively dirty shared checkout. SettingsTipPopup.tsx already contains material readiness wording and shared glass integration; preserve their meaning. Latest material owner is working on backend qualification; do not change their controls.
- Acceptance: compact readable cards, no badges/glow/technical placeholder drawings, truthful short copy, keyboard/mouse dismissal and viewport fit; production build and isolated component browser check.

## Checkpoints

- Read mandatory/handoff/latest updates, state/index, workflow and relevant source. Overview packet failed its existing 24,000-character limit; retrieved targeted source instead. No narrower AGENTS.md found under genie3d-app.
- Illustration generation is a separate next step requested by user; prepare five image concepts and integration contract, without substituting new placeholder drawings.

## Validation

- `npm run build` in genie3d-app: PASS; existing externalized module/large bundle warnings.
- `node --test tests/dual-material-intelligence.test.mjs` in genie3d-app: 3 PASS.
- `node scripts/diagnostics/tip_cards_verify.mjs output/verification/tip-cards-20261029-b`: PASS, all five cards, hover/click, keyboard focus/Escape, outside pointer/focus, custom pagination, 260px viewport, reduced motion and unmount. No page errors. Desktop/narrow screenshots inspected. Narrow card scrolls to preserve all copy.
- First browser attempt `...-a` could not start esbuild inside sandbox (EPERM); approved rerun completed.
- `python scripts/agent_context.py check`: FAIL, broad pre-existing source fingerprint/index drift plus scoped tip changes. No broad refresh of other owners' source.
- Native/manual acceptance unrun. No app/API restart or GPU work.

## Recovery / next action

- Generate/review five consistent 3:2 illustrations using docs/design/tip-card-illustrations.md, then integrate approved WebP assets through mediaUrl/mediaAlt. No diagnostic processes remain running.
- Logical commit requested after shared dirty-baseline review; preserve pre-existing material source changes when staging. This task and app edits are saved on disk.

- Implementation checkpoint: shared component/CSS simplified; one idea per built-in card, media omitted until approved images exist. Existing custom multi-card support retained with quiet navigation. Native controls/model logic unchanged. Narrow update to obsolete prose assertions in dual-material-intelligence.test.mjs; retained all behavioral tests. Illustration brief ready at docs/design/tip-card-illustrations.md.
