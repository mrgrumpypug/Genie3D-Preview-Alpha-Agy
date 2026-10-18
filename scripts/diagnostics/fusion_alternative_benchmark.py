"""Explicit alternative-provider experiment in a separate Python environment.

Inputs are a saved reconstruction state; source photos never leave this machine.
No implicit installation, model download, or production backend selection.
"""
from pathlib import Path
import argparse
import json
import sys
import time
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.isolated_worker import run_isolated

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--python", required=True)
    parser.add_argument("--moge-checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.moge_checkpoint.is_file():
        raise SystemExit("Supply a locally verified MoGe-3 checkpoint; this experiment never downloads weights.")
    state = json.loads(args.state.read_text())
    folder = args.state.parent
    images = [str(folder/s["image"]) for s in state["sources"]]
    masks = [str(folder/s["mask"]) for s in state["sources"]]
    args.output.mkdir(parents=True, exist_ok=False)
    # Model loaders must use provisioned caches, never fetch arbitrary latest weights during a comparison.
    import os
    os.environ["HF_HUB_OFFLINE"] = "1"
    results = {}
    stages = [("match_pairs", [images, masks, str(args.output)]),
              ("solve_cameras", [images, str(args.output)]),
              ("estimate_depth", [images, masks, str(args.output), str(args.output/"evidence.npz"), str(args.moge_checkpoint)])]
    for name, values in stages:
        start = time.perf_counter()
        try:
            result = run_isolated(f"genie3d_api.fusion_alternative:{name}", args=values,
                python_executable=args.python, log=lambda m: print(m, flush=True), timeout_s=1800)
            results[name] = {"seconds": time.perf_counter()-start, "result": result}
        except Exception as error:
            results[name] = {"status": "failed", "error": str(error)}
            (args.output/"experiment.json").write_text(json.dumps(results, indent=2))
            raise
        (args.output/"experiment.json").write_text(json.dumps(results, indent=2))
