# Titlebar stage navigation and cutter Project panel

- Status: complete
- Updated: 2026-11-08
- Owner: Codex /root (this chat)
- Goal: standard titlebar previous/next available project stages; remove seven legacy navigation buttons; cutter uses matching Project panel. Editing Undo/Redo remains separate.
- Scope: frontend stage controller, App routing, document shortcut integration, cutter Project tree/asset views, six legacy button components, focused tests/browser diagnostics/docs. No backend schema, models, app restarts or user project mutation.
- Shared files: App.tsx, ProjectExplorer/projectExplorerTree/useProjectExplorer, documents navigation, cookie-cutter workspace, BatchReviewWorkspace, SegmentView, MultiImageInput, Viewport3D, DevTools/useDevStore. Re-read before edits; preserve extensive pre-existing dirty work on main. Latest cutter project task is complete; no conflicting active source claim found in latest updates.
- Decisions: arrows step composer/preparation/existing result (cutter editor/preview, batch review/existing queue); never generate; side views Back to owning stage; old experimental history setting no longer gates navigation. Project button exposes existing cutter assets/design/settings/export, no new version archive.
- Baseline: five document-navigation tests PASS. Context check FAIL broad existing fingerprints/index drift. Overview packet exceeds default size. No implementation changes during planning.

## Checkpoints
- Initial read-only audit complete; exact seven legacy buttons and separate editing arrows verified.

## Validation
- PASS final `npm run build` (session80918); existing manifold externalization/bundle-size warnings only.
- PASS94focused checks: `node --test tests/stage-navigation.test.mjs tests/project-explorer.test.mjs tests/cookie-cutter-history.test.mjs tests/document-navigation.test.mjs tests/multiview-submission.test.mjs tests/generation-history.test.mjs tests/batch-review.test.mjs tests/cookie-cutter-project.test.mjs tests/meaningful-save.test.mjs tests/library-browser-controls.test.mjs` from genie3d-app. Includes guard failure, serial input, unavailable stages, latest preserved snapshot, replaced-session refusal and existing save cancellation/failure.
- PASS `node scripts/diagnostics/stage_navigation_verify.mjs output/verification/titlebar-stages-20261108-i`: actual StrictMode App, cutter/images/photos/model/batch components;7groups/0page errors. Checks legacy history:false, editor/preview/composer stages, cutter Undo retention, source/settings/export owner return, narrow panel, saving disabled, keyboard navigation, draft/queue stages, no generation requests and zero hidden cutter preview canvases. Desktop/narrow screenshots inspected.
- PASS placement `output/verification/titlebar-stage-placement-20261108-a`: actual titlebar26px targets/14px arrows, default availability, shortcuts/endpoints and narrow menus.
- PASS adapted existing document-dock regression `output/verification/document-dock-stages-20261108-b`: stage dispatch, expanded-first dismissal/CDP mouse inputs, previews/clipboard/tab reopen and12model switches,0page errors/0API writes.
- PASS real isolated cutter project/browser→API→ZIP/disk/library `output/verification/stage-cutter-project-20261108-a`:6groups/0errors, expected disk/old-backend failures retained safely; no user projects used.
- PASS full standalone cutter regression `output/verification/stage-cutter-regression-20261108-a`:8groups/0errors, actual geometry worker/Three/edit/undo/export/mobile. Standalone harnesses now dismiss with Escape; shared titlebar behavior covered by actual-App diagnostic.
- Scoped new/controller/cutter/Project/helper lint PASS without warnings; broader touched files retain known pre-existing warnings. React checklist applied: stable callbacks, active-only ownership, accessible regions, released hidden WebGL resources, no new dependencies.
- Context check FAIL1 broad pre-existing/intentional fingerprint drift and stale generated index; no broad refresh. Scoped source diff check PASS; existing STATE EOF blank line retained.

## Recovery / next action
- No owned browser/Vite/Python/build/model process remains. No launcher/app/API restart, native rebuild, user-file writes or inference. Normal desktop/physical mouse acceptance remains unrun. Final source snapshot through Git Guardian follows; shared HEAD/index and unrelated edits remain intact.

## Stage wiring checkpoint
- Added features/navigation/stages.ts and store.ts; rewired titlebar/DocumentDock shortcuts and error feedback. Removed experimental history toggle and seven legacy buttons. Added cutter-aware Project tree/asset targets, active-only cutter/batch guards and preserved cutter editor mount. App validates target before existing preservation and stage commit.
- First build found unused SegmentView meshVersions after removal; fixed. Frontend build running session21359. Scoped lint exits0 with existing warnings plus new side-owner ref-read warning to resolve. Next: behavioral stage/controller tests and actual-App browser fixture, then existing cutter/project diagnostics adapted to shared controls.

## Final qualification and decisions
- Removed obsolete history recording/controller/preferences and developer toggle. One project-stage resolver/controller drives titlebar and global navigation inputs. No backend schema changes.
- Cutter uses current project data and shared Project panel; local edit history stays mounted while hidden, with active-only guard/keyboard ownership and preview context disposal. Batch review and queue use their existing draft/group identity.
- Browser qualification found the queue's generic modal backdrop covering the titlebar. Added opt-in stage access only for BatchWorkspace: backdrop starts below32px titlebar, dialog is nonmodal to accessibility APIs, Tab may reach global controls, busy dismissal stays blocked. Other expanded library dialogs retain their original defaults.
- Earlier browser a/b failed due obsolete fixture selectors/missing saved-mask replies; d exposed incomplete mocked queue data; e reset during an unfinished async gesture; f exposed the real queue backdrop issue. All corrected; final i passes with no weakened assertions or inferred generation success.
- Source/docs checkpoint13f6065d0161736414683eba089eb4eeaad3e4f8 at refs/autosave/titlebar-stages-20261108 preserved wiring milestone. Final checkpoint receipt follows.
- Final Guardian source/docs checkpoint c0557506f452e18dd3aeb63198b0e5e4edbc93eb at refs/autosave/titlebar-stages-20261108-final (also milestone ref updated); explicit ref update through git-safe.ps1 and rev-parse verified. Branch main and shared index unchanged/empty. Final receipt saved here; no owned diagnostic Node process remains.
