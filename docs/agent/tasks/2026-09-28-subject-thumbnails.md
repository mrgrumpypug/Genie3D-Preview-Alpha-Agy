# Full-color subject thumbnails
- Status: complete
- Owner: /root
- Scope: project library thumbnail endpoint and folder-grid image rendering. Preserve all existing project files.
- Goal: show the saved subject in original colors with mask transparency, fitted fully inside the folder.
- Decisions: use saved active concept and mask; fall back to stored image/mesh preview for older projects without a mask. No AI inference or model loading. Bound decode size and thumbnail cache.
- Validation: pending synthetic image/mask tests and frontend build.
- Next: implement and verify; milestone ready for Git Guardian checkpoint after checks.

## Validation checkpoint
- Five backend library tests PASS, including original-color/alpha/crop assertions, old-image fallback and missing-preview response. Synthetic projects only.
- Edited project_library.py, ProjectHubContent.tsx and WorkspaceShell.css; no user file modification.
- Final frontend build and context checks pending below. Native icon-grid visual acceptance not run.

## Completion
- Frontend build PASS (existing dependency/chunk warnings only). Context check PASS, 179 fingerprints.
- Restart backend/development app to serve the new thumbnail endpoint. Older projects without saved masks show their stored image; no new segmentation is run.
- Logical checkpoint ready; no Git mutations or user-project writes performed.
