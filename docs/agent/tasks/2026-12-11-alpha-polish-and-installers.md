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

Filip flagged the wordmark in the screenshots and requested a Windows certificate path. The original composer uses Inter 800 at 48 px with −2 px tracking. The independent screenshots disabled the original font network request, causing a system-font fallback. The release wordmark source matches the original markup exactly. The unchanged Inter v21 assets now ship locally. Chromium verified rendered Inter with both external font CDNs blocked. The rebuilt Windows MSIX is 48,398,226 bytes and the Apple Silicon DMG is 4,256,115 bytes. Apple Silicon run `48824385619` verified local Inter in the native WebView.

## Windows package lifecycle qualification

The corrected screenshots and native artifacts are verified. No public Windows certificate was configured. Use an ephemeral GitHub-hosted Windows runner to build the private alpha, install two versions under a test-only identity, activate each through Windows, verify the bundled Python child and required-model manifest, then uninstall. The temporary certificate stays inside the runner. Publish only test results to the private repository. Signing for distribution and an NVIDIA-capable clean-device acceptance run remain separate.

The certificate enrollment routes are in the release notes. The local packer can apply an issuer-supplied RFC 3161 SHA-256 timestamp in the same SignTool invocation as certificate signing. The command sequence and missing-certificate validation passed with a disposable test double. A real publisher's timestamped signature still requires verified credentials.

Windows run `48838731053` passed installation with the ephemeral certificate, native activation and bundled backend checks on both versions, upgrade, and uninstall. The downloaded JSON confirms the installed executable chain and required model manifest. Full CUDA setup was checked separately on the laptop. Production screenshot and 29 focused remote protocol passes are preserved under `output/verification/alpha-brand-20261211`. Next is public certificate enrollment and a retail Windows GPU lifecycle check, followed by Apple notarization and physical paired-device acceptance. The agent context checker still reports inherited index drift.

## Certum enrollment, 12 December

Filip selected Certum and asked to advance up to the payment and identity steps. The Certum cart in Edge contains one year of Standard Code Signing in the Cloud. The cart showed €209.00 before account and billing details, and Proceed to Checkout opened the sign-in prompt. The owner handles account authentication, final checkout, and identity verification with Certum. Scope is to verify the vendor installer, signing tools, timestamp service, and previously qualified MSIX inputs. No account data, payment information, certificate identity, or private key will be recorded in the repository.

The official SimplySign Desktop x64 MSI version 9.4.4.92 passed Windows SDK trust and RFC 3161 timestamp verification. Its MSI metadata requires an administrator and a license agreement. The Certum timestamp endpoint accepted a synthetic SHA-256 RFC 3161 request over the vendor-documented HTTP URL. The 3,147-file Windows payload is still sealed and its executable matches the qualified unsigned MSIX. A packer test double passed unsigned, timestamped signing, missing timestamp, and missing signature cases. Next action after Certum issues the certificate is to verify its Windows-store binding, use its exact subject to repack and sign, then test the resulting package using clean Windows trust.
