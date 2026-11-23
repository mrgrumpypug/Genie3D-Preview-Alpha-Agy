# Batch character sheets

- Status: implemented; real 3D qualification pending hardware headroom
- Owner: Codex (character-sheet task)
- Goal: automatically split uploaded neutral-background character sheets, review/correct regions, generate separate models through existing batch scheduling.
- Acceptance: supplied sheets produce 9/6/6/5 complete subjects; original preservation, editable regions, preparation integrity, retry safety and existing batch regressions.
- Scope: batch sheet detection/review/provenance and focused diagnostics. Prompt sheet generation, fusion, rigging and scheduler redesign excluded.
- Baseline: main with extensive pre-existing concurrent modifications, including batch review, server, worker dependencies and documentation. Preserve all unrelated work.
- Owned files: new sheet modules/tests; narrow integrations in batch review/preparation/API/routes/worker. Re-read shared files before edits.
- Decisions: automatic detection plus review; turnaround views remain separate models; tandem default and existing guarded parallel retained.

## Checkpoints

- Read mandatory safety, state/index, handoff/latest updates, batch contract, workflow and relevant segmentation/GPU ownership source. Overview packet exceeds repository's size ceiling; retrieved batch topic directly.
- Existing prepared subjects must match their original input dimensions; sheet children will use matching cropped source/mask, retaining shared full-sheet provenance.
- Added bounded raw foreground/layout detector, image limits/orientation and an exclusive-arbiter API endpoint. Existing automatic SAM's single-mask scoring remains unchanged.
- Added serial detection, lazy crops/OPFS retention, empty-mask/dimension validation, original-sheet region editor, numeric/pointer correction, include/remove/add/keep-one/redetect, cancellation and stale-response suppression. Unchanged regions retain manual masks; omnibox re-entry retains all children.
- Added content-addressed sheet intake, stable child UUID uploads, staging/receipt verification, crash-retry recovery and sheet provenance in normal child archives. Threaded decode workers finish before cancelled request cleanup. Scheduler/admission unchanged.
- Real live segmentation diagnostic produced expected9/6/6/5 boxes;26per-region cutouts have nonempty masks and were visually inspected as four contact sheets. Correct characters/poses/antennas retained; captions and decorative effects removed. These used existing live segmentation endpoint and new layout function; long-lived API has not loaded new routes yet.

## Validation

- PASS: frontend build (`npm run build --prefix genie3d-app`), existing chunk-size/manifold externalization warnings only.
- PASS:29frontend checks (`node --test --test-isolation=none genie3d-app/tests/batch-sheets.test.mjs genie3d-app/tests/batch-review.test.mjs genie3d-app/tests/batch-processing.test.mjs`). OPFS test sandbox updated to supply browser File constructor; verified filename preservation.
- PASS:45backend checks (`venv/Scripts/python.exe -m unittest tests.test_batch_prepared tests.test_batch_processing tests.test_batch_sheets tests.test_generation_lock_ownership`). Initial sandbox attempts failed due Windows temp-directory ACLs; approved unsandboxed rerun passed. Geometry is substituted in child packaging unit tests, explicitly not inference qualification.
- PASS: actual React workspace/editor browser fixture (`node scripts/diagnostics/batch_sheet_ui_verify.mjs`), synthetic images/intercepted API, automatic split/crop readiness/numeric edits/exclusion/pointer addition/cancel/redetect/keep-one/narrow dialog; no page errors. Screenshots inspected. Initial sandbox spawn EPERM resolved with approved run.
- Real foreground and cutout artifacts stay local under output/verification/batch-sheets-a and batch-sheets-cutouts-a. No private images committed or included in context notes.
- Live capacity:5,887MiB available RAM,4,096MiB worker envelope+2,048MiB reserve, estimated_capacity0. No new real 3D job dispatched, no admission bypass, no parallel qualification enabled.
- Repository context check FAIL: broad pre-existing and current source-fingerprint/index drift. No broad refresh that could endorse other agents' work.

## Next action

Normal API restart and native delivery must be coordinated with other active material/UI work. This task did not restart user processes. When hardware capacity admits work, run the supplied-sheet tandem batch, inspect/save/open child models, then qualify parallel only on capable hardware. No pending worker is owned by this task. Prompt-to-sheet generation remains excluded.

## Recovery

Current main has concurrent unrelated modifications. Do not reset or broadly stage files. The source changes are coherent; request a Git Guardian safety snapshot after final checks. Private diagnostic images remain ignored local artifacts.

- Recovery checkpoint confirmed: Git Guardian snapshot9ba9a5acbca983402d8094f6fd784e7ab19d0989 at refs/autosave/batch-character-sheets-20261029. Scoped diff whitespace check PASS. No task-owned processes remain.
