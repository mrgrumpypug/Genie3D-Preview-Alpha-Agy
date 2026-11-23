# Operations and verification

November21 Project Hub: Search, expanded Media Library and expanded Projects open one shared large glass browser. Its upper-left search filters both libraries; the centered All / Media Library / Projects pill starts on the matching entry point and keeps the query while switching. Escape/Close returns focus to the initiating control. Existing import, selection, view/sort and project actions remain available. Notification has no action. [Task and verification](tasks/2026-11-21-library-search-popup.md).

**Current user RAM policy (11 November 2026):** [RAM_POLICY.md](RAM_POLICY.md) supersedes older instructions here to preserve fixed reserve/admission thresholds. Do not ask for apps to be closed merely to satisfy a guessed RAM floor. Audited runtime/diagnostic cutoffs are removed; [verification and managed idle-backend activation](RAM_RUNTIME_FIX_2026-11-11.md). GPU admission, passive telemetry and actual allocation failures remain separate. Historical RAM-floor test descriptions below do not describe current admission behavior.

October22 Batch Processing: start from the new Batch processing button or navigation; choose image files/folder or prompt lines with variation counts, then create a group. Completed items save automatically as individual editable projects and GLBs under Documents/Genie 3D/Projects/Groups. Cancel/resume/retry retain validated children; startup rediscovers interrupted active groups. Parallel override obeys live memory admission, and automatic recommendations remain tandem without a matching real profile. [Detailed usage, APIs, tests and qualification](BATCH_PROCESSING.md), [owned task/evidence](tasks/2026-10-22-batch-group-project.md). Existing API processes must restart normally to expose new routes; packaged application rebuild/native visual acceptance are separate. No launcher restart was used for implementation.

October21 desktop convenience: `Genie 3D Dev.lnk` on the user's Desktop invokes this checkout's `launch.ps1 -Dev` with the repository working directory and app icon, starting PowerShell minimized. It follows the existing launcher, including forced cleanup of Genie/backend processes and older PowerShell processes; save work before use. Shortcut properties verified without executing the launcher. [Task](tasks/2026-10-21-dev-shortcut.md).

October20 library intake/browser update: Omnibox drops,paste,picks and staged transfers remain temporary until Continue; clearing them does not add visible Media Library items. Explicit Import images remains immediate. Media Library and Projects share sort (recent/oldest/name),list,grid and expand controls; sorting updates media range/group selection order. Expanded Projects reuses the same project actions/list data. Expanded windows apply blur/saturation within their translucent glass panel; surrounding backdrop is unblurred and lightly dimmed. Internal tests: `node --test --test-isolation=none genie3d-app/tests/library-browser-controls.test.mjs genie3d-app/tests/multiview-submission.test.mjs genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/project-library.test.mjs` (49pass),frontend build PASS. User visual acceptance pending; no app/backend restart.

October18 Preview Alpha: source remote `origin` is the private Genie3D-Preview-Alpha repository on `main`; old remote is `legacy`. No linked runtime/model directories were found in the full read-only inventory. Keep the physical checkout path stable while the app/runtime uses it; source rename does not move model data. [Dependency/download and cleanup guide](PREVIEW_ALPHA.md), [installer status](INSTALLER_STATUS_2026-10-18.md). Never delete `output/experiments` as generic cache: CADFit and experimental runtimes still use it.

October21 media selection: plain card clicks preserve selection; keyboard activation and explicit selection gestures remain available. The selection pill has a conditional row above Import images/view controls. October20 timing/area clarification: box selection can start across the whole media dialog or open hub background, including margins outside the inner file scroller; buttons,project cards and native scrollbars are excluded. Quick click-and-drag on an unselected thumbnail also draws a box; stationary350ms item hold followed by drag activates sweep without a box. The first activation locks mode until release, regardless input device. Selected card bodies retain native group transfer, circles toggle/sweep, and modifiers retain existing additive/range behavior. Full-region overlay stays independent of inner-list scrolling and fades; hit testing/autoscroll still use the actual inner scroller. Clear cancels gestures, resets stale drop-hover and hides inactive circles (keyboard access preserved). Internal verification: `node --test --test-isolation=none genie3d-app/tests/media-selection-gesture.test.mjs genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/project-library.test.mjs` (30pass), `npm run build --prefix genie3d-app` (pass). User owns visual/native acceptance; no UI automation unless requested. No app/backend restart or packaged rebuild.

