# Installer experiment status — October 18, 2026

## October 21 user acceptance feedback — future installer requirements

User reached the editor after installation, but observed existing projects, media
and recently deleted items. Their origin is unverified; this is not proof that
private data was packaged. Future qualification must check backend ownership and
data/profile isolation. A fresh install should be empty unless the user explicitly
imports existing data, while preserving all existing user files.

For 2.0, user requests a polished branded installer (Arc Browser as a visual
reference), with runtime/model dependency downloads completed during installation,
clear progress and storage/retry controls, before opening the Genie editor.
These requirements are recorded, not implemented. See the
[feedback task](tasks/2026-10-21-installer-feedback.md).

**Built and partly qualified; not ready to call a finished shareable installer.**
Source of evidence: [October 17 release task](tasks/2026-10-17-two-mode-release.md)
and [build procedure](../../scripts/distribution/README.md). This report separates
those recorded completed checks from checks still pending today.

## Completed on October 17

- Small split NSIS/MSI builds, approximately 30/44 MB; large weights downloaded separately.
- Pinned 97-wheel runtime and mandatory Hunyuan/DA3/BiRefNet/SAM2 downloads validated.
- Exact official Hunyuan checkpoint conversion validated.
- Real independent embedded-runtime BiRefNet → Hunyuan40steps/256 → API export → GLB
  reopen passed in834.61s,432372vertices/864822faces. This did not use the development venv.
- Independent DA3 extraction passed for8 cameras at504px.
- Earlier stage-e installed payload matched all3051 sealed files; current-user NSIS
  installation returned0. Uninstall retained a user-data sentinel in the earlier test.
- Dirty payload stage-d rejected by seal verification. Fresh stage-f contains3052
  sealed files and was the final renamed candidate being built/tested at handoff.

## Incident and replacement

An early NSIS artifact used generic `app.exe`; its stock process check closed the
development window. That artifact is superseded. Later source uses
`genie3d-installer-test.exe`, separate identifier `com.genie3d.installertest`, and
pre-install/pre-uninstall hooks that abort when the test executable is running.
Do not distribute the earlier generic-name artifact.

## Still open

- Final stage-f build/artifact identity, native first-run setup and actual ownership
  of its backend on port8765, with no attachment to a development server.
- Project open/export through the installed native app, safe upgrade/guarded uninstall,
  and proof that saved projects, user data and model downloads remain intact.
- Multi-photo replay was refused twice by the unchanged4,000MB free-RAM guard;
  that is a correctly enforced gate, not a passing installed Fusion run.
- Other-computer and physical-phone qualification; signing/MSIX are not delivered.
- The installer retains its separate test name. The main repository/app rename to
  Preview Alpha does not retroactively rename or qualify yesterday's binaries.

The fresh Lancia Fusion2.5 model did export/reopen and looked plausible, but its
minimum free RAM fell to roughly240MB. Memory acceptance failed; this remains open.

Keep `distribution/qualification-20261017-a` and the current sealed stage until these
checks are completed or a verified replacement preservation plan exists. Never run
installers as a documentation check: they can affect running app processes.
