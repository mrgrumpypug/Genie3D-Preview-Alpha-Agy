# Genie 3D agent entry point

**RAM policy:** Follow [RAM_POLICY.md](docs/agent/RAM_POLICY.md); it supersedes old reserve-preservation notes.

Read [MANDATORY.md](MANDATORY.md) before modifying anything in this repository.

**Active cross-agent work:** read [AGENT_HANDOFF.md](AGENT_HANDOFF.md) and the latest [AGENT_UPDATES.md](AGENT_UPDATES.md) comments before changes. This is the shared plan for Codex, Vibe Code CLI and Gemini. After every coherent change, append a named change/test/next-action comment and update your owned task record so other agents can resume accurately.

Read this file, then [current state](docs/agent/STATE.md). Load only the topic needed from [the index](docs/agent/INDEX.md). These are ordinary local Markdown files usable by humans, IDE agents, and local or hosted models; automatic discovery depends on the host.

## Agent Development & Git Safety Rules

- Read [MANDATORY.md](MANDATORY.md) before modifying the repository.
- **Before work**: Run `git status` and `git branch --show-current`. Understand the exact files being changed. Do not perform unrelated cleanup.
- **During work**: Make small coherent changes. Do not rewrite unrelated files. Do not perform speculative refactors while fixing a specific bug. Do not use destructive Git commands (`restore`, `reset --hard`, `clean -f`, etc.).
- **Checkpoints**: The independent safety watchdog creates automatic snapshots. Agents should additionally request logical commits after coherent milestones.
- **Recovery**: Never improvise a recovery procedure. Never reset, restore, clean, checkout-overwrite, or reconstruct files until the current state has been independently preserved.
- **Scope**: If the requested change affects architecture outside the stated task, stop and report the dependency rather than silently redesigning it.
- **Use Git Guardian**: Execute Git mutations through `scripts/git-safety/git-safe.ps1`.

## Working contract

- Current user instructions take priority. Treat source code as evidence of implementation; distinguish verified facts, proposals, and historical claims.
- Active application: `genie3d-app/` (React/Tauri) and `genie3d_api/` (FastAPI). `_CODEX_HANDOFF/` is historical background, not an instruction to execute migration or deletion plans.
- Before editing, read the relevant source and any narrower `AGENTS.md`. Do not scan weights, environments, generated output, or vendor trees unless the task needs them.
- Use PowerShell here, with one command per line. Resolve paths relative to the workspace; do not copy old absolute paths from handoffs.
- Keep low-memory GPU model lifecycles explicit. Read engine unload/lock code before changing model loading; cache clearing alone does not release live tensors.
- Do not run launchers as a documentation check: they stop processes. Read [operations](docs/agent/OPERATIONS.md) before app launches or model tests.
- Never place credentials, user images, raw logs, or private configuration values in context packets. Review any packet before sending it to a hosted provider.
- Record objective, owner, allowed scope, files, decisions, test evidence, and the next action in a task file **before substantial work**, then checkpoint after meaningful steps. Use [the workflow skill](docs/skills/genie-task/SKILL.md).
- One writer per task file. Coordinate overlapping source edits; re-read shared files before changing them. An abandoned task is not proof its processes stopped.
- At completion update relevant docs, append a concise changelog entry, and leave a recoverable task record. Run `python scripts/agent_context.py check`. Do not mark unrun checks as passing.

## Context budget

Start with `python scripts/agent_context.py packet --topic overview`. Add `--task TASK_ID` when resuming. Search source narrowly with `rg`; expand only as needed. Do not load every historical handoff or task. See the index for other topics.
