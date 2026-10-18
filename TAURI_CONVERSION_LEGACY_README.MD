# Genie 3D: Tauri Conversion & Legacy Fallback Plan

We have upgraded Genie 3D to run as a standalone desktop application using Tauri and Rust. This unlocks significantly better performance for sculpting and native OS features (like real drag-and-drop support).

However, in the event that something goes wrong with the new architecture, your old browser-based architecture is fully intact and completely usable.

## How to use the New Desktop App (Tauri + Rust)
To use the new desktop version, you just run the main launcher script:
```powershell
.\launch.ps1
```
Behind the scenes, this will automatically start up your FastAPI Python server, spin up the React server in the background, and launch the native desktop window. Drag and drop from your file explorer directly into the app is supported.

## How to use the Legacy App (Browser + JS)
If you encounter crashes, bugs, or just want to run the app exactly as it was before we introduced Tauri, you can run the legacy launcher:
```powershell
.\launch_legacy.ps1
```
This script bypasses Tauri entirely. It will start the FastAPI backend and spin up your React dev server, then provide you with a `http://localhost:1420` link that you can open in Chrome/Edge/Firefox. 

Because we implemented an **Environment Adapter**, the React frontend will automatically detect that it's running in a normal web browser and gracefully switch back to using the old JavaScript-based mesh sculpting logic instead of trying to communicate with Rust.

## What changes were made?
1. **Environment Adapter (`Viewport3D.tsx`)**: We added a `isTauri()` check. When you use the brush tool, if the app is in Tauri, it sends the complex vertex math to Rust. If it's in a browser, it uses the original JavaScript fallback code.
2. **Launch Scripts Unified**: `launch.ps1` was changed to just launch Tauri. We created `start_services.ps1` which Tauri calls automatically to manage the Python and Node.js servers in the background.
3. **OS Drag & Drop**: We configured `tauri.conf.json` to disable its own file drop handler (`fileDropEnabled: false`). This lets your existing `DropZone.tsx` perfectly capture native file drops from Windows Explorer into the 3D canvas.
