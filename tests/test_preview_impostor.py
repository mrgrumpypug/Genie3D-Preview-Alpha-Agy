import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pygltflib
import trimesh
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from genie3d_api.preview_3d import generate_preview_3d
from genie3d_api.preview_impostor import (
    generate_impostor_preview,
    oct_decode,
    oct_encode,
    parse_goct_header,
)


def _make_textured_rgba_glb(tex_size: int = 256, subdivisions: int = 3) -> bytes:
    sphere = trimesh.creation.icosphere(subdivisions=subdivisions, radius=1.0)
    verts = np.asarray(sphere.vertices)
    u = 0.5 + np.arctan2(verts[:, 2], verts[:, 0]) / (2.0 * np.pi)
    v = 0.5 - np.arcsin(np.clip(verts[:, 1], -1.0, 1.0)) / np.pi
    uv = np.column_stack([u, v])

    rng = np.random.default_rng(123)
    pixels = rng.integers(30, 240, size=(tex_size, tex_size, 4), dtype=np.uint8)
    pixels[:, :, 3] = 200  # Force non-255 alpha so GLB compactor exercises alpha branch
    tex_img = Image.fromarray(pixels, mode="RGBA")

    mat = trimesh.visual.material.PBRMaterial(
        baseColorTexture=tex_img,
        metallicFactor=0.2,
        roughnessFactor=0.6,
    )
    sphere.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
    return sphere.export(file_type="glb")


class PreviewImpostorTests(unittest.TestCase):
    def test_octahedral_encode_decode_round_trip(self):
        rng = np.random.default_rng(7)
        dirs = rng.normal(size=(500, 3)).astype(np.float32)
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        for d in dirs:
            u, v = oct_encode(d)
            reconstructed = oct_decode(u, v)
            dot = float(np.clip(np.dot(d, reconstructed), -1.0, 1.0))
            self.assertGreater(dot, 0.99999)

    def test_generates_adaptive_goct_with_normals_and_caches(self):
        glb = _make_textured_rgba_glb(tex_size=256, subdivisions=3)
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir) / "imp_cache"
            fast = generate_impostor_preview(
                glb,
                quality="fast",
                preview_id="car-1",
                revision=2,
                include_normals=True,
                cache_dir=cache_dir,
            )
            self.assertFalse(fast["cached"])
            self.assertEqual(fast["format"], "octa_atlas_v1")
            self.assertEqual(fast["gridSize"], 8)
            self.assertTrue(fast["hasNormals"])
            self.assertLessEqual(fast["size"], 1_048_576)
            self.assertEqual(fast["sha256"], hashlib.sha256(fast["bytes"]).hexdigest())

            hdr = parse_goct_header(fast["bytes"])
            self.assertEqual(hdr["gridSize"], 8)
            self.assertEqual(hdr["mapping"], "oct_full_sphere")
            self.assertTrue(hdr["hasNormals"])

            # Verify WebP albedo & normal slices decode cleanly
            prefix_len = 10 + int.from_bytes(fast["bytes"][6:10], "little")
            albedo_bytes = fast["bytes"][prefix_len + hdr["albedoOffset"] : prefix_len + hdr["albedoOffset"] + hdr["albedoBytes"]]
            normal_bytes = fast["bytes"][prefix_len + hdr["normalOffset"] : prefix_len + hdr["normalOffset"] + hdr["normalBytes"]]
            with Image.open(io.BytesIO(albedo_bytes)) as a_img:
                self.assertEqual(a_img.size, (8 * 256, 8 * 256))
            with Image.open(io.BytesIO(normal_bytes)) as n_img:
                self.assertEqual(n_img.size, (8 * 128, 8 * 128))

            # Cache hit
            fast_cached = generate_impostor_preview(
                glb,
                quality="fast",
                preview_id="car-1",
                revision=5,
                include_normals=True,
                cache_dir=cache_dir,
            )
            self.assertTrue(fast_cached["cached"])
            self.assertEqual(fast_cached["bytes"], fast["bytes"])

            # Studio 10x10 preset
            studio = generate_impostor_preview(
                glb,
                quality="studio",
                preview_id="car-1",
                revision=2,
                include_normals=True,
                cache_dir=cache_dir,
            )
            self.assertEqual(studio["gridSize"], 10)
            self.assertLessEqual(studio["size"], 1_572_864)

    def test_preview3d_glb_never_embeds_undeclared_webp_for_alpha_textures(self):
        glb = _make_textured_rgba_glb(tex_size=512, subdivisions=4)
        with tempfile.TemporaryDirectory() as tmpdir:
            res = generate_preview_3d(glb, max_faces=4000, max_edge_px=256, cache_dir=Path(tmpdir))
            gltf = pygltflib.GLTF2.load_from_bytes(res["bytes"])
            for img in gltf.images or []:
                self.assertNotEqual(img.mimeType, "image/webp")
                self.assertIn(img.mimeType, ("image/png", "image/jpeg"))


if __name__ == "__main__":
    unittest.main()
