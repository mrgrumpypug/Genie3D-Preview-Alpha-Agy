# Genie 3D - legacy Vite starter (backend lifecycle now belongs to Tauri)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Warning "start_services.ps1 is retained for compatibility; Tauri now supervises Python directly."
Write-Host "[UI] Starting React dev server on port 1420..." -ForegroundColor Cyan
Set-Location (Join-Path $root "genie3d-app")
npm run dev -- --port 1420 --strictPort
