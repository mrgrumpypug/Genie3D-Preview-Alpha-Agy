# Preview Alpha standalone repository and storage audit

- Status: source migration/audit/bounded cleanup complete; bulk-cache cleanup blocked by automatic approval review
- Owner: Codex Preview Alpha
- Updated: 2026-10-18 Europe/Prague
- Goal: private Genie3D-Preview-Alpha GitHub repository mirroring current source; independent local Git/runtime/weights; understandable storage/dependency layout; installer report; reclaim space only after verified working replacement and backup.
- Exclusions: BrickGenius, Concierge, unrelated folders, and C:/Genie3d claude. No deletion or source rollback authorized before replacement qualification.
- Scope: repository identity/remotes, documentation, read-only dependency/storage audit, bounded build/runtime verification, subsequently verified redundant Genie artifacts.
- Baseline: clean codex/independent-recovery-20261017 at 04149e9; requested immediate checkpoint 07229be. Physical .git and only one worktree verified.
- Owned files: this task, Preview Alpha guide/audit tooling; shared README, state, changelog and updates append/re-read before writing.

## Checkpoints

- Read mandatory/shared rules, workflow, state/index/operations and installer task. Default overview packet FAILED because 86566 characters exceeds 24000 ceiling; no automatic omission.
- Immediate source checkpoint committed through Guardian. Initial push to legacy origin started; stopped owned push processes after discovery that local history includes an 864 MiB preservation pack and prior recovery intentionally published matching source trees without wholesale historical bundles. No force/reset/restore. Remote completion not established.
- Existing legacy origin mrgrumpypug/Genie3D verified private. Requested new repository absent. GitHub CLI authenticated; no credential contents recorded.
- Installer has successful independent Hunyuan inference and DA3 component evidence, but final stage-f native first-run/backend/project-open/uninstall qualification remains pending. Earlier generic app.exe artifact unsafe/superseded.

## Validation

- Private new repository created, initial main pushed and live API tree SHA matches local7294ca92da02571f0f2dcdba8033c1dc51aaae02. Same initial clean source checkpoint pushed to legacy preview-alpha-checkpoint-20261018. Local original main renamed legacy-main-before-preview-alpha; new current branch main tracks origin/main. Original historical branches preserved.
- Read-only full inventory PASS:133503967486 logical bytes, zero links/junctions/errors; four configured paths exist inside workspace; no tracked files over50MiB. Local report output/verification/preview-alpha-20261018/storage-before.json. No deletion.
- Preview name applied to native config/title, HTML and custom title bar. Product identifier unchanged. Development watcher observed compiling after native config change; no launcher or explicit app/process termination by this task.
- Frontend production build PASS with existing externalization/chunk warnings.37 focused Python checks PASS (hunyuan_memory, isolated_worker, fusion_integration, setup_download, fusion_25); fixture HTTP503 ResourceWarning only.
- Vendor preparation --check PASS with zero missing/differing snapshot files. Fresh real shape test active in output/verification/preview-alpha-shape-20261018-a, exec session60696;40steps/256/guidance6/seed0. User freed RAM; initial worker admission4.10GiB. No quality/reserve reduction, no user project overwritten. Wait for final report and process exit before claims/cleanup.

- Exact required-model checks PASS13/13 against pinned digests, including derived Hunyuan. Both workspace and installer qualification original/converted checkpoint pairs verified against official/derived hashes. No deletion yet.
- Fresh remote clone a exposed Git CRLF conversion vs vendor provenance; fixed .gitattributes/raw vendor blobs in d17cf7f. Fresh clone b prepared155 vendor files and exact parity PASS. Context checker then exposed mixed source line endings and three untracked downloaded model-cache files in baseline; fixed canonical source hashing/model-cache pruning in517413f. Six harness tests PASS via python tests/test_agent_context.py; initial host module-form unittest command failed due host tests namespace resolution, corrected direct command passed. Fresh clone context267 PASS without refreshing its baseline; main local context267 PASS.
- Live GitHub API confirms private/main and commit517413f equal local HEAD. Tracked common credential-pattern scan reports zero matching files; this is a bounded scan, not a universal secret guarantee.
- Detailed storage audit found obsolete multiview-fix native build1.66GiB, debug incremental5.38GiB and two redundant official CKPT containers13.72GiB total. Active loader uses converted safetensors; existing-folder installer reuse explicitly accepts converted-only storage. Cleanup plan pending final real inference/evidence gates at output/verification/preview-alpha-20261018/cleanup-plan.json. No Rust compiler observed after config-triggered build settled; watcher still exists and must be rechecked before deleting build cache.
- Old Hunyuan folder has4.20GiB of environment remnants; old Alpha has3.23GiB plus links into this checkout. Both left intact. Protected claude/unrelated folders not inspected or modified.

