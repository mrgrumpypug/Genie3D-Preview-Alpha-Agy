"""CPU-only saved Fusion visibility audit; never loads models or changes a cache."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import cv2
import numpy as np
import psutil
import trimesh
from PIL import Image

from genie3d_api.materials.fusion_observations import prepare_fusion_observations
from genie3d_api.materials.observations import MaterialCamera, render_buffers, _raster


def audit(source, materials, destination, refine=False):
    destination.mkdir(parents=True, exist_ok=False)
    observations = prepare_fusion_observations(source / 'state.json', destination / 'observations')
    mesh = trimesh.load(materials / 'proposal.glb', force='mesh', process=False)
    uv = np.asarray(mesh.visual.uv)
    resolution = 1024
    _, ids, bary = _raster(np.column_stack([uv[:, 0]*(resolution-1), (1-uv[:, 1])*(resolution-1)]),
                           np.ones(len(uv)), np.asarray(mesh.faces), resolution, resolution)
    indices = np.flatnonzero(ids >= 0)
    fi = ids.ravel()[indices]
    points = (np.asarray(mesh.vertices)[mesh.faces[fi]]*bary.reshape(-1, 3)[indices, :, None]).sum(axis=1)
    normal = np.asarray(mesh.face_normals)[fi]
    unions = {name: np.zeros(len(points), bool) for name in ('visible', 'mask', 'edge', 'depth')}
    rows = []
    for index, observation in enumerate(observations):
        camera = MaterialCamera.from_dict(observation['camera'])
        rgba = np.asarray(Image.open(observation['image']).convert('RGBA'))
        refinement = None
        if refine:
            from genie3d_api.materials.camera_refinement import refine_material_camera
            camera, refinement = refine_material_camera(mesh, camera, rgba[..., 3])
            (destination / f'camera-{index}.json').write_text(json.dumps(camera.to_dict(), indent=2))
        depth, _, _ = render_buffers(mesh, camera)
        target = rgba[..., 3] >= 254
        mask = cv2.erode(target.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        max_depth = cv2.dilate(depth, np.ones((3, 3), np.uint8))
        min_depth = cv2.erode(np.where(depth > 0, depth, np.finfo(np.float32).max), np.ones((3, 3), np.uint8))
        edge = mask & (depth > 0) & ((max_depth-min_depth) < np.maximum(depth*.03, 1e-6))
        source_depth = np.load(observation['depth'], allow_pickle=False)
        valid = edge & np.isfinite(source_depth) & (source_depth > 0)
        values = np.flatnonzero(valid)[::max(1, int(valid.sum()/10000))]
        fit = np.linalg.lstsq(np.column_stack([source_depth.ravel()[values], np.ones(len(values))]),
                              depth.ravel()[values], rcond=None)[0]
        residual = np.abs(source_depth*fit[0]+fit[1]-depth)/np.maximum(depth, 1e-8)
        trusted = valid & (residual < .03) if fit[0] > 0 else edge
        pixel, z = camera.project(points)
        x, y = np.rint(pixel).astype(np.int64).T
        chosen = np.flatnonzero((z > 0) & (x >= 0) & (y >= 0) & (x < camera.width) & (y < camera.height))
        direction = camera.center-points
        direction /= np.maximum(np.linalg.norm(direction, axis=1, keepdims=True), 1e-8)
        facing = np.einsum('ij,ij->i', normal, direction)
        tolerance = z[chosen]*.003 + np.max(mesh.extents)/max(camera.width, camera.height)
        chosen = chosen[(facing[chosen] > .08) & (np.abs(z[chosen]-depth[y[chosen], x[chosen]]) <= tolerance)]
        fractions = {}
        for name, gate in [('visible', depth > 0), ('mask', mask), ('edge', edge), ('depth', trusted)]:
            accepted = chosen[gate[y[chosen], x[chosen]]]
            unions[name][accepted] = True
            fractions[name] = len(accepted)/len(points)
        row = {'view': index, 'refinement': refinement, 'size': [camera.width, camera.height], 'silhouette_iou':
               float(np.count_nonzero(target & (depth > 0))/max(1, np.count_nonzero(target | (depth > 0)))),
               'source_depth_fit': fit.tolist(), 'relative_depth_residual_percentiles':
               np.percentile(residual[valid], [25, 50, 75, 90]).tolist(), 'atlas_fraction_after_gate': fractions}
        rows.append(row)
        overlay = rgba[..., :3].copy()
        overlay[(depth > 0) & ~target] = [255, 30, 30]
        overlay[target & ~(depth > 0)] = [30, 30, 255]
        overlay[edge & ~trusted] = (overlay[edge & ~trusted]*.4 + np.array([255, 180, 0])*.6).astype(np.uint8)
        Image.fromarray(overlay).save(destination / f'view-{index}-gates.png')
        print(json.dumps(row), flush=True)
    result = {'triangles': len(mesh.faces), 'occupied_texels': len(points), 'views': rows,
              'union_atlas_fraction_after_gate': {name: float(mask.mean()) for name, mask in unions.items()}}
    (destination / 'report.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result['union_atlas_fraction_after_gate']), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--materials', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--refine', action='store_true')
    args = parser.parse_args()
    audit(args.source, args.materials, args.output, args.refine)
