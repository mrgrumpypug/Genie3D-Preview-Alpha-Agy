# Changelog

## 2026-10-20

- Omnibox images stay temporary until Continue,preventing accidental drops cleared from intake from appearing in Media Library. Media/Projects share sort,list,grid,expand controls; added expanded Projects. Expanded windows use translucent glass panels with an unblurred surrounding backdrop.49 internal checks/build pass; visual acceptance pending.

- Enlarged media box-selection start/overlay region from narrow inner-list gutters to full hub/dialog background. Restored quick thumbnail drag→rectangle and stationary hold→sweep timing; kept mode locked after activation, real inner-list scrolling, control/scrollbar exclusions and Clear cleanup.30 internal checks/build pass; user visual acceptance pending.

- Clear now cancels media gestures, resets stale Omnibox drag-hover feedback, and hides inactive image toggles. Added drag termination/Escape/blur/pointer cleanup. Kept outside-image box and on-image hold/sweep independent of input device; no gesture-routing change in this repair.27 internal checks/build pass; user visual acceptance pending.

- Separated working blank-space rectangle selection from thumbnail hold-and-sweep after user clarification. Thumbnail350ms hold activates visited-photo sweeping without a box; early movement cancels arming. Deferred card capture preserves ordinary clicks. Internal24 checks/build pass; user visual acceptance pending.

- Rechecked active workspace independence after old Genie folders moved to desktop contingency. Verified no reverse links/runtime use; local RAR integrity and27 unique assets pass. Cloud backup presence user-confirmed; further checking stopped at user request. Nothing deleted.

- Media selection follow-up: removed empty38px selection-toolbar gap and held-thumbnail switch to invisible sweep; selection actions now use the import/view toolbar row and selection captures pointers immediately.24 internal checks/build pass; native visual acceptance remains with the user.

- Media library now draws an Explorer-style selection rectangle when dragging an unselected card as well as blank space. Hold-and-sweep and selected-group transfer remain available. Widened sidebar list rows and grid tiles by reducing horizontal padding.

## 2026-10-18

- Audited the remaining old Genie folders read-only: active Preview Alpha has no observed runtime references to them. Found27 old-Alpha mesh/project assets without identical active-output copies; retained all old folders and documented recovery-backup/deletion constraints.

- Established private Genie3D-Preview-Alpha source repository and independent main branch, preserving old local history and a legacy remote checkpoint. Renamed desktop/frontend labels; documented model/runtime storage, download requirements, optional dependency gaps and installer qualification status. Added read-only storage/path audit and provenance-checked fresh-checkout vendor preparation.

- Verified fresh full Hunyuan inference/GLB reopen, DA3 evidence, cached real Fusion2.5 replay and required model hashes before removing14.73GB of redundant original checkpoint containers. Retained all converted weights, user data, runtimes, installer evidence and old/protected folders. Bulk cache removal was blocked by automatic approval review; those caches remain. Fixed exact vendor-byte preservation and source-context portability for Windows clones.

- Media-library long press now selects/checkmarks the starting image after 350 ms, visibly confirming sweep activation before dragging.

- Repaired media-library hold-and-sweep selection and desktop-style marquee in sidebar/expanded list/grid. Added usable blank gutters, stable selection toolbar, fast-pointer/scroll hit testing and cancellation cleanup; selected groups still drag into the Omnibox.

- Matched Genie Fusion settings to the single-image right panel; moved generation controls out of the top bar. Separated mesh-resolution segments/custom octree from generation presets and hidden inference sliders. Added per-photo Hunyuan steps/guidance, source-bound persistence/cache matching, and pipeline/menu disclosures.

- Added native editor recovery page and OS fallback for WebView failure, plus confirmed close when React is unavailable. Replaced the captured Hunyuan PyTorch storage-slicing read path with owned checkpoint buffer views. Latest seven-photo Fusion run completed in the background and retained its model despite the earlier renderer failure. RAM policy unchanged.

- Added bounded recovery for native Hunyuan candidate crashes: two-thread CPU pools, one fresh single-thread retry with unchanged quality settings, retained completed candidates and local native fault logs. Repeated crashes identify the failed candidate and saved progress. RAM safeguards/paging unchanged.

- Removed six obsolete LLaDA download/compatibility/spike diagnostics to streamline the retired integration. Renewed model deletion was again blocked before execution; dedicated files remain on disk.

- Retired LLaDA Image Turbo from the model catalog and picker; saved LLaDA selections switch to FLUX.2 4B. Dedicated local files measured 67.62 GB (62.98 GiB); automatic approval review blocked disk deletion, so they remain installed.

## 2026-10-17

- Added pinned, resumable Windows AI setup and small MSI/NSIS test installers, with separate user-data storage, distinct test executable and guards against terminating running apps. Independent runtime segmentation/Hunyuan export and eight-camera DA3 tests pass; native release qualification remains active.
- Generated and saved a plausible Fusion2.5 Lancia Fulvia from eight new website photos. Corrected false save prompts on project hydration/version browsing and kept legacy generation/candidate controls in Developer Tools. The busy laptop still failed the fresh Fusion memory target; preflight now honors its declared free-RAM minimum.

- Media Library adds circular selection toggles, Windows-style marquee and an expanded selection dialog; removes brush/drag collisions. Photo metadata deduplicates originals across projects, excludes known masks/cutouts and preserves distinct same-name uploads. Title separator/spacing tightened and dirty dot removed.

- PWA 2.0 remembers phone pairing and its port across desktop restarts, reconnects on Wi-Fi return/foreground, reports authenticated connection state, and supports explicit Forget/reset.

- Checkpointed the latest recovered source, including Media Library selection/drag/scroll styling and pinned installer model metadata, for local Git and private GitHub backup.

- Centered the phone popup title and description above its QR code.

- Added one line of space above the phone popup title to separate it from the corner close control.

- Moved phone popup close cross into the top-right corner; clicking the QR code now refreshes pairing using the existing reset action.

- Simplified phone pairing popup header to one large unboxed close cross, removing its reload button.

- Removed the GENIE3D LINK eyebrow from the phone pairing popup and collapsed its heading gap.

- Removed the three emoji tips below the home omnibox; replacement tip card deferred.

- Simplified the home screen: moved photo/prompt guidance into the omnibox, removed the standalone perex, and enlarged the Genie 3D title from 42px to 48px.

- Preserved current Fusion2.5/UI/native work before restoring independent Git history and local runtime/vendor/model dependencies. Added bounded recovery, verification and private backup helpers; guarded the unfinished installer router for local startup. Source checkpoint is verified on private GitHub; runtime/data backup and real inference qualification are recorded separately.

