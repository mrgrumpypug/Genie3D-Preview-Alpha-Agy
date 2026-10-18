> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 08 — Project Directory & Structure Index

**Target Audience:** Codex, Developers, DevOps Engineers  
**Root Path:** `c:\Genie3D hunyuan v2.1\`  

---

## 1. Master Directory Tree

```
c:\Genie3D hunyuan v2.1\
├── _CODEX_HANDOFF/                      # Master Handoff & Architecture Knowledge Base
│   ├── 00_README_MASTER_INDEX.md        # Executive orientation & sitemap
│   ├── 01_INVENTORY_AND_AUDIT.md        # Heritage audit (BrickGenius vs Genie3D)
│   ├── 02_MASTER_ARCHITECTURE.md        # Source of truth architectural blueprint
│   ├── 03_AI_PROVIDER_ABSTRACTION.md    # Pluggable AIProvider interface (Gemini/OpenAI/Ollama)
│   ├── 04_CODE_AUDIT_MIGRATION_MAP.md   # Granular tag-based migration map
│   ├── 05_GENERATION_PIPELINE.md        # 4-tier progressive segmentation & Hunyuan3D deep dive
│   ├── 06_DEVELOPMENT_AND_OPERATIONS.md # Windows/PowerShell guide, hurdles & solutions
│   ├── 07_API_REFERENCE.md              # FastAPI endpoint schemas & SSE stream formats
│   ├── 08_PROJECT_STRUCTURE.md          # Annotated filesystem tree index (this document)
│   ├── 09_CHANGELOG_AND_ROADMAP.md      # Milestones, historical changelog & future TODOs
│   ├── README.md                        # Mirror of master index for GitHub/IDE previews
│   └── archive/                         # Cloned historical logs, plans, and ADRs
│       ├── task_logs/                   # Cloned Antigravity task execution logs (task-*.log)
│       ├── plans_and_walkthroughs/      # Cloned implementation plans & walkthroughs
│       └── DECISION_RECORDS.md          # Architectural Decision Records (ADRs)
│
├── genie3d-app/                         # Desktop Frontend (Tauri v2 + React 19 + Three.js)
│   ├── package.json                     # Node dependencies (Vite, React 19, Three.js, Zustand)
│   ├── vite.config.ts                   # Vite configuration
│   ├── src/                             # TypeScript & TSX source code
│   │   ├── main.tsx                     # React DOM entry point
│   │   ├── App.tsx                      # Main application orchestrator & view state transitions
│   │   ├── components/                  # Primary UI views and panels
│   │   │   ├── DropZone.tsx             # Drag-and-drop ingestion & pre-warm trigger
│   │   │   ├── SegmentView.tsx          # 2D Segmentation canvas, presets dropdown & tools
│   │   │   ├── Viewport3D.tsx           # 3D WebGL canvas (Three.js / Drei / R3F)
│   │   │   ├── PrintBuildPreview.tsx    # Slicing planes & build volume inspector
│   │   │   ├── ProgressOverlay.tsx      # SSE generation progress overlay
│   │   │   ├── TitleBar/                # Frameless window title bar with native controls
│   │   │   └── DevTools/                # Developer Tools Labs
│   │   │       ├── DevToolsModal.tsx    # Draggable floating modal with position persistence
│   │   │       └── metrics/             # Mesh diagnostics & edge-manifold checks
│   │   ├── features/                    # Feature modules
│   │   │   ├── segmentation/            # Bounding box & tiered segmentation hooks
│   │   │   │   ├── InteractiveBoundingBox.tsx # 8-handle responsive bbox overlay
│   │   │   │   └── useTieredSegmentation.ts   # Tier 0-3 transition state machine
│   │   │   └── sculpting/               # 3D Sculpting & Eraser engines
│   │   │       └── engines/             # ManifoldCSGEngine, VoxelSDFEngine, DynamicClipEngine
│   │   ├── store/                       # Zustand state management
│   │   │   ├── useAppStore.ts           # Global application state (views, active meshes)
│   │   │   └── useDevStore.ts           # Developer tools state & experimental toggles
│   │   └── workers/                     # Web Workers
│   │       └── segmentationWorker.ts    # Off-thread Tier 0 Alpha Scan & Studio Color-Delta
│   └── src-tauri/                       # Native Desktop Harness (Rust)
│       ├── Cargo.toml                   # Rust package manifest
│       ├── tauri.conf.json              # Window specifications (frameless, transparent)
│       └── src/main.rs                  # Rust application initialization
│
├── genie3d_api/                         # Backend Engine (Python FastAPI @ Port 8765)
│   ├── server.py                        # FastAPI routes, SSE streaming & process locking
│   ├── gen_runner.py                    # Hunyuan3D-2 shapegen/texgen worker & progress parser
│   ├── concept_generator.py             # 2D text-to-concept diffusion generator
│   ├── frontal_bas_relief.py            # Wei-Klette surface normal integration & depth relief
│   ├── geometry_transplant.py           # Detail blending between relief and 3D mesh
│   ├── normal_estimator.py              # Fast Sobel-based normal estimation
│   ├── sam2_segmentation.py             # SAM 2.1 model loader & point prompt decoder
│   ├── error_formatter.py               # User-facing error standardization
│   ├── system_logger.py                 # Telemetry & execution tracing
│   └── segmentation/                    # Multi-engine segmentation package
│       ├── tiered_pipeline.py           # 4-tier progressive proposal, crop & plinth guards
│       ├── interactive_session.py       # Cached SAM 2.1 embeddings for <25ms Smart Brush
│       ├── engine_registry.py           # Dynamic engine catalog & hardware tier detection
│       ├── lasso_segmentation.py        # Polygonal ROI lasso extraction
│       ├── base_engine.py               # Abstract base class for segmentation engines
│       ├── engines/                     # Concrete engine implementations (BiRefNet, RMBG, etc.)
│       └── postprocessing/              # Island pruning, cavity fill, shadow stripper
│
├── Hunyuan3D/                           # Tencent Hunyuan3D-2 Python Source (`hy3dgen`)
├── Hunyuan3D-weights/                   # Local pretrained weights cache for Hunyuan3D
├── models/DepthAnythingV3/              # Monocular depth model checkpoints
├── tests/                               # Verified automated test suites
│   ├── test_tiered_pipeline.py          # Tier 0, 1, 2, 3 unit tests
│   └── test_api_endpoints.py            # FastAPI integration tests
│
├── config.json                          # Central application configuration file
├── launch.ps1                           # Master production launcher & lifecycle watchdog
├── launch_legacy.ps1                    # Browser-based development launcher
├── start_services.ps1                   # Background service manager for Tauri
├── requirements.txt                     # Python dependencies
├── README_ANTIGRAVITY_HANDOFF_FOR_CODEX.md # Master discovery beacon for AI & developers
│
└── [Legacy BrickGenius Directories - Marked for Removal/Archival]
    ├── ldraw/                           # LDraw LEGO CAD parts library (.dat files)
    ├── omr/                             # Official Model Repository cache
    ├── scripts/                         # 39 BrickGenius LEGO scripts
    ├── ui/legacy_tkinter/               # Deprecated Tkinter desktop UI
    ├── ui/api_server.py                 # Obsolete prototype API server
    └── docs/                            # Old BrickGenius architectural documents
```

