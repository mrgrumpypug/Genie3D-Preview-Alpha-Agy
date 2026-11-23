"""Original-byte/numeric/cleanup qualification for the material runtime loader."""
from pathlib import Path
import sys
import tempfile
import unittest

import torch
from safetensors.torch import save_file

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from genie3d_api.materials.checkpoint_streaming import TensorSource, bind_checkpoint, checkpoint_index, streamed_offload


class CheckpointStreamingTests(unittest.TestCase):
    def test_tiny_chunks_match_original_bfloat16_and_cast(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'weights.safetensors'
            value = torch.arange(125, dtype=torch.float32).reshape(5, 25).to(torch.bfloat16)
            save_file({'weight': value}, str(path))
            source = checkpoint_index([path])['weight']
            self.assertTrue(torch.equal(source.load('cpu', torch.bfloat16, chunk_bytes=18), value))
            self.assertTrue(torch.equal(source.load('cpu', torch.float32, chunk_bytes=18), value.float()))

    def test_mismatched_keys_and_shapes_fail_before_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'weights.safetensors'
            save_file({'wrong': torch.zeros(3)}, str(path))
            model = torch.nn.Linear(3, 4, device='meta')
            with self.assertRaisesRegex(ValueError, 'keys'):
                bind_checkpoint(model, [path])
            save_file({'weight': torch.zeros(1, 3), 'bias': torch.zeros(4)}, str(path))
            with self.assertRaisesRegex(ValueError, 'shape'):
                bind_checkpoint(model, [path])

    @unittest.skipUnless(torch.cuda.is_available(), 'Requires CUDA qualification')
    def test_cuda_output_matches_resident_model_and_releases_every_block(self):
        with tempfile.TemporaryDirectory() as directory:
            torch.manual_seed(42)
            baseline = torch.nn.Sequential(torch.nn.Linear(16, 24), torch.nn.ReLU(), torch.nn.Linear(24, 8)).eval().requires_grad_(False)
            path = Path(directory) / 'weights.safetensors'
            save_file(baseline.state_dict(), str(path))
            model = torch.nn.Sequential(torch.nn.Linear(16, 24, device='meta'), torch.nn.ReLU(), torch.nn.Linear(24, 8, device='meta')).eval().requires_grad_(False)
            bind_checkpoint(model, [path])
            values = torch.randn(5, 16, device='cuda')
            with torch.inference_mode():
                expected = baseline.to('cuda')(values)
                for _ in range(2):
                    with streamed_offload(model, tuple(model), 'cuda'):
                        actual = model(values)
                        self.assertTrue(all(parameter.is_meta for parameter in model.parameters()))
                    self.assertTrue(torch.equal(expected, actual))
            self.assertFalse(any(module._forward_hooks or module._forward_pre_hooks for module in model.modules()))

    @unittest.skipUnless(torch.cuda.is_available(), 'Requires CUDA qualification')
    def test_failed_forward_restores_meta_and_hooks(self):
        class Broken(torch.nn.Linear):
            def forward(self, _value):
                raise RuntimeError('trial failure')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'weights.safetensors'
            save_file(torch.nn.Linear(3, 4).state_dict(), str(path))
            model = Broken(3, 4, device='meta').eval().requires_grad_(False)
            bind_checkpoint(model, [path])
            with self.assertRaisesRegex(RuntimeError, 'trial failure'):
                with torch.inference_mode(), streamed_offload(model, (model,), 'cuda'):
                    model(torch.zeros(1, 3, device='cuda'))
            self.assertTrue(all(parameter.is_meta for parameter in model.parameters()))
            self.assertFalse(model._forward_hooks or model._forward_pre_hooks)


if __name__ == '__main__':
    unittest.main()
