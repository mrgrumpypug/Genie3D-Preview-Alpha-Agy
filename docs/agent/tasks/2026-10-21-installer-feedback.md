# Installer 2.0 feedback and clean first launch

- Status: complete (feedback recorded; future implementation pending)
- Updated: 2026-10-21
- Owner: Codex
- Goal: preserve user feedback for future installation work; no implementation requested now.
- Scope: documentation only. No app launches, source changes, data deletion, downloads or process control.
- Files: this task, installer status report, STATE.md, CHANGELOG.md, AGENT_UPDATES.md.
- Baseline: main, clean working tree before documentation edits.

## Recorded requirements and evidence

- User wants a polished modern branded installer, with Arc Browser as a visual reference. Current installer and first-launch setup presentation are unsatisfactory.
- Required dependency/runtime/model downloads belong in the installer, before the Genie editor opens. Provide understandable stages, actual progress, storage choices and retry/resume; launch into the usable app after completion. This is future direction, not implemented behavior.
- User reports existing projects immediately after installation. Supplied screenshot confirms populated Projects, Media Library and Recently deleted. No private project names or images are copied into this record.
- Fresh installation should start with empty projects/media/trash unless the user explicitly chooses existing-data import or migration. Preserve existing user data; do not solve this by deleting it.
- Cause remains unverified: future work must distinguish installed-backend ownership/port collision, shared storage or frontend profile, retained previous test data, and accidental packaged data. Screenshot alone does not establish which applies or prove existing data shipped in the installer.

## Validation

- Documentation-only change; application/setup/inference tests not run.
- `python scripts/agent_context.py check`: PASS, 269 source fingerprints and documentation checks.
- `git diff --check`: PASS. Documentation milestone ready for a logical Guardian commit; no Git mutation performed.

## Recovery / next action

- Future installer task: inspect live backend ownership and effective data paths read-only, then qualify a genuinely fresh isolated user profile. Verify empty first launch, explicit migration, installer-owned dependency setup and preservation of existing projects.
- No owned processes. User continues manual acceptance; no diagnosis or fix claimed.