- Audited deleted external dependencies: documented broken worktree metadata/shared junctions, missing baseline weights/runtime, surviving source/cache/project assets and a proposed restoration order. No application changes or downloads.
- Corrected restoration recommendation after inspecting G-drive preservation: missing weights/runtime and October14 Git history have backup records and present objects; GitHub latest push is October11. Verify backup integrity before recovering newer current files alongside older history.

## 2026-10-16

- Gave the phone-pairing popup a translucent frosted-glass background; confined blur to the card and reduced surrounding dimming.

- Kept Send from phone in its normal appearance until a phone connects, removing the waiting label and blue status indicator.

- Removed the waiting-state Cancel pairing button and empty footer spacing; retained Close and connected-phone Disconnect.

- Replaced the Send from phone square glyph with a basic QR-code SVG icon.

- Added quick 180ms ease-in-out roll animations to sidebar folder expansion/collapse and chevrons, respecting reduced-motion preferences.

- Made left-sidebar folders mutually exclusive: opening a folder collapses the previously open one; clicking the open folder closes it.

- Kept the bottom status bar background stationary and opaque during startup while preserving the content entrance animation.

- Updated the 3D Smooth icon to a finger touching a rounded surface, matching the user's sketch and existing outline icon style.

## 2026-10-15

- Added opt-in CADFit beside UV textures in generation options and photo settings. Runs local mesh-only CAD fitting before textures, preserves originals, and rejects topology/shape/detail regressions or photo evidence regressions. One CPU worker, ten-minute deadline and 2 GiB free-RAM reserve; real-car acceptance remains unverified.

- Enabled FBX in Save & Export with a native Rust binary FBX 7.4 writer connected to the current edited frontend mesh. Preserves baked scene placement, normals, UVs, vertex colors, base-color materials and embedded PNG textures, with unit metadata and safe file replacement. Static mesh export does not require the Python API; animation and extra PBR channels are excluded.

## 2026-10-14

- Replaced desktop composer mouse-paste browser clipboard reads with native image/text access, avoiding origin permission prompts. Centered every multi-photo action label. Added a source-grounded candidates Q&A; reconstruction behavior unchanged.

- Made the registered, automatically selected Hunyuan 2.1 source the default multi-photo result, preserving original topology instead of requiring Poisson assembly. Recorded selected source provenance and distinct preserved-result metadata. Experimental assembly remains explicit in Developer Tools with existing rejection safeguards. New photo defaults match the recovered 40-step/guidance-6/256 profile, with separate photo preferences and project overrides. Preserved previous experimental source and checksum-verified artifacts before changes; no new model inference or desktop restart.

- Exported the user's last six conversational messages verbatim with the actual GLB, audit image, reports and a portable ZIP. Preserved and selectively corrected artifacts are explicitly distinguished.

## 2026-10-13

- Fixed experimental region-growth hash overhead and suspended source-mesh retention. Exact collar pruning and bounded zipper costs retain geometry/gates; completed real cached replay remains rejected. Added a hash-verified camera-correction diagnostic preserving source shape/projection; its real run stopped at the existing RAM reserve before joining. Current model and production default remain unchanged; CADFit/material completion is not claimed.

- Added immutable cached join replay, consistent floor-based ownership lookup and compact geodesic source regions. Fixed foreground SIFT budgets being consumed by background features. Independent camera diagnostics now separate image-only pose, predicted depth and held-out agreement: a rear-pair hypothesis passes, while whole-object calibration and real Fusion acceptance remain unfinished. No production default switch, tolerance relaxation or object-specific recipe.

- Added experimental automatic photographic region ownership with SSD fields, unchanged-resolution fine surface sampling and exact original-triangle interiors joined by constrained collars. Versioned automatic validation avoids a manual-review prerequisite while preserving truthful visual-review status. Twenty core/seam/promotion tests pass, including synthetic four/twenty-view evidence; actual car acceptance remains pending and the production assembler has not switched. Labelled optional source recovery as Advanced inspection.

- Recovered an intact cached car original and added **Use this surface** to save selected candidates without inference. Shared backend promotion decisions and frontend completion checks prevent rejected/unreviewed Fusion from replacing better geometry; saved proposals remain inspectable. Live cached candidate export verified with the desktop kept open. Restricted triangle-preserving patch experiment passes synthetic checks, but real car verification remains blocked by memory reserve; no claim of completed regional Fusion.

- Added depth agreement, self-visibility and independent-view free-space rejection to seamless Fusion; restricted inferred completion to hidden regions and replaced unconditional success with actual topology/component checks. Preserved the duplicate-hull correction and tandem/preview work. Cached comparison improves depth fit but remains visually rough and fails acceptance; no claim of a finished car repair. Added focused regressions and a reproducible same-input CPU comparison diagnostic.

## 2026-10-11

- Repaired the user-facing localhost `ERR_CONNECTION_REFUSED` startup failure and verified it on this machine. Development launches now run a bounded frontend readiness preflight before creating any WebView or backend and show a native Retry/Close recovery dialog when the dev server is unavailable; bundled production builds bypass the check and use embedded assets. Runtime checks: 15 focused Rust tests pass, the dialog was reproduced on the real no-Vite failure path with no WebView/backend spawned, and a rebuilt release executable launched to a healthy IDLE backend in ~13 s with port 1420 empty throughout. Media Library duplicate audit remains open.

- Recorded the user-reported localhost `ERR_CONNECTION_REFUSED` page as an open startup/recovery bug with future acceptance checks. Documentation only; cause and fix remain unverified.

- Fixed stitching RAM exhaustion being misclassified as geometry quality and silently falling back. Synthetic five/twenty-photo interruption/reuse flow now passes with explicitly modeled headroom; real-host RAM and seam-quality acceptance remain open.

- Added root shared-agent handoff, append-only change comments, AGENTS discovery link and Gemini pointer. Recorded user priorities and evening car-result target, verified buffer evidence, incomplete simulation and unresolved memory/recovery work. Checkpointed the synthetic pipeline simulation script and failed-run evidence; no production behavior change.

- Added and twice completed a deterministic CPU disk-buffer verification runner with fresh-process 3/5/10/20-candidate comparisons, geometry hashes, memory gates, saved reports and twelve focused regressions. Measured lower retained private commit with matching geometry; full GPU/UI acceptance remains separate.

- Moved completed aligned candidate geometry to lossless disk buffers in normal Fusion and cached re-fusion. Assembly preparation now loads candidates on demand and releases parent geometry before launching the existing stitching worker. Geometry/settings preserved; focused equivalence/ownership checks pass. Final Boolean memory, full pause/resume and native multi-candidate acceptance remain open.