October18 settings: use the right panel for both normal generation modes. Mesh resolution segments are independent of Generation presets; Custom opens the corresponding More settings arrow. Fusion Apply to all images defaults on; turn it off for per-photo steps/guidance. Automatic selection still generates at most four shape candidates; settings for evidence-only photos do not force more candidates. Pipeline options contains CADFit and Photo textures; Menu contains Remember my 3D options. Existing saved photo profiles are restored by Add photos. The idle development API was refreshed and its live OpenAPI exposes the new optional `image_settings` form field; Vite updates the frontend automatically, while packaged release builds need rebuilding. Model-free checks: `node --test --test-isolation=none genie3d-app/tests/fusion-settings-controls.test.mjs genie3d-app/tests/generation-resolution.test.mjs genie3d-app/tests/photo-generation-settings.test.mjs genie3d-app/tests/multiview-submission.test.mjs`; `venv/Scripts/python.exe -m unittest tests.test_fusion_settings tests.test_fusion_routes tests.test_fusion_integration`.

October18 renderer recovery: rebuilt development native shell handles renderer failure through a Genie recovery page with user-initiated Reopen editor; repeated recovery/browser-process death gets an OS notice. Saved generation files remain on disk. Closing while React is dead uses native confirmation; active generation stops only after confirmed app closure. Full native failure injection is not yet verified. The seven-photo job a62c5321-8089-4613-99a0-ba996d1b1e87 completed after the screenshot's renderer failure; its final mesh is `<job-id>.reconstruction/result.glb` (printable-volume acceptance false, visual review unrun). Revised Hunyuan checkpoint views remove the captured torch/storage.py slicing access; a real load/conditioning/first step passes, not a new full generation. Rust: `cargo test --offline --lib` in genie3d-app/src-tauri (22pass/1ignored); focused Python: `venv/Scripts/python.exe -m unittest tests.test_hunyuan_memory tests.test_isolated_worker tests.test_fusion_integration` (26pass). Packaged release rebuild remains separate from the active native dev watcher.

October18 native-worker recovery: disposable Hunyuan candidate workers cap CPU/BLAS pools at two threads; a Windows access violation (0xC0000005) retries only the failed candidate once in a fresh single-thread worker after existing process-tree cleanup. Seed, steps, resolution and weights are unchanged. A repeated crash reports the candidate stage and saved candidate count; native stacks/output stay in local `spec-*.worker.log` beside worker specs (normally the reconstruction directory). This is a bounded mitigation, not proof that the torch_cpu.dll defect cannot recur. RAM admission/pressure thresholds and Windows paging behavior are unchanged by this repair. Fresh reconstruction children load the new source immediately; the long-lived API needs a refresh for typed error propagation. Focused checks: `venv/Scripts/python.exe -m unittest tests.test_isolated_worker tests.test_worker_pressure tests.test_fusion_integration tests.test_hunyuan_memory tests.test_fusion_routes`.

Verified rebuilt release: native Fusion2.5 four-photo generation, project save/reopen and GLB export passed on October16. Ready example: `output/verification/fusion25-native-20261016-a/Fusion-2.5-fresh-car.genie3d`. Fresh40-step/256 four-candidate run took70.37min on this laptop. For an export preserving the generated surface, disable repair/auto-level; renderer normalization can still change scale/centering. Different-object quality remains for acceptance.

Fusion2.5 is now the normal multi-photo path; Hunyuan3D2.1 is the normal single-image path. Developer Tools' session-only legacy switch reveals former generation selectors, the legacy Fusion opt-out and candidate inspection. Uses the existing local DA3/Hunyuan workers with up to four complementary hypotheses. Diagnostics live in `<job-id>.reconstruction/fusion25-report.json` and `fusion25-weights.npz`; the contribution overlay is before optional CADFit. Canonical result and final export are hash-checked. A `no_fusion` result explicitly retains the source. CPU-only saved-candidate replay: `venv/Scripts/python.exe scripts/diagnostics/fusion25_smoke.py --source <saved-reconstruction-directory> --output <fresh-directory> --candidates 2 1`. Focused tests: `venv/Scripts/python.exe -m unittest tests.test_fusion_25`. [Evidence/limitations](FUSION_25_FINDINGS.md). Source integration does not imply an already-running bundled app has reloaded it.

CADFit: enable **3D Options → CADFit** directly below UV Textures, or the CADFit switch beside Photo textures. Default off; Remember settings persists the choice. Fitting requires an oriented closed mesh and the existing pinned local `output/experiments/cadfit-source` plus `cadfit-runtime` (no downloads or GPU inference). It runs before textures for up to ten minutes with a 2 GiB available-RAM reserve. Rejected/failed/missing-runtime fits retain the original and report why in generation logs; calibrated jobs also require photographic improvement. Single-image artifacts: `<job-id>-cadfit/`; photo artifacts: `<job-id>.reconstruction/cadfit-finish/`. Each contains the original and `finish.json`; worker proposals/stage reports remain under `fit/`. Focused checks: `output/experiments/cadfit-runtime/Scripts/python.exe -m unittest tests.test_cadfit_finish tests.test_cadfit_resume`; API checks: `venv/Scripts/python.exe -m unittest tests.test_fusion_routes`. Full-car fit/UV/desktop interaction acceptance remains unrun.

