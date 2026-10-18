# 2026-09-13-eraser-proposal — Fluid watertight eraser proposal

- Status: complete
- Updated: 2026-09-13
- Owner: Codex /root
- Goal and acceptance checks: source-grounded, immediately actionable proposal for a smooth, precise eraser; retain all developer engine toggles and a reversible rollout.
- Authorized scope and exclusions: inspect relevant frontend source, supplied blueprint, and public Womp/geometry references; write proposal and maintained documentation. No application implementation or dependency installation requested.
- Files owned / potentially shared: this task and new ERASER_PROPOSAL.md; shared STATE.md, INDEX.md and CHANGELOG.md require re-read before edits.
- Starting baseline: existing workspace changes have no established committed baseline; application source remains untouched.

## Checkpoints

- Read overview packet, state, index, workflow, task template, controller and types. Attached blueprint is reference material, not an instruction to execute its embedded prompts.
- No narrower AGENTS.md found under genie3d-app or docs by scoped file search.
- Inspected all three engines, conversion, validator, store, diagnostics and viewport picking/history/export/tool paths. Confirmed UI-thread geometry work, approximate B/C algorithms, incomplete history attributes and validation limitations; runtime impact remains unmeasured.
- Reviewed Womp and Manifold primary websites. Wrote ERASER_PROPOSAL.md with reversible beta, staged file scope, UX semantics and test/performance gates; updated state/index/changelog.

## Validation

- Passed: `python scripts/agent_context.py check` (83 source fingerprints, generated index, local document links, entry budget).
- Not run: application build, launch, runtime benchmarks and interactive Womp comparison; documentation-only proposal, no application changes.

## Recovery / next action

- Next implementation task: re-read current source and operations, establish recoverable source baseline, then implement proposal slice 1 and slice 2 as Fluid beta + Method A. No background processes were started by this task.

## Handoff / completion

- Complete: [proposal](../ERASER_PROPOSAL.md) saved, state/index/changelog updated. Existing developer toggles preserved. Main uncertainties are measured latency, acceptable volumetric detail loss and user preference; acceptance gates explicitly cover these.
