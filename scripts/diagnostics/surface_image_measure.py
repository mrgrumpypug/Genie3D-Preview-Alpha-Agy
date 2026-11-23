"""Independent post-run measurements and fixed-camera silhouette comparisons.

Run after both inference jobs finish. Does not alter meshes or acceptance gates.
"""
import argparse
import gc
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
from PIL import Image
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.materials.observations import fit_reference_camera, render_buffers, render_preview


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stats(mesh):
    _, counts = np.unique(mesh.edges_sorted, axis=0, return_counts=True)
    return dict(vertices=len(mesh.vertices), triangles=len(mesh.faces),
                components=int(mesh.body_count), euler_number=int(mesh.euler_number),
                watertight=bool(mesh.is_watertight), consistent_winding=bool(mesh.is_winding_consistent),
                oriented_volume=bool(mesh.is_volume), finite_vertices=bool(np.isfinite(mesh.vertices).all()),
                boundary_edges=int(np.sum(counts == 1)), nonmanifold_edges=int(np.sum(counts > 2)),
                exactly_zero_area_faces=int(np.sum(mesh.area_faces == 0)),
                bounds_model_units=mesh.bounds.tolist(), extents_model_units=mesh.extents.tolist(),
                area_model_units_squared=float(mesh.area), signed_volume_model_units_cubed=float(mesh.volume))


def distances(original, proposal, folder):
    directions, all_distances = [], []
    scale = float(max(original.extents))
    for name, source, target in [('source_to_proposal', original, proposal),
                                 ('proposal_to_source', proposal, original)]:
        samples, _ = trimesh.sample.sample_surface(source, 4096, seed=20261107)
        indices = np.linspace(0, len(source.vertices)-1, min(4096, len(source.vertices)), dtype=int)
        points = np.vstack([samples, source.vertices[indices]])
        measured = []
        for start in range(0, len(points), 128):
            _, distance, _ = trimesh.proximity.closest_point(target, points[start:start+128])
            measured.extend(distance / scale)
        measured = np.asarray(measured)
        np.savez_compressed(folder / (name + '.npz'), points=points, normalized_distances=measured)
        all_distances.append(measured)
        directions.append(dict(direction=name, points=len(points),
                               p95_fraction=float(np.percentile(measured, 95)), maximum_fraction=float(measured.max())))
    measured = np.concatenate(all_distances)
    return dict(method='Independent bidirectional exact point-to-triangle queries; 4096 area samples + up to4096 evenly indexed vertices/direction; seed20261107',
                normalization='largest original bounding-box extent; percentages are not millimetres',
                total_points=len(measured), p50_percent=float(np.median(measured)*100),
                p95_percent=float(np.percentile(measured, 95)*100), maximum_percent=float(measured.max()*100),
                volume_change_percent=(float(abs(proposal.volume/original.volume-1)*100)
                                       if original.is_volume and proposal.is_volume else None),
                signed_volume_formula_change_percent=float(abs(proposal.volume/original.volume-1)*100),
                volume_caveat='Enclosed-volume change is undefined for an open or inconsistently oriented mesh; signed-volume formula remains diagnostic only.',
                maximum_bound_change_percent=float(np.max(np.abs(original.bounds-proposal.bounds))/scale*100),
                directions=directions, caveat='Sampled maximum is not a certified Hausdorff bound. Source is a generated mesh, not ground-truth object geometry.')


