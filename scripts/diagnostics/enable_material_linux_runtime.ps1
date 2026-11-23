[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$taskRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$taskEvidence = Join-Path $taskRoot 'output/experiments/supratex-wsl'
New-Item -ItemType Directory -Path $taskEvidence -Force | Out-Null
$taskIdentity = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $taskIdentity.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'This reviewed setup step requires an administrator PowerShell. It never restarts Windows.'
}
try {
    $taskResult = Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform -All -NoRestart
    [PSCustomObject]@{ Status = 'enabled'; RestartNeeded = $taskResult.RestartNeeded } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $taskEvidence 'windows-feature-result.json')
} catch {
    [PSCustomObject]@{ Status = 'failed'; Error = $_.Exception.Message } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $taskEvidence 'windows-feature-result.json')
    throw
}
Write-Output 'Virtual Machine Platform setup finished. No restart was requested. Reboot later before starting the material Linux runtime.'
