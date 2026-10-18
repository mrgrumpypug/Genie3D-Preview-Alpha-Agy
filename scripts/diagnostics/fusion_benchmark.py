"""Deterministic, model-free geometry benchmark. Synthetic evidence is labelled.

Run: venv/Scripts/python.exe scripts/diagnostics/fusion_benchmark.py --output output/verification/fusion-benchmark
This tests reconstruction mathematics, not learned model or real-photo accuracy.
"""
import argparse
import json
from pathlib import Path
import sys
import time
import numpy as np
import trimesh
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.fusion_evidence import (EvidenceBundle, compute_support, render_depth, evaluate_mesh,
    backproject, refinement_accepted, surface_labels)
from genie3d_api.fusion_geometry import fuse_sdf, refine_surface


def fixtures():
    body = trimesh.creation.box([1, 0.7, 0.8])
    extra = trimesh.creation.icosphere(subdivisions=1, radius=0.22)
    extra.apply_translation([0.65, 0.1, 0])
    organic = trimesh.creation.icosphere(subdivisions=2, radius=0.55)
    organic.vertices[:, 1] *= 1.4
    thin = trimesh.creation.box([1, 0.08, 0.7])
    hole = trimesh.creation.annulus(r_min=0.22, r_max=0.55, height=0.25, sections=32)
    separate = body.copy()
    separate.apply_translation([-0.8, 0, 0])
    return {"asymmetric": trimesh.util.concatenate([body, extra]), "organic": organic,
            "thin": thin, "hole": hole, "disconnected": trimesh.util.concatenate([separate, extra])}


def camera(angle, distance=3.5):
    center = np.array([np.sin(angle)*distance, 1.0, np.cos(angle)*distance])
    forward = -center/np.linalg.norm(center)
    right = np.cross(forward, [0, 1, 0])
    right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    r = np.stack([right, down, forward])
    return np.column_stack([r, -r@center])


