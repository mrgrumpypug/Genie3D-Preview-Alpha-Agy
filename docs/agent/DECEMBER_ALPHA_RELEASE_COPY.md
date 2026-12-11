# December alpha release copy

The private release checkout keeps the original desktop layout. A blue-violet glass material marks the composer action, Schedule, and first-run module setup. The treatment uses a tint, inner rim, and restrained blur, with a solid disabled state, a keyboard focus ring, and support for forced colors. Preserve existing control dimensions and neutral secondary actions. The design review used the control hierarchy from the design-agency reference board and actual-size checks. [Apple material guidance](https://developer.apple.com/design/human-interface-guidelines/materials).

Photo intake, single-photo or multi-photo reconstruction, project save, and export remain the core. Developer Tools exposes experimental routes for new Cookie Cutter sessions, printer discovery, and mesh settings. Existing saved cutter projects continue to open. Legacy models and reconstruction inspection have their own Developer Tools switch.

## Cookie Cutter

The original automatic trace assumed dark artwork on a light background unless any pixel had transparency. This can select the whole background for an inverted drawing. Auto now samples the perimeter to choose the likely foreground polarity, and supports transparent cutouts. On an unusable trace it displays a recovery message and retains the editable image reference. Manual polarity, threshold, contour editing, details, and STL export remain available.

Choose a drawing or transparent PNG, check the outline, inspect the 3D result, then export. Set size while preserving blade geometry. Photo extraction lives under a disclosure, and detail tracing is opt-in. Test real examples with a dark outline, light outline, transparent art, detailed line drawing, and irregular photo. Closed geometry and dimensions are separate from tracing accuracy. [Cookiecad tracing and outline options](https://docs.cookiecad.com/cookiecad-designer/features-overview/), [sizing behavior](https://app.cookiecad.com/docs/settings/resizing-in-designer).

## Windows customer package

The x64 MSIX uses the existing verified Windows stage and includes the Tauri app and embedded Python bootstrap. Models and CUDA runtime wheels are pinned and fetched after installation. The setup starts the required download plan on first launch in the Windows release build, can use verified existing weights on manual retry, and keeps successful download pieces. The real staged HTTP endpoint reports 8,508,392,516 bytes of required models, plus about 2.8 GiB for the runtime. Check per-user data retention on MSIX upgrade and uninstall in a clean VM.

The verified unsigned candidate is 48,170,572 bytes. The local SHA-256 is `55da52900f314315d7b86e70daa8a621991f2771ed2bb047c234cb1809f5518a`. MakeAppx validated the package structure. A trusted Windows signing certificate and an installed CUDA generation run remain release gates.

Create a fresh stage using `scripts/distribution/stage.py` and check its inventory with `verify_stage.py`. Build with `VITE_GENIE_AUTO_SETUP=1` and `npx tauri build --no-bundle --config src-tauri/tauri.alpha.conf.json` from `genie3d-app`. From the root, run `python scripts/distribution/pack_msix.py --stage distribution/stage-alpha --executable genie3d-app/src-tauri/target/release/app.exe --output distribution/Genie3D.msix`. For signed distribution provide `--publisher` matching the certificate subject and `--certificate-thumbprint` selecting a trusted code-signing certificate. Verify signature trust and App Installer launch on a clean Windows machine. [Microsoft MakeAppx](https://learn.microsoft.com/en-us/windows/msix/package/create-app-package-with-makeappx-tool), [MSIX signing](https://learn.microsoft.com/en-us/windows/msix/package/sign-app-package-using-signtool).

## Apple Silicon

The private repository's manual Apple Silicon workflow builds the desktop shell into a DMG and checks image integrity, architecture, and internal signing. The development artifact uses an ad-hoc signature. A customer release requires Developer ID signing, notarization and an available compute path.

The embedded Windows runtime and CUDA dependencies are platform-specific. A native Mac local runtime requires Darwin ARM64 wheels and qualification of model operators on Metal/MPS. A Mac client paired to the Windows engine is an alternative with an existing encrypted Companion protocol, but the desktop Mac build needs an integrated pairing entry and installed verification. It must use that protocol or another authenticated transport. A plain shared FastAPI address has no pairing boundary. [Tauri DMG](https://v2.tauri.app/distribute/dmg/), [Tauri macOS signing](https://v2.tauri.app/distribute/sign/macos/).

The backend tests use a snapshot of the Companion capture payload schema from `01d1167` so this independent release checkout can validate receipts without a neighboring clone.
