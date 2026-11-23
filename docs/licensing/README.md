# Licensing follow-up — deferred during the engineering sprint

Updated 2026-10-08 at the user's explicit request.

The user reports that upstream GitHub projects contain conflicting licensing information and that discussions with maintainers have not resolved the paperwork. This is user-reported context, not an independently verified legal conclusion.

**Current instruction for agents:** prioritize engineering. Do not turn licensing research into a blocker or repeatedly reopen it during this local Fusion/CADFit experimental sprint. Record new upstream notices here for later review. Preserve original notices and source revisions; do not label unresolved rights as cleared.

## Deferred follow-up

| Component | Reference | Status |
| --- | --- | --- |
| CADFit | https://github.com/ghadinehme/CADFit | README currently declares CC BY-NC 4.0 and a provisional patent application. Detailed/reconciled review deferred by the user. Keep source and dependencies in the optional experimental environment. |
| Point2CAD | https://github.com/prs-eth/point2cad | Future reference; not integrated by this sprint task. Review deferred. |
| CAD-Recode | https://github.com/filaPro/cad-recode | Future reference; not integrated by this sprint task. Review deferred. |
| GenCAD | https://gencad.github.io/ | Research reference; no new runtime integration implied. Review deferred. |
| Hunyuan 2.1 / DA3 / optional splatting dependencies | Existing engine manifests and upstream notices | Preserve notices; unresolved questions belong here, not in repeated engineering detours. |

This record does not grant additional rights or authorize publication/distribution. No commercial distribution is being performed by this local experiment. Revisit unresolved terms when the user resumes licensing/release work.

## 2026-11-06 surface-reconstruction source audit

No upstream code integrated or distributed by this audit. Preserve original notices/transitive revisions during subsequent experiments; do not treat this table as clearance or block the local engineering research on it.

| Candidate | Observed notice / source | Follow-up |
| --- | --- | --- |
| ArtCraft CADCraft | Current workspace manifest declares MIT OR Apache-2.0; https://github.com/storytold/cadcraft/blob/main/Cargo.toml | Preserve NOTICE and selected module attribution when adapting; do not infer transitive suite terms. |
| Truck | Inspected truck-geometry manifest declares Apache-2.0; revision55548a27de0af3e87cceeb677b809aa110a87028 | Pin and preserve actual dependency notices. |
| Instant Meshes | Inspected batch.cpp header refers to BSD-style LICENSE.txt; revision7b3160864a2e1025af498c84cfed91cbfb613698 | Preserve/review complete license and dependencies when vendoring. |
| quadfit | README/source inspected at a886dacb1b56d46b6d949418d012b0689d8498ec; complete license not inspected | Record unresolved terms and those of libgeom/jet-wrapper/bezier-extractions/bspline-connect before distribution. |
| CADmium | README declares Elastic License2.0; repo archived/inactive | Architecture reference only in this proposal. |
| Fidget | README badge declares MPL-2.0 | Secondary implicit-geometry reference only. |
