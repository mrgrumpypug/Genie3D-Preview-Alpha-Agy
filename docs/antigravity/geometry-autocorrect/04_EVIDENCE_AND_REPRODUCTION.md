# Evidence ledger and reproduction runbook

All measurements below are recorded Stage5j evidence. This documentation handoff checks references and bindings; it does not rerun the full geometry suite or claim new quality acceptance.

During handoff preparation, read-only checks verified all 35 active recipe-code hashes, 747 frozen fixture assets, 96 reused audit payload files, the native executable and ten normalized implementation/profile blobs against their pinned evidence. The fixture/report hashes and the aggregate outcome counts also match. See the [handoff baseline-binding receipt](../../../output/verification/geometry-autocorrect-antigravity-handoff-20261113/full-baseline-binding-check.json). This is a new integrity check of existing evidence, not a new geometry experiment.

## Git and working-tree position

Original workspace: C:\Genie3D_TREE3_TEST.

- Shared branch: main.
- Shared HEAD at handoff start: 95886d34963308a02ea9a70dd15aa0dedfef06c7.
- Shared index SHA256 at handoff start: 4066b1d9f7f7bef0eaadda9d176f4ea969ada152b730d8de289e07c9115af35a.
- Stage5j final private ref: refs/autosave/surface-v3-stage5j-20261113.
- Stage5j final commit: 4d08b7a4109837821b31cb78f0e806faa951ec7f.
- Its source-v2 parent: a049d8c1500d47d178a8abd8988f93eafc7bc35c.
- Earlier source-v1 checkpoint: a057ce7a97349403a1999ed96e4bd3e1805fc220.

The checkout contains extensive unrelated modifications and untracked source. The private ref preserves a coherent milestone without replacing the shared branch/index. Do not assume an untracked file is disposable or that an ordinary shared-index diff correctly describes private-checkpoint-only paths.

The [Stage5j final receipt](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/final-checkpoint.json) binds 19 owned files at that milestone. Later maintained-document changes are expected; verify the frozen implementation/profile blobs separately. The checkpoint is local preservation, not proof of remote backup or publication.

Read-only examples:

    git status --short
    git branch --show-current
    git rev-parse refs/autosave/surface-v3-stage5j-20261113
    git hash-object --path=genie3d_api/surfaces/path_clearance_v3.py genie3d_api/surfaces/path_clearance_v3.py
    git rev-parse refs/autosave/surface-v3-stage5j-20261113:genie3d_api/surfaces/path_clearance_v3.py

The last two hashes should agree for an unchanged normalized source file. They are more informative than a misleading deletion shown when the shared index does not track that path. Never respond with reset/restore/clean.

## Authoritative final fixture and report

- [Fixture-b manifest](../../../output/verification/surface-v3-stage5j-fixture-20261113-b/fixture.json), SHA256 20cdc3b19a6c69692dbd99d85c658339d3edb862be450d471c2b2f975a9f0bc9.
- [Final-b report](../../../output/verification/surface-v3-stage5j-final-20261113-b/report.json), SHA256 f3a0444736dd21b7dedea2976db9103460dd042fe462ddc8262d15a6f920728d.
- [Measured human-readable report](../../agent/SURFACE_V3_STAGE5J.md).
- [Final delivery checks](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/delivery-checks.json).

The manifest binds active code, assets and the native executable. The v2 resumer verified 706 reused files and all eight original control geometries. The independent reuse bridge binds 86 fresh-case files and 20 retained source/candidate arrays to earlier evidence.

Final-b replays 24 retained typed path receipts, then reruns fresh qualification. It does not freshly author the retained candidate geometry or rerun its old endpoint audits.

## Independent proof receipts

- [Integer-dyadic certificate verification](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-certificates.json): 60 paths, 1,741 certified frontier pairs, 1,745 witnesses, maximum dyadic depth 2; 11 unproven pairs belong to rejected negative controls.
- [Separately recomputed retained certificates](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-retained-certificates.json): 24 precision paths and 1,734 witnesses, rebound into the final aggregate by exact report hashes.
- [Fresh geometry reconstruction](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-fresh-geometry.json): 72 native author fields, six edited proposals, two identities, native stencil/derivative/frame/transport and cohort checks.
- [Fresh quality arithmetic](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-fresh-quality.json): all eight identity/edit rows and both area-sampling densities.
- [Native audit payload bindings](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-audit-bindings.json): exact mesh/native/report correspondence for 20 new final audits and eight reused fresh input/truth audits.
- [Fresh source-only options](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-fresh-source.json): 36 original/curvature-frame source-fit options, originally bound to fixture-a.
- [Reuse bridge](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-reuse-bindings.json): connects the source-option and retained-geometry checks to byte-identical fixture-b inputs.
- [Retained geometry reconstruction](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-retained-geometry.json): 144 retained field records and the older native/evaluator evidence.
- [Unchanged other qualification gates](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/gate-equivalence.json).

A native field record, a full-mesh audit, a numeric coarse-cage evaluator comparison and a temporal certificate are different units. Do not add them into a single verification count.

## Audit freshness

Final-v2 fresh qualification has 20 new full-mesh audit records: four source and sixteen canonical/Float32 candidate audits. Eight fresh input/truth audits were produced during fixture-a construction and reused. Thirty-two retained Stage5i audits and 24 retained numeric cage comparisons are explicitly reused. Fresh qualification adds 12 new numeric cage comparisons.

