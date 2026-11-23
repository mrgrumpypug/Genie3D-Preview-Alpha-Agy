# 2026-11-09-surface-v3-audit-design — Geometry Autocorrect audit and proposal

- Status: complete (audit/design only)
- Updated: 2026-11-09, Europe/Prague
- Owner: Codex /root (single writer)
- Goal: turn the supplied Surface v3 architecture brief into a source-grounded reuse matrix, integration design, detector proposal, bounded correction proof and migration/regression plan. Distinguish verified implementation, historical reports and recommendations.
- Acceptance: concrete file/symbol evidence; immutable source and v1/v2 preserved; explicit uncertainties, interfaces, rejection behavior and test requirements; documentation context check recorded.
- Authorized scope: read relevant surface source/tests/evidence; new design and this task; narrow coordination/index/changelog additions. No application implementation, model runs, launches, dependency installation or user-asset changes.
- Owned files: this task and docs/agent/SURFACE_V3_AUTOCORRECT_PROPOSAL.md (new). Shared append-only coordination: AGENT_UPDATES.md, CHANGELOG.md; narrowly add proposal pointers if appropriate.
- Starting baseline: main with extensive unrelated tracked modifications and untracked surface implementation/docs already present. Initial git status and branch inspected. Do not stage unrelated work or replace shared documents.

## Checkpoints

- Read MANDATORY.md, shared handoff and latest update entries, current state/index, genie-task workflow, Surface finish and surface-rebuild README. Supplied brief is a proposed architecture, not implementation evidence.
- Required `python scripts/agent_context.py packet --topic overview` attempted: FAIL, packet 125921 characters exceeds 24000 limit. Used selective local reads instead; no broad refresh or private packet export.
- Existing documentation reports dense panda detail loss/intersections and car topology rejection. Verify implementation/report artifacts before drawing conclusions. No v3 capability implemented.
- Completed [implementation proposal](../SURFACE_V3_AUTOCORRECT_PROPOSAL.md): verified dependency map and reuse matrix, GIG source/support/uncertainty schema, service/persistence/API boundaries, detector priorities/failure modes, selective attached-boss proof and staged regression plan. Recommendations and saved evidence explicitly labeled.
- Added narrow links in STATE.md, INDEX.md and SURFACE_VECTOR_REBUILD_PLAN.md and a design-only changelog entry. No application source, dependencies, models, original assets or runtime modified. Required shared records appended separately.

## Validation

- PASS: `.\venv\Scripts\python.exe -m unittest tests.test_surface_subdivision tests.test_surface_v2_geometry tests.test_surface_document tests.test_surface_finish tests.test_surface_routes tests.test_surface_relief_diagnostic` — 53 tests, 30.681 s, exit 0. Existing Starlette/httpx deprecation warning observed. Tests include bounded native geometry work; no generation models or app launch.
- Verified current source boundaries and inspected saved dimensions-c/validity-d, dense panda relief/intersection and final car topology report JSON. Historical reports remain distinguished from fresh tests. Earlier dimension failure is superseded by the later two-case passing dimensions-c report.
- PASS: proposal local-link/whitespace check — 36 existing local targets, no missing links or trailing whitespace; task file also clean.
- FAIL (existing shared baseline): `python scripts/agent_context.py check` exits 1, 218 source fingerprint differences and stale generated source index. This task changes no source; no broad refresh performed. Entry-point/link issues were not reported by that command.
- Unrun: app/browser/model/native launches, fresh whole-object experiments, implementation of proposed v3 behavior.

## Recovery / next action

Audit complete. First implementation action: freeze attached-boss source and baseline artifacts plus regional evaluation profile, then extract pure recognition adapters with legacy parity tests. Graph-only persistence and source overlays precede geometric correction. No task-owned process running. A future implementation should claim its own task and re-read live source/shared updates.

## Handoff / completion

Proposal and acceptance/test requirements delivered. No v3 code or production promotion. Both real-object acceptance problems remain open. A Guardian private-index checkpoint of the two owned documents follows; shared main/index and unrelated work remain intact.

- Guardian owned-document checkpoint: `71d33c9e388e3dabd7ffaa19ff3bd87611aa1dc5` at `refs/autosave/surface-v3-audit-20261109`; only the two new documents differ from its parent. Shared HEAD and index hashes verified unchanged. Final diagram clarification distinguishes direct generation finishing from editor routes; final document receipt checkpoint follows.
- Final checkpoint is `7dfe2f8b0c1a5a74bba0c3c7a0c5d11be5856977` at the same ref, capturing the clarified proposal/task. Guardian ref update and unchanged shared HEAD/index verified; owned-document milestone `git diff --check` exits 0. This final receipt line is a working-tree handoff note added after that snapshot.
