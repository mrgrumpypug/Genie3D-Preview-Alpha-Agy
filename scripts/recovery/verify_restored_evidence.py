"""Exercise restored DA3 using saved project inputs in a fresh output folder."""
import argparse
import json
import time
import zipfile
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(root / 'output/verification'):
        raise RuntimeError('Verification output must stay inside output/verification')
    out.mkdir(parents=True, exist_ok=False)
    project = root / 'output/verification/fusion25-native-20261016-a/Fusion-2.5-fresh-car.genie3d'
    images = []
    with zipfile.ZipFile(project) as archive:
        for name in archive.namelist():
            if name.startswith('multi/') and name.lower().endswith(('.png', '.jpg', '.jpeg')) and 'mask' not in name.lower():
                destination = out / ('view-' + str(len(images)) + Path(name).suffix)
                with destination.open('xb') as target:
                    target.write(archive.read(name))
                images.append(str(destination))
                if len(images) == 2:
                    break
    if len(images) != 2:
        raise RuntimeError('Two original saved project views required')
    from genie3d_api.isolated_worker import run_isolated
    start = time.monotonic()
    result = run_isolated('genie3d_api.fusion_pipeline:extract_da3_evidence_isolated',
        args=[images, str(out / 'evidence.npz')], kwargs={'process_res': 504, 'seed': 0},
        work_dir=out / 'worker', timeout_s=600, log=lambda message: print(message, flush=True))
    from genie3d_api.fusion_evidence import EvidenceBundle
    import numpy as np
    bundle = EvidenceBundle.load(out / 'evidence.npz')
    assert len(bundle.depth) == 2
    assert np.isfinite(bundle.depth).all() and np.any(bundle.depth > 0)
    report = dict(status='pass', result=result, elapsed_seconds=time.monotonic()-start,
                  depth_shape=list(bundle.depth.shape), finite_positive_depth=True,
                  scope='Real restored DA3 inference and calibrated evidence archive validation; original project unchanged.')
    (out / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
