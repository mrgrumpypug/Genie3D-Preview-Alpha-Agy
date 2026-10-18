import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import trimesh
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genie3d_api import gen_runner


class _FakeRender:
    def __init__(self):
        self.render_resolution = None
        self.texture_resolution = None

    def set_default_render_resolution(self, value):
        self.render_resolution = value

    def set_default_texture_resolution(self, value):
        self.texture_resolution = value


class _FakePaintPipeline:
    def __init__(self):
        self.config = SimpleNamespace(render_size=2048, texture_size=2048)
        self.render = _FakeRender()
        self.offload_calls = 0

    def enable_model_cpu_offload(self):
        self.offload_calls += 1


class _FakeRasterizer:
    def __init__(self, native=False):
        self.dr = object()
        self.get_glctx = lambda _device: None
        self.rasterize = lambda *_args, **_kwargs: None
        if native:
            self.custom_rasterizer_kernel = object()


class UvTextureRuntimeTests(unittest.TestCase):
    def test_python_rasterizer_fallback_is_patched_but_native_build_is_not(self):
        fallback = _FakeRasterizer()
        old_rasterize = fallback.rasterize
        native = _FakeRasterizer(native=True)
        native_rasterize = native.rasterize

        self.assertTrue(gen_runner._install_custom_rasterizer_compatibility(fallback))
        self.assertIsNot(fallback.rasterize, old_rasterize)
        self.assertTrue(fallback._genie3d_nvdiffrast_compat)
        self.assertFalse(gen_runner._install_custom_rasterizer_compatibility(native))
        self.assertIs(native.rasterize, native_rasterize)

    def test_low_memory_profile_enables_offload_and_bounds_atlas(self):
        pipeline = _FakePaintPipeline()
        messages = []

        result = gen_runner._configure_texture_pipeline(
            pipeline,
            low_memory=True,
            log_fn=messages.append,
        )

        self.assertIs(result, pipeline)
        self.assertEqual(pipeline.offload_calls, 1)
        self.assertEqual(pipeline.config.render_size, 1024)
        self.assertEqual(pipeline.config.texture_size, 1024)
        self.assertEqual(pipeline.render.render_resolution, 1024)
        self.assertEqual(pipeline.render.texture_resolution, 1024)
        self.assertTrue(any("laptop profile" in message for message in messages))

    def test_full_profile_preserves_vendor_resolution(self):
        pipeline = _FakePaintPipeline()

        gen_runner._configure_texture_pipeline(pipeline, low_memory=False)

        self.assertEqual(pipeline.offload_calls, 0)
        self.assertEqual(pipeline.config.render_size, 2048)
        self.assertEqual(pipeline.config.texture_size, 2048)

    def test_textured_glb_requires_uv_material_and_embedded_image(self):
        document = {
            "asset": {"version": "2.0"},
            "images": [{"bufferView": 0, "mimeType": "image/png"}],
            "textures": [{"source": 0}],
            "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "material": 0}]}],
        }
        summary = gen_runner._summarize_textured_gltf(document)

        self.assertEqual(summary, {"uv_primitives": 1, "embedded_images": 1})

    def test_validator_accepts_real_trimesh_embedded_texture_export(self):
        mesh = trimesh.creation.box()
        uv = np.zeros((len(mesh.vertices), 2), dtype=np.float32)
        uv[:, 0] = np.linspace(0.0, 1.0, len(mesh.vertices))
        mesh.visual = trimesh.visual.texture.TextureVisuals(
            uv=uv,
            image=Image.new("RGB", (4, 4), (30, 120, 220)),
        )

        document = gen_runner._decode_glb_json(trimesh.exchange.gltf.export_glb(mesh))
        summary = gen_runner._summarize_textured_gltf(document)

        self.assertGreaterEqual(summary["uv_primitives"], 1)
        self.assertGreaterEqual(summary["embedded_images"], 1)

    def test_textureless_glb_is_rejected_instead_of_reported_as_success(self):
        document = {
            "asset": {"version": "2.0"},
            "materials": [{"pbrMetallicRoughness": {}}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "material": 0}]}],
        }
        with self.assertRaisesRegex(ValueError, "without usable UV coordinates"):
            gen_runner._summarize_textured_gltf(document)


if __name__ == "__main__":
    unittest.main()
