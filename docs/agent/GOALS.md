# Goals and strategy

## Delivered in this task

Durable project context that does not depend on a chat provider: compact entry rules, topic routing, code evidence, task records, decisions, changelog, and a local retrieval/drift-check tool.

## Delivered in the Git baseline

A reviewed local root repository now versions source, tests, lockfiles, manifests, small application assets, and durable documentation. Ignore rules keep credentials, machine-local configuration, environments, weights, datasets, generated output, logs, backups, user projects, and nested upstream repositories out of the root history. The baseline is local only; a private remote remains optional follow-up work.

## Proposed next work (not yet implemented)

- **Reported localhost failure (2026-10-11): repaired and runtime-verified.** Development launches preflight the dev server and show a Retry/Close recovery dialog instead of the raw `ERR_CONNECTION_REFUSED` page; bundled builds bypass the check and were verified launching healthy with port 1420 unused. Remaining follow-up: Media Library duplicate audit. See [bug record and acceptance checks](tasks/2026-10-11-localhost-connection-refused.md).

1. **Private backup:** choose a Git host, create a private remote, review repository visibility and history, then push the root baseline. Separately baseline intentional changes inside nested vendor repositories. Success: disk-loss recovery without publishing credentials, weights, user data, or proprietary assets.
2. **Safer launch lifecycle:** track owned process IDs and paths rather than terminate generic process names/port owners. Success: unrelated apps/listeners survive start and stop; owned child processes are cleaned up.
3. **Reproducible checks:** isolate CPU tests from prewarm/download/GPU tests and document a verified environment. Success: a lightweight repeatable gate and explicit optional GPU integration gate.
4. **Configuration consistency:** one API address contract across launchers and UI. Success: a changed port works end to end.
5. **App provider abstraction:** review handoff 03 against current requirements, implement capability contracts and adapters incrementally. Success: mocked provider contract tests, explicit offline behavior, and credentials outside documentation. Coding-agent portability delivered here is separate from app inference-provider support.
6. **Runtime resilience/security:** investigate persistent generation jobs, CORS/CSP boundaries, and model concurrency. Success criteria should follow a focused audit and selected deployment assumptions.

Choose one scoped task, record acceptance checks before editing, and close it with evidence. Add semantic search only if curated routing and narrow source search prove insufficient; an embedding service would add synchronization and privacy work today.
