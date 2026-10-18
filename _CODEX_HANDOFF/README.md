> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# Antigravity-to-Codex Master Architecture & Codebase Handoff

**Project Name:** Genie 3D (Hunyuan v2.1 Engine)  
**Workspace Root:** `c:\Genie3D hunyuan v2.1\`  
**Target Audience:** Codex, Claude, Human Architects, and Core Maintainers  

---

## 1. Executive Orientation

Welcome to **Genie 3D**. This documentation suite has been engineered specifically for AI coding assistants (like **Codex**) and human developers to rapidly understand the complete system architecture, historical evolution from **BrickGenius**, current active production pipelines, and technical constraints.

### The Mission of Genie 3D
Genie 3D is a state-of-the-art, local-first **2D-to-3D mesh generation studio**. It takes 2D concept images, applies an intelligent **4-Tier Progressive Ingestion & Segmentation Pipeline** (BiRefNet, SAM 2.1, Depth Anything v2), and synthesizes production-grade 3D meshes using **Tencent Hunyuan3D-2**, complete with client-side WASM Boolean sculpting (**Manifold-3D**) and high-fidelity frontal bas-relief surface normal integration.

---

## 2. Master Document Sitemap

| Document | Title & Focus | Primary Value |
| :--- | :--- | :--- |
| [01_INVENTORY_AND_AUDIT.md](./01_INVENTORY_AND_AUDIT.md) | **Inventory & Heritage Audit** | Details what is active vs what remains from the legacy BrickGenius LEGO system. Identifies dependencies, models, and hacks vs production primitives. |
| [02_MASTER_ARCHITECTURE.md](./02_MASTER_ARCHITECTURE.md) | **Master Architecture Blueprint** | Single source of truth. System component hierarchy, end-to-end data flows, sequence diagrams, and subsystem design. |
| [03_AI_PROVIDER_ABSTRACTION.md](./03_AI_PROVIDER_ABSTRACTION.md) | **AI Provider Abstraction Layer** | Decouples Genie 3D core from Gemini/OpenAI/Ollama/Local models. Contains complete Python interface, schemas, and fallback cascade. |
| [04_CODE_AUDIT_MIGRATION_MAP.md](./04_CODE_AUDIT_MIGRATION_MAP.md) | **Code Audit & Migration Map** | Every file in the repo classified with `[KEEP]`, `[REFACTOR]`, `[REPLACE]`, `[REMOVE]`, `[TODO]`, `[RISK]`, or `[QUESTION]`. |
| [05_GENERATION_PIPELINE.md](./05_GENERATION_PIPELINE.md) | **Generation & Segmentation Deep Dive** | Mathematical and architectural breakdown of 4-Tier Ingestion, Plinth Guard (+20% expansion), SAM 2.1 Smart Brush, and Hunyuan3D synthesis. |
| [06_DEVELOPMENT_AND_OPERATIONS.md](./06_DEVELOPMENT_AND_OPERATIONS.md) | **Development & Operations Guide** | Windows 11 / PowerShell command chaining, `launch.ps1` lifecycle, test suites, and known hurdles & solutions. |
| [07_API_REFERENCE.md](./07_API_REFERENCE.md) | **FastAPI Protocol & Endpoint Reference** | Complete REST request/response schemas, Server-Sent Events (SSE) progress streams, and error codes. |
| [08_PROJECT_STRUCTURE.md](./08_PROJECT_STRUCTURE.md) | **Project Directory Index** | Comprehensive annotated filesystem tree mapping every directory to its functional purpose. |
| [09_CHANGELOG_AND_ROADMAP.md](./09_CHANGELOG_AND_ROADMAP.md) | **Changelog & Roadmap** | Historical progression through Phases 1–20 and upcoming milestones for future development. |
| [archive/DECISION_RECORDS.md](./archive/DECISION_RECORDS.md) | **Architectural Decision Records (ADRs)** | Explanations of key architectural choices (Tauri v2, WASM CSG, 8GB VRAM limits, viewport coordinates). |
| [archive/task_logs/](./archive/task_logs/) | **Antigravity Task Execution Logs** | Cloned raw logs from Antigravity background executions (`task-*.log`). |
| [archive/plans_and_walkthroughs/](./archive/plans_and_walkthroughs/) | **Cloned Plans & Walkthroughs** | Cloned implementation plans and walkthroughs capturing step-by-step engineering history. |

---

## 3. Quickstart Rules for Codex & Future AI Agents

When continuing development or refactoring code in this repository, strictly adhere to these four core rules:

1. **PowerShell Syntax Rule:**
   - Always run commands in PowerShell and chain using semicolons `;`. Never use `&&` or Bash-specific operators.
   - Example: `cd genie3d-app; npm run build`
2. **Strict 8GB GPU VRAM Rule:**
   - Do not load multiple heavy neural models (e.g. SAM 2.1 and Hunyuan3D DiT) simultaneously into GPU VRAM on Low hardware tiers.
   - Always invoke `torch.cuda.empty_cache()` and `gc.collect()` immediately following inference.
3. **Application Lifecycle via `launch.ps1`:**
   - To test the desktop app, use `.\launch.ps1`.
   - If port 8765 is locked or previous processes hang, run `.\launch.ps1 -Kill` before restarting.
   - If `npx tauri build` errors with `Access is denied (os error 5)`, close any running instances of `app.exe`.
4. **Preserve Separation of Concerns:**
   - Keep the AI Provider layer decoupled (see [03_AI_PROVIDER_ABSTRACTION.md](./03_AI_PROVIDER_ABSTRACTION.md)). Do not bake proprietary cloud APIs directly into core segmentation or 3D generation logic.

