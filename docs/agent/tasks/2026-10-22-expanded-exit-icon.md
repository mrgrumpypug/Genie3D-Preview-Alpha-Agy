# Expanded view exit icon

- Status: complete
- Updated: 2026-10-22
- Owner: Codex
- Goal: shared expand toggle shows inward arrows when expanded,outward arrows when collapsed.
- Scope: existing ExpandViewIcon and shared LibraryViewControls; maintained docs. No behavioral changes or new dependencies.
- Baseline: main,shared pre-existing docs retained. No overlapping source changes recorded.
- Decision: optional expanded prop on shared icon(default false),matching existing stroke and14px toolbar size. Existing Close expanded labels/callback unchanged.
- Validation: existing library controls checks,build,context/diff. No new tests for reversible icon-only change; native visual acceptance user-owned.
- Next: implement,verify and checkpoint.

- PASS6 existing library-control checks,production build(existing warnings),context270 and diff check. Reviewed React prop default/state wiring,matching SVG style and existing accessibility label. No owned process; next user native visual acceptance. Shared docs preserved outside scoped checkpoint.
