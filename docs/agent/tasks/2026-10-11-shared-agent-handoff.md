# Shared agent handoff

- Owner: Codex /root; status: handoff published.
- Objective: user-requested discoverable, current handoff for Vibe Code CLI, Gemini and Codex, with shared priorities, evidence, remaining work and mandatory agent change notes.
- Scope: root handoff/update log and discovery pointers; checkpoint interrupted simulation accurately. No production changes.
- Priority: RAM and explicit disk-backed stage handoff, then usable car Fusion, then evidence-constrained CADFit geometry regularization. Target demonstration by evening October 11, 2026, Europe/Prague; deadline is a target, not a verified result.
- Published: `AGENT_HANDOFF.md`, `AGENT_UPDATES.md`, `GEMINI.md`, link in `AGENTS.md`, current-state/changelog pointers; accurately checkpointed unfinished simulation and its diagnostic script.
- Contract: every agent reads current shared notes, claims files in its own task, appends named change/verification/next-action comments after coherent changes, and preserves other agents' work. No assertion of automatic synchronization or already achieved car quality.
- Next: other agents explicitly read the root handoff; complete memory attribution and simulation before the real car acceptance run. Documentation/link checks and diagnostic syntax check are recorded below.
- Verification: `python -m py_compile scripts/diagnostics/fusion_pipeline_simulate.py` passes; `python scripts/agent_context.py check` passes 228 source fingerprints, index, links and entry budget; `git diff --check` passes. No production/runtime success inferred from these checks.