Cached join replay: `venv/Scripts/python.exe scripts/diagnostics/fusion_join_replay.py --source <completed-automatic-directory> --output <fresh-directory>`. Requires hashed original surfaces/evidence/scaffold/ownership; no field regeneration or inference. Failed collars and a join-stage report survive a later photographic-validation resource failure. The unchanged768MiB reserve still applies.

Independent camera audit: `venv/Scripts/python.exe scripts/diagnostics/fusion_camera_audit.py --source <reconstruction-cache> --output <fresh-directory> --maximum-dimension 1024`. Optional `--affine` adds bounded viewpoint simulation for foreground tracks; use explicit2048 to match the production matching dimension. Saves pair correspondences and diagnostic pose proposals, never applies cameras or activates a model. Pairwise held-out success is not whole-scene acceptance; sparse/planar/repeated/reflected tracks remain limitations.

Latest runtime: native debug app34316 remains open, backendIDLE, development frontend1420 absent at inspection. Manual-close response pending; automatic approval review rejected forced app-tree restart, so no restart occurred. Restore and verify Vite before reopening the debug executable. Temporary renderer page eviction did not release allocations and is not a memory fix.

Camera-corrected diagnostic: `venv/Scripts/python.exe scripts/diagnostics/fusion_camera_corrected_smoke.py --source <completed-automatic-directory> --pose-report <hashed-pose-report.json> --audit-directory <correspondence-directory> --cached-evidence <original-evidence.npz> --output <fresh-directory>`. Preserves original inputs, uses the saved extraction resolution, recomputes support and records exact camera/surface transforms; no inference or live promotion. The saved camera-corrected-a inputs are reusable, but its partial field files have no durable completion journal. Re-run from immutable corrected inputs only with sufficient actual RAM; do not call a partial field validated. `fusion_join_replay.py --trace` optionally captures local delayed stacks; those are diagnostic data, not instructions.

Automatic cached diagnostic: `venv/Scripts/python.exe scripts/diagnostics/fusion_automatic_smoke.py --source <cache-directory> --output <fresh-directory> --resolution <saved-resolution>`. No preferred source or GPU inference; saved buffer-order metadata is required. It preserves raw photographic coordinates, runs isolated CPU geometry with the unchanged768MiB reserve, reports field progress and saves rejection/failure evidence. Real car trial a was explicitly cancelled because full-volume queries were impractical; trial b uses fine surface-band queries at the same256 resolution. Do not treat synthetic tests or a running trial as real acceptance. Source recovery controls are under Advanced inspection.

Independent structural inspection: `venv/Scripts/python.exe scripts/diagnostics/fusion_photographic_structure.py --source <cache-directory> --output <fresh-directory> --resolution <saved-resolution>`. Uses only independent cached photographic depth/cameras for the raw-world structure; registered originals are comparison rows. It never promotes a model or claims completed Fusion. The standalone mesher's default normalization must not be mixed into raw-frame assembly; use its explicit `normalize_output=False` contract.

October 13 recovery controls: **Inspect & assemble → Use this surface** exports the selected registered original through the existing immutable cached job, without inference or assembly. A rejected reassembly retains the active model and offers its proposal for inspection. The route accepts `action=assemble` (default) or `use_candidate`; inspect `regional_fusion.decision`, not job completion alone, to identify successful assembly. Missing new decision metadata blocks automatic activation of a new cached result. The current development instance serves this checkout at 1420; backend-only refresh was verified with the desktop kept open. Packaged/release deployment is not implied.

Model-free targeted verification: `venv/Scripts/python.exe -m unittest tests.test_fusion_decision tests.test_fusion_patch_join tests.test_fusion_routes tests.test_fusion_buffers tests.test_fusion_integration tests.test_isolated_worker tests.test_fusion_input_ownership`; frontend: `node --test --test-isolation=none genie3d-app/tests/fusion-completion.test.mjs genie3d-app/tests/multiview-submission.test.mjs genie3d-app/tests/scene-memory.test.mjs`. The missing-weights route fixture now intercepts submit; a failed assertion must never launch a real model.

Restricted cached patch diagnostic: `venv/Scripts/python.exe scripts/diagnostics/fusion_patch_join_smoke.py --source <cache-directory> --output <fresh-directory> --preferred-source-id <registered-source-id>`. Requires saved buffer order and unchanged 768 MiB geometry reserve; resource-blocked attempts leave a report and nonzero exit. Never lower the reserve to manufacture a geometry pass. The zipper path has not passed real-car acceptance and is not the production default. Actual candidate-only endpoint diagnostic: `scripts/diagnostics/fusion_candidate_live_smoke.py` creates a new cached job, downloads its result and does not activate a UI version; supply identity/source-id/output explicitly.

Use the workspace root as the working directory unless stated otherwise. Commands below describe the existing project; dependency installation and hardware compatibility were not certified by this audit.

