# December alpha release copy and installers

- Owner: Codex.
- Starting revision: `4adc59d` in an isolated clone. The source checkout stays in place. GitHub rejected a same-owner fork. Filip chose the private `mrgrumpypug/Genie3D-December-Alpha` copy.
- Scope: glass treatment for selected primary buttons, release visibility for experimental tools and existing saved projects, Cookie Cutter research and focused remediation, and Windows/macOS setup packaging.
- Checks: photo-first app flow, keyboard/disabled appearance, developer-only entries, UI screenshots, measured installer payload and dependency setup, and target-platform signing and clean install evidence where available.
- Current: copied current desktop/backend source into this release checkout. Built the Windows native application and a 48,170,572-byte unsigned MSIX. Its embedded bootstrap reported 8,508,392,516 bytes of required models over HTTP before download. UI fixtures passed first-run progress, glass interaction, and options visibility scenarios. The clean-machine inference and signed install checks are pending.
- Next: push to the private GitHub repository and run the Apple Silicon build. Validate the installed Mac compute path and signing before customer release.