- Audited Fusion memory ownership, SSD artifacts and pause/resume: documented accumulated geometry in alignment/assembly, joint evidence limits, partial cache validity and recovery gaps. Defined controlled attribution and restart acceptance gates; no production changes or claim of 20-photo acceptance from this audit.

- Released cached photographic evidence/detail arrays before sequential Fusion model inference, reloading evidence for alignment. Persisted stage-boundary process memory attribution, including desktop WebView when observable. Seven focused tests pass. Investigation confirms declining available RAM across angles and large renderer private commit, but its cause and full multi-candidate acceptance remain open; emergency reserve and geometry quality are unchanged.

## 2026-10-10

- Replaced Hunyuan 2.1 transformer initialization/offload with app-owned meta initialization and bounded streaming of unchanged checkpoint weights. Blocks return to meta placeholders rather than retaining CPU weight copies. Numeric ownership regression and real five-photo DA3 → 40-step/256 Hunyuan → GLB export pass: 2.78 GiB peak sampled process-tree RSS, at least 3.43 GiB available, model workers confirmed exited. Refreshed the idle backend with the desktop kept open. No reserve or geometry-quality setting was reduced; full multi-candidate UI/512 acceptance remains unrun.

## 2026-10-09

- Investigated Fusion versus single-image RAM behaviour and added a bounded first-step diagnostic. Confirmed shared model loader/offload, extra Fusion process overhead and differing reserve enforcement; measured a cold standalone loading spike and audited checkpoint component sizes. No memory-policy/model changes shipped from this investigation; meta-initialization experiment remains inconclusive.

- Fixed restored JPEG/WebP photos disappearing between the omnibox and multi-photo review: project import now returns correct image MIME types, intake repairs missing/generic MIME metadata for recognized image extensions, and initial review exposes validation errors. Added restored-JPEG handoff and import MIME regressions.

- Removed unused viewport boundary/component allocations and made smoothing adjacency lazy, reducing editing-table memory while simply inspecting dense meshes.

- Reconstruction now releases idle API model owners before launching, generates candidates before retaining aligned meshes, and waits up to 15 seconds for a measured 1.5 GiB launch reserve. Resource failures no longer trigger quality fallback generation; emergency RAM errors include post-cleanup availability. The reserve is not a model peak estimate. Candidate previews no longer use a persistent global GLTF cache; viewport teardown disposes geometry/textures and clears editing arrays. Focused checks/build pass; native/GPU memory acceptance is pending.

- Fusion workers now stop at a 768 MiB RAM reserve, preserve cleanup under Windows paging-file errors, and release derived mesh caches between candidate runs. Windows error 1455 receives a specific memory message. Full 384 multiview memory acceptance remains unverified.

- Fixed a final-edit indentation regression in Fusion's seam print gate that prevented the isolated reconstruction engine from importing. Rechecked final-source syntax and 11 focused engine/API tests.

- Added persistent High (384) default geometry settings, lower-resolution choices in multi-photo review, original-photo preservation and consistent candidate/result lighting. Cached candidates keep their actual saved resolution.
- Added experimental direct region assembly, provenance overlays, sparse photographic detail verification and seam rejection. Real car output remains rejected; dense close-up refinement is not complete. Failed seams withhold printable export.
- CADFit now supports validated analysis resumption and Windows-safe generated paths; a bounded synthetic ring produced a closed fit. Photographic regional fitting remains unverified.

## 2026-10-08

- Planning update: added CADFit regional structure fitting, validated intermediate reuse, bounded runtime and detail-preservation gates to the adaptive assembly plan. Existing CADFit timeout remains unresolved; no runtime changes.

- Planning only: recorded coverage-driven patch assembly, close-up registration/detail, adaptive-resolution equations and ordered delivery gates in `docs/agent/ADAPTIVE_PATCH_PLAN.md`; supersedes base-preserving donor correction as the target. No application code changed.

- Implemented smooth gradient fade and interactive news ticker marquee for long project names in Project Hub list view: overflowing project names now softly fade out on the right edge via a CSS gradient mask instead of using hard ellipsis dots; on hover, the name smoothly scrolls to the left to reveal the complete name, pauses, glides back to the start, pauses, and loops as long as the user hovers, resetting gracefully on mouse leave. The row options ellipses (`⋯`) button is now hidden by default and smoothly reveals only on hover or when the options menu is open.
- Fixed cached Fusion submission failing on a missing orchestrator import and protected saved source photos from temporary-upload cleanup. Restored missing photos from a verified completed refinement after preserving the affected folder.


- Deployed saved Fusion candidate previews and preferred-base cached re-fusion with new mesh versions and optional photo rebaking. Local donor distortion/conflict limiting replaces whole-patch rejection; live five-photo API run retains one closed component. CADFit remains experimental and unavailable as a quality toggle.


- Corrected multi-image project navigation and intake: opening a multiple-image-to-mesh project and clicking Back in the 3D viewport returns to the home Omnibox with all original source files staged. Prevented Omnibox from wiping staged files on transition to multiview subject selection, guarded state synchronization so staged images are retained, enabled live Media Library intake inside MultiImageInput, and eliminated the zero-image hang at "Preparing subject selection...".
- Maintained full transparent acrylic vibrancy glass effect across the application window: preserved native Windows acrylic blur and transparent root in `globals.css`, `tauri.conf.json`, and `lib.rs`, locked WebView2 to standard sRGB via `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--force-color-profile=srgb"`, ensured vertex normals are calculated on loaded meshes in `Viewport3D.tsx`, and calibrated 3D studio lighting and neutral clay shading to prevent clipping on untextured meshes.
- Fixed overblown/overexposed 3D viewport and screen capture for untextured models: calibrated Viewport3D lighting and tone mapping exposure (reduced excessive environment and key light intensity), applied neutral studio clay shading (`#9ca3af`, roughness 0.65) to untextured meshes and "Textures OFF" toggle to reveal geometric contours, and assigned standard studio PBR material in multi-image reconstruction exports.
- Added experimental preferred-base donor correction with fixed topology, independent-view checks, triangle-altitude displacement limits and source-identity preference through reconstruction jobs. Cached van correction preserves one closed component; large-scale detail improvement remains open.
- Added an isolated mesh-only CADFit adapter, pinned source/dependencies, recorded Windows compatibility edits and RAM/deadline cancellation. Deferred licensing follow-up to `docs/licensing/README.md` at the user's request. CADFit quality acceptance remains open.


- Began the authorized Fusion symbiosis sprint: complementary 2.1 candidates, persisted aligned meshes and regional ownership maps, native-evidence-resolution regional selection, and memory-bounded 384–512-cell stitching replace whole-prior selection in the default experimental path. Added focused regional checks and a cached-candidate CPU smoke diagnostic. Learned inference resolution and broader quality acceptance remain unchanged/unverified; see the build task.