## Version control and recovery

Optional model installation: the picker download arrow and manager gear open the
model installer. Choose Download and install explicitly; phase progress is
indeterminate, not a byte percentage. Downloads continue when the dialog closes
while the backend remains running. Retry reuses completed Hub files. The local
POST/GET `/models/{model_id}/installation` API reports background state; completion
requires manifest-required files and indexed shards. Downloads never load models.
Klein9B also downloads/verifies its shared 4B tokenizer/scheduler/VAE components;
shared lookup uses the installed runtime model root. Completion verifies file
presence/shard completeness, not model quality or successful GPU loading.
Unknown models return404; missing/unsupported runtime returns409 before download;
one active download is allowed. Unsupported Mage cannot be installed for generation
until its runtime adapter is implemented. CLI `scripts/download_models.py --model ID`
shares this installer and runtime storage paths. Restarted backends forget job status,
but partial files remain for retry. No real download or GPU qualification was run for
this repair; focused checks: `venv/Scripts/python.exe -m unittest tests.test_model_downloads tests.test_model_installation`
and `node scripts/diagnostics/model_installer_verify.mjs` (synthetic API/browser).

October17 update supersedes the older checkout description below: TREE3 has an independent physical `.git`, on `codex/independent-recovery-20261017`. Current newer source was captured before dependency recovery; no source checkout/reset occurred. Physical local runtime/vendor/model directories replace the deleted shared junctions. [Recovery record](RECOVERY_2026-10-17.md) identifies source, private runtime/data backups, hash evidence and remaining qualification limits. Keep using Git Guardian; do not copy an older bundle over current working files.

The workspace root is a local Git repository on `main`. Review changes with `git status --short` and `git diff`; stage named files or bounded source directories instead of `git add .`. Root ignore rules exclude local `config.json`, credentials, weights, environments, datasets, generated output, logs, backups, user projects, and the nested upstream worktrees.

`Hunyuan3D/`, `TRELLIS/`, and `TripoSR/` have their own Git metadata and are not captured by root commits. Check and commit their changes from inside the relevant repository when intentionally changing vendor code. A local root commit supports diff/revert but is not an off-machine backup; configure a private remote separately before relying on it for disk-loss recovery.

Set `REBRICKABLE_API_KEY` in the process environment when legacy Rebrickable tooling needs it. Do not put the value back in `config.py` or any tracked file. Copy `config.example.json` to the ignored `config.json` and adjust local paths/settings as needed.

## Documentation only (no app/model imports)

```powershell
python scripts/agent_context.py check
python scripts/agent_context.py packet --topic overview
python tests/test_agent_context.py
```

## Frontend checks

Working directory: `genie3d-app/`. With installed Node dependencies:

```powershell
npm run lint
npm run build
```

The build runs TypeScript and Vite; it does not build the desktop Rust binary or validate CUDA inference. Scripts are sourced from `package.json`, not a generic framework template.

## Desktop launch

From the root, `.\launch.ps1` launches production; `.\launch.ps1 -Dev` launches development; `.\launch.ps1 -Build` requests a rebuild. Source edits no longer trigger an implicit build on ordinary launch; run `-Build` to use updated sources. Ordinary startup no longer sweeps processes or ports: Tauri starts and owns its Python child. `.\launch.ps1 -Kill` remains an explicit emergency cleanup command and does broadly stop `app` processes plus the port-8765 owner, so inspect process ownership before using that switch. `start_services.ps1` is now a Vite-only compatibility wrapper.

For Python hot reload, start uvicorn separately and set `GENIE_EXTERNAL_BACKEND=1` before starting Tauri. In this mode Tauri monitors health but never starts, restarts, or stops Python. Set `GENIE_PYTHON` to override interpreter discovery. Otherwise discovery checks bundled runtime locations, `venv/Scripts/python.exe`, then `python` on `PATH`. The status bar receives native supervisor state and bounded log lines while `/health` is unavailable.

Production expects an interpreter with installed dependencies, local model files, and a built `genie3d-app/src-tauri/target/release/app.exe` (or a working Rust/Node build toolchain). The current bundle configuration does not ship the Python/model stack; validate packaging separately. Do not infer Python/CUDA support from the old README's broad version claim.

## Genie3D Link phone intake

Companion / PWA 2.0: [remote pairing and qualification](REMOTE_PAIRING.md) adds a separate hosted code/QR/approval flow when release URLs are configured. Customers install no server/Docker software. Managed Node hosting configuration is prepared in the Companion repository; no public service or configured release has been deployed. Existing local Wi-Fi behavior is described below. The UI footer now uses a simple status and smaller copy-link fallback, with no port/API paragraph.