## Next action

Final documentation/source checkpoint and remote parity verification. Any later cache cleanup must address the automatic approval block; do not silently retry the bulk deletion through another mechanism. Optional future physical relocation requires process/session preservation and interpreter/config rebinding. Continue installer native qualification only under its own task. No old checkout or recovery archive deletion planned.

## Completed runtime and cleanup evidence

### Follow-up: other Genie folders (read-only audit)

- User asks whether deleting old Hunyuan, Alpha and recovery folders can break the active app or remove needed weights/data. Owner remains Codex Preview Alpha. Scope: read-only incoming-path/process checks, old-folder inventory and unique-data/recovery classification; no deletion/rename and no changes to claude/unrelated folders. Starting baseline clean main50fd1a6.
- Initial current-source search finds no old-folder references in active API/frontend/native/launcher code. No process executable observed under the three old roots. Old Alpha .git still points into old Hunyuan's missing .git/worktrees tree; it is not an independent current checkout. Check runtime import paths and data uniqueness before any deletion recommendation.
- Follow-up complete: active Python sys.path and Torch/Hunyuan/FastAPI/trimesh/DA3 origins remain in TREE3 or system C:/Python314, with no old roots. Claude only root link metadata/config old-root references checked, none found; no changes or full Claude-runtime audit.
- Recovery folder inventory48776967149bytes/45.43GiB, includes16.03GB output/Documents ZIP and7.37GB Hunyuan backup plus other archives/intermediate data. Not an active runtime source; retain until independent backup re-verification. Detailed report other-folder-recovery-inventory.json stays local.
- Old Alpha126 output assets compared by content against all active-output candidates with matching sizes:99 duplicates,27 unmatched(19GLB,6FBX,2genie3d),716949742bytes. Preserve before deleting old Alpha. Current output comparison does not assess copies inside archives. Old Hunyuan contains4.20GiB venv remnants, no active-app dependency found. No deletion/rename in this follow-up. Updated guide with folder-specific recommendations and limits.

- Real shape session60696 exit0:748.061s,153516vertices/307084faces;40steps/256/guidance6/seed0. GLB finite/nonempty independently reopened. Report output/verification/preview-alpha-shape-20261018-a/report.json.
- DA3 session50671 exit0:27.967s,2 cameras/504px, finite positive depth. Report output/verification/preview-alpha-da3-20261018-a/report.json.
- Cached real Fusion session96513 exit0:9.745s,7847 modified vertices, accepted blend, identical exported faces/max vertex error5.96e-08, original source artifacts unchanged. Report output/verification/preview-alpha-fusion25-20261018-a/report.json. This is a cached real replay, not a fresh full multi-candidate job.
- Automatic approval review rejected the guarded bulk cleanup command before execution; stated reason only blocked by policy. No files changed by that attempt. Safer exact non-recursive original-checkpoint removal allowed: sessions57281 and16881 exit0, both target paths absent. Immediately before each removal, retained safetensors SHA256 verified to5f21e98a6cb99b13b5e224abaee33929570fff7af2b6a0060001559a04ba9d72.
- Removed only two original CKPT containers,total14732779536bytes/13.72GiB. Original official source URLs/revision/hashes remain committed in model-lock.json; converted data remains local and qualified. Rust cache directories remain intact. Detailed cleanup-result.json records actual bounded outcome and approval block. Free disk after removal322371768320bytes (other host activity affects comparisons).
- No old/protected folder, user media/project, installer stage, private runtime or optional dependency deleted. API /health healthy/IDLE after cleanup. No owned model/diagnostic worker remains. Final inventory session83951 exit0:118880991605logical bytes,zero links/errors,all four internal configured paths retained; context267/diff checks PASS. Source checkpoint/push final verification follows.
