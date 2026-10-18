# BrickGenius

**BrickGenius** is a state-of-the-art, local-first generative AI application designed to convert 2D visual media (images, sketches, and textures) into physical, builder-ready LEGO assemblies. It provides a complete generation, optimization, animation, and export workspace.

---

## 🚀 Core Capabilities
* **Multi-Modal AI Pipeline:** Volumetric signed distance field extraction combined with 2D semantic UV projection.
* **Voxel-to-Brick Optimization:** Translates 3D coordinates into standard LEGO bricks using high-speed morphological shell segmentations and greedy layout algorithms.
* **Granular Viewport Controls:** Spherical camera controls (Azimuth & Elevation sliders and input entries) with automatic framing, zoom integration, and depth clipping plane protection.
* **Step-by-Step Animation:** Native play, pause, and rewind interface visualizing step-by-step layer building.
* **Digital Export Formats:** Outputs directly to standardized LDraw (`.ldr`) files and Stud.io (`.io`) zip archives.

---

## 💻 System Prerequisites
* **Operating System:** Windows 11.
* **Terminal Shell:** PowerShell (requires semicolon `;` command chaining; `CMD` or `&&` operator syntax is not supported).
* **Python Environment:** Python version 3.10 to 3.14.
* **Hardware GPU:** Dedicated CUDA-compatible GPU with at least 8GB VRAM (required for local AI; a CPU procedural fallback mode is integrated).

---

## ⚙️ Quickstart Guide
To start the application:
1. Open PowerShell in the project directory:
   ```powershell
   cd C:\BrickGenius\
   ```
2. Launch the application using the project virtual environment:
   ```powershell
   & C:\BrickGenius\venv\Scripts\python.exe C:\BrickGenius\frontend_wrapper.py
   ```

---

## 📁 Directory & Workspace Overview
* `docs/` - Comprehensive technical documentation.
  * [ARCHITECTURAL_MASTER_DOC.md](file:///c:/BrickGenius/docs/ARCHITECTURAL_MASTER_DOC.md) - Architectural specs and roadmaps.
  * [SYSTEM_AUDIT_LOG.md](file:///c:/BrickGenius/docs/SYSTEM_AUDIT_LOG.md) - System environment logs and revision histories.
* `logs/runtime_sessions/` - Output directory for individual session performance run logs.
* `scripts/` - Underlying layout optimization and segmenter algorithms.
* `projects/` - Saved user projects (including output meshes, source images, and configurations).
* `TRELLIS/`, `TripoSR/`, `Hunyuan3D/` - Generative deep learning backends.
