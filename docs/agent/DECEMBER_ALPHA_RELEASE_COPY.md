# December alpha release copy

The private release checkout keeps the original desktop layout. A blue-violet glass material marks the composer action, Schedule, and first-run module setup. The treatment uses a tint, inner rim, and restrained blur, with a solid disabled state, a keyboard focus ring, and support for forced colors. Preserve existing control dimensions and neutral secondary actions. The design review used the control hierarchy from the design-agency reference board and actual-size checks. [Apple material guidance](https://developer.apple.com/design/human-interface-guidelines/materials).

Photo intake, single-photo or multi-photo reconstruction, project save, and export remain the core. Developer Tools exposes experimental routes for new Cookie Cutter sessions, printer discovery, and mesh settings. Existing saved cutter projects continue to open. Legacy models and reconstruction inspection have their own Developer Tools switch.

Scheduled offers **Schedule prompt** and **Schedule saved batch** with the native date and time field. A prompt schedule that needs the optional text-to-image module opens the existing installer and preserves the draft. The packaged API accepts schedule edits and deletes. Tray Quit opens the unsaved work and queue review. Tray operation still requires the host process to stay running. The standalone remote daemon remains outside these packages.

## Cookie Cutter

The original automatic trace assumed dark artwork on a light background unless any pixel had transparency. This can select the whole background for an inverted drawing. Auto now samples the perimeter to choose the likely foreground polarity, and supports transparent cutouts. On an unusable trace it displays a recovery message and retains the editable image reference. Manual polarity, threshold, contour editing, details, and STL export remain available.

Choose a drawing or transparent PNG, check the outline, inspect the 3D result, then export. Set size while preserving blade geometry. Photo extraction lives under a disclosure, and detail tracing is opt-in. Test real examples with a dark outline, light outline, transparent art, detailed line drawing, and irregular photo. Closed geometry and dimensions are separate from tracing accuracy. [Cookiecad tracing and outline options](https://docs.cookiecad.com/cookiecad-designer/features-overview/), [sizing behavior](https://app.cookiecad.com/docs/settings/resizing-in-designer).

## Windows development package

The x64 MSIX uses the existing verified Windows stage and includes the Tauri app and embedded Python bootstrap. Models and CUDA runtime wheels are pinned and fetched after installation. The setup starts the required download plan on first launch in the Windows release build, can use verified existing weights on manual retry, and keeps successful download pieces. The real staged HTTP endpoint reports 8,508,392,516 bytes of required models, plus about 2.8 GiB for the runtime. Check per-user data retention on MSIX upgrade and uninstall in a clean VM.

The verified unsigned candidate is 48,175,957 bytes. Its SHA-256 is `a54cc21d01e69694267399b8ca9e65f313afdc254026507d42b0cffad849cca2`. MakeAppx built the package and independent checks verified ZIP integrity, the x64 executable, and the full-trust desktop identity.

The staged interpreter downloaded and installed the pinned CUDA runtime. The real model downloader resumed the 25,165,824-byte Hunyuan partial with HTTP 206 and verified all four required model sets, including the converted Hunyuan checkpoint. In a separate isolated Windows profile, the packaged backend verified the existing pinned weights and generated a watertight 490,392-face GLB from a synthetic image on an RTX 4060 Laptop GPU. Schedule create, edit, and delete passed through that same backend. Trusted signing, signed App Installer launch, clean-machine upgrade and uninstall, and native multi-photo acceptance remain release gates.

Create a fresh stage using `scripts/distribution/stage.py` and check its inventory with `verify_stage.py`. Build with `VITE_GENIE_AUTO_SETUP=1` and `npx tauri build --no-bundle --config src-tauri/tauri.alpha.conf.json` from `genie3d-app`. From the root, run `python scripts/distribution/pack_msix.py --stage distribution/stage-alpha --executable genie3d-app/src-tauri/target/release/app.exe --output distribution/Genie3D.msix`. For signed distribution provide `--publisher` matching the certificate subject and `--certificate-thumbprint` selecting a trusted code-signing certificate. Verify signature trust and App Installer launch on a clean Windows machine. [Microsoft MakeAppx](https://learn.microsoft.com/en-us/windows/msix/package/create-app-package-with-makeappx-tool), [MSIX signing](https://learn.microsoft.com/en-us/windows/msix/package/sign-app-package-using-signtool).

## Apple Silicon

The private repository's manual Apple Silicon workflow built a 4,047,166-byte DMG. It mounted the image, checked the arm64 executable and ad-hoc signature, and launched the native WebView with Web Crypto on the Apple Silicon runner. The downloaded artifact matched SHA-256 `ca0dafc4da7e2cd60e8afa1f50e596a018dcd42a3eaeccf88ae79ab1a9bff34e`. A customer release requires Developer ID signing and notarization. [Apple Silicon build and artifact](https://github.com/mrgrumpypug/Genie3D-December-Alpha/actions/runs/48822266590).

On Windows, open **Connect phone** and enter its eight-character pairing code on the Mac. Compare the number shown on both machines before accepting the pairing on Windows. The Mac can send photos to the Windows host, start reconstruction, and save a checksum-verified GLB through the native save dialog. The browser exercised these steps against a simulated host. An installed Windows-to-Mac run and a physical Mac save dialog check remain open. Local Mac inference requires a Darwin ARM64 and Metal/MPS port. [Tauri DMG](https://v2.tauri.app/distribute/dmg/), [Tauri macOS signing](https://v2.tauri.app/distribute/sign/macos/).

## Audit status

The Windows browser fixture passed five release scenarios and the Mac browser fixture passed five remote scenarios. The local frontend suite passed 343 of 362 checks. Its 19 failures also occur in the original checkout. The broader suite uses the separate Companion checkout as a local test dependency. Fourteen focused backend tests passed. The backend tests use a snapshot of the Companion capture payload schema from `01d1167` so this independent release checkout can validate receipts without a neighboring clone.

The full route audit tracks outstanding saved-batch recurrence, notification recovery when output is missing, installed tray transfers, and host sleep behavior. The xtool AppImage was verified. WSL still needs Windows to restart before Ubuntu registration and `xtool --version` can be retried.
