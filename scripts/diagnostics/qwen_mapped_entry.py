"""App-owned experiment bootstrap; upstream source and inference math unchanged."""
import importlib.util
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parents[2]
native = root / 'output/experiments/supratex-source/deployment/runtime/qwen/examples/qwen_image_21/pbr'
sys.path.insert(0, str(native))
spec = importlib.util.spec_from_file_location('genie_mapped_offload', root / 'genie3d_api/materials/mapped_offload.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
import inference_offload
inference_offload.sequential_cpu_offload = module.mapped_cpu_offload
runpy.run_path(str(native / 'infer.py'), run_name='__main__')
