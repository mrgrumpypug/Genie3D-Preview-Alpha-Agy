# 2026-10-16-sidebar-accordion — One expanded sidebar folder

- Status: complete
- Updated: 2026-10-16
- Owner: Codex
- Goal and acceptance: Opening any expandable left-sidebar folder closes the previously open folder; clicking the open folder closes it. Preserve media/trash actions and Projects content.
- Scope/files: ProjectHubContent.tsx section state and handlers; architecture sentence; changelog, shared update log, this task, source fingerprints.
- Baseline: recovery/test-tree-candidate-3, extensive pre-existing shared edits preserved. Latest shared updates read; no overlapping active source claim found. No narrower AGENTS.md.
- Evidence: Media Library and Recently deleted use independent booleans. Projects is a permanent heading rather than a disclosure. Shared ProjectHubContent serves sidebar and hover preview.
- Decision: One nullable expanded-section state enforces mutual exclusion in a single React update, using the same toggle handler for every current folder. Preserve collapse-all action.

## Validation

- PASS: `npm run build` (TypeScript and Vite; existing externalization/chunk-size warnings).
- PASS: `python scripts/agent_context.py refresh` and `python scripts/agent_context.py check` (256 fingerprints, index, links, entry budget).
- Source review confirms both disclosure handlers use the shared toggle and New Project clears the single state. No added test for the bounded state/UI change; native click-through unrun.

## Recovery / next action

- Implemented; architecture and changelog updated. Ready for user interaction review. No launch/restart or running owned processes. Logical commit suggested after shared source review; no Git mutations performed.
