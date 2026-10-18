# Documentation and architecture audit — 2026-09-12

Method: inspected handoff/index documents, active source entry points, launcher scripts, package/build configuration, and test code. No running app, GPU inference, exhaustive dependency/security review, or complete dead-code analysis. Findings below separate observed facts from inferred consequences.

| Priority | Finding and evidence | Disposition |
| --- | --- | --- |
| High | Root README named BrickGenius and pointed to an old directory/nonexistent frontend wrapper. | Replaced with current orientation; original preserved in `docs/agent/archive/README.brickgenius.md`. |
| High | Handoff 03 specifies provider interfaces; current `concept_generator.py` directly loads SD-Turbo. | Label proposal explicitly; do not tell agents cloud adapters exist. |
| High | Original audit found no `.git` repository at workspace root. | Resolved 2026-09-15 by the reviewed local source baseline; no remote backup is configured. |
| High | Original ordinary launch and development paths stopped every `app` process and arbitrary port-8765 owners. | Resolved 2026-09-15 for ordinary startup: Tauri supervises only its owned child and attaches a Windows kill-on-close Job Object when available. The explicitly destructive `launch.ps1 -Kill` escape hatch remains. |
| Medium | `segmentation.py` and `segmentation/` coexist; tests import package exports. | Record authoritative package entry point; defer deletion pending caller analysis. |
| Medium | API header documents only a subset of current routes. | Add AST-generated complete direct `app` route inventory without importing server/models. |
| Medium | Root `config.json` port setting coexists with hardcoded 8765 in UI and launchers. | Record coupling; configuration unification proposed. |
| Medium | `_jobs` in `gen_runner.py` is in memory. | IDE context recovery is addressed; backend generation-job crash recovery remains separate work. |
| Medium | API CORS permits all origins; Tauri config has `csp: null`. | Observed settings, not an exploit finding; threat-model review proposed before broader exposure. |
| Medium | Handoff uses machine-specific `file:///` links and mixes roadmap with verified descriptions. | Replaced handoff links with relative paths and added historical notices; maintained docs take precedence. |
| Medium | Migration map labels root test images for removal while tests use root fixtures. | Treat remove-tags as proposals; no artifact deletion performed. |
| Medium | Frontend README is a stock Vite template. | Add a project orientation pointer; preserve framework notes below it. |

## Scope and limits

The new context harness checks known active source trees and curated docs, not every vendor file or semantic claim. Fingerprints detect edits but cannot prove docs are accurate. Agents must checkpoint their work and follow the workflow for crash recovery to help. Context size can be reduced by selective retrieval, but no measured token/cost reduction or universal IDE auto-loading is claimed.
