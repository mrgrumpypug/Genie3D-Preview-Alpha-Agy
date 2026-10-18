"""Bounded real shape inference after dependency recovery; never replaces a project."""
import json
import time
import zipfile
import argparse
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--steps', type=int, default=40)
    parser.add_argument('--resolution', type=int, default=256)
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT / 'output/verification'):
        raise RuntimeError('Verification output must stay inside output/verification')
    out.mkdir(parents=True, exist_ok=False)
    archive = ROOT / 'output/verification/fusion25-native-20261016-a/Fusion-2.5-fresh-car.genie3d'
    source = out / 'input.png'
    with zipfile.ZipFile(archive) as z:
        selected = None
        for name in z.namelist():
            if name.lower().endswith('.png'):
                with z.open(name) as f, Image.open(f) as image:
                    if image.mode == 'RGBA' and min(image.size) >= 256 and image.getchannel('A').getextrema() == (0, 255):
                        image.save(source)
                        selected = name
                        break
        if selected is None:
            raise RuntimeError('No saved foreground image suitable for the restoration smoke test')
    from genie3d_api.isolated_worker import run_isolated
    start = time.monotonic()
    result = run_isolated('genie3d_api.fusion_pipeline:generate_hunyuan_prior_isolated',
        args=[str(source), str(out / 'result.glb')],
        kwargs={'steps': args.steps, 'octree_res': args.resolution, 'guidance': 6., 'seed': 0},
        work_dir=out / 'worker', timeout_s=2700, log=lambda s: print(s, flush=True))
    import numpy as np
    import trimesh
    mesh = trimesh.load(out / 'result.glb', force='mesh', process=False)
    if not len(mesh.vertices) or not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise RuntimeError('Restored shape pipeline did not export finite nonempty geometry')
    report = dict(status='pass', elapsed_seconds=time.monotonic()-start,
        result=result, reopened_vertices=len(mesh.vertices), reopened_faces=len(mesh.faces),
        settings=dict(steps=args.steps, octree_resolution=args.resolution, guidance=6., seed=0),
        scope='Real restored-runtime inference and GLB reopen. Saved project and application defaults unchanged.')
    (out / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
