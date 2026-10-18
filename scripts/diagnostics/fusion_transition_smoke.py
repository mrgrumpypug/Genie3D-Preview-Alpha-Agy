"""Cached local-transition proposal, photo gates and neutral comparison; no inference."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '2'
from pathlib import Path
import sys
import argparse
import json
import numpy as np
import trimesh
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.fusion_transitions import cut_cap_faces, propose_transition
from genie3d_api.fusion_evidence import EvidenceBundle, evaluate_mesh, refinement_accepted
from genie3d_api.fusion_geometry import upright_transform
from scripts.diagnostics.fusion_inspect import inspect


def run(source, evidence_path, output):
    import psutil
    if psutil.virtual_memory().available < 1536*1024**2:
        raise RuntimeError('Below unchanged 1.5 GiB launch reserve')
    output.mkdir(parents=True, exist_ok=False)
    spec = json.loads((source/'spec.json').read_text())
    mesh = trimesh.load(source/'assembled-cells.glb', force='mesh', process=False)
    evidence = EvidenceBundle.load(evidence_path)
    for item in spec['candidates']:
        if evidence.source_ids[item['source_index']] != item['source_id']:
            raise ValueError('Evidence identities do not match cached assembly')
    caps = cut_cap_faces(mesh, spec)
    proposal, report = propose_transition(mesh, caps)
    proposal.export(output/'proposal-world.glb')
    before = evaluate_mesh(mesh, evidence, resolution=256)
    after = evaluate_mesh(proposal, evidence, resolution=256)
    report.update(before=before, after=after,
        proposal_status=report['status'], photographic_support='evaluated_against_cached_DA3_cameras_and_depths',
        photo_gate=refinement_accepted(before, after),
        accepted=False, status='experimental_review_required',
        acceptance_note='Photographic improvement and user seam review both required; no automatic promotion.')
    (output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    transform = upright_transform(evidence, mesh)
    for name, surface in [('before', mesh), ('proposal', proposal)]:
        surface.apply_transform(transform)
        surface.export(output/f'{name}.glb')
        inspect(output/f'{name}.glb', output/f'{name}.png')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.source, args.evidence, args.output)
