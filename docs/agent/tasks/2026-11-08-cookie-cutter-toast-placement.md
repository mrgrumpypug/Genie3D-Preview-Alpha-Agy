# 2026-11-08-cookie-cutter-toast-placement — Hide scrollbar and keep tutorial inside toast

- Status: complete
- Updated: 2026-11-08 Europe/Prague
- Owner: Codex /root
- Goal and acceptance checks: hide toolbar scrollbar; instructional text appears only in a populated viewport Tip toast, never alongside action buttons. Keep status as separate card, dynamic drawing/preview guidance and working narrow-screen scrolling.
- Authorized scope and exclusions: cutter workspace/editor message placement/CSS, existing browser diagnostic, maintained docs. No geometry/history/model changes or app restart.
- Files owned / potentially shared: cookie-cutter/CookieCutterWorkspace.tsx, OutlineEditor.tsx, DetailEditor.tsx, cookieCutter.css; scripts/diagnostics/cookie_cutter_verify.mjs; this task and shared contract/changelog/updates.
- Starting baseline: main; latest shared notes record completed toast layout. User screenshot shows toolbar tutorial and empty Tip, while current source uses distinct action/hint portal targets. Do not claim a proven runtime root cause; remove hint-target routing to make placement unambiguous.

## Checkpoints

- Render each editor's tutorial card as ordinary viewport JSX, beside the canvas; only action buttons retain their toolbar portal. Shared viewport grid layers canvas across the full area and stacks separate Tip/Status cards without resizing the viewport. Preview owns its own Tip card. Hide scrollbar using standard and WebKit rules, retain overflow scrolling.

## Validation

- PASS frontend `npm run build` (TypeScript/Vite), existing manifold browser-externalization/large-chunk warnings. Scoped lint on three changed TSX components clean. React review: tutorial content uses ordinary editor JSX, no hint-target synchronization/state; only action buttons retain toolbar portal.
- PASS `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/cutter-toast-placement-20261108-a`: eight actual React/WASM/Three browser groups. Explicit no instruction text in toolbar, populated Tip, two pointer-transparent cards, standard/WebKit hidden-scrollbar CSS, aligned controls, dynamic drawing hint and existing editing/history/export/shortcut/mobile/project isolation. Zero page errors; AI/native adapters simulated.
- Curves-only browser-a PASS; browser-b rerun adds actual horizontal scrolling assertion with hidden scrollbar at320px, PASS alongside curved insertion/sharp nodes/history/draft/STL/SVG checks. Command: `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/cutter-toast-placement-curves-20261108-b --curves-only`.
- Visually inspected full-run detail-toolbar.png and narrow-toolbar.png: tutorial lives in Tip, no inline instructions/visible scrollbar, status separately below, canvas retains full stage area. Native live acceptance/rebuild/restart not run.
- Context audit FAIL1 broad existing source fingerprint/index drift including intentional edits; no broad refresh. No new unit tests for presentation changes; existing browser behavior checks used.

## Recovery / next action

Complete; no owned browser/server/build/model process remains. Guardian private-index checkpoint follows without changing HEAD/shared index. Existing user app retained; no app/API restart.

## Handoff / completion

Toolbar scrollbar is hidden while overflow scrolling works. Actual outline/detail/preview tutorial text renders directly in its Tip toast and cannot be routed into toolbar or leave a separate empty target. Live Status remains independent; full-size canvas spans the viewport grid underneath both cards. Geometry/history/curves/intake/save behavior unchanged. Contract/changelog/shared notes updated.

- Guardian checkpoint0693a69caf5bcd569f8c54b5cab337714b5bcb04 at refs/autosave/cutter-toast-placement-20261108; HEAD/shared index unchanged.
