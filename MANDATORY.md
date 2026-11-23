# MANDATORY DEVELOPMENT SAFETY RULES

These rules override all ordinary development instructions.

## User-directed RAM policy

Follow [RAM_POLICY.md](docs/agent/RAM_POLICY.md). No arbitrary system-RAM free-memory/commit floors that block, delay, abort, disable features or lower quality. A reservation is allowed only for a specific known workload with an explicit reason, justified amount, owner and lifetime. Old instructions to preserve guessed RAM reserves are superseded. Keep actual allocation-error handling, proper memory ownership and unrelated correctness constraints.

## Git Safety Rules

Never execute any destructive Git operation directly.

The following operations are strictly forbidden without explicit human authorization:

- `git reset --hard`
- `git clean -f` / `git clean -fd` / `git clean -fdx`
- `git checkout -- <files>`
- `git restore` of modified working-tree files
- `git switch --discard-changes`
- `git branch -D`
- `git tag -d`
- `git stash drop`
- `git stash clear`
- `git worktree remove`
- `git worktree prune`
- `git reflog expire`
- `git prune`
- `git gc --prune`
- `git push --force`
- `git push --force-with-lease`
- Destructive `update-ref` operations
- History rewriting

Never perform a Git "recovery" automatically.

Before attempting recovery:
1. Preserve the current state.
2. Create an independent snapshot.
3. Inspect reflog and objects read-only.
4. Present findings to the human.

Never delete or overwrite uncommitted work as part of fixing a Git problem.

Use `scripts/git-safety/git-safe.ps1` for Git mutations.
