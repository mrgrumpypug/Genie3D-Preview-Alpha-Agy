---
name: genie-task
description: Resume, perform, or hand off development work in the Genie 3D workspace with durable task checkpoints and selective context retrieval. Use for Genie 3D code or documentation tasks, not unrelated projects.
---

# Genie task workflow

For memory/resource work and new application scaffolding, apply [the user's RAM policy](../../agent/RAM_POLICY.md): no arbitrary host-RAM admission/wait/abort/quality floors; reservations require a named known workload, justified amount, reason and lifetime. It supersedes older reserve-preservation notes.

Read [AGENTS.md](../../../AGENTS.md), [current state](../../agent/STATE.md), and the selected topic from [the index](../../agent/INDEX.md). For resumption read the existing task record before editing. Do not load all historical files.

Create a uniquely named file in `docs/agent/tasks/` using [the template](../../agent/tasks/TEMPLATE.md), or claim the existing task after verifying its owner is inactive. Record the user's goal, acceptance checks, scope, current evidence, and the next action. Add a pointer in current state when appropriate. Keep one writer per task and coordinate overlapping source changes.

Inspect source before trusting a handoff. Save a checkpoint before long operations and after each meaningful result; include changed paths and commands/results. Plans and uncertain observations must remain labeled. Keep secrets, private images, and raw logs out of notes.

Use `python scripts/agent_context.py packet --topic TOPIC --task TASK_ID` from root for portable handoff text. Review the packet before external use. If context is missing, retrieve the specific source needed rather than expand the entire archive.

At completion, update relevant maintained docs and changelog. If source fingerprints changed, review the corresponding documentation before running `python scripts/agent_context.py refresh`. Run `python scripts/agent_context.py check`; record its outcome and any app tests separately. Leave the task complete or explicitly blocked with the next action. Never imply documentation checks prove the app works.
