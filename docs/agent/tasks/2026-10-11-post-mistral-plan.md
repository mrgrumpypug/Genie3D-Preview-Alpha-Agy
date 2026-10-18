# Post-Mistral continuation plan

Owner: Codex /root. Date: 2026-10-11. Status: planning complete; implementation below is proposed.

Objective: recover useful interrupted work without repeating broad investigation; deliver visible photographed-car improvement through short, durable work packages.

Scope of this task: read current changes, verify one claimed check, maintain this plan and shared discovery notes. No application changes, launches or inference. Preserve other agents' edits, including ProjectHubContent.tsx. Mistral's task remains its historical record.

## Findings from current source

- Mistral replaced a list of trimmed solids with sequential pairwise union in fusion_patch_cells.py. This is a plausible peak-memory optimization, not demonstrated resolution of the reported memory problem.
- The accumulator grows with assembled geometry; Boolean intermediates and possibly deferred native evaluation also need measurement. Two input handles do not imply constant memory or prove the claimed 200–400 MiB saving.
- Assembly happens after candidate generation. This patch alone cannot explain declining headroom between generation candidates or large renderer private commit.
- The 768 MiB guard is restored numerically, but moved from each iteration to only before the loop. Restore ongoing admission checks as part of patch review.
- Verified now: `venv/Scripts/python.exe -m unittest tests.test_memory_fix_verification` FAILS. It forbids `batch_boolean`, which the new code calls with two inputs. Source-string checks do not establish release or geometry equivalence.
- Mistral reports three synthetic geometry tests passing with a temporarily lowered guard. That is not unchanged-guard production acceptance or real-car visual acceptance. Buffer verification exercises prior disk-buffer work; it does not measure this Boolean change.
- No completed real multi-candidate car run or renderer ownership diagnosis is established by the new notes. No runtime improvement claimed here.

## Delivery sequence

1. **Finish the interrupted patch review.** Preserve snapshot; read exact current diff. Reinstate per-iteration memory/cancellation checks. Replace the brittle source-string test with a focused behavioral check. Compare old/new assembly in isolated workers using identical cached inputs: peak private/RSS, elapsed time, output components, surface/seam changes. Explicitly evaluate whether native Boolean operations retain inputs. Keep the optimization only with useful measured results; do not lower production reserves. Deliverable: reviewed patch plus a small before/after report, not a system-wide RAM-fixed claim.
2. **Show a car improvement using saved candidates.** Reuse existing DA3 evidence and Hunyuan 2.1 meshes without regeneration. Inspect alignment and ownership at the headlights/front first. Compare registered candidates, existing assembly and one revised output under identical lighting/cameras. Preserve detailed patch interiors; repair only mismatched transition bands. Planar cuts and broad smoothing are not the target. Stop after one bounded geometry change and present saved GLB/comparison with defects identified. Use the adaptive patch plan as the architectural target; do not attempt its entire implementation in one session.
3. **Resolve the remaining memory owner with one controlled trace.** Read current processes/headroom first. Attribute API, worker descendants, renderer and GPU separately at stage boundaries. Compare equivalent cached preview interactions with a static-view control if renderer growth recurs. Scope each fix to an observed owner. A blocked launch is a reported blocker, not a reason to repeat synthetic tests or relax guards. Do not kill unrelated applications.
4. **Generate higher-resolution candidates only when needed and admitted.** Preserve selected settings, fixed sources/seeds and sequential inference. Save and validate each completed candidate before the next. Reuse valid completed artifacts after interruption. Demonstrate the actual multi-candidate run; synthetic 20-photo checks do not substitute for it. Do not silently promise mid-denoising resume or raise the four-global-candidate cap.
5. **Deploy the accepted geometry path and inspect export.** Verify the running app actually uses the new revision; preserve existing mesh versions. Reopen textured GLB and compare several views. Keep print repairs separate. Add CADFit only afterward as a reversible regional proposal with a demonstrated real-car benefit, not blanket smoothing.

Cached geometry work may proceed before full inference-memory acceptance if its own memory reserve is satisfied. This prevents the whole visual milestone being held behind another broad memory project. Licensing stays delegated; no Hunyuan 2mv detour or quality reduction.

## Context-cutoff-resistant work contract

- One fresh agent session gets one numbered work package, explicit allowed files and one deliverable. Do not hand it the whole project history.
- Read AGENTS.md, shared handoff, latest updates, this plan and the relevant task/source only. The overview packet currently exceeds its 24,000-character budget; use targeted reads rather than expanding it.
- Before any long test and after every coherent edit, save a short task checkpoint: changed files, what is proven, failed checks, exact next command, output location, and owned live PIDs if any. Append a concise shared update. Checkpoint completed milestones with Git Guardian.
- Use roughly 30–45 minute work packages or one meaningful patch/result, whichever comes first; renew context early rather than rely on automatic compression or an exact token-limit detector.
- On cutoff, a fresh session starts from saved files and process inspection. Do not repeat completed work or assume an abandoned agent stopped its children. One writer per source area.
- Tests stay focused: one regression for changed behavior and one relevant real artifact comparison; broaden only after a concrete failure. No tests that merely assert implementation text exists.

## Verification / next action

Current test failure recorded above. Application and GPU checks intentionally unrun for this planning task. Next implementation action: package 1, reviewing fusion_patch_cells.py and replacing the invalid verification test. Package 2 is the first visible user deliverable.
