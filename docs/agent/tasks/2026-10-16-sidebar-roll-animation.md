# 2026-10-16-sidebar-roll-animation — Quick folder expansion/collapse

- Status: complete
- Updated: 2026-10-16
- Owner: Codex
- Goal: Subtle 180ms ease-in-out roll down/up on all sidebar folder disclosures, retaining simultaneous accordion switching.
- Scope: ProjectHubContent.tsx shared disclosure wrapper, WorkspaceShell.css chevron/reduced-motion styling; changelog and handoff records.
- Baseline: recovery/test-tree-candidate-3 with shared uncommitted changes preserved. Latest updates and relevant source read; prior accordion complete.
- Decision: Animate actual content height with existing Framer Motion dependency, keep exiting content mounted so collapse can animate, make collapsed content inert/aria-hidden. Preserve capped internal scrolling and respect reduced motion.

## Validation

- PASS: `npm run build` (TypeScript/Vite; existing externalization and chunk-size warnings).
- React best-practices skill reviewed: shared component at module scope, unconditional reduced-motion hook, collapsed content inert and aria-hidden, no new dependency or data fetching. Existing cap and scrollbar styles remain on inner content.
- PASS: context refresh/check (256 fingerprints, index, links and entry budget). No new tests for bounded presentation change; native visual acceptance unrun.

## Recovery / next action

- Implementation/build/context checks complete. No desktop launch/restart or owned processes. Logical commit suggested after shared-source review.