## 2026-10-07

- Recorded the user's Fusion symbiosis architecture and build-first sprint contract: complementary Hunyuan 2.1 single-image candidates, DA3/photographic alignment, high-resolution regional selection/stitching, explicit exclusion of 2mv, focused checks and user-led visual acceptance. This is a planning checkpoint, not an engine implementation or quality claim.

- Repaired Media Library intake end to end: development media downloads now use the existing same-origin API proxy, filenames are URL-encoded, failed loads no longer show false success, and selected groups work through both drag/drop and “Stage in Omnibox”. Added library drop feedback and busy-state protection, and moved the phone action below the omnibox tips with clear spacing.
- Recorded a user-requested local WIP checkpoint of accumulated Fusion, DA3 and Media Library source work; existing experimental and native acceptance limitations remain documented in their task records.
- Completed desktop-style Media Library intake: the omnibox `+` menu now opens Genie3D Link through “Send from phone”, library cards support ordinary, Ctrl/Cmd-toggle, and Shift-range selection, and a selected group can be dragged directly into the omnibox without duplicating already-persisted media.
- Added experimental evidence-driven Genie Fusion with reproducible artifacts, two shape priors, object-independent registration, bounded SDF proposals, per-view acceptance, regularized surface refinement and independent support/conflict provenance. Preserved the historical baseline and existing work through Git Guardian snapshots.
- Corrected backend reporting and unsupported options, retained source pixels for 2048 photo texture baking, validated embedded GLB textures, separated printable geometry, added versioned project reconstruction state and incremental photo intake/support viewing.
- Added varied synthetic benchmarks and real van diagnostics. Visual checks rejected a jagged refinement version; generated painting failed the system-RAM reserve and now uses an explicit neutral-fill fallback when insufficient RAM is available. RoMa/COLMAP/MoGe remains in a separate experimental environment: only two of four van cameras currently register. These changes do not claim professional-quality or release acceptance; see `docs/agent/GENIE_FUSION_PLAN.md`.

## 2026-10-02

- Repaired multi-photo car reconstruction: original RGB views now drive DA3 camera/depth estimation while reviewed cutouts supply aligned object masks, and projective signed-distance fusion replaces sparse point occupancy. The preserved four-photo car set now produces one watertight zero-handle mesh (81,317 vertices/162,630 faces) at resolution 192 instead of the prior 942-handle shredded shell; GPU allocation returns from 1,692.6 MiB peak to 16.3 MiB after model release.

## 2026-10-01

- Added Genie3D Link, an explicitly enabled same-Wi-Fi phone intake for the desktop app. Genie 3D now creates a 15-minute QR pairing session backed by a separate least-privilege Rust HTTP surface; the existing FastAPI model/project/export API remains loopback-only. The mobile-first web app captures or selects up to 20 images, normalizes them to bounded JPEGs, previews and transfers them with progress, and stages validated uploads in the existing desktop omnibox without automatically starting generation. The desktop QR dialog dismisses as soon as the first photo is successfully staged, while the active session continues receiving the rest of the batch in the background. Pairing uses a 256-bit random bearer secret held in the QR URL fragment, bounded pending storage, content-signature and dimension checks, restrictive browser headers, explicit disconnect, and automatic expiry.

## 2026-09-30

- Replaced Hunyuan3D-2mv and its canonical front/back/left/right contract with a 2–20 unordered-photo DA3-BASE reconstruction path. DA3 estimates cameras and consistent depth; Genie3D masks and fuses confident geometry, extracts a watertight triangle mesh, reload-verifies the GLB, and passes it through the existing mesh/download/export path. Ordinary Hunyuan3D 2.1 single-image generation remains available.
- Removed the 2mv manifest/runtime/UI assumptions and deleted the precisely verified app-owned `models/weights/hunyuan3d-2mv` directory (15 files, 9,856,797,318 bytes) while preserving the shared single-image weights at `C:\Genie3D hunyuan v2.1\Hunyuan3D-weights`.
- Added reproducible model and mesh diagnostics. A two-view 504 px RTX 4060 Laptop run at voxel resolution 128 produced a watertight 28,273-vertex/58,354-face GLB in 6.39 seconds at 1,113.7 MiB peak allocated VRAM and 1,754.0 MiB peak process RAM; only 12.1 MiB remained allocated after releasing the model, and the existing exporter converted it to a 2.78 MiB watertight STL. This does not claim car-photo, native UI, or 20-photo validation.

## 2026-09-29

- Stabilized low-memory 2D regeneration: model teardown now has one owner-release path instead of repeatedly invoking overlapping orchestrator/mesh cleanup, automatic generation transitions no longer trim the Python working set, and FLUX briefly rechecks host availability after a multi-gigabyte unload settles. A transport failure now waits for the supervised backend to become healthy and retries the same seeded reroll once, while HTTP/preflight errors remain visible without retry.
- Removed a dense-mesh viewport interaction bottleneck: the React Three Fiber scene no longer registers the full model for triangle raycasting during ordinary cursor movement/orbiting, and texture/wireframe synchronization now runs only when its inputs change instead of traversing the scene every frame. High-octree geometry remains unchanged for editing and export.
- Repaired UV texture generation on the 8 GB laptop baseline: shape weights are now released before paint loads, sub-12 GiB GPUs use sequential CPU offload with a bounded 1024 px atlas, the incompatible Python/nvdiffrast rasterizer fallback is patched at the app boundary, and requested texture jobs verify embedded UV/base-color data before succeeding. A cached-weight synthetic RTX 4060 run exported and reloaded a real self-contained textured GLB.
- Corrected Send to Slicer orientation after the initial auto-level attempt: glTF input now receives a deterministic Y-up to slicer Z-up conversion, then is centered and grounded without convex-hull facet alignment. This preserves the authored viewport pose and prevents organic models with sloped or irregular contact surfaces from being tipped by up to 10° during export.
- Fixed auto-level build plate alignment in export service and 3D viewport: restricted convex hull normal search from an overly permissive 53° (`dot > 0.6`) to near-vertical alignment (`dot >= 0.985`, ~10°), eliminating false tilts onto rump/tail bridge facets and ensuring models stand upright with lowest contact points grounded at Z=0 and centered in XY.
- Added independent `slicerUnits` configuration ('cm' default) in `useProjectStore` and `SendToSlicerPane`, enabling models sent directly to slicers (Creality Print, Bambu Studio, PrusaSlicer, OrcaSlicer) to fit naturally on standard 220×220 mm build plates without triggering oversized model alerts.
- Made the Export Settings section in Send to Slicer collapsible with smooth framer-motion folding, a live status pill badge displaying active format and units (e.g. `STL • CM`), and an interactive rotating chevron toggle, saving vertical space and keeping primary actions uncluttered.

