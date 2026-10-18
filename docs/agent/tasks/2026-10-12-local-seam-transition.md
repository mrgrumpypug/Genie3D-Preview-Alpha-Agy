# Local seam transition prototype

Owner: Codex /root. Status: active.
Objective: reduce artificial cut transitions in cached complementary car assembly while preserving source detail away from joins.
Scope: new fusion transition module, focused fixture, cached diagnostic and documentation. No changes to source photos, existing artifacts, frontend/sidebar or model settings. Experimental proposal only until photographic and geometric checks pass.
Decision: locate generated planar cap faces from recorded cell planes, constrain changes to a narrow intrinsic neighborhood, pin source interiors, and retain the original version. This is a transition repair of the already assembled topology, not CADFit, a new evidence source or a complete adaptive patch-ownership implementation. Do not claim success merely because cap faces are no longer planar.
Acceptance: unchanged vertices outside local band; bounded displacement and no flipped/degenerate triangles; before/after held geometry/photographic measurements and rendered views. If the car cannot pass, preserve both and record actual failure.
Next: implement bounded local fairing proposal and evaluate cached geometry without GPU regeneration. Prior memory milestone checkpoint 2e377085783e226e1dd91e2464caca137a1461e7 preserves current tree.

## Checkpoint
- Implemented experimental fusion_transitions.py and scripts/diagnostics/fusion_transition_smoke.py. Two focused tests pass; both modules compile. No production dispatch or frontend change; proposal cannot claim acceptance without photographic and visual checks.
- Real car trial stopped at the unchanged 1.5 GiB admission guard before loading inputs. Available RAM rechecked at 0.90 GiB. No trial process left running.
- Read-only ownership observation: llama-server.exe PID17392 belongs to LM Studio backend, ~9.4 GiB private committed; pyrefly.exe PID24472 belongs to Antigravity extension, ~3.6 GiB private committed. These are not RSS and do not alone explain all physical pressure. No unrelated processes stopped. User asked to close unused apps; answer pending.
- Resume command (output does not yet exist): venv/Scripts/python.exe scripts/diagnostics/fusion_transition_smoke.py --source output/verification/cells-production-blas2-20261012 --evidence "C:/Genie3D hunyuan v2.1/output/81561969-9cc1-4e21-af85-44af1a7fb22a.reconstruction/evidence.npz" --output output/verification/local-transition-car-20261012
- Next: run with stable headroom, verify evidence identity, inspect report and neutral before/proposal images. Reject harmful or merely cosmetic changes. Current prototype preserves topology and does not replace the complete adaptive patch graph. No visual improvement verified yet.

## Actual car evaluation after user freed RAM
- Headroom 8.87 GiB; both trials completed, no inference needed. First solver hit 120-iteration limit; corrected with column equilibration and explicit rejection of unconverged solves. Conditioned run converged in 47/50/48 iterations. Three focused tests pass including preservation on solver failure.
- Conditioned report: output/verification/local-transition-car-conditioned-20261012/report.json. Source identities verified. 4,415 vertices changed inside the band; exterior unchanged, movement <=0.6% object span.
- Objective 0.1574840 -> 0.1573260; worst silhouette decrease 0.0173 percentage points, worst depth residual increase 0.745%. Existing photo gate passes; observed coverage slightly declines 7.9107% -> 7.8966%. These are cached DA3/camera-relative measurements, not ground-truth fidelity or measured repeat-run superiority.
- Visually inspected before/proposal contact sheets. Sharp cross-body joins remain obvious; the repair does not yield an acceptable asset. Reject for deployment despite numeric photo-gate pass. No app routing changed, original remains intact. Added explicit visual review artifact.
- Conclusion: local fairing is insufficient for these mismatched cell boundaries. Do not tune smoothing strength repeatedly. Next geometry milestone must select/align compatible overlapping patches and replace transition topology, rather than relaxing the gate or polishing exposed planar caps. The complete adaptive patch plan remains the target.
