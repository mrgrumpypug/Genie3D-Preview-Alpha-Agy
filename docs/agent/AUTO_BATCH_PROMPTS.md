# Local Auto batch prompt planning

Auto now opens the same editable prompt popup as Manual after resolving the count.
Its rows are generated locally before reference images or meshes are submitted.
Manual continues to use literal user-written rows. Proceed hands every nonempty
Auto row to the existing review as one independent prompt with count one. Start
batch remains a separate action. The original requested idea and count are retained
in the composer session; no reference/model job starts from the prompt editor.

## Planning and variations

`prompt_planner.py` asks a local instruction model for a base description, explicit
requirements and 3–6 subject-derived attributes with 3–8 choices each. Requirements
must be source substrings. Schema/length/unique-choice/combination-capacity checks
reject malformed plans; errors remain visible and retryable without fake prompts.
Explicit “assets/props/objects/pieces for …” wording constrains collection scope.
Collections explicitly request one related asset, rather than an entire scene.
Other scope wording is inferred by the model; no soldier/tree/house catalog exists.

`autoBatchPlan.ts` traverses a seeded permutation of the attributes' mixed-radix
product, without materializing the full product. This produces exactly the requested
number of distinct combinations, including the existing 10,000-per-prompt API limit
when the plan offers enough combinations. Prompt length remains at most 4,000.
Unique combinations do not guarantee visually unique images or semantic perfection;
the editable review is intentional. Actual image/mesh quality is a separate check.

The **Variations** menu shows the actual inferred attributes. Each can stay
Randomize or be fixed to one choice. New variations updates unlocked entries.
Per-row reroll excludes existing combinations, including the old row's combination.
Manual edits automatically lock that entry; its lock can be toggled explicitly.
If settings offer too few available combinations, the editor reports the problem
and retains all rows. No count is silently reduced. Add prompt creates a manual,
locked entry. Reopening the same idea retains rows/edits/settings without inference;
editing the source creates a fresh Auto draft. Closing cancels an active request,
and stale responses cannot publish after unmount. Retry uses a new seed.

## Local model, installation and ownership

User explicitly chose a new local model on 21 November 2026. No prompt is sent to a
cloud service. Downloads fetch model/runtime artifacts only. Runtime requests bypass
system HTTP proxies, bind to loopback and use an ephemeral API token.

- Model: [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507),
  [Unsloth Q4_K_M GGUF](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF).
  Revision `a06e946bb6b655725eafa393f4a9745d460374c9`, 2,497,281,120 bytes,
  SHA256 `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597`.
- Runtime: [llama.cpp b12608](https://github.com/ggml-org/llama.cpp/releases/tag/b12608),
  Windows CPU x64 archive SHA256
  `7f83ea573f23eb3233ccea0ef4dbcb6eb84aec4b558034e39f08270989f4c3c6`.
  [Upstream server API](https://github.com/ggml-org/llama.cpp/blob/b12608/tools/server/README.md).
- Weights: existing `runtime_paths.WEIGHTS` / model ID. Runtime: data directory /
  `runtimes/prompt-planner/b12608`. No dependencies added to Python/Torch/CUDA.
  Root runtime downloads are Git-ignored; packaging copies the Python source and
  uses first-use download, rather than embedding this machine's runtime/cache.
- `prompt_planner_runtime.py` owns one CPU-only llama-server process per request,
  serialized within the API. GPU layers are explicitly zero; existing GPU ownership
  is unaffected. A Windows WorkerJob kills descendants if the API exits. Success,
  error, cancellation and HTTP disconnect terminate/wait the model process; mappings
  and KV allocations are released by process exit. No retained text-model cache.
- Follow RAM_POLICY.md: no free-RAM/commit admission floor, reserve or quality change.
  Actual allocation/startup failures are reported. Loading/completion deadlines are
  request liveness limits, not memory thresholds.

Missing installations show an explicit Download local planner · 2.5 GB action in
the editor. Installation streams/resumes pinned files, verifies SHA256, preserves
corrupt partials separately, and checks zip paths. Developer setup can run
`python scripts/diagnostics/install_prompt_planner.py`. Windows x64 is the supported
bundled runtime; other targets require a reviewed runtime artifact before enablement.

## API and verification

Mounted under the existing batch router:

- `GET /batches/prompt-planner/status` reports installation without loading a model.
- `POST /batches/prompt-planner/install` installs pinned artifacts.
- `POST /batches/prompt-planner/plan` accepts prompt/count/seed and returns the typed
  plan. Disconnect cancels and joins the owned operation. No batch/project is created.

Focused tests: `venv/Scripts/python.exe -m unittest discover -s tests -p test_prompt_planner.py`;
existing batch regression: same command with `test_batch_processing.py`.
Frontend: `node --test --test-isolation=none genie3d-app/tests/auto-batch-plan.test.mjs
genie3d-app/tests/auto-batch-iterations.test.mjs genie3d-app/tests/batch-review.test.mjs`.
Synthetic editor fixture: `node scripts/diagnostics/omnibox_tools_verify.mjs`.
Live API/model/editor: `node scripts/diagnostics/auto_prompt_live_verify.mjs`.
The live diagnostic blocks image/mesh/project endpoints; it verifies the planning
story without spending generation time or changing user projects.

See [owned task](tasks/2026-11-21-auto-batch-planner.md) for exact receipts, earlier
failed semantic/browser attempts, current process ownership and activation status.