- Integrated official vector logos and authentic brand identity color coding for 3D slicer integration (Bambu Studio, PrusaSlicer, Creality Print, and OrcaSlicer):
  - Replaced generic/makeshift slicer icons with official vector logos: Bambu Studio 4-stalk bamboo columns (`#00AE42`), PrusaSlicer sliced circle desktop icon (`#ED6B21`/`#363636`), Creality Print 7.0 green gradient delta/arrowhead (`#8AB033`/`#329740`), and OrcaSlicer official whale with teal wave (`#009789`/`#292826`).
  - Color-coded slicer selection cards with rich brand tokens (subtle ambient background gradients, responsive hover states, brand-accented borders, custom radio indicators, and glowing drop-shadows).
  - Dynamically styled the primary "Open in [Slicer]" action button and the post-export slicer launch button to adopt the active slicer's official brand gradient and colored glow.

- Updated Save & Export Hub sidebar 3D export items: removed arbitrary left-side geometric icons and replaced each format label with a crisp muted rounded rectangle containing its file extension prefixed with a period (e.g., `.OBJ`, `.GLB`, `.STL`, `.3MF`, `.FBX`, `.PLY`), preserving clear type distinction and clean layout alignment.

- Updated Save & Export Hub sidebar navigation: styled the "EXPERIMENTAL" section label above "Send to Printer" as a tight yellow rounded rectangle badge with amber outline and background, keeping it aligned above the navigation item while clearly designating its experimental status.

- Fixed 3D viewport skooching orientation to be camera-relative across all 360-degree orbit angles: previously, the offset was hardcoded along world -X, which only matched screen-left when viewing from the front; viewing the model from the back or sides caused the model to shift to the right behind the Save menu or along the depth axis. Skooch translation is now computed along the camera's local horizontal right vector (-rightVec), ensuring the model always glides to the visible left of the screen regardless of orbit perspective.

- Fixed 3D viewport floor seating so models sit flush on the ground plane rather than floating in mid-air. Previously, the floor grid had a hardcoded elevation of y = -1.05, which only matched tall/upright objects whose height was their maximum dimension (normalized to 2.0, placing bottom at ~ -1.0). Low, horizontal, or flat meshes (e.g. cars like Lightning McQueen, animals on all fours, dishes, or vehicles) had much lower heights (~0.6), placing their bottom at -0.3 and causing them to hover 0.75 units above the plane. The floor grid is now dynamically anchored to the model's actual lowest vertex (loorY = -height / 2), ensuring all models sit squarely on the plane from any angle.

- Refined Save Project menu aesthetics and viewport layout: eliminated outer backdrop blur and dimming so background content stays crisp; added smooth 3D model offset in Viewport3D (ModelSkoochGroup) to glide the model to the open left area when the hub opens and center it on close; removed horizontal divider lines above the Cancel and Save Project action buttons; and cleaned up the Estimated Size row by removing technical deterministic/heuristic disclaimer text and styling the metric in an accent pill badge.

## 2026-09-28

- Refined omnibox right-click context menu: eliminated the native Win32 icon/gutter left indentation in favor of a sleek in-app glassmorphic menu flush with item labels. Made actions content-sensitive so Cut, Copy, and Select All are disabled when the box has no content, while Paste remains active for text and clipboard images.

- Replaced the desktop composer's browser/custom menu split with native Cut, Copy, Paste and Select All. Replaced simulated exports with actual current-mesh conversion, atomic disk writes and verified receipts; folder/slicer actions use the saved path and show in-app errors. Added dependency-free geometry 3MF output and disabled unsupported FBX. Removed intake shape prewarm; single-image selection releases engines, and completed mesh jobs release shape/depth/normal model owners on all hardware tiers. Real cached BiRefNet selection returned CUDA allocation to 8.1 MiB after a 1612.8 MiB peak.

- Follow-up to actual dev-mode feedback: clipboard image identity now uses content hashes so changed filenames/timestamps cannot duplicate a paste; added a composer mouse Paste menu. Extracted the real single-image settings and hardware defaults into shared components used by 2mv, forwarding every option to the backend instead of hardcoding steps/octree. Camera assignment stays with image review. Noninteractive automatic/lasso selection force-unloads segmentation models before returning, including failure paths.

- Stopped automatic picture splitting during drop/paste/picker intake: each file remains one view and duplicate deliveries are deduplicated. Hunyuan3D-2mv now enters the shared mesh loading viewport before upload/preflight completes, attaches job progress after acceptance, and restores original review inputs with a visible error on failed or malformed submissions.

## 2026-09-26

- Corrected the staged multi-image UX from native screenshot feedback: the home omnibox now shows thumbnails only, single objects with disconnected bases/props no longer qualify as multiple embedded views, and Hunyuan3D-2mv review now uses the single-image editor's toolbar/tool-rail/fitted-viewport/settings-panel proportions. Its bottom thumbnails are numbered and the in-viewport Next/Generate action uses the standard rounded-rectangle button shape.
- Made Hunyuan3D-2mv intake a mandatory numbered subject-review sequence: each source is auto-segmented sequentially, the transparent cutout is shown over a checkerboard, users can draw a replacement subject loop, numbered filmstrip badges retain review state, and only reviewed cutout PNGs can be submitted. Multi-image segmentation skips unnecessary interactive-session pre-caching and its retained engines are purged before 2mv memory preflight.

## 2026-09-25

