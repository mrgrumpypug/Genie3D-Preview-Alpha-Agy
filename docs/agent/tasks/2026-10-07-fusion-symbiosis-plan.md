# 2026-10-07-fusion-symbiosis-plan — Preserve the agreed build-first architecture

- Status: complete (documentation only; implementation awaits Start)
- Updated: 2026-10-07
- Owner: Codex /root
- Goal: save the user's corrected Fusion architecture in discoverable maintained documentation and schedule the requested one-time 01:30 October 8 Prague reminder.
- Scope: sprint proposal, pointers in current state/index/maintained Fusion plan, changelog. No engine changes, model runs or broad test suites.
- Files: this task; `docs/agent/FUSION_SYMBIOSIS_SPRINT.md`; `docs/agent/STATE.md`; `docs/agent/INDEX.md`; `docs/agent/GENIE_FUSION_PLAN.md`; `CHANGELOG.md`.
- Starting baseline: branch `recovery/test-tree-candidate-3`; pre-existing modified/untracked application and documentation work preserved by Git Guardian snapshot `068059953cfab5ceb08d1812f5b23cb8fc415e88`, ref `refs/autosave/fusion-symbiosis-plan-before`. No unrelated cleanup.

## Decisions

- Hunyuan 2mv is excluded following the user's prior experiments. Use complementary Hunyuan 2.1 single-image candidates, photographic/DA3 alignment and regional geometry selection/stitching.
- User requests a working experimental build by end of this week, with restrained agent testing and user-led visual acceptance. Earlier exhaustive benchmark-first sequencing is superseded for this sprint; do not claim deferred checks passed.
- Planning now; user presses Start at the reminder. No automatic implementation launch.

## Checkpoints

- Read mandatory rules, state, index, workflow skill and existing plan. Overview packet failed its 24,000-character ceiling (51,516 characters); read relevant maintained files directly instead.
- One-time thread reminder created: `start-genie-fusion-sprint`, 01:30 local Prague time October 8, 2026. Reminder only.

## Validation

- `python scripts/agent_context.py check`: PASS, 208 source fingerprints, generated index, local document links and entry budget. Application tests intentionally not run for this documentation change.

## Recovery / next action

Sprint document and discovery pointers are saved; final Guardian checkpoint requested at `refs/autosave/fusion-symbiosis-plan`. On Start, inspect current engine and candidate artifacts before implementing the smallest complete regional-fusion path. Read [the agreed contract](../FUSION_SYMBIOSIS_SPRINT.md) first.
