"""Run the production DA3 unordered-photo adapter and emit mesh diagnostics."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genie3d_api.da3_reconstruction import reconstruct_to_mesh


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", help="2-20 overlapping photos in arbitrary order")
    parser.add_argument("--output", default="output/verification/multiphoto/da3-mesh.glb")
    parser.add_argument("--voxel-resolution", type=int, default=192, choices=(96, 128, 160, 192, 224, 256))
    parser.add_argument("--confidence-percentile", type=float, default=40.0)
    args = parser.parse_args()
    if not 2 <= len(args.images) <= 20:
        parser.error("provide 2-20 images")
    missing = [path for path in args.images if not Path(path).is_file()]
    if missing:
        parser.error(f"missing input: {missing[0]}")

    output = (ROOT / args.output).resolve() if not Path(args.output).is_absolute() else Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    diagnostics = reconstruct_to_mesh(
        [str(Path(path).resolve()) for path in args.images],
        str(output),
        voxel_resolution=args.voxel_resolution,
        confidence_percentile=args.confidence_percentile,
        log=lambda message: print(message, flush=True),
    )
    print(json.dumps({**diagnostics, "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
