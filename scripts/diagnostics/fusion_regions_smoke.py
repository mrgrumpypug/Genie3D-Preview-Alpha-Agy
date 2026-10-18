"""One CPU regional-fusion smoke from preserved candidates; no model inference."""
from pathlib import Path
import argparse
import json
import sys
import time
import numpy as np
import trimesh
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.fusion_evidence import EvidenceBundle, compute_support, evaluate_mesh
from genie3d_api.fusion_geometry import upright_transform, validate_surface
from genie3d_api.fusion_regions import fuse_candidates
from genie3d_api.fusion_resources import ResourceMonitor


def run(state_path, output, resolution, preferred_prior=None, method="assembly"):
    state_path, output = Path(state_path), Path(output)
    state = json.loads(state_path.read_text(encoding="utf-8"))
    evidence = compute_support(EvidenceBundle.load(state_path.parent/"evidence.npz"))
    output.mkdir(parents=True, exist_ok=False)
    if method == 'assembly':
        from genie3d_api.fusion_photo_detail import photo_detail_evidence
        print('Matching original-photo detail evidence',flush=True)
        photo_detail_evidence([str(state_path.parent/s['image']) for s in state['sources']],evidence,output)
    candidates = []
    for prior in state["priors"]:
        if not prior.get("transform"):
            continue
        mesh = trimesh.load(state_path.parent/prior["path"], force="mesh", process=False)
        mesh.apply_transform(np.asarray(prior["transform"]))
        quality = evaluate_mesh(mesh, evidence, resolution=256)
        candidates.append((quality["objective"], mesh, evidence.source_ids.index(prior["source_id"]), prior, quality))
    if not candidates:
        raise ValueError("No saved registered candidates")
    candidates.sort(key=lambda c: c[0])
    if preferred_prior:
        if not any(c[3]['path'] == preferred_prior for c in candidates):
            raise ValueError('Preferred prior is not a registered candidate')
        candidates.sort(key=lambda c: c[3]['path'] != preferred_prior)
    start = time.perf_counter()
    monitor = ResourceMonitor().start()
    print(f"Fusing {len(candidates)} cached candidates using {method}; no GPU inference", flush=True)
    try:
        mesh, report = fuse_candidates([c[1] for c in candidates], [c[2] for c in candidates], evidence, output, resolution, method=method)
        report['preferred_prior'] = preferred_prior
        mesh.export(output/"world-mesh.glb")
        report["surface_validation"] = validate_surface(mesh)
        report["quality"] = evaluate_mesh(mesh, evidence, resolution=256)
        report["baseline_quality"] = candidates[0][4]
        report["candidate_order"] = [c[3]["path"] for c in candidates]
        report["cached_input_only"] = True
        report["vertices"], report["faces"] = len(mesh.vertices), len(mesh.faces)
        transform = upright_transform(evidence, mesh)
        mesh.apply_transform(transform)
        mesh.export(output/"result.glb")
        for index, item in enumerate(candidates):
            candidate = item[1].copy()
            candidate.apply_transform(transform)
            candidate.export(output/f"candidate-{index}.glb")
        palette = np.array([[95, 170, 255], [245, 175, 65], [190, 100, 235], [245, 100, 130], [60, 205, 130]], np.uint8)
        for path in output.glob("regions-view-*.npz"):
            with np.load(path) as data:
                labels = data["labels"]
                rgb = palette[np.maximum(labels, 0) % len(palette)]
                rgb[labels < 0] = 24
            Image.fromarray(rgb).save(path.with_suffix(".png"))
        report["seconds"] = round(time.perf_counter()-start, 2)
        report["resources"] = monitor.finish()
        (output/"report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({k: report[k] for k in ("vertices", "faces", "seconds", "surface_validation", "resources")}), flush=True)
    finally:
        monitor.finish()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--resolution", type=int, default=384)
    parser.add_argument("--preferred-prior")
    parser.add_argument("--method", choices=['assembly', 'selective', 'implicit'], default='assembly')
    args = parser.parse_args()
    run(args.state, args.output, args.resolution, args.preferred_prior, args.method)
