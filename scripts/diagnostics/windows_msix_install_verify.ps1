$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'This verification provisions certificate trust on an ephemeral GitHub-hosted runner.'
}

$identity = 'Genie3D.DecemberAlpha'
$publisher = 'CN=Genie 3D Alpha Lab'
$folder = Join-Path $env:RUNNER_TEMP 'genie-msix-install'
New-Item -ItemType Directory -Path $folder | Out-Null
$evidence = [ordered]@{ testPublisher = $publisher; installed = @(); uninstalled = $false }

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class GenieAlphaActivation
{
    [ComImport, Guid("2E941141-7F97-4756-BA1D-9DECDE894A3D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    private interface IApplicationActivationManager
    {
        [PreserveSig]
        int ActivateApplication([MarshalAs(UnmanagedType.LPWStr)] string appId, [MarshalAs(UnmanagedType.LPWStr)] string arguments, uint options, out uint processId);
    }

    public static uint Start(string appId)
    {
        var type = Type.GetTypeFromCLSID(new Guid("45BA127D-10A8-46EA-8AB7-56EA9078943C"));
        var manager = (IApplicationActivationManager)Activator.CreateInstance(type);
        try {
            uint processId;
            Marshal.ThrowExceptionForHR(manager.ActivateApplication(appId, String.Empty, 0, out processId));
            return processId;
        } finally {
            Marshal.ReleaseComObject(manager);
        }
    }
}
'@

function Get-AlphaPackage {
    Get-AppxPackage -Name $identity | Where-Object Publisher -eq $publisher
}

function Get-AlphaPort {
    Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
}

function Test-AlphaLaunch($package) {
    if (Get-AlphaPort) { throw 'Another process already owns the backend port.' }
    $applicationId = "$($package.PackageFamilyName)!Genie3D"
    $desktop = Get-Process -Id ([GenieAlphaActivation]::Start($applicationId))
    $expectedDesktop = Join-Path $package.InstallLocation 'Genie3D.exe'
    if ($desktop.Path -ne $expectedDesktop) { throw 'Windows activated a different executable.' }
    try {
        $status = $null
        $deadline = [DateTime]::UtcNow.AddSeconds(35)
        do {
            if ($desktop.HasExited) { throw 'The packaged app exited before boot.' }
            try {
                $status = Invoke-RestMethod -Uri 'http://127.0.0.1:8765/health' -TimeoutSec 2
            } catch {
                Start-Sleep -Milliseconds 500
            }
        } while (-not $status -and [DateTime]::UtcNow -lt $deadline)
        if (-not $status.setup_required) { throw 'The app did not start its installer backend in this fresh profile.' }
        $listener = Get-AlphaPort | Where-Object LocalAddress -eq '127.0.0.1' | Select-Object -First 1
        if (-not $listener) { throw 'The installer backend is not listening on IPv4 loopback.' }
        $backend = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
        $expectedPython = Join-Path $package.InstallLocation 'python\python.exe'
        if ($backend.ExecutablePath -ne $expectedPython -or $backend.ParentProcessId -ne $desktop.Id) {
            throw 'The desktop did not launch the Python interpreter from its installed package.'
        }
        $setup = Invoke-RestMethod -Uri 'http://127.0.0.1:8765/setup/status' -TimeoutSec 5
        if ($setup.requiredBytes -ne 8508392516) { throw 'The mandatory model download manifest did not load.' }
        return [ordered]@{
            version = "$($package.Version)"
            validInstalledBootstrap = $true
            requiredModelBytes = $setup.requiredBytes
            setupPhase = $setup.phase
        }
    } finally {
        if (-not $desktop.HasExited) {
            Stop-Process -InputObject $desktop
            $null = $desktop.WaitForExit(5000)
        }
        $deadline = [DateTime]::UtcNow.AddSeconds(10)
        while ((Get-AlphaPort) -and [DateTime]::UtcNow -lt $deadline) { Start-Sleep -Milliseconds 500 }
        if (Get-AlphaPort) { throw 'The app-owned Python process was left listening after exit.' }
    }
}

try {
    if (Get-AppxPackage -Name $identity) { throw 'A Genie alpha package already exists on this runner.' }
    $cert = New-SelfSignedCertificate -Subject $publisher -Type CodeSigningCert -KeyAlgorithm RSA -KeyLength 2048 -HashAlgorithm SHA256 -KeyExportPolicy NonExportable -CertStoreLocation 'Cert:\CurrentUser\My' -NotAfter ([DateTime]::Now.AddDays(1))
    $publicCert = Join-Path $folder 'runner-only.cer'
    Export-Certificate -Cert $cert -FilePath $publicCert | Out-Null
    Import-Certificate -FilePath $publicCert -CertStoreLocation 'Cert:\LocalMachine\TrustedPeople' | Out-Null
    $kits = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
    $signTool = Get-ChildItem (Join-Path $kits '10.*\x64\signtool.exe') |
        Sort-Object { [version]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
    if (-not $signTool) { throw 'Windows SDK SignTool was missing.' }

    foreach ($version in '0.1.0.0', '0.1.1.0') {
        $msix = Join-Path $folder "Genie3D-$version.msix"
        python scripts/distribution/pack_msix.py --stage distribution/stage-alpha --executable genie3d-app/src-tauri/target/release/app.exe --output $msix --publisher $publisher --version $version
        if ($LASTEXITCODE) { throw "Packaging failed for $version." }
        & $signTool.FullName sign /fd SHA256 /sha1 $cert.Thumbprint $msix
        if ($LASTEXITCODE) { throw "Signing failed for $version." }
        Add-AppxPackage -Path $msix
        $package = Get-AlphaPackage
        if ("$($package.Version)" -ne $version) { throw "Expected installed version $version." }
        $evidence.installed += Test-AlphaLaunch $package
    }
    $package | Remove-AppxPackage
    if (Get-AlphaPackage) { throw 'The package is still registered after uninstall.' }
    $evidence.uninstalled = $true
} catch {
    $evidence.error = $_.Exception.Message
    throw
} finally {
    if ($cert) {
        Get-AlphaPackage | Remove-AppxPackage -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath "Cert:\LocalMachine\TrustedPeople\$($cert.Thumbprint)" -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath "Cert:\CurrentUser\My\$($cert.Thumbprint)" -ErrorAction SilentlyContinue
    }
    $json = $evidence | ConvertTo-Json -Depth 4
    $json | Set-Content -Path (Join-Path $env:RUNNER_TEMP 'genie-msix-install-evidence.json') -Encoding UTF8
    Write-Output $json
}