Seventy-two fresh author fields contain 38 newly evaluated edited cages and 34 exact C0 basis copies. Four additional first-run identity audit records remain in failed run-a and are not counted as final-v2 audits.

## Assets and precision

Retained cases are panda-body, car-hood, a-dev-73129 and b-held-429293. Fresh cases are a-fresh-617381 and b-fresh-902117.

The authoritative real originals remain local:

- [Panda original](../../../output/verification/surface-image-benchmark-20261107-a/panda/surface/original.glb), SHA256 8cd0f4c9c634b9361d500e7eacf1c2a3ec88d85ff6a866919568dfc6e53fb026.
- [Car original](../../../output/verification/surface-image-benchmark-20261107-a/car/surface/original.glb), SHA256 9d8e06f1a5b954aca5531a45678bf8736ec9fa039d24afedcb8f61f03416378b.

GLB positions are actually rounded Float32. Keep NPZ canonical arrays distinct from exported/loaded GLB arrays and preserve source indexing. A Float64 margin can disappear on export. Photos, references and user assets are local evidence; this handoff does not authorize uploading them to another provider.

The current native executable is output/experiments/surface-rebuild-build/Release/genie-subdivision.exe, SHA256 6e30b0c79e836a616155dda8bfa85154d9efeca7f81e808874f5b5d49d341e63.

## Tests

[Full recorded test receipt](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/tests.json): 247 tests passed in 1930.814 seconds, including 14 new clearance tests. [Supplemental receipt](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/supplement-tests.json): four diagnostic tests passed in 7.213 seconds.

A targeted future run is:

    .\venv\Scripts\python.exe -m unittest tests.test_surface_path_clearance tests.test_surface_path_controls

A broad future selection is:

    .\venv\Scripts\python.exe -m unittest discover -s tests -p "test_surface*.py"

The discovery command is a proposed current-checkout regression invocation, not a recovered exact command for the historical 247-test run. Record the actual selected count and result. Imported/inherited test cases can affect counts. Do not label a run 251 merely to match the report.

Useful domain test modules include test_surface_v3_analysis, test_surface_intent, test_surface_autocorrect, test_surface_organic, test_surface_organic_family, test_surface_representation, test_surface_fidelity, test_surface_assembly, test_surface_atlas, test_surface_refined_atlas, test_surface_regularized_atlas, test_surface_detail_atlas and test_surface_edited_detail.

Use focused tests while editing; run the appropriate broader regression set after coherent changes. Never use launchers to check documentation.

## Reproduction

The [main diagnostic](../../../scripts/diagnostics/surface_v3_path_clearance_verify.py) can freeze a genuinely new output directory and then run it. The [v2 resumer](../../../scripts/diagnostics/surface_v3_path_clearance_resume.py) uses explicit verified source reuse from the preserved fixture-a/run-a and then reruns fresh qualification.

Example commands for a deliberate rerun, using fresh directory names:

    .\venv\Scripts\python.exe scripts/diagnostics/surface_v3_path_clearance_resume.py freeze --output output/verification/surface-v3-stage5j-fixture-REPLAY_UNIQUE
    .\venv\Scripts\python.exe scripts/diagnostics/surface_v3_path_clearance_resume.py run --fixture output/verification/surface-v3-stage5j-fixture-REPLAY_UNIQUE --output output/verification/surface-v3-stage5j-final-REPLAY_UNIQUE

Replace the unique names before executing. These scripts require their pinned historical local evidence. They do not download missing baselines or independently restore another computer. Never overwrite existing output directories, and verify worker ownership before retrying an interrupted run.

The [independent verifier directory](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/) contains scripts and receipts. Several scripts deliberately point at the frozen final-b run. Read them before reusing them on a new experiment; create a new verifier/receipt rather than silently changing old evidence.

## Preserved failures and review

[Run-a failure](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/run-a-failure.json), [control amendment](../../../output/verification/surface-v3-stage5j-controls-20261113-a/results/report.json), [verification-writer revision](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/independent-checker-revision.json) and original source-a snapshots remain available.

The reviewed final figures are [clearance frontiers](../../../output/verification/surface-v3-stage5j-review-20261113-c/retained-clearance-frontiers.png), [fresh quality](../../../output/verification/surface-v3-stage5j-review-20261113-c/fresh-deformed-quality.png) and [temporal controls](../../../output/verification/surface-v3-stage5j-review-20261113-c/temporal-witness-controls.png). The separate [inspection receipt](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/review-inspection.json) completes the generation-time review manifest.

## Runtime and documentation checks

Final-b took 1661.959 seconds. Sampled process-tree RSS peaked at 700,411,904 bytes; minimum reported available RAM was 108,351,488 bytes; reserve zero, telemetry errors zero. This includes retained receipt replay plus fresh qualification, not a cold end-to-end build.

Initial source/input construction took 767.719 seconds. V2 verified reuse took 57.249 seconds. These phases and reused evidence must stay distinct.

The [context disposition](../../../output/verification/surface-v3-stage5j-20261113-checkpoint/context-disposition.json) records exit 1: 266 source drifts, comprising 262 inherited and four scoped source/test files, plus a stale generated index. No other errors were present then. Do not broadly refresh unrelated fingerprints to manufacture a passing check.
