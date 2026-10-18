"""Bounded first-step comparison. No export, no downloads, no app shutdown.

Run with --mode single or fusion. Parent stops its own child below 768 MiB
available RAM or after 120 seconds. Input is a preserved reconstruction mask.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def child(mode, source, empty_dit=False, mapped_offload=False, stream_blocks=False):
    import psutil
    def sample(phase):
        m = psutil.Process().memory_info()
        data = dict(phase=phase, rss=m.rss, private=getattr(m, 'private', m.vms),
                    available=psutil.virtual_memory().available)
        torch = sys.modules.get('torch')
        if torch is not None and torch.cuda.is_initialized():
            data.update(cuda_allocated=torch.cuda.memory_allocated(), cuda_reserved=torch.cuda.memory_reserved())
        print('MEMORY ' + json.dumps(data), flush=True)
    sample('start')
    from genie3d_api import gen_runner
    sample('runner_imported')
    original_get = gen_runner.get_pipeline
    class StepComplete(Exception):
        pass
    def completed(*args):
        sample('first_step_complete')
        raise StepComplete()
    def get_pipeline(*args, **kwargs):
        import hy3dgen.shapegen.pipelines as implementation
        if mapped_offload or stream_blocks:
            def offload(self, gpu_id=None, device='cuda'):
                import torch
                from accelerate import cpu_offload
                self.device = torch.device(device)
                self._all_hooks = []
                from accelerate import cpu_offload_with_hook
                _, cond_hook = cpu_offload_with_hook(self.conditioner, self.device)
                self._all_hooks.append(cond_hook)
                self.model.register_forward_pre_hook(lambda *_: cond_hook.offload())
                if stream_blocks:
                    from genie3d_api.hunyuan_memory import stream_transformer_blocks
                    checkpoint = Path(gen_runner.WEIGHTS_PATH)/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1/model.fp16.safetensors'
                    stream_transformer_blocks(self.model, checkpoint, self.device)
                else:
                    for part in self.model.blocks:
                        cpu_offload(part, execution_device=self.device,
                                    preload_module_classes=[type(part).__name__])
                for name, part in self.model.named_children():
                    if name != 'blocks':
                        part.to(self.device)
                # VAE decode is called directly, so retain its existing whole-model
                # hook for this first-diffusion-step experiment (decode is not run).
                _, hook = cpu_offload_with_hook(self.vae, self.device)
                self._all_hooks.append(hook)
            implementation.Hunyuan3DDiTPipeline.enable_model_cpu_offload = offload
        instantiate = implementation.instantiate_from_config
        def measured_instantiate(config, *a, **k):
            target = config.get('target', '').split('.')[-1]
            sample('before_construct_' + target)
            if empty_dit and 'DiT' in target:
                from accelerate import init_empty_weights
                with init_empty_weights():
                    model = instantiate(config, *a, **k)
            else:
                model = instantiate(config, *a, **k)
            sample('after_construct_' + target)
            return model
        implementation.instantiate_from_config = measured_instantiate
        sample('before_load')
        try:
            pipeline = original_get(*args, **kwargs)
        finally:
            implementation.instantiate_from_config = instantiate
        sample('after_load')
        for name in ('prepare_image', 'encode_cond', 'prepare_latents'):
            original = getattr(pipeline, name)
            def measured(*a, _name=name, _original=original, **k):
                sample('before_' + _name)
                value = _original(*a, **k)
                sample('after_' + _name)
                return value
            setattr(pipeline, name, measured)
        original_call = type(pipeline).__call__
        def call(self, *a, **k):
            k.update(callback=completed, callback_steps=1)
            return original_call(self, *a, **k)
        type(pipeline).__call__ = call
        return pipeline
    gen_runner.get_pipeline = get_pipeline
    try:
        if mode == 'fusion':
            from genie3d_api.fusion_pipeline import generate_hunyuan_prior_isolated
            sample('fusion_imported')
            generate_hunyuan_prior_isolated(source, 'unused.glb', steps=40, octree_res=256, guidance=6., log=print)
        else:
            from PIL import Image
            pipeline = get_pipeline(model_version='2.1', log_fn=print)
            with Image.open(source) as image:
                formatted = gen_runner.format_image_for_hunyuan(image.convert('RGBA'), target_size=512, target_ratio=.88, alpha_threshold=16)
            pipeline(image=formatted, num_inference_steps=40, guidance_scale=6., octree_resolution=256)
    except StepComplete:
        return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['single', 'fusion'], required=True)
    parser.add_argument('--source', required=True)
    parser.add_argument('--output')
    parser.add_argument('--child', action='store_true')
    parser.add_argument('--empty-dit', action='store_true')
    parser.add_argument('--mapped-offload', action='store_true')
    parser.add_argument('--stream-blocks', action='store_true')
    args = parser.parse_args()
    if args.child:
        return child(args.mode, args.source, args.empty_dit, args.mapped_offload, args.stream_blocks)
    import psutil
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    samples = []
    reason = 'completed'
    with (output/'worker.log').open('w', encoding='utf-8') as log:
        command = [sys.executable, str(Path(__file__).resolve()), '--child', '--mode', args.mode, '--source', args.source]
        if args.empty_dit:
            command.append('--empty-dit')
        if args.mapped_offload:
            command.append('--mapped-offload')
        if args.stream_blocks:
            command.append('--stream-blocks')
        proc = subprocess.Popen(command,
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            env={**os.environ, 'PYTHONUNBUFFERED':'1', 'PYTHONIOENCODING':'utf-8'},
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        started = time.monotonic()
        owned = psutil.Process(proc.pid)
        descendants = {}
        try:
            while proc.poll() is None:
                available = psutil.virtual_memory().available
                try:
                    descendants.update({p.pid: p for p in owned.children(recursive=True)})
                    rss = private = 0
                    for process in [owned, *descendants.values()]:
                        try:
                            m = process.memory_info()
                            rss += m.rss
                            private += getattr(m, 'private', m.vms)
                        except psutil.NoSuchProcess:
                            pass
                    samples.append(dict(seconds=round(time.monotonic()-started, 2), available=available,
                                        rss=rss, private=private))
                except psutil.NoSuchProcess:
                    break
                if available < 768*1024**2:
                    reason = 'reserve_stop'
                    break
                if time.monotonic()-started > 120:
                    reason = 'timeout'
                    break
                time.sleep(.2)
        finally:
            for process in reversed(list(descendants.values())):
                try:
                    process.kill()
                except psutil.NoSuchProcess:
                    pass
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=15)
            psutil.wait_procs(list(descendants.values()), timeout=15)
    if reason == 'completed' and proc.returncode != 0:
        reason = 'worker_error'
    report = dict(mode=args.mode, empty_dit=args.empty_dit, mapped_offload=args.mapped_offload,
                  stream_blocks=args.stream_blocks, reason=reason, exit_code=proc.returncode,
                  peak_rss=max((s['rss'] for s in samples), default=0),
                  peak_private=max((s['private'] for s in samples), default=0),
                  samples=samples)
    (output/'memory.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({k:v for k,v in report.items() if k != 'samples'}))
    for line in (output/'worker.log').read_text(encoding='utf-8').splitlines():
        if line.startswith('MEMORY '):
            print(line)


if __name__ == '__main__':
    main()