def synthetic_evidence(mesh, count=4, sparse=False, resolution=48, offset=0):
    # Two narrow opposite clusters deliberately leave large unobserved angular gaps.
    angles = (np.linspace(0, 2*np.pi, count, endpoint=False) if not sparse else
              np.concatenate([center+np.linspace(-.08, .08, count//2) for center in (0, np.pi)])) + offset
    cameras = np.stack([camera(a) for a in angles])
    k = np.array([[resolution*1.4, 0, resolution/2], [0, resolution*1.4, resolution/2], [0, 0, 1.]])
    depths = np.stack([render_depth(mesh, k, e, (resolution, resolution)) for e in cameras])
    bundle = EvidenceBundle(depths, np.repeat(k[None], count, 0), cameras,
                            np.ones_like(depths), depths > 0, [f"synthetic-{i}" for i in range(count)])
    return compute_support(bundle)


def geometry_error(mesh, truth, evidence):
    """Bounded point-to-triangle distances, normalized by ground-truth diagonal."""
    points = []
    for i in range(len(evidence.depth)):
        xyz = backproject(evidence.depth[i], evidence.intrinsics[i], evidence.extrinsics[i])
        points.extend(xyz[evidence.masks[i] & (evidence.support[i] > 0)])
    diagonal = max(float(np.linalg.norm(truth.extents)), 1e-8)
    def distances(target, samples):
        if not len(samples):
            return None
        samples = np.asarray(samples)[::max(1, len(samples)//128)][:128]
        measured = []
        for start in range(0, len(samples), 8):
            measured.extend(trimesh.proximity.closest_point_naive(target, samples[start:start+8])[1])
        return {"mean": float(np.mean(measured)/diagonal), "p95": float(np.percentile(measured, 95)/diagonal),
                "samples": len(samples)}
    labels = surface_labels(mesh, evidence)
    return {"observed_truth_to_mesh": distances(mesh, points),
            "inferred_mesh_to_truth": distances(truth, mesh.vertices[labels == 0]),
            "normalization": "ground-truth bounding-box diagonal"}


def adversarial_checks(truth):
    import copy
    from scipy.ndimage import gaussian_filter
    original = synthetic_evidence(truth, 4)
    baseline = evaluate_mesh(truth, original, 48)
    records = {}
    for name in ('reordered', 'duplicate', 'blurred_depth_proxy', 'contradictory'):
        variant = copy.deepcopy(original)
        indices = [3, 2, 1, 0] if name == 'reordered' else [0, 1, 2, 3, 0] if name == 'duplicate' else list(range(4))
        for field in ('depth', 'intrinsics', 'extrinsics', 'confidence', 'masks'):
            setattr(variant, field, getattr(variant, field)[indices].copy())
        variant.source_ids = [original.source_ids[i] for i in indices]
        if name == 'blurred_depth_proxy':
            # A mathematics stress test, explicitly not a test of photo blur/model behavior.
            variant.depth[0] = gaussian_filter(variant.depth[0], 1.5)
        if name == 'contradictory':
            variant.depth[0] *= 1.25
        compute_support(variant)
        quality = evaluate_mesh(truth, variant, 48)
        records[name] = {"quality": quality, "conflict_pixels": int((variant.conflict > 0).sum())}
        if name in ('reordered', 'duplicate'):
            assert abs(quality['objective']-baseline['objective']) < 1e-7
            assert abs(quality['coverage']-baseline['coverage']) < 1e-7
    return records


def imperfect_prior_check(truth):
    evidence = synthetic_evidence(truth, 8)
    held_out = synthetic_evidence(truth, 6, offset=np.pi/12)
    prior = truth.copy()
    prior.vertices = prior.vertices*.92
    before = evaluate_mesh(prior, evidence, 48)
    proposal, _ = fuse_sdf(prior, evidence, 96)
    after_sdf = evaluate_mesh(proposal, evidence, 48)
    accepted = refinement_accepted(before, after_sdf)
    result, _, steps = refine_surface(proposal if accepted else prior, evidence)
    return {"source": "synthetic-known-geometry", "prior_perturbation": "uniform 0.92 scale",
            "before": before, "sdf_proposal": after_sdf, "sdf_accepted": accepted,
            "after": evaluate_mesh(result, evidence, 48), "surface_steps": steps,
            "held_out_before": evaluate_mesh(prior, held_out, 48),
            "held_out_after": evaluate_mesh(result, held_out, 48),
            "geometry_before": geometry_error(prior, truth, evidence),
            "geometry_after": geometry_error(result, truth, evidence)}


def run(output, counts=(2, 4, 8, 20)):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    records = []
    for name, truth in fixtures().items():
        truth.export(output/f'{name}-truth.glb')
        held_out = synthetic_evidence(truth, 6, offset=np.pi/12)
        for count in counts:
            for sparse in (False, True):
                started = time.perf_counter()
                evidence = synthetic_evidence(truth, count, sparse)
                before = evaluate_mesh(truth, evidence, 48)
                # Exact prior is an invariance test: fusion must not invent symmetry or delete parts.
                fused, provenance = fuse_sdf(truth, evidence, resolution=64)
                after = evaluate_mesh(fused, evidence, 48)
                repeated = evaluate_mesh(fused, evidence, 48)
                noise = abs(repeated['objective']-after['objective'])
                accepted = refinement_accepted(before, after, noise=max(noise, 1e-4))
                retained = fused if accepted else truth
                trial = output/f'{name}-{count}-{"sparse" if sparse else "orbit"}'
                trial.mkdir(exist_ok=True)
                evidence.save(trial/'evidence.npz')
                fused.export(trial/'proposal.glb')
                # Red = observed silhouette, blue = proposal; agreement appears magenta.
                depth = render_depth(fused, evidence.intrinsics[0], evidence.extrinsics[0], (48, 48))
                overlay = np.zeros((48, 48, 3), np.uint8)
                overlay[..., 0] = evidence.masks[0]*255
                overlay[..., 2] = (depth > 0)*255
                Image.fromarray(overlay).resize((384, 384), Image.Resampling.NEAREST).save(trial/'silhouette-overlay.png')
                record = {"object": name, "source": "synthetic-known-geometry", "count": count,
                          "capture": "sparse" if sparse else "orbit", "before": before, "after": after,
                          "proposal_accepted": accepted, "retained": evaluate_mesh(retained, evidence, 48),
                          "held_out_proposal": evaluate_mesh(fused, held_out, 48),
                          "geometry_error": geometry_error(fused, truth, evidence),
                          "repeat_evaluation_objective_delta": noise,
                          "watertight": bool(fused.is_watertight), "components": len(fused.split()),
                          "observed_vertices": int((provenance == 1).sum()),
                          "seconds": round(time.perf_counter()-started, 3)}
                records.append(record)
                print(name, count, record["capture"], record["seconds"], flush=True)
                (output/"metrics.json").write_text(json.dumps({"seed": 0, "records": records,
                    "real_photo_validation": "separate GPU report; not established by these fixtures",
                    "repeat_scope": "CPU evaluation only; learned-model repeat variability remains unmeasured"}, indent=2))
        (output/f'{name}-adversarial.json').write_text(json.dumps(adversarial_checks(truth), indent=2))
        (output/f'{name}-imperfect-prior.json').write_text(json.dumps(imperfect_prior_check(truth), indent=2))
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    run(args.output, (2, 4) if args.quick else (2, 4, 8, 20))
