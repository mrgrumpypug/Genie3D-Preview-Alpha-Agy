"""Inspect photographic structure in the SAME raw frame as registered priors."""
import os
os.environ['OPENBLAS_NUM_THREADS']='2'
from pathlib import Path
import argparse
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
import trimesh
from genie3d_api.fusion_automatic import _reserve
from genie3d_api.fusion_evidence import EvidenceBundle,evaluate_mesh
from genie3d_api.da3_reconstruction import fuse_depths_to_printable_mesh
from genie3d_api.fusion_geometry import upright_transform
from scripts.diagnostics.fusion_reference_recover import render_comparison


def run(source,output,resolution):
    output.mkdir(parents=True,exist_ok=False);_reserve()
    evidence=EvidenceBundle.load(source/'evidence.npz')
    indices=[];seen=set()
    for i,identity in enumerate(evidence.source_ids):
        if identity in seen or (evidence.prior_assisted and evidence.prior_assisted[i]):continue
        seen.add(identity);indices.append(i)
    if len(indices)<2:raise ValueError('Independent photographic structure is unavailable')
    if not 64<=resolution<=512:raise ValueError('Unsupported structure resolution')
    hull=fuse_depths_to_printable_mesh(evidence.depth[indices],evidence.intrinsics[indices],
        evidence.extrinsics[indices],evidence.confidence[indices],evidence.masks[indices],
        voxel_resolution=resolution,normalize_output=False)
    hull.export(output/'photographic-world.glb')
    report=dict(status='structure_only_not_completed_fusion',accepted=False,resolution=resolution,
        photographic_frame='raw cameras; no centering, scale normalization, or upright transform',
        physical_scale='uncalibrated',bounds=hull.bounds.tolist(),faces=len(hull.faces),
        quality=evaluate_mesh(hull,evidence,resolution=128),live_promoted=False)
    transform=upright_transform(evidence,hull)
    display=hull.copy();display.apply_transform(transform)
    meshes=[display];labels=['photographic structure']
    state=json.loads((source/'state.json').read_text())
    for prior in state['priors']:
        mesh=trimesh.load(source/prior['path'],force='mesh',process=False)
        mesh.apply_transform(np.asarray(prior['transform']));mesh.apply_transform(transform)
        meshes.append(mesh);labels.append(prior['path'])
    render_comparison(meshes,labels,output/'comparison.png')
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','faces','bounds','physical_scale')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--resolution',type=int,default=256)
    args=parser.parse_args();run(args.source,args.output,args.resolution)
