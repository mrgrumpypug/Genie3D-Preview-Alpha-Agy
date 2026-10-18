import gc
import sys
import unittest
import weakref
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class Payload:
    pass


class IdleModelReleaseTests(unittest.TestCase):
    def test_generation_release_drops_shape_and_enhancement_owners(self):
        from genie3d_api import gen_runner, normal_estimator, frontal_bas_relief
        shape, normal, depth = Payload(), Payload(), Payload()
        references = [weakref.ref(value) for value in (shape, normal, depth)]
        normal_wrapper = object.__new__(normal_estimator.MarigoldNormalsWrapper)
        normal_wrapper.pipeline = normal
        depth_wrapper = object.__new__(frontal_bas_relief.DepthAnything3Wrapper)
        depth_wrapper.model = depth
        depth_wrapper.input_processor = None
        depth_wrapper.output_processor = None
        previous_pipeline = gen_runner._cached_pipeline
        self.assertIsNone(previous_pipeline, 'Test requires an idle generation runner')
        gen_runner._cached_pipeline = shape
        with patch.object(normal_estimator.MarigoldNormalsWrapper, '_instance', normal_wrapper), \
             patch.object(frontal_bas_relief.DepthAnything3Wrapper, '_instance', depth_wrapper):
            del shape, normal, depth
            gen_runner.release_generation_models()
            self.assertIsNone(gen_runner._cached_pipeline)
            self.assertIsNone(normal_wrapper.pipeline)
            self.assertIsNone(depth_wrapper.model)
            gc.collect()
            self.assertTrue(all(reference() is None for reference in references))


if __name__ == '__main__':
    unittest.main()
