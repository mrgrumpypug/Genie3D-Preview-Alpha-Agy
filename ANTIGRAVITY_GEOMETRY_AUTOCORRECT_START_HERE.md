# Antigravity: start Geometry Autocorrect here

Prepared for Filip on 13 November 2026, Europe/Prague. This is the entry point for a new swarm with no chat history.

**Objective: recognize geometric intent, correct selectively, preserve everything else.** Continue the existing Genie3D Surface v3 work. The next engineering milestone is **Stage5k: independent real-object quality qualification**, followed by Stage5l client/editor work and Stage6 product integration.

The full handoff is in [docs/antigravity/geometry-autocorrect/README.md](docs/antigravity/geometry-autocorrect/README.md). It includes architecture, implementation pointers, the entire stage progression, successes and failures, exact evidence, a detailed execution plan, proposed ideas and a ready-to-use swarm assignment.

## Read before changing files

1. [AGENTS.md](AGENTS.md), [MANDATORY.md](MANDATORY.md) and the [RAM policy](docs/agent/RAM_POLICY.md).
2. The [handoff reading map](docs/antigravity/geometry-autocorrect/README.md).
3. [Product intent and nonnegotiable constraints](docs/antigravity/geometry-autocorrect/01_PRODUCT_INTENT.md).
4. [Current architecture](docs/antigravity/geometry-autocorrect/02_ARCHITECTURE_AND_SOURCE_MAP.md), then the [Stage5k plan](docs/antigravity/geometry-autocorrect/05_STAGE5K_REAL_OBJECT_QUALITY_PLAN.md).
5. [Swarm coordination and acceptance](docs/antigravity/geometry-autocorrect/07_SWARM_EXECUTION.md), then use the [next-session prompt](docs/antigravity/geometry-autocorrect/09_ANTIGRAVITY_ASSIGNMENT.md).

## Current position

- Stage5j is implemented and measured: 12/12 retained edited proposals pass structural/protection/export checks; six fresh edits and two fresh identity controls qualify.
- Recorded regression evidence is 251 passing tests across a 247-test run and a separate four-test run. This handoff does not rerun them.
- Real panda/car quality, unrestricted editing, a complete hybrid client/editor and product approval remain open. All eight retained real-asset deliveries are still exact originals.
- Shared main is broadly dirty. Stage5j source is preserved on a private checkpoint ref. Many important files appear untracked relative to the shared index. **Do not clean, reset, restore or reconstruct this checkout.**
- No arbitrary host-RAM cutoff or reserve is allowed. Old instructions to preserve 2 GiB or 768 MiB reserves are superseded. GPU VRAM constraints and actual allocation-failure handling are separate.

Start by verifying the evidence and freezing the real-object evaluation protocol. Do not start by rewriting the solver, enabling a global smoothing pass or connecting an unqualified result to the app.

[Latest measured report](docs/agent/SURFACE_V3_STAGE5J.md) · [Detailed evidence/runbook](docs/antigravity/geometry-autocorrect/04_EVIDENCE_AND_REPRODUCTION.md) · [Handoff task](docs/agent/tasks/2026-11-13-geometry-autocorrect-antigravity-handoff.md)
