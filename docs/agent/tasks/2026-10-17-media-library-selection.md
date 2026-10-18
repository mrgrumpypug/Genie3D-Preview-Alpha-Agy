# Media library originals and desktop selection

- Status: complete
- Owner: Codex media UI
- Updated: 2026-10-17
- Goal: remove brush/drag collision; corner selection toggles, empty-space marquee, expanded library dialog, originals-only metadata deduplication with reusable project references; compact title separator without dirty dot.
- Scope: ProjectHubContent, WorkspaceShell.css, media interaction helpers/store, title display, project_library media endpoints and focused tests. No generation, installer, dirty-state semantics, native restart or user-file cleanup.
- Baseline: codex/independent-recovery-20261017; existing release task/update/acquisition edits preserved. Release task owns generation/save/package paths; this task owns media/title presentation only.
- Acceptance: focused metadata/import/selection regression checks, frontend build, diff and context checks. Native interactive verification reported separately.

## Checkpoints

- Read mandatory/shared notes/state/index and genie-task workflow. Overview packet exceeded its configured size; retrieved focused source instead. Current brush handlers mutate on mouse-down/hover. Media upload overwrites same-name photos; archive multi extraction includes masked derivatives. Implement metadata roles and content identities without deleting legacy files.

## Next action

Native release rebuild/restart remains for the release owner; the active app/backend were not restarted. Development browser used the existing backend, so live originals-only migration was not claimed there. New metadata behavior exercised through isolated API tests. No model jobs started.

## Validation / outcome

- Final frontend production build PASS; existing manifold/chunk warnings only.
- `venv/Scripts/python.exe -m unittest tests.test_project_library`: PASS11, including metadata roles/shared references, legacy duplicate suppression, reconstruction preview exclusion, filename collision preservation and pixel identity across embedded metadata changes.
- `node --test genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/project-library.test.mjs`: PASS11.
- Browser1421: two corner checkmarks selected; expanded grid preserves selection; blank-space rectangle selected four intersecting photos; toggle deselected one; Escape closed dialog preserving three selections. Focused React checklist reviewed (event cleanup, pointer capture cleanup, dialog focus/keyboard, shared state and stable photo IDs).
- Diff whitespace check PASS. Source fingerprints refreshed only for seven owned reviewed files; global context check still reports concurrent two-mode-release source drift, not media drift. No link/index/budget failures.
- Legacy files are retained, while visible entries deduplicate by identity; future duplicate imports do not write copies. Source/derivative classification uses project metadata; unreferenced legacy images without provenance remain available rather than being guessed/deleted.
- Documentation/changelog/shared notes updated. Own frontend preview process will be stopped after verification. Logical Git Guardian checkpoint next; concurrent PWA/release paths remain outside this task.
- Checkpoint: Git Guardian commit37ef5de contains seven owned source/test paths and this task. Shared documentation/fingerprint changes remain in the working tree alongside concurrent release/PWA documentation; no unrelated files were staged. Temporary browser closed and owned Vite1421 session stopped.
