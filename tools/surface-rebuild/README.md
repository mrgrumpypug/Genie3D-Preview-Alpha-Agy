# Experimental Surface v2 geometry worker

Current user RAM policy: [no arbitrary host-RAM guards](../../docs/agent/RAM_POLICY.md). Audited 2 GiB runtime checks have been removed; [verification](../../docs/agent/RAM_RUNTIME_FIX_2026-11-11.md). Historical reserve descriptions below record earlier implementation and must not be restored.

This implements the first gated stages of `docs/agent/SURFACE_VECTOR_REBUILD_PLAN.md`.
It is not enabled in production generation or the existing v1 surface editor.

The primary document is a connected quad cage with shared vertex IDs and explicit
creases. OpenSubdiv exports sparse limit position/derivative stencils. Python and
the browser worker evaluate the same stencils. The default wireframe follows
evaluated surface edges; optional cage lines are a separate display.

## Reuse

- OpenSubdiv CPU Far evaluator, pinned source
  `1d90921ea32b9dcae31d30b907cbacefc0c616bf`, built locally with MSVC/CMake.
  Build verifies the recorded original source hashes.
- QuadWild-BiMDF via the attributed ReQuad v0.11.3 Windows engine, pinned
  archive and executable hashes. The downstream engine source revision and
  workflow are recorded in `third-party/requad/UPSTREAM.json`. This is an
  author's binary, not a Genie reproducible source build. No Blender add-on UI
  is installed/imported. Complex-layout regularity and bounded density correction
  follow the source-inspected upstream adapter; notices are retained.
- Existing PyMeshLab 2025.7.post1 supplies topology-preserving analysis
  decimation and VCG noncoplanar intersection detection. A separate normalized
  coplanar overlap test fills the filter's coplanar blind spot. Shared-edge
  foldovers are checked separately. These are floating-point finite-tessellation
  checks, not exact subdivision-solid certification.
- Existing NumPy/SciPy provide regional robust geometric fits and sparse inverse
  subdivision fitting. This stage is application code, not CGAL shape detection.

## Local diagnostics (PowerShell, repository root)

```powershell
.\venv\Scripts\python.exe -m scripts.diagnostics.provision_subdiv
.\venv\Scripts\python.exe scripts/diagnostics/build_subdiv.py
.\venv\Scripts\python.exe -m scripts.diagnostics.provision_requad
.\venv\Scripts\python.exe -m unittest tests.test_surface_subdivision tests.test_surface_v2_geometry
```

Use fresh output paths for `surface_v2_verify.py`, `surface_v2_features_verify.py`,
`surface_v2_rebuild_verify.py`, and `surface_v2_real_verify.py`. The latter replays
the immutable saved whole panda/car GLBs without GPU inference. Failed runs and
raw native layouts are deliberately retained. Diagnostic trace reuse requires
identical source/config bytes and records copied artifact hashes; no failed
quadrangulation is reused.

`surface_v2_review.py` plus `surface_v2_review.mjs` produces an offline HTML
before/after viewer and actual browser screenshots. It renders stored proposal
geometry and native evaluated edge samples, never a surrogate fitted object.

For complex closed inputs, `--preserve-topology` solves a donor field separately
and imports transferred4ROSY directions on unchanged target geometry, skipping
the source-inspected destructive native cleanup branch. Stage closure/Euler and
serialization bounds must pass. Diagnostic local edge guides are not SubD creases.
Regularized targets and fitted limit surfaces have independent collision audits;
updates backtrack locally or retain the last valid surface. A closed valence-two
corner uses a diagonal through the corner to avoid duplicate exported triangles.

`surface_v2_assess.py` audits complete parts/assembly and records8192bidirectional
preservation samples. `surface_v2_wire_verify.py` checks evaluated wire segments
against independently reloaded GLB edges. `surface_v2_layout_preview.py` exposes a
failed single-component layout explicitly as rejected, never as a completed fit.
`surface_v2_review.mjs <folder> --build-only` writes an offline manual review without
launching a browser. `surface_v2_render.py` prepares stored geometry/native wires
for direct background CPU Blender rendering; Blender is a diagnostic dependency,
not a production reconstruction dependency. Raw logs/images stay local.

## Current limits

The November8 detail diagnostic compares installed Blender5.2.2 LTS QuadriFlow
directly on the dense original, without a decimated/MLS preparation target:
`surface_v2_dense_layout.py --input <one-component.glb> --output <fresh-folder>
--faces 12000 --panda --render`. Optional `--fit --oriented` uses dense source
anchors and side-aware fitting. Optional `--normal-weight 2` jointly constrains
both native tangents to supported source normals; a coupled XYZ solve preserves
slopes rather than relying only on point distances. It passes a native curvature
regression but the real panda still loses eye relief and intersects; this profile
is unqualified. Rejected solver documents/history are retained for actual native
replay with `surface_v2_attempt_review.py`. This is a CPU diagnostic dependency only, not
a bundled runtime or replacement feature-reconstruction engine. The adapter
records the installed build/API and reversibly converts units by a power of two
to avoid Blender's fixed small-edge rejection. No edge collapse or hole filling
is used to bypass a failure. [Upstream manifold/edge-size check](https://github.com/blender/blender/blob/main/source/blender/editors/object/object_remesh.cc)
was inspected; `surface_v2_quad_probe.py` records the installed operator RNA.

Dense layout alone still blurs panda eyes and has contacts; both12000face car
settings and17000face car trial change topology and are rejected. A dense panda
fit improves source-relative relief versus the previous fit but remains rejected
for contacts and softer eyes. `surface_v2_relief_verify.py` raycasts explicit
saved-panda eye/mouth/hat regions and records high-pass depth retention; this
measures preservation, not semantic reconstruction, denoising or photo accuracy.
All fixed regions/filter scales and raw depth samples are recorded. Missing
surface samples cannot be interpolated into a retention result.

Experimental resource caps are20000controls/20000faces/300000native samples;
8million stencil entries,256MiB transfer,4million refinement vertices,
500000audit triangles and2GiB live available-RAM reserve remain unchanged.
Full control-level native evaluation is position-equivalent to its parent, but
different finite tessellations can expose contacts. Machine-precision evaluator
agreement is not a solid-validity or model-quality pass. Full-model editor latency
and packaging remain unqualified.

Simple synthetic reconstruction/evaluation/editing proofs do not certify whole
generated objects. Regional design intent, protected fine detail, adaptive
screen-space wire sampling, full radius/constraint editing, project capability
versioning, packaging and generation/Fusion/batch integration remain gated.
The original is always retained. All current outputs are experimental proposals.
