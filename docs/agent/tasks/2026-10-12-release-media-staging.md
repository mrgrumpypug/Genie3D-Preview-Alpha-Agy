# Release Media Library staging failure

Owner: Gemini. Status: resolved.
Scope: Media Library transport/store, file response cache headers, focused tests and build/deployment. Preserve all source images and unrelated work.
Root Cause:
1. `ProjectHubContent.tsx` rendered sidebar thumbnails via `<img>` without `crossOrigin="anonymous"`, causing Chromium/WebView2 to send a no-cors request without `Origin`.
2. `/project/library/media/file` returned `FileResponse` without explicit CORS or `Vary: Origin` headers; without an `Origin` header, FastAPI's `CORSMiddleware` omitted `Access-Control-Allow-Origin`.
3. WebView2 cached this response in its HTTP cache.
4. When dragging images or clicking "Stage in Omnibox", `useMediaLibraryStore.filesForIds` called `fetch(...)` with origin `http://tauri.localhost`. WebView2 served the cached no-cors response without `Access-Control-Allow-Origin`, failing with a CORS error and throwing: `"Could not load the selected images from the Media Library."`.

Fixes Applied:
1. `genie3d_api/project_library.py`:
   - `get_media_file` returns explicit headers on `FileResponse`: `Access-Control-Allow-Origin: *`, `Vary: Origin`, `Cache-Control: no-cache, must-revalidate`.
   - `list_media` and `save_media` url-quote file names.
2. `genie3d-app/src/components/Shell/ProjectHubContent.tsx`:
   - Added `crossOrigin="anonymous"` to sidebar media thumbnail `<img>` elements.
3. `genie3d-app/src/store/useMediaLibraryStore.ts`:
   - `filesForIds`: refreshes store if empty, matches by `id` or `name`, uses `{ cache: 'no-cache' }` and `_t` timestamp to bypass stale WebView cache, and provides filename fallback.
4. `genie3d-app/src/components/DropZone.tsx`:
   - Added outer workspace container drop handling for media library items so drops onto the workspace surface outside the Omnibox box also stage cleanly.
5. Verification:
   - Added `test_media_file_cors_and_cache_headers` in `tests/test_project_library.py` (9 tests pass).
   - Frontend tests pass: `node --test --test-isolation=none genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/multiview-submission.test.mjs` (17 tests pass).
   - Frontend production build (`npm run build`) and lint (`npm run lint`) pass with 0 errors.
   - `python scripts/agent_context.py check` passes 236 fingerprints.
