"""Compare a preserved cached result with depth-gated Poisson, without inference."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '2'
from pathlib import Path
import argparse
import json
import sys
import time
import numpy as np
import trimesh
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.fusion_buffers import DiskMeshes
from genie3d_api.fusion_evidence import EvidenceBundle, evaluate_mesh, project
from genie3d_api.fusion_geometry import upright_transform
from genie3d_api.fusion_seamless import fuse_candidates_seamless
from scripts.diagnostics.fusion_inspect import inspect


def previous_pooling(meshes, indices, evidence):
    """v2 comparison: facing/mask/confidence only, full primary anchor, no displacement."""
    import pymeshlab
    points, normals = [], []
    h, w = evidence.depth.shape[1:]
    for mesh, index in zip(meshes, indices):
        pts, faces = trimesh.sample.sample_surface(mesh, 120_000, seed=index)
        norms = mesh.face_normals[faces]
        e = evidence.extrinsics[index]
        ray = -e[:3, :3].T @ e[:3, 3] - pts
        cosine = np.sum(norms * ray / np.maximum(np.linalg.norm(ray, axis=1, keepdims=True), 1e-6), axis=1)
        uv, z = project(pts, evidence.intrinsics[index], e)
        xy = np.rint(np.nan_to_num(uv, nan=-1, posinf=-1, neginf=-1)).astype(int)
        ids = np.flatnonzero((cosine > .15) & (z > .05) & (xy[:, 0] >= 0)
            & (xy[:, 0] < w) & (xy[:, 1] >= 0) & (xy[:, 1] < h))
        x, y = xy[ids].T
        conf = evidence.confidence[index, y, x]
        keep = evidence.masks[index, y, x] & (conf >= np.percentile(conf, 20)) if len(ids) else []
        points.append(pts[ids[keep]])
        normals.append(norms[ids[keep]])
        del mesh
    primary = meshes[0]
    pts, faces = trimesh.sample.sample_surface(primary, 20_000, seed=0)
    points.append(pts)
    normals.append(primary.face_normals[faces])
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=np.vstack(points), v_normals_matrix=np.vstack(normals)))
    ms.generate_surface_reconstruction_screened_poisson(depth=9, pointweight=4.0)
    result = trimesh.Trimesh(ms.current_mesh().vertex_matrix(), ms.current_mesh().face_matrix(), process=False)
    result = max(result.split(only_watertight=False), key=lambda c: float(c.area))
    if not result.is_watertight:
        trimesh.repair.fill_holes(result)
        trimesh.repair.fix_inversion(result)
        trimesh.repair.fix_winding(result)
    trimesh.repair.fix_normals(result, multibody=True)
    return result


def run(source, output):
    output.mkdir(parents=True, exist_ok=False)
    state = json.loads((source/'state.json').read_text(encoding='utf-8'))
    evidence = EvidenceBundle.load(source/'evidence.npz')
    priors = [p for p in state['priors'] if p.get('transform') is not None]
    priors.sort(key=lambda p: p['source_id'] != state['settings'].get('preferred_source_id'))
    order = state.get('regional_candidate_order')
    if order:
        priors.sort(key=lambda p: order.index(p['path']))
    indices = [list(evidence.source_ids).index(p['source_id']) for p in priors]
    meshes = DiskMeshes([source/f'cached-aligned-{i}.npz' for i in range(len(priors))])
    before = previous_pooling(meshes, indices, evidence)
    start = time.perf_counter()
    after, report = fuse_candidates_seamless(meshes, indices, evidence, output,
        resolution=state['settings'].get('octree_res', 384))
    report['seconds'] = time.perf_counter() - start
    report['baseline'] = 'v2 pooling reproduced on identical cached candidates; seeded sampling for both paths'
    print(json.dumps(report), flush=True)
    for name, mesh in [('before', before), ('after', after)]:
        report[name] = evaluate_mesh(mesh, evidence, resolution=128)
    (output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    transform = upright_transform(evidence, before)
    for name, mesh in [('before', before), ('after', after)]:
        mesh.apply_transform(transform)
        mesh.export(output/f'{name}.glb')
        inspect(output/f'{name}.glb', output/f'{name}.png')
    print('Saved comparison and report', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.source, args.output)