Open the Genie 3D home intake and choose **Send from phone**. Connect the phone to the same Wi-Fi and scan once. Pairing is remembered across Wi-Fi absence, page reopening and desktop restarts; opening the desktop home intake resumes the remembered listener. Keep Genie 3D open to transfer. The phone retries while visible and on foreground/online events. Navigation keeps the listener alive; bounded pending photos appear on return to home intake. **Forget phone** explicitly revokes access; clicking the QR resets pairing and revokes previously paired phones. Incoming photos enter the ordinary staging tray without starting generation.

Windows may show a firewall prompt the first time the executable opens its LAN listener. Allow access only on private networks. Guest Wi-Fi/client isolation, an active VPN route, or a firewall denial can prevent the phone from reaching the computer even when both devices show the same Wi-Fi name. The saved port is reused. Reserve the computer’s IP in your router for a stable home-screen link; if its IP changes, open pairing on the desktop and scan the current link. An occupied saved port is reported instead of silently changing the phone’s origin. Do not forward the port on a router and do not bind the Python API to `0.0.0.0`.

The phone page can be saved with the browser's **Add to Home Screen** or **Install app** action. Because direct private-LAN pairing uses plain HTTP, some browsers create a standalone shortcut rather than granting full service-worker PWA installation; transfer remains local and functional while the desktop listener is available. Plain HTTP cannot guarantee background execution or offline shell loading; reopening on reachable Wi-Fi restores access without another pairing.

Focused validation commands:

```powershell
cd genie3d-app
node --test --test-isolation=none tests/genie-link.test.mjs tests/multiview-submission.test.mjs
npm run build
cd src-tauri
cargo test genie_link --lib
```

## Backend tests

### Reconstruction memory lifecycle

Fast deterministic buffer verification (CPU only, fresh output directory required):

```powershell
.\venv\Scripts\python.exe scripts/diagnostics/fusion_buffer_verify.py --output output/verification/fusion-buffer-new-run
```

The runner waits for all children and returns nonzero on failed tests, geometry mismatch, insufficient measured savings, timeout or low memory. It saves `report.json`, source hashes and individual logs; compares 3/5/10/20 deterministic meshes in fresh processes and runs twelve focused checks including real geometry-kernel tests. Default fixtures gate settled private-commit savings, not full inference peaks. Two October 11 runs pass; see [verification record](tasks/2026-10-11-fusion-buffer-verification.md). Run without a memory cleaner during measurement. Do not interpret this as 20-photo/GPU/UI or pause/resume acceptance.

Aligned candidates now use lossless NPZ working buffers and a lazy `DiskMeshes` sequence; cached re-fusion also spills transformed candidates. Assembly preparation releases each loaded mesh/score array before advancing and does not retain the completed candidate set in its parent. Texture visuals, when present, use a GLB sidecar with exact geometry/UV arrays in NPZ. Buffers are additional artifacts inside the immutable reconstruction directory; do not treat them as a validated pause/resume manifest. The region-cut child assembles trimmed solids through a pairwise incremental union: the running accumulator still grows with the joined solid and native Boolean temporaries are kernel-owned, the 768 MiB RAM reserve is checked on every iteration, and joint photographic evidence still requires RAM. Focused checks: `venv/Scripts/python.exe -m unittest discover -s tests -p test_fusion_buffers.py`. See [buffer checkpoint](tasks/2026-10-11-fusion-disk-buffers.md).

Old-versus-current region-cut measurement: `venv/Scripts/python.exe scripts/diagnostics/fusion_cells_union_compare.py --output <new-dir>` runs the current `cut_cells` and the embedded pre-patch revision (verbatim from `git show HEAD:genie3d_api/fusion_patch_cells.py`) in isolated cadfit-runtime workers on identical cached synthetic boxes, comparing peak/settled worker RSS/private, elapsed time and output geometry (volume/area/bounds/watertight/components/ownership shares). It never edits the working tree and never lowers the reserve; below 768 MiB available RAM the workers abort at the reserve and the run reports incomplete. The replacement verification test is behavioral: `output/experiments/cadfit-runtime/Scripts/python.exe -m unittest tests.test_memory_fix_verification` (per-iteration RAM admission via mocked psutil; incremental-vs-one-shot batch Boolean equivalence). It skips cleanly outside the geometry runtime.

Fusion stage entries in `state.json` now persist `memory_before` before launching and `memory_after` after completion/failure, with per-process RSS/private bytes and system availability. Desktop-tree coverage is identified by `desktop_observed`; `incomplete` flags inaccessible/exited processes. A hard-killed coordinator may leave a running stage with only its before snapshot. Compare private bytes per PID across stages rather than adding shared RSS. Photographic evidence is released during serial candidate generation and reloaded from its existing disk cache for alignment. See the [iteration investigation](tasks/2026-10-10-fusion-iteration-memory.md); renderer allocation growth is still unresolved.

