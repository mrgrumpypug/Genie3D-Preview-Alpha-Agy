"""Placement math/lifetime tests in the separate frontend CUDA runtime."""
import sys
from pathlib import Path
import unittest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from genie3d_api.materials.mapped_offload import mapped_cpu_offload


@unittest.skipUnless(torch.cuda.is_available(), 'Requires the qualified CUDA runtime')
class MappedOffloadTests(unittest.TestCase):
    def test_identical_output_and_original_cpu_storage_after_each_block(self):
        torch.manual_seed(42)
        model = torch.nn.Sequential(torch.nn.Linear(16, 24), torch.nn.ReLU(), torch.nn.Linear(24, 8)).eval().requires_grad_(False)
        original = {name: (tensor.data_ptr(), tensor.clone()) for name, tensor in model.named_parameters()}
        values = torch.randn(5, 16, device='cuda')
        with torch.inference_mode():
            model.to('cuda')
            expected = model(values)
            # Restore the exact original CPU values/storage for the real trial.
            for name, parameter in model.named_parameters():
                parameter.data = original[name][1]
            pointers = {name: parameter.data_ptr() for name, parameter in model.named_parameters()}
            with mapped_cpu_offload(model, tuple(model), 'cuda'):
                actual = model(values)
                self.assertTrue(all(parameter.device.type == 'cpu' for parameter in model.parameters()))
            self.assertTrue(torch.equal(expected, actual))
            for name, parameter in model.named_parameters():
                self.assertEqual(parameter.data_ptr(), pointers[name])
                self.assertTrue(torch.equal(parameter, original[name][1]))

    def test_exception_restores_views_and_removes_hooks(self):
        model = torch.nn.Linear(3, 4).eval().requires_grad_(False)
        pointers = [tensor.data_ptr() for tensor in model.parameters()]
        with self.assertRaisesRegex(RuntimeError, 'trial'):
            with torch.inference_mode(), mapped_cpu_offload(model, (), 'cuda'):
                raise RuntimeError('trial')
        self.assertEqual([tensor.data_ptr() for tensor in model.parameters()], pointers)
        self.assertTrue(all(tensor.device.type == 'cpu' for tensor in model.parameters()))
        self.assertFalse(model._forward_hooks)
        self.assertFalse(model._forward_pre_hooks)

    def test_trainable_or_overlapping_blocks_rejected(self):
        model = torch.nn.Sequential(torch.nn.Linear(3, 4))
        with self.assertRaisesRegex(ValueError, 'frozen'):
            with mapped_cpu_offload(model, (model[0],), 'cuda'):
                pass
        model.requires_grad_(False)
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            with mapped_cpu_offload(model, (model, model[0]), 'cuda'):
                pass


if __name__ == '__main__':
    unittest.main()
