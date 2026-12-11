# December alpha release copy and installers

- Owner: Codex.
- Starting revision: `4adc59d` in an isolated clone. The source checkout stays in place. GitHub rejected a same-owner fork. Filip chose the private `mrgrumpypug/Genie3D-December-Alpha` copy.
- Scope: glass treatment for selected primary buttons, release visibility for experimental tools and existing saved projects, Cookie Cutter research and focused remediation, and Windows/macOS setup packaging.
- Checks: photo-first app flow, keyboard/disabled appearance, developer-only entries, UI screenshots, measured installer payload and dependency setup, and target-platform signing and clean install evidence where available.
- Delivered: release source pushed to the private GitHub repository, 48,175,957-byte unsigned Windows x64 MSIX, and 4,047,166-byte ad-hoc Apple Silicon DMG. Audit, screenshots, hashes, and verification logs were retained locally.
- Windows evidence: sealed 3,147-file payload, native Windows build, live CUDA dependency setup, live HTTP 206 resume and verification of all required models, installed API schedule CRUD, and a synthetic single-photo generation with a watertight GLB. The generation used read-only verified model reuse.
- Mac evidence: Apple Silicon run `48822266590` verified the mounted DMG, arm64 executable and ad-hoc signature before the native WebView and Web Crypto smoke test. The browser passed pairing, upload, generation, GLB integrity, and offline behavior with a simulated host.
- Regression evidence: Windows and Mac browser fixtures each passed five scenarios. Focused Python passed 14. Full frontend passed 343 of 362 with 19 baseline failures. The agent context checker reports inherited stale index entries and absent historical evidence in the isolated clone.
- Pending: trusted Windows signing, Apple Developer ID signing and notarization, a signed clean-machine lifecycle test, real inter-device pairing and tray transfer, and full native multi-photo acceptance. Check WSL registration after the host restarts to finish xtool. [Release verification](../DECEMBER_ALPHA_RELEASE_COPY.md).

## Brand and Windows publisher follow-up

Filip flagged the wordmark in the screenshots and requested a Windows certificate path. The original composer uses Inter 800 at 48 px with −2 px tracking. The independent screenshots disabled the original font network request, causing a system-font fallback. Scope is to bundle the original Inter font, confirm its rendering on both releases, replace the screenshots, and document the public-trust certificate enrollment paths. The original checkout stays the typography reference. Next action is to compare the actual fonts and rebuild both test packages.
