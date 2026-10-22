# Context index

The maintained starting point is [AGENTS.md](../../AGENTS.md) plus [STATE.md](STATE.md). Evidence was inspected on 2026-09-12; source changes require review, not blind trust in this date.

| Need | Read | Source entry points |
| --- | --- | --- |
| Preview Alpha repository, weights, storage and installer status | [PREVIEW_ALPHA.md](PREVIEW_ALPHA.md), [installer report](INSTALLER_STATUS_2026-10-18.md) | Private source mirror, local independence, downloads and deletion gates |
| System boundaries | [ARCHITECTURE.md](ARCHITECTURE.md) | `genie3d-app/src/App.tsx`, `genie3d_api/server.py` |
| Genie Fusion reconstruction | [GENIE_FUSION_PLAN.md](GENIE_FUSION_PLAN.md) | Current engine, benchmark evidence, experimental stages and release gates |
| Batch Processing / group projects | [BATCH_PROCESSING.md](BATCH_PROCESSING.md) | Independent image/prompt items, durable folder queue, shared hardware admission and paged workspace |
| Fusion next sprint / architectural commitment | [FUSION_SYMBIOSIS_SPRINT.md](FUSION_SYMBIOSIS_SPRINT.md) | Latest user direction: 2.1 candidates, regional fusion, high resolution, no 2mv, build-first delivery |
| Deferred licensing questions | [Licensing README](../licensing/README.md) | User requested engineering-first local experiments; record unresolved notices without repeating licensing detours |
| Fluid watertight eraser | [FLUID_ERASER_BETA.md](FLUID_ERASER_BETA.md), [proposal](ERASER_PROPOSAL.md) | Implemented opt-in Method A beta, usage, worker/brush/history contracts, test evidence and remaining roadmap |
| Smooth brush repair | [SMOOTH_BRUSH_PLAN.md](SMOOTH_BRUSH_PLAN.md) | Source-grounded plan for event-independent, constrained polishing; not implemented |
| Image input / optimizer proposal | [INPUT_OPTIMIZER_AUDIT.md](INPUT_OPTIMIZER_AUDIT.md) | Source-to-DINO trace, mask risks, resolution defaults, staged proposal; not implemented |
| Source preservation / frontal projection | [PROJECTION_PRESERVATION.md](PROJECTION_PRESERVATION.md) | High-detail source branch, alpha provenance, reversible stencil and future project contract; not implemented |
| Start/build/test | [OPERATIONS.md](OPERATIONS.md) | `launch.ps1`, `start_services.ps1`, `genie3d-app/package.json` |
| Risks and discrepancies | [AUDIT.md](AUDIT.md) | Source references within each finding |
| Priorities and strategy | [GOALS.md](GOALS.md) | Proposals, not authorization for unrelated changes |
| Durable decisions | [DECISIONS.md](DECISIONS.md) | Append a decision when a tradeoff changes |
| Resume or hand off | [workflow skill](../skills/genie-task/SKILL.md), [task template](tasks/TEMPLATE.md) | `tasks/<id>.md` |
| API route lookup | [generated inventory](generated/source-index.md) | AST-derived routes; inspect handlers for schemas |
| Older design reasoning | [historical handoff](../../_CODEX_HANDOFF/README.md) | Read only the relevant numbered document |
| Changes | [CHANGELOG.md](../../CHANGELOG.md) | New entries only; old history stays in handoff |

## Portable context tool

Run from the workspace root with Python 3.10+ (standard library only):

```powershell
python scripts/agent_context.py packet --topic backend
python scripts/agent_context.py packet --topic frontend --task 2026-09-12-context-foundation
python scripts/agent_context.py check
python scripts/agent_context.py refresh
```

Topics: `overview`, `backend`, `frontend`, `operations`, `providers`. Packets print curated text to stdout, with a default 24,000-character ceiling. Oversized packets fail rather than silently omit instructions. A character count is not an exact model token count. Redirect to a local temporary file when useful; avoid saving duplicate packets as maintained documentation.

`refresh` rebuilds route/file inventory and SHA-256 fingerprints of active source/configuration code, normalizing CRLF to LF for Windows clone portability. Downloaded `genie3d_api/models` code is excluded; model/vendor integrity checks separately require exact bytes. It does not import the app or record configuration values. Review affected docs **before** refreshing: a new fingerprint only acknowledges a baseline, not correctness. `check` detects drift, missing local links in maintained docs, and excessive entry-point size. It does not audit runtime behavior.

## Moving between IDEs and providers

Open the same workspace and explicitly supply `AGENTS.md` if the tool does not discover it. For an API-only or offline model, provide the selected packet with your task request, then supply narrowly requested source excerpts. The skill is stored as plain Markdown at a portable project path; this does not install it in any IDE's automatic skill registry. Configure a host's project instruction field to read `AGENTS.md` if available; avoid copies of the full rules in multiple formats.

Task notes persist independently of chat history once saved. They cannot recover unsaved buffers, guarantee disk durability during power loss, or replace source backups/version control. This workspace root had no Git repository at audit time. See [GOALS.md](GOALS.md) for the versioning prerequisite.
