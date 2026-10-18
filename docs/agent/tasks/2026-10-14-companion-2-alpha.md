# 2026-10-14-companion-2-alpha — Genie3D Companion 2.0 Alpha Architecture & Multi-Platform Implementation

- Status: complete (Milestones 0 & 1 implemented and verified; separate repository and 4 permanent branches created)
- Updated: 2026-10-14
- Owner: Gemini / Antigravity
- Goal: Establish Genie3D Companion 2.0 as a functional, local-first, cross-platform companion system for Genie3D Windows desktop application. Deliver native iOS (Swift/SwiftUI + ARKit 6), native Android (Kotlin/Jetpack Compose + ARCore), and PWA (TypeScript + Vite) communicating via Protocol v1.
- Acceptance: Separate repository `Genie3D-Companion` with 4 permanent branches (`main`, `ios`, `android`, `pwa`); GitHub Actions CI workflows for iOS (Sideloadly IPA), Android (debug APK), PWA, and contract tests; Protocol v1 OpenAPI 3.1 & schemas; Orbit Scan auto-shutter motion delta calculation on iOS & Android; Desktop receiver endpoints mounted in `genie3d_api` with 100% passing tests without altering the primary reconstruction pipeline.
- Scope: Companion monorepo initialization, contracts, mobile applications, CI workflows, desktop receiver router, integration tests. Zero destructive changes to desktop reconstruction, weights, or CADFit.
- Baseline: recovery/test-tree-candidate-3 at 7352e0b1477ecd2362f4629f004f84584e3d2919; snapshot commit 208207385d8646b94111f3a47e55dd3b2d4c9941.

## Checkpoints

1. Baseline preserved: Guardian snapshot verified (`refs/autosave/recovery_test-tree-candidate-3`). Desktop `.gitignore` updated with `/Genie3D-Companion/`.
2. Initialized `Genie3D-Companion` git repository with initial commit `1c05b60` and 4 permanent branches: `main`, `ios`, `android`, `pwa`.
3. Created Protocol v1 in `packages/protocol/`: OpenAPI 3.1 `openapi.yaml`, JSON schemas `capture.schema.json` and `pairing.schema.json`.
4. Created Design Tokens in `packages/design-tokens/` with Genie3D dark monochrome & blue/violet accents.
5. Implemented self-hostable WebSocket rendezvous & encrypted relay in `services/rendezvous/`.
6. Implemented PWA application in `apps/pwa/`: camera viewfinder, SHA-256 calculation, transfer queue, connection state machine, Vite config for GitHub Pages.
7. Implemented Native iOS application in `apps/ios/`: Swift/SwiftUI, ARKit 6 `OrbitScanTracker` (auto-shutter motion delta: $Δd \ge 0.15\text{m}$ or $Δ\theta \ge 12^\circ$, velocity guard, 360° viewpoint coverage ring), Keychain storage, URLSession upload queue, and XcodeGen `project.yml`.
8. Implemented Native Android application in `apps/android/`: Kotlin/Jetpack Compose, ARCore `OrbitScanTracker`, OkHttp upload queue, and Gradle build files for Android SDK 34 / minSdk 30.
9. Implemented CI workflows in `.github/workflows/`: `build-ios.yml` (unsigned IPA packaging for Sideloadly on Windows), `build-android.yml` (debug APK), `build-pwa.yml` (static bundle), and `integration-tests.yml`.
10. Implemented Desktop Receiver in `genie3d_api/companion_receiver.py` and mounted in `genie3d_api/server.py`: supports pairing handshake, heartbeat, project listing, image uploads with SHA-256 validation, and resumable chunk transfers.
11. Unit & Integration test suite `tests/test_companion_receiver.py` (7 tests, 0.584s) and `test_schemas.py` pass. Regression test `tests/test_project_library.py` (9 tests) passes.
12. `scripts/agent_context.py check` passes with 250 source fingerprints.
13. Published repository to GitHub as private repository `mrgrumpypug/Genie3D-Companion`. Configured Xcode 15.4 compatibility (objectVersion 56, AppIcon asset catalog, unit test directory) in `apps/ios/`. Verified `Build iOS Companion` GitHub Actions workflow run 38769975692 PASS (35s); downloaded and confirmed `Genie3DCompanion-unsigned.ipa` artifact.
