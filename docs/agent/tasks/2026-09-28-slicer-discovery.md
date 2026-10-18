# Slicer discovery and handoff
- Status: complete
- Owner: /root
- Goal: detect installed Creality Print and make slicer discovery, preference, and handoff truthful and recoverable.
- Scope: slicer_manager.rs, command registration, project store, SendToSlicerPane, focused tests/docs. Preserve unrelated pending edits.
- Evidence: Windows uninstall registry identifies Creality Print 7.0 with executable DisplayIcon; current code only probes fixed paths including 5.0. Remember checkbox is memory-only; format label is hardcoded 3MF despite Creality using STL.
- Decisions: registry + bounded version-directory discovery, explicit native executable browse with validation, rescan, persisted custom paths and preference, accurate file-format descriptions. Never start printing or change slicer profiles.
- Validation: pending Rust/frontend checks and actual local detection. No user model launch without a suitable verified export.
- Next: implement discovery and UI; logical Git Guardian checkpoint after coherent validation (no mixed-tree commit).


## Validation checkpoint
- Native tests: 2 fixture/parser tests pass; explicit read-only local detector test passes and finds Creality Print 7.0 plus PrusaSlicer. No slicer was launched.
- Frontend: 7 preference/export tests pass, covering persisted selection, manual path registration, cancellation/error preservation, verified export and launch errors.
- TypeScript/Vite build passed before final small shortcut/preference edits; final repeat pending.
- Changed native command registration and slicer manager, store, SendToSlicerPane, ExportSuccessPane and Send handler. No model/runtime lifecycle changes or downloads.
- Full native picker UI and opening a model in the external slicer remain unverified. Dev restart recompiles native changes; normal production launch requires -Build.
- Logical milestone ready for Git Guardian checkpoint; no mixed-tree Git mutations performed.

## Completion
- Final TypeScript/Vite build PASS (existing manifold/chunk warnings only); focused diff check PASS.
- Context check PASS: 179 source fingerprints.
- Native discovery verified on actual machine; no running test processes remain. Restart with launch.ps1 -Dev to compile and load new native commands.
