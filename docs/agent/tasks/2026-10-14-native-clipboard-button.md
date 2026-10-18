# Native clipboard and photo button

- Status: active
- Owner: Codex /root
- Goal: remove desktop browser clipboard permission prompt, center every photo action label, explain candidates from current source.
- Scope: DropZone mouse paste, native clipboard command/dependencies, MultiImageInput action alignment; no model/pipeline changes or restart.
- Baseline: recovery/test-tree-candidate-3; extensive existing edits preserved. Latest shared notes read; alpha work is isolated elsewhere, Companion work excluded.
- Files owned: DropZone.tsx bounded paste branch, MultiImageInput.tsx button style, new native_clipboard.rs, lib.rs registration, Cargo manifests, focused tests and this record.
- Evidence: browser read/readText in pasteFromMouse triggers prompt; btn inline-flex lacks horizontal justification. fusion_engine caps generated priors at four and default preserves selected registered source.
- Next: implement OS clipboard read with image/text support, build and focused tests, record native acceptance separately.
- Context overview packet failed its 24000-character limit (73086); required files read directly and narrowly.

## Completion
- Status: complete (implementation/build); native interactive acceptance unrun.
- npm run build PASS; node --test --test-isolation=none tests/multiview-submission.test.mjs PASS13, including native image bytes, text selection and error/no-browser-fallback checks.
- cargo test native_clipboard --lib PASS1 RGBA/alpha PNG roundtrip; cargo build --release PASS75s. Executable rebuilt at genie3d-app/src-tauri/target/release/app.exe. No restart/process termination performed.
- Targeted oxlint completed with existing warnings, no errors. Bounded diff whitespace check PASS. Context refresh/check PASS251 fingerprints/links/budget.
- React review applied: event-only explicit clipboard access, state updater and captured selection, existing semantic button/disabled states retained, centered all labels.
- Source Q&A saved at docs/agent/CANDIDATES_QA.md. Four cap/normal preserved source unchanged; screenshot is eight DA3 photos/four priors. No run-specific defect attribution or GPU acceptance claimed.
- Next: user can reopen rebuilt desktop normally; verify right-click Paste with text/image and photo button visually. Guardian checkpoint requested for coherent milestone; unrelated existing changes left intact.