The older idle `/memory/clean` endpoint still calls Windows `EmptyWorkingSet`; its reported RSS reduction is not proof that private committed allocations were freed. The isolated-worker launch wait itself does not trim working sets. Compare private commit and system available RAM alongside RSS. A bounded first-step diagnostic exists at `scripts/diagnostics/hunyuan_memory_compare.py`; experimental flags record the investigated alternatives, not separate production modes. See the [comparison checkpoint](tasks/2026-10-09-fusion-single-memory-comparison.md) before running it.

Hunyuan 2.1 now uses the application-owned `hunyuan_memory.py` loader. DiT construction uses meta parameters, and each transformer block reads its unchanged FP16 weights from the local checkpoint only during its forward call. CPU buffers and device weights are released after use rather than accumulating CPU copies through sequential offload. This trades checkpoint I/O for bounded block residency. Existing API processes need a restart for their singleton loader; fresh reconstruction workers import the current source. The active backend was refreshed October 10. Focused numeric ownership check: `venv/Scripts/python.exe tests/test_hunyuan_memory.py`. A real five-photo DA3-to-Hunyuan handoff and 40-step/256 candidate export passed at 2.78 GiB peak tree RSS; full multi-candidate UI/512 acceptance remains unrun. Details are in the comparison task.

Viewport opening no longer computes unused boundary/component tables. Smoothing adjacency is allocated on first Smooth use and invalidated after geometry changes; viewing alone does not retain that table.

The API releases cached model owners before Fusion starts. Candidate model workers finish before aligned candidate meshes are loaded. Fusion waits cancellably for up to 15 seconds below a 1.5 GiB available-system-RAM launch reserve; its 768 MiB emergency guard remains enabled. These are minimum reserves, not measured stage peak requirements. Resource failures do not enter geometry-quality fallback generation. Worker errors report available memory after process cleanup. No working-set trimming or third-party memory booster is used.

Viewer previews own their GLTF loads and dispose resources on closure/switching, including late arrivals. Main viewport teardown releases scene resources and editor arrays. Model-free checks: `venv/Scripts/python.exe tests/test_isolated_worker.py`, `venv/Scripts/python.exe -m unittest discover -s tests -p test_fusion_input_ownership.py`, `venv/Scripts/python.exe -m unittest discover -s tests -p test_fusion_integration.py`; frontend: `node --test --test-isolation=none tests/scene-memory.test.mjs`. Native repeated-run private-commit/RSS/available-RAM measurement is still required; source tests do not prove peak-memory acceptance.

Existing standalone suites, run from root with the project environment when appropriate:

```powershell
.\venv\Scripts\python.exe tests/test_tiered_pipeline.py
.\venv\Scripts\python.exe tests/test_api_endpoints.py
```

These are not guaranteed lightweight unit checks: endpoint prewarm can start model loading; tests depend on imaging libraries, local images, and timing thresholds. Inspect selected tests first. Report test name, command, environment, outcome, and untested paths in the task record. Do not trigger downloads or GPU work merely to validate Markdown.

## Documentation maintenance

### Silent optional material stages (October29 investigation)

The original process set progress to93percent once without intermediate UV/atlas messages; see [investigation](tasks/2026-10-29-semantic-pbr-live-investigation.md). Revised source adds bounded UV work, heartbeat/counters and geometry checkpoint. Trained semantic inference is now installed/qualified in a separate owned CUDA worker; idle backend refresh retained the desktop. Full SUPRA reports setup required without heuristic substitution. Approved Windows feature enable completed without reboot; hypervisor/WSL remain inactive. Never interrupt jobs for deployment. Preview layer/pass count remains animation. See [contract/harnesses](MATERIAL_PIPELINE.md) for actual limits/downloads, color preservation, dense viewport and reopened textures.

Fusion-specific model-free checks are `venv/Scripts/python.exe -m unittest discover -s tests -p test_fusion*.py`, `venv/Scripts/python.exe tests/test_isolated_worker.py`, and `venv/Scripts/python.exe tests/test_project_transfer.py`. `scripts/diagnostics/fusion_benchmark.py --output <new-directory>` runs synthetic CPU fixtures. `fusion_real_smoke.py` is an explicit GPU diagnostic; use a fresh output identity and optional `--previous-state` to reuse matching work. Never treat cached CPU runs as full inference memory acceptance. The alternative provider uses the dedicated runtime and pinned lock in `scripts/diagnostics/`; do not install its dependencies into the app venv. See [Fusion acceptance record](GENIE_FUSION_PLAN.md).