def silhouette(mesh, camera, image, folder, name):
    rendered = render_buffers(mesh, camera)[0] > 0
    target = image[..., 3] > 127
    intersection, union = np.count_nonzero(rendered & target), np.count_nonzero(rendered | target)
    overlay = np.full((*target.shape, 3), 244, dtype=np.uint8)
    overlay[target & ~rendered] = [200, 95, 70]
    overlay[rendered & ~target] = [70, 140, 190]
    overlay[rendered & target] = [85, 105, 100]
    Image.fromarray(overlay).save(folder / (name + '-silhouette.png'))
    Image.fromarray(render_preview(mesh, camera)).save(folder / (name + '-reference.png'))
    return dict(iou=float(intersection/max(1, union)), intersection_pixels=int(intersection), union_pixels=int(union),
                input_only_pixels=int(np.count_nonzero(target & ~rendered)), model_only_pixels=int(np.count_nonzero(rendered & ~target)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--input', required=True)
    args = parser.parse_args(); root = Path(args.input).resolve()
    from genie3d_api.surfaces.runtime import paths
    runtime = paths()
    provenance = dict(captured='after generation runs; measurements do not load model weights',
        python=platform.python_version(), cpu=platform.processor(),
        package_versions={key: importlib.metadata.version(key) for key in ('numpy', 'scipy', 'trimesh', 'rtree', 'numba')},
        native_binary_sha256={key: sha(runtime[key]) for key in ('kernel', 'fit', 'instant', 'precision') if runtime[key]})
    (root/'measurement-runtime.json').write_text(json.dumps(provenance, indent=2))
    reports = []
    for name in ('panda', 'car'):
        folder = root / name; run = json.loads((folder / 'report.json').read_text())
        if run['status'] != 'generated':
            reports.append(dict(case=name, status='not_measured', reason=run.get('error'))); continue
        started = time.perf_counter(); report = dict(case=name, status='measuring')
        events = [json.loads(line) for line in (folder/'events.jsonl').read_text(encoding='utf-8').splitlines()]
        shape_done = next((event['elapsed_seconds'] for event in events
                           if 'Shape generation complete.' in event.get('log', '')), None)
        report['timings'] = dict(submission_to_shape_seconds=shape_done,
                                native_finish_seconds=run.get('surface', {}).get('elapsed_seconds'),
                                end_to_end_with_settled_sample_seconds=run['elapsed_seconds'])
        original_path = folder / 'surface/original.glb'
        proposal_path = folder / 'surface/fit/proposal.glb'
        delivered_path = folder / 'delivered.glb'
        original = load_mesh(original_path.read_bytes()); delivered = load_mesh(delivered_path.read_bytes())
        report.update(original=stats(original), delivered=stats(delivered),
                      original_geometry_retained=bool(np.array_equal(original.vertices, delivered.vertices)
                                                       and np.array_equal(original.faces, delivered.faces)))
        proposal = load_mesh(proposal_path.read_bytes()) if proposal_path.exists() else None
        if proposal is not None:
            report.update(proposal=stats(proposal), deviation=distances(original, proposal, folder))
        image = np.asarray(Image.open(folder / 'input.png').convert('RGBA'))
        deadline = time.monotonic()+300
        def guard():
            if time.monotonic() > deadline:
                raise TimeoutError('Silhouette camera search reached five-minute measurement budget')
        try:
            camera, fit = fit_reference_camera(original, image, check_cancel=guard,
                                               log=lambda text: print(f'[{name}] {text}', flush=True))
            (folder / 'camera.json').write_text(json.dumps(camera.to_dict(), indent=2))
            report['silhouette'] = dict(camera_search=fit, camera_fitted_to='original only; proposal/delivered use identical camera',
                resolution_pixels=[camera.width, camera.height],
                original=silhouette(original, camera, image, folder, 'original'),
                delivered=silhouette(delivered, camera, image, folder, 'delivered'),
                caveat='Optimized 2D outline overlap only. No unseen-side/interior/absolute3D accuracy or image-to-mesh ground truth is established.')
            if proposal is not None:
                report['silhouette']['proposal'] = silhouette(proposal, camera, image, folder, 'proposal')
        except Exception as error:
            report['silhouette_error'] = str(error)
        report.update(status='measured', measurement_seconds=time.perf_counter()-started,
                      artifact_sha256={str(path.relative_to(folder)): sha(path) for path in
                          [folder/'input.png', original_path, delivered_path, *([proposal_path] if proposal is not None else [])]})
        (folder / 'measurements.json').write_text(json.dumps(report, indent=2))
        reports.append(report)
        print(json.dumps(dict(case=name, status=report['status'], deviation=report.get('deviation'),
                              silhouette=report.get('silhouette', {}).get('original'),
                              original_retained=report['original_geometry_retained'])), flush=True)
        del original, proposal, delivered; gc.collect()
    (root / 'measurements.json').write_text(json.dumps(reports, indent=2))