- Changed home-screen image intake to an explicit preview tray: dropping, pasting, or picking images no longer advances immediately; embedded panels or separated sketch poses can be expanded into up to four views; one confirmed image follows standard Hunyuan, while 2–4 confirmed images open a large-image review viewport with automatic named-view labels, a bottom filmstrip, and a floating Next/Generate action for Hunyuan3D-2mv.
- Stabilized first 2D rerolls and multi-image 3D intake: FLUX and Hunyuan now share one process-wide hardware reservation, unsafe low-memory starts fail without killing the backend, reroll errors remain visible, WebView previews are bounded, and uploaded canonical sources are normalized before Hunyuan3D-2mv execution.
- Implemented Off-Canvas Underlay Drawer Foundation: established the permanent 3-region shell (`TitleBar` static top, `WorkspaceRevealShell` middle clipping boundary, and `StatusBar` static bottom). Created `NavigationUnderlay` underneath at `z-index: 0` with calm structural placeholder foundation, and `WorkspaceSurface` foreground sheet at `z-index: 1`. Main application reflows and compresses horizontally via CSS bounds (`left: var(--drawer-reveal)`, `right: var(--workspace-right-inset)`), strictly avoiding visual `scaleX()` distortion. Added the left side panel toggle button to the far left of the bottom status bar with pixel-accurate SVG vector states matching the user-supplied icon assets, tooltips, and `Ctrl+B` keyboard shortcut.
- Unified outer shell background fill across `TitleBar`, `NavigationUnderlay`, and `StatusBar` using the shared design token `var(--bg-base)` (`#07070E`), forming one seamless outer frame while preserving subtle dividing borders.
- Replaced blanket grayscale desaturation on menus during 2D concept generation in `SegmentView.tsx` with clean inactive control styling: eliminated `grayscale(0.7)` and parent panel dimming, added `disabled` state handling to `ToolRail`, dimmed active interactive controls naturally without washing out panel backgrounds and borders.
- Added animated rounded corners to `WorkspaceSurface` (`border-top-left-radius` and `border-bottom-left-radius` smoothly transitioning from `0px` to `12px` / `var(--drawer-sheet-radius)` on reveal, with `border-top` and `border-bottom` continuous arc accents and hardware layer isolation).

## 2026-09-19

- Repaired desktop lifecycle ownership: terminal asynchronous shutdown, cancellable probes/backoff, frontend polling/request cancellation, bounded private worker shutdown and owned process-tree cleanup; removed normal launcher process sweeps and implicit rebuild delays. Added native toolbar tooltips through the existing detached popup system, Windows single-owner backend lease, lifecycle diagnostics and regression tests. Native acceptance evidence and remaining limits are recorded in the desktop lifecycle task.

## 2026-09-18

- Refactored Model Selector & Instructions Menu in `DropZone.tsx` (`ModelPicker.tsx`): consolidated the composer to eliminate the separate `3D: Auto ▾` button; established desktop-native progressive disclosure hierarchy with concise `MODEL` header and subdued `⚙` gear action ("Manage models"); simplified model rows to clean names with checkmark indicators and circular download glyphs (`↓`) for uninstalled options; transitioned hardware compatibility to an exception-only amber warning triangle (`⚠`) with contextual VRAM tooltips; and added nested `Instructions ›` submenu with 5 `View` options (`Auto (3/4)`, `Front 3/4`, `Front`, `Side Profile`, `Rear 3/4`) and visually disabled `Custom Instructions`.
- Implemented native desktop popup surfaces for `Instructions` and `View` cascading submenus: elevated submenus to owned, transparent, undecorated native Tauri desktop windows (`WebviewWindow`) with `GWLP_HWNDPARENT` assignment to eliminate main window DOM boundary clipping; implemented physical monitor work-area collision detection so submenus cascade to the right by default and flip left only at monitor boundaries; established cross-window hover bridging with grace timers to enable seamless pointer movement between windows; aligned all menu elements flush-left and removed redundant horizontal divider lines; and added route isolation (`#desktop-popup`) in `main.tsx` to render lightweight surfaces without booting the main 3D application runtime.

## 2026-09-15

- Implemented Genie3D Architecture Overhaul: state-driven Save & Export Hub matching the 5 design mockups, versioned `.genie3d` ZIP64 project persistence with atomic writes, centralized dirty-state tracking with titlebar revision indicators (`*`), segmented `[💾 Save Project | ▾]` toolbar control with quick save (`Ctrl+S`) and `✓ Saved` feedback, centralized `CloseGuard` unsaved changes protection, native Windows dialogs and explorer highlight via Tauri (`rfd`, `explorer.exe /select`), and Slicer integration supporting Bambu Studio, PrusaSlicer, Creality Print, and OrcaSlicer with 3MF handoff.
- Improved Fluid eraser targeting and stroke flow: bounded footprint acquisition catches small remnants, presses in empty viewport space arm drag-in strokes, and rapid clicks are queued against the newly committed mesh with separate undo steps. Preserved engine toggles and added subpixel-targeting and browser interaction regressions. Added a separate, unimplemented Smooth brush repair plan focused on predictable polishing and reduced shape shrinkage.

- Polished desktop UI interaction feel: disabled browser-like text selection app-wide (`user-select: none`) while keeping text inputs and textareas selectable with a refined electric blue highlight; suppressed native browser context menus ("Save image as...", "Copy image") across viewports, canvases, images, and controls while preserving them in textareas; prevented browser image ghost-dragging; and added right-click dragging for smooth 2D viewport panning in `SegmentView`.
- Added a preview-only UX mockup for a segmented Save Project control and expanded professional save/export panel covering resumable project contents, additional 3D formats, branded slicer choices with default memory, experimental printer handoff, estimated file size, and collision-safe duplicate naming. No application behavior was implemented.
- Replaced ordinary PowerShell Python/watchdog orchestration with a Tauri/Tokio backend supervisor: async health and log handling, bounded crash restart, Windows kill-on-close process-tree cleanup, safe handling of unowned port listeners, `GENIE_EXTERNAL_BACKEND`/`GENIE_PYTHON` development controls, and native startup status in React. Launch scripts no longer sweep unrelated processes during normal startup; HTTP/SSE and mesh IPC remain compatible.
- Fixed supervised Windows mesh generation failing with `[Errno 22] Invalid argument`: managed Python now emits UTF-8 and Tokio drains stdout/stderr as bounded raw bytes with lossy decoding, preventing a legacy-encoded progress character from closing the pipe and aborting Hunyuan model construction.
- Established a reviewed local Git baseline on `main` for source, tests, manifests, lockfiles, small application assets, and durable documentation. Added root ignore/attribute policy, excluded runtime/private/generated/vendor state, replaced a plaintext API credential with environment lookup, and added a safe local configuration template. No remote was configured.
- Polished Fluid eraser cursor: persistent viewport ring including empty space, matched screen-size diameter, normal UI cursors, and capture-phase tracking during strokes. Preserved surface projection and all engine toggles. Frontend build, 11 eraser tests and browser empty-space/UI checks passed.

## 2026-09-14