For the October 8 build-first symbiosis slice, prefer the focused `venv/Scripts/python.exe tests/test_fusion_regions.py` checks. `venv/Scripts/python.exe scripts/diagnostics/fusion_regions_smoke.py --state <saved-reconstruction/state.json> --output <new-directory> --resolution 384` exercises regional fusion from cached registered candidates, without GPU inference. It preserves meshes, ownership maps and a report for user inspection. Do not launch the broad benchmark matrix by default; follow [the user's sprint contract](FUSION_SYMBIOSIS_SPRINT.md).

When source changes, `check` fails until its fingerprint baseline is reviewed. Update architecture, operations, or audit notes as needed, run `refresh`, then `check`. Review the generated diff when version control is available. Do not refresh reflexively to conceal drift. Runtime logs, configuration secrets, weights, outputs, and arbitrary historical task logs are excluded from packet construction.

## Desktop lifecycle diagnostics

Set `GENIE_LIFECYCLE_TRACE` to a local file path before launch for timestamped startup/close milestones and diagnostic application logging. Remove it after testing. The milestone file records no prompts or images; normal backend logs may contain runtime details and should not be copied into context packets. Build production through `npx tauri build --no-bundle`, or after `npm run build` use `cargo build --release --features tauri/custom-protocol`; plain `cargo build --release` alone does not select bundled frontend assets.

Targeted checks: `cargo test --manifest-path genie3d-app/src-tauri/Cargo.toml --lib` from root; `node --test --test-isolation=none tests/app-lifecycle.test.mjs` from genie3d-app. Neither substitutes for native edge-hover or active GPU generation checks. See the [repair record](tasks/2026-09-19-desktop-lifecycle-repair.md).

The desktop worker watcher avoids blocking Windows stdin reads (which can deadlock NumPy imports). Run `.\venv\Scripts\python.exe tests/test_desktop_runtime.py` for pipe/NumPy regression checks and `python tests/test_desktop_health.py` for import-free health checks.


### Optional CADFit mesh-only experiment

Use the dedicated Python 3.11 runtime at `output/experiments/cadfit-runtime`; never install CADFit into the application venv. Source provisioner: `scripts/diagnostics/provision_cadfit_source.py`; runtime lock: `scripts/diagnostics/cadfit-runtime-lock.txt`. Source and original meshes are preserved. The adapter copies pinned source into the new output directory and records compatibility patches there.

`venv/Scripts/python.exe scripts/diagnostics/fusion_cadfit_experiment.py --mesh <validated-existing.glb> --output <new-directory> --timeout 600`

The diagnostic defaults to one worker and cancels its process tree below 2048 MiB free system RAM. Windows has no per-operation SIGALRM timeout; the parent deadline bounds the entire run. An experiment is not successful unless STL, CadQuery program and IoU artifacts all exist. Output normalization is restored to the original mesh coordinates. CADFit output never replaces the reconstruction automatically. No bundled image generator is invoked.

Selective cached Fusion comparison: `scripts/diagnostics/fusion_regions_smoke.py --state <saved-state.json> --output <new-directory> --preferred-prior prior-1.glb`. This label is specific to the preserved van cache. General reconstruction preference is a source identity, not candidate index. `--method implicit` retains the earlier topology-changing experiment for comparison.

### Measured geometry-worker BLAS limit (October 12)

The disposable `fusion_patch_cells:cut_cells` worker now sets `OPENBLAS_NUM_THREADS=2` before imports. This does not change the parent environment, model workers, resolution, or RAM reserves. On the cached car, peak sampled private commit decreased from 1502.0 to 347.5 MiB; RSS remained roughly 270 MiB. This is committed-memory savings, not a claim of 1.13 GiB lower resident memory or fixed multi-candidate retention. Runtime was 4.25 versus 4.57 seconds in these individual trials. GLB and assembly-report hashes match exactly across unrestricted BLAS, two-thread BLAS and the actual application worker. The car still fails seam acceptance.

To reproduce with the existing comparison diagnostic, supply `--spec <saved assembly-cells.json> --blas-threads 2 --output <fresh-directory>`; omit the thread option for the inherited environment. Compare the same variant between reports. The old-versus-incremental geometry equivalence gate itself fails on the car and dense synthetic fixture; do not label that optimization fully validated merely because both variants completed. Evidence and exact next work are in [Codex continuation](tasks/2026-10-12-codex-memory-continuation.md).

### Reconstruction pressure and process ownership (October 12 repair)

Fresh worker launches still require 1.5 GiB available RAM. Active Fusion workers no longer die on a single physical-availability sample: worker_pressure.py permits low physical availability with Windows commit headroom and gives combined physical/commit pressure a 10-second grace. If commit measurement is unavailable, sustained physical pressure uses the same grace. Explicit Windows paging-limit errors remain failures. Geometry algorithm allocation checks are unchanged; this is not permission for unbounded allocations.

Every isolated Windows worker is assigned to a kill-on-close Job Object. Nested descendants inherit kernel ownership, so termination also covers children missed between process-enumeration polls. Existing psutil cleanup remains as fallback. Tests cover an unenumerated child, nested cancellation/crash and simulated paging-limit tracking failure. No claim of universal crash-proof cleanup.

Multi-photo intake/submission canonicalizes Genie Fusion and sends exactly one model_id. Its loading screen uses a static source image to avoid a continuously filtered compositor workload. The failed October 12 run recorded a WebView growing to 9.64 GiB private commit while three candidate models finished; the static preview is a mitigation pending a controlled real-generation comparison, not a proven diagnosis of the exact native allocation.

## Native FBX export

Use the rebuilt desktop app: Save & Export → FBX, choose filename/folder/units, then Export FBX. The current edited mesh is exported by Rust without a running Python export API. World placement is baked; static meshes, vertex colors, normals, UVs and base-color materials/textures are supported. Animation and additional PBR channels are excluded. Browser-only preview shows a desktop-required error. Existing running desktop processes must be reopened normally to load a newly built Rust command; do not restart an unsaved user session automatically.

Validation from `genie3d-app/`: `node --test --test-isolation=none tests/native-fbx.test.mjs tests/real-export.test.mjs`, then `npm run build`. The FBX test invokes `cargo test fbx_export --lib`, writes a fixture under `src-tauri/target/native-fbx-test/`, and independently reopens its Rust-generated bytes with Three FBXLoader, checking geometry, materials and embedded PNG content. It requires the local Rust toolchain/subprocess access. Build the self-contained desktop frontend with `cargo build --release --features tauri/custom-protocol` in `src-tauri/` (or `npx tauri build --no-bundle` from the app folder). Plain cargo release builds use the development URL in this repository. These tests do not establish interactive import acceptance in Blender, Maya, Unity or Unreal.

Optional actual DCC acceptance after generating the fixture: run your installed Blender executable with `--background --factory-startup --disable-autoexec --python-exit-code 1 --python genie3d-app/tests/verify-fbx-blender.py` from repository root. Blender 5.2.2 passes this fixture's normals/UV/colors/materials, centimeter-to-meter dimensions and decoded embedded PNG pixels. This is automated fixture acceptance; interactive testing on a user's full model in their target DCC remains separate.

### Two-mode release source (October17, qualification in progress)
Normal generation presents Hunyuan3D2.1 for one image and Fusion2.5 for multiple images. Developer Tools has a session-only legacy-generation switch for former selectors and candidate inspection. Restoring project photos/browsing saved assets does not create an edit; adding photos, renaming and sculpting still do. Frontend build and24 focused checks pass. The fresh eight-photo Lancia run completed in47.4min, exported/reopened120075vertices/240262faces and looks plausible in six views;8028 vertices changed automatically. Memory target failed (240MB minimum free), so this is not optimized laptop acceptance. Self-contained project/GLB/preview are in `output/verification/lancia-fulvia-20261017-a/`. Installer runtime/model downloads and exact conversion pass; native launch/inference/uninstall qualification remains active. [Build/layout](../../scripts/distribution/README.md). Acquisition/qualification helpers retain original photo/mask pairs and immutable submission identities; use --watch to reconnect, never resubmit the same case.

October22 expanded-view policy: expanding Media Library or Projects temporarily collapses the left panel; close/Escape/back restores the prior requested sidebar state after the last expanded view exits. Save & Export shares this policy. Future expanded menus use `useExpandedView` rather than manually toggling navigation. Hover previews remain mounted but hidden during expanded views. No app/backend restart required for frontend development updates; packaged build replacement not performed.

October22 expanded search: Media Library/Projects toolbar search filters names case-insensitively and trims surrounding spaces. Clear restores all matching entries; sort/list/grid remain available at right. Media query only affects expanded view; project query is shared with existing sidebar project search. Future expanded browsers use ExpandedViewToolbar for the same layout.


## Desktop and installer branding

The canonical app icon is `genie3d-app/src-tauri/icons/app-icon.svg`, the user's halftone sphere artwork. Keep this icon for future installer versions. Tauri's existing `bundle.icon` references generated desktop PNG/ICO/ICNS files; `bundle.windows.nsis.installerIcon` and `uninstallerIcon` explicitly use `icons/icon.ico`, inherited by the installer-test override. Regenerate desktop assets with the installed Tauri CLI `icon` command when the approved source changes. New app/installer builds are required to embed changes; existing installed executables are unchanged. Validate the setup executable, installed shortcut, running window/taskbar and uninstall icon on the next Windows installer qualification. An MSI file's generic Windows package association icon is separate from the installed app branding. [Task/evidence](tasks/2026-10-22-desktop-app-icon.md).

October22 desktop icon: native app and installer/uninstaller icon assets now derive from the final supplied SVG in `genie3d-app/src-tauri/icons/app-icon.svg`. The Dev shortcut references the regenerated ICO; running applications pick up compiled icons after their next normal restart. Separate Genie3D Link companion branding retained. [Source and regeneration](../../genie3d-app/src-tauri/icons/README.md), [task/evidence](tasks/2026-10-22-desktop-icon.md).
