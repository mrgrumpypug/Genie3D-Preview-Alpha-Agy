# 2026-10-17-landing-title-omnibox — Simplify home introduction

- Status: complete
- Updated: 2026-10-17
- Owner: Codex (landing UI task)
- Goal and acceptance checks: remove the home perex, put concise photo/prompt guidance inside the omnibox, and enlarge the Genie 3D title slightly.
- Authorized scope and exclusions: landing presentation only; no generation, model, recovery or native lifecycle changes.
- Files owned / potentially shared: `genie3d-app/src/components/DropZone.tsx`; append-only shared changelog/update notes and context metadata as needed.
- Starting baseline: branch `codex/independent-recovery-20261017`; existing recovery/documentation changes and removed optional model manifest belong to other work. DropZone starts clean.

## Checkpoints

- Follow-up authorized: remove all three emoji tips below the omnibox. Scope is removal only; future tip card deferred. Next remove the presentation block and build/check.
- Read mandatory rules, shared handoff/latest updates, state, index, workflow and relevant component. No narrower AGENTS.md found. Overview/frontend packet commands fail existing character ceilings (79150/107744 characters); used targeted source/docs instead.
- Decision: increase title from 42px to 48px; replace idle placeholder with concise existing subtitle guidance without the instant-generation claim; preserve focus/typewriter and generating placeholders.

## Validation

- Follow-up PASS: `npm run build` after emoji-tip removal; same dependency/chunk warnings. Context refresh/check PASS259. No card added; native visual acceptance not run.
- PASS: `npm run build` in genie3d-app (TypeScript + Vite; existing manifold browser-externalization/chunk-size warnings).
- PASS: bounded component diff review and `git diff --check` (line-ending warnings only).
- Initial context check reported only the edited DropZone fingerprint. Reviewed relevant maintained documentation, added changelog entry, ran `python scripts/agent_context.py refresh`, then `python scripts/agent_context.py check`: PASS259 fingerprints/index/links/budget.
- Native visual acceptance not run; do not restart the user's running app.

## Recovery / next action

- Implementation and documentation complete; ready for logical Git Guardian commit alongside only owned paths. No Git mutation performed; shared recovery work remains separate.
- Native visual acceptance remains optional next action in the running development app; no desktop restart or native rebuild performed.
