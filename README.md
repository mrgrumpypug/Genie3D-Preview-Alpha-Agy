# Genie3D Windows preview 0.1.1.0

This December 12, 2026 test build is for Windows 10 (build 19041 or newer) and Windows 11 on x64 PCs. You need a supported NVIDIA GPU with a working driver, at least 26 GiB of free space and an internet connection. First launch automatically downloads about 11.5 GB of models and runtime packages.

## Before you install

This MSIX uses a self-signed test certificate. Trusting it requires administrator approval and applies to the whole computer. Windows can then trust other software signed with the same certificate. Only proceed on a test PC where you have permission to make that change and trust the publisher. You can wait for a publicly signed version instead.

1. Extract the ZIP. In the extracted folder, open PowerShell and run `Get-FileHash -Path *.cer, *.msix -Algorithm SHA256`.
2. Compare both SHA-256 values with the ones published at https://github.com/mrgrumpypug/Genie3D-Preview-Alpha-Agy/releases/tag/windows-preview-0.1.1.0 and listed below. Stop if either differs.
3. Open the .cer file and confirm the name is **Genie 3D Private Alpha**. Choose **Install Certificate**, then **Local Machine**. Choose **Place all certificates in the following store** and select **Trusted People**. Never select Trusted Root Certification Authorities. Cancel if the correct store is unavailable.
4. Open the .msix file with Windows App Installer and select **Install**. If Windows reports an invalid signature or blocks the package, stop. Keep Windows security protections enabled.
5. Launch Genie 3D and allow setup to finish before starting a project.

## After testing

Uninstall Genie 3D from Windows Settings under Apps. To remove the test certificate, open **Manage computer certificates** (certlm.msc), then **Trusted People** and **Certificates**. Verify the certificate name and SHA-1 thumbprint below before removing only that certificate.

## File verification

- Genie3D-Private-Alpha.cer SHA-256 `dd09eb1a81db732dd9553b53867215a1de30b9b0d1ed58b942bbd87449c01095`
- Genie3D-Private-Alpha-Windows-x64-0.1.1.0.msix SHA-256 `eb89e0fe74660a7fdc8f122ebb45f4b27cc58bfd6cd53aa8d07d87e366104c0f`
- Certificate thumbprint (SHA-1) `24:40:CA:EF:EA:A0:B1:A1:84:C4:29:E6:07:FF:48:65:75:D3:50:C2`
