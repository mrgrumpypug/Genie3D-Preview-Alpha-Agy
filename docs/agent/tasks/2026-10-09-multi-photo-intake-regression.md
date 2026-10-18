# Multi-photo intake regression

- Status: implemented and release build verified; live user-project confirmation pending
- Owner: Codex /root
- Goal: preserve omnibox photos when entering multi-photo review; reproduce the zero-photo failure and test the actual handoff.
- Scope: image intake validation, restored source MIME metadata and focused frontend checks/build. Preserve previous memory fixes and all other existing edits.
- Baseline: recovery/test-tree-candidate-3, extensive pre-existing changes; mandatory rules and git status reread. Using existing genie-task workflow.

## Evidence

- Screenshot shows review mounted with zero files. Removed viewport editing tables have no references in photo intake. Investigating strict image MIME filtering against restored File metadata rather than assuming causality.
- MultiImageInput silently filters initial files; project/media restoration uses any nonempty response Content-Type even if it is application/octet-stream.

## Validation / next action

- Confirmed project_transfer.read_asset served every non-PNG/non-GLB asset as application/octet-stream; project restoration preserved this MIME and review rejected it. No dependency on removed viewport editing tables.
- Fixed project_transfer.py response map (case-insensitive PNG/JPEG/WebP/GLB), multiImageFiles.ts missing/generic MIME normalization, and MultiImageInput.tsx shared initial validation with visible errors. No image bytes changed.
- New regression exercises actual App handleMultipleImages and MultiImageInput initial intake with two generic-binary JPEG Files, checking file count, MIME, timestamps and bytes; unsupported text remains rejected. First run exposed a test harness binding-name mismatch, corrected; all 11 multiview-submission tests now pass.
- Four project-transfer tests pass, including MIME headers. Frontend production build passes with existing bundle/manifold warnings. Desktop release build pending. Running app is target/debug/app.exe and remains open.
- Exact user's live project was not reopened automatically; native visual confirmation is not claimed. Next action: finish release build, refresh/check docs, then user can use Back/continue in live dev UI or reopen release.
- Release desktop build passed in 44.24 seconds. Context refresh/check (223 fingerprints) and scoped diff whitespace check passed. Current session was not stopped or altered.