- Implemented Model Orchestration subsystem (`genie3d_api/orchestrator/`), establishing sequential GPU occupation, YAML/JSON manifest registry, and real-time VRAM/RAM pre-flight checking (`check_memory_availability()`) targeting the baseline RTX 4060 Laptop (8GB VRAM + 16GB RAM).
- Added Model Picker UI in `DropZone.tsx` (`ModelPicker.tsx`) positioned immediately to the left of the main CTA button inside the omnibox, featuring dynamic status badges (Comfortable, Tight, Offloaded, Unsupported), glassmorphic styling, and model parameter handoff.
- Added model manifests for base lineup: Sana 0.6B (Lightweight), Sana 1.6B (Balanced), FLUX.2 [klein] 4B (Quality), and Z-Image-Turbo (Experimental) with TypeScript definitions.
- Added model downloader and verification CLI (`scripts/download_models.py`, `scripts/download_models.ps1`) with HuggingFace Hub support and local integrity verification.
- Added graceful OOM degradation in `ModelOrchestrator` to catch CUDA allocations and automatically fall back along the model chain, releasing tensors and cache explicitly.
- Fixed prompt Reroll model tracking in `SegmentView.tsx` and `App.tsx`: active and last-used model ID is now persisted and explicitly passed to `POST /text2image` during re-roll operations.
- Fixed post-generation Hunyuan3D GPU retention: added `unload_pipeline()` in `gen_runner.py` with automatic eviction on low-memory profiles (<= 8.5GB VRAM) and wired `POST /pipeline/unload` on Start New and Back flows to immediately restore full VRAM for text-to-image concept generation.
- Deprecated and removed Z-Image-Turbo (`stabilityai/sd-turbo`) from the manifest catalog, model downloader, UI picker, and storage after evaluation proved it produced unacceptable, distorted generations unsuitable for 3D reference reconstruction.
- Integrated FLUX.2 klein 9B (Q4 Quantized) as the Maximum Quality / Experimental tier: added manifest (`models/manifests/flux2-klein-9b.yaml`), downloader support for `unsloth/FLUX.2-klein-9B-GGUF` (5.63GB Q4_K_M) and `OzzyGT/flux2_klein_9B_bnb_4bit_text_encoder` (5.96GB NF4 4-bit Qwen3), preflight GGUF weight detection, `ModelPicker.tsx` integration, and single-occupant GPU lifecycle execution in `ModelOrchestrator` reaching only ~6.8GB peak VRAM on RTX 4060 Laptop (8GB VRAM).
- Removed Magic Wand tool from `SegmentView.tsx`: cleaned up BFS flood-fill logic, tolerance state/controls, and toolbar button to streamline the manual segmentation workflow to semantic tools (Circle to Select Lasso, Smart Brush, Add Brush, and Erase Brush).

## 2026-09-13

- Implemented opt-in Method A Fluid eraser beta: projected surface brush, screen-space size, optional bounded hold-to-deepen, worker Boolean batches, cancellation rollback and UV/material-aware history. Kept Legacy A/B/C; fixed swept-hull API use, geometry ownership, and display toggles resetting edits. Added focused tests and synthetic browser/benchmark fixtures; dense-mesh performance remains a documented beta limitation.
- Added source-grounded fluid eraser proposal: preserve A/B/C toggles, improve stroke lifecycle/preview/history, move Method A to a worker, and separately evaluate a genuine volumetric engine. No application changes or runtime benchmarks.
- Extended optimizer proposal with source/alpha preservation, independent high-detail projection, reversible operations and future project data requirements. Corrected projection notes against current DA3 depth and Marigold normal branches; no application changes.
- Added source-to-Hunyuan input audit and minimal optimizer proposal, with CPU evidence for mask mutation, alpha attenuation, and crop endpoint loss. Documented 512 canvas / 518 DINO input and duplicated framing. No application code changed.

## 2026-09-12

- Added provider-neutral agent instructions, topic documentation, architecture audit, decisions, goals, and a per-task recovery workflow.
- Added an offline context packet tool and source fingerprint/route inventory checks.
- Replaced the obsolete root orientation and labeled historical handoff material; retained original root README in the documentation archive.
- Application runtime code and provider integrations were not changed. Earlier historical milestones remain in `_CODEX_HANDOFF/09_CHANGELOG_AND_ROADMAP.md`.

## 2026-09-20 — Generation/editor upgrade, first checkpoint (ongoing)
- Stabilized 2D ingestion File identity; restored saved concept masks and registered uploaded concepts.
- Extracted shared history thumbnails and replaced collision-prone timestamp IDs with UUIDs.
- Added shared horizontal tool settings and globally routed native/portal tooltips.
- Added immediate reference-generation viewport with responsive square-wave loading animation.
- Production frontend build and two targeted regression tests passed; native/GPU verification and remaining architecture phases pending.
- Model catalog/CLI now share YAML metadata; installation checks reject config-only/partial-shard models and preflight no longer unloads pipelines.
- Removed SANA runtime and app-owned weights, plus silent model/synthetic-art fallback. Downloaded official Hunyuan3D-2mv and LLaDA snapshots; adapter integration remains ongoing. VGGT needs access approval; Mage official repository unavailable.
- Added plus popup, automatic multi-file review stage, explicit canonical view assignments, strict reconstruction routing, and local Hunyuan3D-2mv execution path. Real low-resolution GPU smoke produced a GLB; higher-resolution verification in progress.
- Reset requests cancellation without releasing live GPU ownership; added per-job cancellation action and regression coverage for stale lock release.

## 2026-09-20 — Generation architecture persistence checkpoint
- Project v2 preserves mesh history, concept IDs/masks and selected artifacts; v1 loading remains supported.
- Failed/incompatible backend saves no longer report success; concurrent edits remain dirty.
- Hunyuan 2mv 20-step/octree192 GPU verification exported 103,984 vertices / 207,964 faces at 2,639.42 MiB peak allocated VRAM and released the pipeline.
- Full architecture goal remains active; adapter and native UI acceptance work is incomplete.

## 2026-09-20 — Mesh history UI checkpoint
- Connected shared mesh thumbnails with one static render per result.
- Preserve per-version sculpt snapshots when selecting history or returning to the image editor; save snapshots and previews in the project container.
- Snapshot the image mask before Back/Forward navigation. Interactive desktop acceptance remains pending.

## 2026-09-20 — Mesh regeneration checkpoint
- Added segmented Regenerate with concept-history source picker and saved-cutout reuse.
- Keep existing viewport/results during rerolls and errors; store submitted source/settings with results.
- Ignore stale mesh-job callbacks and replace global busy-reset retry with owned-job cancellation.

## 2026-09-21 — Project reopening checkpoint
- Added File > Open Project / Ctrl+O with unsaved-change protection and complete artifact hydration.
- Stream project archive assets and restore masks, previews, mesh versions and active sculpt snapshot; reject failed imports without replacing the current document.

## 2026-09-21 — Selection race repair
- Cancel stale tiered requests and correlate worker replies; prevent delayed image decoding from replacing newer masks.
- Guard smart-brush responses/fallbacks against source changes; painting cancels background ingestion.

## 2026-09-21 — Camera instruction compilation
- Fixed top-down becoming frontal and explicit views receiving conflicting three-quarter guidance.
- Validate view modes, honor explicit 45-degree three-quarter selection, and retain compiled prompt/inference metadata with references.

