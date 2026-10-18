"""Numeric parity and ownership of checkpoint-streamed transformer blocks."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class StreamingTests(unittest.TestCase):
    def test_checkpoint_views_match_and_retain_ownership_without_storage_slicing(self):
        import gc
        import torch
        from safetensors.torch import save_file, load_file
        from genie3d_api.hunyuan_memory import CheckpointViews
        tensors = {'half': torch.arange(12, dtype=torch.float16).reshape(3, 4),
                   'integer': torch.arange(5, dtype=torch.int64),
                   'empty': torch.empty(0, 2), 'scalar': torch.tensor(True)}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'weights.safetensors'
            save_file(tensors, path)
            original = path.read_bytes()
            with CheckpointViews(path) as reader:
                actual = {key: reader.get_tensor(key) for key in reader.keys()}
            del reader
            gc.collect()
            for key in tensors:
                torch.testing.assert_close(actual[key], tensors[key])
            actual['half'][0, 0] = 99
            self.assertEqual(path.read_bytes(), original, 'Mapped parameter writes must not alter weights')
            torch.testing.assert_close(load_file(path)['half'], tensors['half'])
            del actual
            gc.collect()

    def test_repeated_forward_matches_weights_and_releases_parameters(self):
        import torch
        from safetensors.torch import save_file
        from genie3d_api.hunyuan_memory import stream_transformer_blocks
        torch.manual_seed(17)
        model = torch.nn.Module()
        model.blocks = torch.nn.ModuleList([torch.nn.Linear(4, 4), torch.nn.Linear(4, 4)])
        x = torch.randn(3, 4)
        with torch.no_grad():
            expected = model.blocks[1](model.blocks[0](x))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'weights.safetensors'
            save_file({'model.'+name: tensor for name, tensor in model.state_dict().items()}, path)
            stream_transformer_blocks(model, path, 'cpu')
            self.assertTrue(all(p.is_meta for p in model.parameters()))
            for _ in range(3):
                with torch.no_grad():
                    actual = model.blocks[1](model.blocks[0](x))
                torch.testing.assert_close(actual, expected)
                self.assertTrue(all(p.is_meta for p in model.parameters()))
                self.assertTrue(all(block._hf_hook.weights_map.reader is None for block in model.blocks))


if __name__ == '__main__':
    unittest.main()
