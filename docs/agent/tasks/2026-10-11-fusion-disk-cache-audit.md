# Fusion disk cache and pause/resume audit

- Owner: Codex /root; status: audit complete; runtime causality unresolved.
- Objective: prove or disprove retained-per-angle memory hypothesis from available evidence; audit bounded RAM and durable disk checkpoints for 20 and future larger photo sets before stitching. CADFit deferred.
- Scope: read active engine, evidence, worker cleanup, API/UI recovery and stitching paths; produce source-linked findings and acceptance criteria. No production pipeline redesign or heavy model run in this audit.
- Baseline: clean working tree on recovery/test-tree-candidate-3, after 38dfc47. Mandatory/workflow rules already read this session; root sole writer.
- Evidence: previous task has aggregate RAM decline and post-run renderer measurements, not a per-process time series proving causality. Distinguish source proof, observations, and hypotheses.
- Files: this task, audit report, state/changelog; focused existing checks as needed.
- Result: [audit report](../FUSION_DISK_CACHE_AUDIT.md). Generation already serializes meshes to disk; alignment and active cell assembly retain accumulated geometry. Compressed evidence is fully loaded; DA3 takes the whole image set; partial cache reuse is not durable pause/resume. Renderer causality remains unproven. Twenty photos currently permit at most four generated candidates.
- Decision: no production edits or heavy probes during this audit. Preserve current limits/reserve; establish process attribution and durable checkpoint/ownership requirements before expanding scale. CADFit deferred; geometric perfection is not an acceptance guarantee.
- Verification: five integration and two memory-attribution tests pass; `python scripts/agent_context.py check` passes 226 fingerprints, generated index, links and entry budget. These are model-free checks, not 20-photo or crash-resume runtime proof.
- Next: controlled synthetic UI-progress versus static-preview memory comparison, then per-process candidate sequence measurement. Implement the report's checkpoint, release, alignment and bounded stitching contracts after attribution; validate restart/fault recovery before increasing bounds.