## 2026-09-21 — Runtime availability and preflight
- Separate runtime-adapter availability from downloaded weights in the catalog.
- Select explicit manifest adapters, enforce installation/memory checks before loading, and retain underlying failure messages.

## 2026-09-21 — Generation job construction repair
- Fixed canonical_paths constructor mismatch missed by isolated pipeline tests.
- Remove synthetic prompt-failure placeholder and prepare references before loading shape weights.

## 2026-09-21 — Per-mesh camera restoration
- Preserve camera position, orbit target and zoom on mesh navigation and project persistence; reject invalid numeric state.


## 2026-09-29

- Refined Save Project menu aesthetics and viewport layout: eliminated outer backdrop blur and dimming so background content stays crisp; added smooth 3D model offset in Viewport3D (ModelSkoochGroup) to glide the model to the open left area when the hub opens and center it on close; removed horizontal divider lines above the Cancel and Save Project action buttons; and cleaned up the Estimated Size row by removing technical deterministic/heuristic disclaimer text and styling the metric in an accent pill badge.

## 2026-09-28 — Real project library and controlled RAM cleanup
- Removed seeded/name-only project placeholders; discover and reopen actual saved project containers.
- Added per-project three-dot Rename/Delete actions with collision protection, preserved assets, and recoverable `.trash` deletion.
- New projects start as Untitled project; image/prompt titles remain readable and ordinary saves retain the actual file identity.
- RAM meter opens a guarded cleanup action for idle Genie models and the backend's own Windows working set, with measured feedback.


## 2026-09-29

- Refined Save Project menu aesthetics and viewport layout: eliminated outer backdrop blur and dimming so background content stays crisp; added smooth 3D model offset in Viewport3D (ModelSkoochGroup) to glide the model to the open left area when the hub opens and center it on close; removed horizontal divider lines above the Cancel and Save Project action buttons; and cleaned up the Estimated Size row by removing technical deterministic/heuristic disclaimer text and styling the metric in an accent pill badge.

## 2026-09-28 — Slicer discovery and preference repair
- Detect versioned Creality Print installations from Windows registration and bounded installation directories.
- Add native Browse and Rescan, validated custom executable paths, and persisted preferred slicer choice.
- Show actual export format/path and accurate Not detected state; restrict export-success handoff to available slicers and compatible formats.


## 2026-09-29

- Refined Save Project menu aesthetics and viewport layout: eliminated outer backdrop blur and dimming so background content stays crisp; added smooth 3D model offset in Viewport3D (ModelSkoochGroup) to glide the model to the open left area when the hub opens and center it on close; removed horizontal divider lines above the Cancel and Save Project action buttons; and cleaned up the Estimated Size row by removing technical deterministic/heuristic disclaimer text and styling the metric in an accent pill badge.

## 2026-09-28 — Full-color folder subjects
- Project icon view now displays the saved subject in original color with selection-mask transparency, cropped to its bounds and fitted inside the folder.
- Older image-only projects use stored previews; thumbnail generation is bounded, cached and requires no AI models.


## 2026-10-01 — Reject invalid multi-photo reconstruction results
- Reject highly perforated voxel artifacts and severely fragmented geometry previously accepted merely because a component was watertight.
- Record DA3 provenance for multi-photo jobs and remove the unconditional Hunyuan viewport label.
- This is a failure-detection safeguard; the car reconstruction quality issue remains under investigation.

- Reconstruction-error follow-up: surface the intentional geometry rejection reason and reuse prepared subject selections instead of rerunning segmentation after a failed mesh job.

- 2026-10-08 audit only: recorded candidate/main rendering mismatch, hidden hardware-selected Fusion resolution, and topology-preserving multi-angle donor limitations in docs/agent/tasks/2026-10-08-fusion-resolution-audit.md. No application changes.

## 2026-10-11 — Post-Mistral continuation planning
- Preserved interrupted work and documented source/test discrepancies, bounded delivery order and context-cutoff recovery in docs/agent/tasks/2026-10-11-post-mistral-plan.md. No application changes.

## 2026-10-12 — Sidebar submenus
- Media Library and Recently deleted now expand independently in place, with left disclosure chevrons, indented child rows and a shared scrollbar. Projects remain below; media selection, import, drag and trash restore controls are retained.

## 2026-10-12 — DeepSeek delegation brief
- Added actionable memory/recovery implementation handoff and corrected role assignment; no application changes.

## 2026-10-12 — Geometry worker committed-memory reduction
- Cap isolated region-assembly BLAS pools at two threads: cached-car peak private commit 1502 to 348 MiB with byte-identical GLB/report. Preserved resolution and memory guards; model workers unchanged. Added cached-input/thread controls to the comparison diagnostic. Car seams and full inference acceptance remain open.

## 2026-10-12 — Experimental local assembly transitions
- Added constrained local seam proposal and cached photo-evaluated comparison diagnostic. Source interiors remain pinned; no default enablement or verified car-quality improvement. Real trial awaiting sufficient host RAM.

- Local-transition real-car evaluation completed: conditioned solver converges, photo gates pass but visible seams remain unacceptable. Proposal retained experimentally and not deployed; solver failure now preserves original geometry.

## 2026-10-12 — Reconstruction routing and pressure repair
- Fixed stale backend selection and duplicate multipart model_id on first photo reconstruction. Multi-photo loading uses a static preview. Active workers tolerate transient physical pressure; Windows job ownership closes descendant cleanup gaps. Fresh-launch and geometry allocation reserves remain. Full generation memory acceptance pending.
# 2026-10-16 — Fusion 2.5 experimental surface transfer

- Added separate opt-in multi-photo geometry transfer with uncertain DA3 viewing directions, complementary hypotheses, local donor projection, smooth displacement weights and geometric/photo regression checks. Preserved existing generation and experimental engines.
- Added immutable real-car replay, contribution visualization, geometry/export hashes, explicit no-fusion reasons and CADFit change attribution. Existing candidate geometry is preserved; visible quality/native acceptance remains open.
- Allowed the new Fusion 2.5 entry point through the real isolated-worker boundary, with an actual subprocess regression. Fresh native four-photo generation, three-donor blending, project save/reopen and GLB export passed; different-object visual acceptance remains open.


- Release work in progress: normal Hunyuan3D2.1/Fusion2.5 modes with developer-only legacy controls, corrected multi-photo restore/version-browsing save prompts, and reproducible public Lancia qualification helpers. New-object inference and independent installer qualification remain pending.

- 2026-10-18 follow-up: user manually removed all four LLaDA directories; read-only absence checks pass, both FLUX directories preserved. Previously measured67.62GB installation removed.
