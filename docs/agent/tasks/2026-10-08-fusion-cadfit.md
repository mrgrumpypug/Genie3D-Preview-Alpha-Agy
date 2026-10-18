# Candidate-1 preservation, seam repair and isolated CADFit experiment

- Status: checkpointed implementation; overall Fusion sprint remains active
- Owner: Codex /root
- Updated: 2026-10-08
- Objective: continue checkpoint `32dca4c` using the user's Fusion + CADFit brief, preserve preferred cached candidate 1, improve selective fusion/topology, and try CADFit on existing valid meshes in isolation. Multi-image reconstruction remains core MVP scope; no Hunyuan 2mv.
- Scope: licensing follow-up README; Fusion selection and repair; isolated CADFit adapter/runtime and reproducible local comparisons; focused checks and checkpoints. Preserve all original meshes and prior failed experiments. Do not change unrelated app/library work or launch/stop the running app.
- Baseline: Guardian snapshot `5564055bb2db5e804258669a666d6bd15e064bae`, ref `refs/autosave/fusion-cadfit-before`.
- Source brief: user-supplied Fusion Symbiosis + CADFit document. User's live instruction supersedes its licensing-audit sequencing: defer licensing investigation, keep notices in [licensing README](../../licensing/README.md), focus on engineering.
- Deadline intent: meaningful working results today; no unsupported delivery or quality guarantee.

## Decisions

- Candidate 1 means the preferred mesh labelled candidate 1 in the October 8 comparison, not a universal second-index rule for arbitrary objects. Preserve its identity explicitly in the van experiment.
- CADFit should consume existing watertight meshes; never invoke its bundled image-to-CAD/Hunyuan generator. Keep full-resolution originals and fitting proxies separate.
- Current regional proposal is not an accepted improvement. A failed proposal must not replace the preferred valid base.

## Validation / checkpoints

- Read current task/source and attached brief. Existing first-slice output has open boundaries and 40 components; no print-ready claim.
- Preferred cached candidate 1: 34,084 vertices / 68,168 faces, oriented closed single component. Candidate 0: two components. Previous implicit prototype: 40 components/open boundaries, rejected.
- Implemented default selective donor projection (`fusion_selective.py`), retaining face connectivity and base identity. Incident triangle altitude bounds fixed distortion of tiny triangles. Sources with repeated identities cannot inflate support. API/server/job forward and persist optional `preferred_source_id`; explicit source preference participates in candidate generation and ordering.
- Cached experiment `output/verification/fusion-candidate1-altitude-20261008`: accepted small corrections on 781 unique vertices across two passes; all four evaluated silhouettes unchanged. Median relative depth residuals: .0181689→.0181051, .0155587→.0155177, .0331745→.0330565, .0216082 unchanged. One closed component, zero boundary/nonmanifold edges, 1.88 s, sampled RSS 388,964,352 bytes. Result and fixed-camera comparison saved. Visual comparison remains nearly identical. This is a conservative interim repair, not completed topology-changing fusion or high-resolution generation.
- Seven focused tests pass (`venv/Scripts/python.exe -m unittest discover -s tests -p test_fusion_regions.py`, outside sandbox after temporary-directory permission failures). Covers preferred-source routing, successful donor correction, duplicate-support rejection, old implicit fixture/cancellation. No GPU inference, texture or broad benchmark run this task.
- CADFit pinned commit `227a7acdc6972c646859d7e12da279e6e4ae2789`, source hashes and Python 3.11 runtime lock preserved. Imports passed in isolated runtime. No application dependencies changed.
- Initial full candidate-1 CADFit run reached final stage in 286.5 s but failed on Windows SIGALRM. It also exposed trimesh entity API mismatch. Sampled process RSS reached 6.50 GB and available RAM only 13.6 MB: memory acceptance FAILED. Do not repeat that unguarded configuration.
- A guarded retry stopped at the 2 GiB free-RAM threshold after 21.1 s. Investigation found contour extraction silently starts 30 workers, ignoring the upstream inner-worker setting. Compatibility copy now records three patches: correct entity vertices argument, Windows total-process-tree deadline in place of unavailable per-operation SIGALRM, contour default reduced to one process. Upstream files remain unchanged.
- Final bounded run: `output/verification/cadfit-selective-single-worker-20261008` completed translation/revolve analysis and reached greedy reconstruction, then timed out at 600.289 s. No final STL/program/IoU triple; CADFit is NOT an accepted result. Patched Windows path passed the previously failing SIGALRM stage. Sampled peak process-tree RSS 1,027,747,840 bytes; minimum available system RAM 4,265,181,184 bytes. Parent timeout terminated the experiment tree. Original input, sketches, analysis and fitting intermediates preserved; automatic stage resume is not implemented yet.
- Exported selective result reloads as an oriented watertight single component (34,084 vertices / 68,168 faces). Self-intersections and physical scale remain unmeasured.
- Syntax parsed five changed routing/adapter files. `python scripts/agent_context.py refresh` then `check`: PASS (212 source fingerprints). These are not runtime quality acceptance.
- Guardian milestone snapshot: `ff25f7df560bdf8a7d796547569263ec9ee4e5cc`, ref `refs/autosave/fusion-cadfit-selective`; final outcome documentation checkpoint follows.

## Next action

Next engineering slice: continue from saved CADFit translation/revolve artifacts with explicit validated stage resumption, rather than repeating preprocessing; retain one worker and free-RAM guard. Final fitting/runtime/geometry acceptance remains open. For core Fusion, build larger coherent detail/part transfers and actual higher-resolution candidates without replacing the preferred base with fragmented topology. User visual acceptance, higher-resolution GPU runs, fresh texture/export integration and varied-object acceptance remain unrun. No Hunyuan 2mv detour; no licensing audit during this sprint.

## Files in this milestone

`fusion_selective.py`, `fusion_regions.py`, `fusion_engine.py`, `server.py`, `gen_runner.py`, `fusion_cadfit.py`, `isolated_worker.py`, `tests/test_fusion_regions.py`; diagnostic source provisioner, CADFit runner/runtime lock and cached Fusion runner; maintained Fusion plan/sprint, operations, state/index, licensing README and changelog. Existing unrelated app/library changes were not edited.
