"""Strict app-owned checkpoint loader; upstream model/forward/weights unchanged."""
import importlib.util
import inspect
import os
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parents[2]
native = root / 'output/experiments/supratex-source/deployment/runtime/qwen/examples/qwen_image_21/pbr'
sys.path.insert(0, str(native))
spec = importlib.util.spec_from_file_location('genie_checkpoint_streaming', root / 'genie3d_api/materials/checkpoint_streaming.py')
streaming = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = streaming
spec.loader.exec_module(streaming)
import torch
import inference_utils
import inference_offload


def explicit_load(model_class, component, device, dtype, converter=None):
    from diffsynth.core.vram.initialization import skip_model_initialization
    constructor = inspect.signature(model_class.__init__).parameters
    config = {key: value for key, value in component['config'].items() if key in constructor and key != 'self'}
    with skip_model_initialization():
        model = model_class(**config)
    # dtype-only conversion leaves parameters on meta and preserves native
    # class-specific FP32 buffer restoration, including Qwen rotary buffers.
    model.to(dtype=dtype).eval().requires_grad_(False)
    streaming.bind_checkpoint(model, component['files'], converter=converter)
    inference_utils.log(f'Bound complete {model_class.__name__} checkpoint; parameters stay unloaded between stages.')
    return model


def build_model(cfg, device):
    from peft import LoraConfig, inject_adapter_in_model
    from diffsynth.models.qwen_image_21_dit import QwenImage21DiT
    from diffsynth.pipelines.qwen_image_21_pbr import QwenImage21PBRModel
    dit = explicit_load(QwenImage21DiT, inference_utils.checkpoint_component(Path(cfg['model_root']), 'transformer'), device, torch.bfloat16)
    if len(dit.transformer_blocks) != 32:
        raise ValueError('Expected complete pretrained32-layer backbone')
    config = LoraConfig(r=cfg['lora_rank'], lora_alpha=cfg['lora_alpha'], lora_dropout=0., bias='none',
        target_modules=['attn.to_q', 'attn.to_k', 'attn.to_v', 'attn.to_out.0'] + (['proj_out'] if cfg['lora_output_projection'] else []))
    model = QwenImage21PBRModel(inject_adapter_in_model(config, dit))
    for parameter in model.parameters():
        if parameter.requires_grad:
            parameter.data = parameter.data.float()
    return model


def strict_adapter(model, weights):
    expected = {name: parameter for name, parameter in model.named_parameters() if parameter.requires_grad}
    if expected.keys() != weights.keys():
        raise ValueError('Adapter key set differs from constructed model')
    for name, parameter in expected.items():
        tensor = weights[name]
        if tensor.shape != parameter.shape or tensor.dtype != parameter.dtype or not torch.isfinite(tensor).all():
            raise ValueError(f'Adapter tensor mismatch: {name}')
        path, key = name.rsplit('.', 1) if '.' in name else ('', name)
        model.get_submodule(path)._parameters[key] = torch.nn.Parameter(tensor, requires_grad=False)
    model.eval().requires_grad_(False)


inference_utils.explicit_load = explicit_load
inference_utils.build_model = build_model
inference_offload.sequential_cpu_offload = streaming.streamed_offload
inference_offload.stage_on_device = lambda model, device, enabled=True: streaming.streamed_offload(model, (), device, enabled)
# run_path supplies a globals copy; replace the adapter entry after definitions
# through an owned wrapper so all upstream validation/output code still runs.
namespace = runpy.run_path(str(native / 'infer.py'), run_name='genie_native_qwen')
namespace['main'].__globals__['strict_load_adapter'] = strict_adapter
if os.environ.get('GENIE_MATERIAL_DETERMINISTIC') == '1':
    original_load = namespace['load_checkpoint']
    def deterministic_checkpoint(path):
        config, weights, step = original_load(path)
        return config | {'deterministic_algorithms': True}, weights, step
    namespace['main'].__globals__['load_checkpoint'] = deterministic_checkpoint
namespace['main']()
