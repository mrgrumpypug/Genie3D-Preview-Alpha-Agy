import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genie3d_api.da3_reconstruction import (
    _prepare_square_photos,
    fuse_depths_to_printable_mesh,
    validate_reconstruction_mesh,
)
from genie3d_api.error_formatter import ReconstructionQualityError, format_error


class MeshExtractionTests(unittest.TestCase):
    def test_quality_error_reaches_user_without_becoming_unexpected_error(self):
        message = "Photo reconstruction could not combine the depth estimates into one reliable object."
        self.assertEqual(format_error(ReconstructionQualityError(message), 'trace'), message)

    def test_unexpected_value_error_does_not_expose_internal_details(self):
        self.assertNotIn('private internal detail', format_error(ValueError('private internal detail'), 'trace'))

    def test_original_rgb_is_preserved_while_reviewed_alpha_supplies_mask(self):
        from PIL import Image

        directory = ROOT / 'output' / 'verification' / 'da3-preparation-test'
        directory.mkdir(parents=True, exist_ok=True)
        source_path = directory / 'source.png'
        mask_path = directory / 'mask.png'
        Image.new('RGB', (8, 4), (12, 34, 56)).save(source_path)
        mask = Image.new('RGBA', (8, 4), (200, 100, 50, 0))
        mask.putalpha(Image.fromarray(np.pad(np.full((2, 4), 255, dtype=np.uint8), ((1, 1), (2, 2)))))
        mask.save(mask_path)
        photos, masks = _prepare_square_photos([str(source_path)], [str(mask_path)], target_size=8)

        self.assertEqual(photos[0].getpixel((4, 3)), (12, 34, 56))
        self.assertTrue(masks[0, 3, 4])
        self.assertFalse(masks[0, 2, 1])

    def test_calibrated_sphere_depths_fuse_to_one_watertight_volume(self):
        size = 48
        focal = 55.0
        k = np.array([[focal, 0, (size - 1) / 2], [0, focal, (size - 1) / 2], [0, 0, 1]], dtype=np.float32)
        camera_positions = np.array([
            [0, 0, 3], [0, 0, -3], [3, 0, 0], [-3, 0, 0], [0, 3, 0], [0, -3, 0],
        ], dtype=np.float32)
        depths = []
        masks = []
        extrinsics = []
        u, v = np.meshgrid(np.arange(size), np.arange(size))
        camera_rays = np.stack(((u - k[0, 2]) / focal, (v - k[1, 2]) / focal, np.ones_like(u)), axis=-1)
        for position in camera_positions:
            forward = -position / np.linalg.norm(position)
            up = np.array([0, 1, 0], dtype=np.float32)
            if abs(float(np.dot(forward, up))) > 0.9:
                up = np.array([0, 0, 1], dtype=np.float32)
            right = np.cross(forward, up)
            right /= np.linalg.norm(right)
            down = np.cross(forward, right)
            rotation = np.stack((right, down, forward))
            world_rays = camera_rays @ rotation
            a = np.sum(world_rays * world_rays, axis=-1)
            b = 2 * np.sum(world_rays * position, axis=-1)
            c = float(np.dot(position, position) - 1.0)
            discriminant = b * b - 4 * a * c
            hit = discriminant >= 0
            frame_depth = np.zeros((size, size), dtype=np.float32)
            frame_depth[hit] = (-b[hit] - np.sqrt(discriminant[hit])) / (2 * a[hit])
            depths.append(frame_depth)
            masks.append(hit)
            w2c = np.eye(4, dtype=np.float32)
            w2c[:3, :3] = rotation
            w2c[:3, 3] = -rotation @ position
            extrinsics.append(w2c)

        depth = np.stack(depths)
        mesh = fuse_depths_to_printable_mesh(
            depth,
            np.repeat(k[None], len(depth), axis=0),
            np.stack(extrinsics),
            np.ones_like(depth),
            np.stack(masks),
            confidence_percentile=0,
            voxel_resolution=64,
        )
        self.assertTrue(mesh.is_watertight)
        self.assertEqual(len(mesh.split()), 1)
        self.assertEqual(validate_reconstruction_mesh(mesh)['surface_handles'], 0)
        self.assertAlmostEqual(float(np.max(mesh.extents)), 2.0, places=5)
        raw = fuse_depths_to_printable_mesh(depth,np.repeat(k[None],len(depth),axis=0),
            np.stack(extrinsics),np.ones_like(depth),np.stack(masks),
            confidence_percentile=0,voxel_resolution=64,normalize_output=False)
        shifted=np.stack(extrinsics).copy();offset=np.array([2.,4.,-3.])
        shifted[:,:3,3]=3*shifted[:,:3,3]-np.einsum('nij,j->ni',shifted[:,:3,:3],offset)
        moved=fuse_depths_to_printable_mesh(depth*3,np.repeat(k[None],len(depth),axis=0),
            shifted,np.ones_like(depth),np.stack(masks),
            confidence_percentile=0,voxel_resolution=64,normalize_output=False)
        np.testing.assert_allclose(moved.bounds,raw.bounds*3+offset,atol=2e-4)

    def test_closed_smooth_surface_passes_topology_sanity_check(self):
        import trimesh
        sphere = trimesh.creation.icosphere(subdivisions=2)
        self.assertEqual(validate_reconstruction_mesh(sphere)['surface_handles'], 0)

    def test_watertight_high_genus_geometry_is_not_accepted_as_success(self):
        import trimesh
        rings = [trimesh.creation.torus(major_radius=1, minor_radius=0.2, major_sections=12, minor_sections=8) for _ in range(65)]
        for index, ring in enumerate(rings):
            ring.apply_translation([index * 3, 0, 0])
        mesh = trimesh.util.concatenate(rings)
        self.assertTrue(mesh.is_watertight)
        with self.assertRaisesRegex(ValueError, '65 artificial surface tunnels'):
            validate_reconstruction_mesh(mesh)

    def test_shape_mismatch_is_rejected_before_meshing(self):
        depth = np.zeros((2, 4, 4), dtype=np.float32)
        with self.assertRaisesRegex(ValueError, "do not align"):
            fuse_depths_to_printable_mesh(
                depth,
                np.repeat(np.eye(3, dtype=np.float32)[None], 2, axis=0),
                np.repeat(np.eye(4, dtype=np.float32)[None], 2, axis=0),
                np.ones((2, 4, 4), dtype=np.float32),
                np.ones((1, 4, 4), dtype=bool),
            )


    def test_inverted_camera_up_is_reoriented_to_positive_y(self):
        size = 32
        focal = 40.0
        k = np.array([[focal, 0, (size - 1) / 2], [0, focal, (size - 1) / 2], [0, 0, 1]], dtype=np.float32)
        extrinsics = []
        for pos in ([0, 0, 3], [3, 0, 0]):
            pos = np.array(pos, dtype=np.float32)
            fwd = -pos / np.linalg.norm(pos)
            down = np.array([0, 1, 0], dtype=np.float32)
            right = np.cross(down, fwd)
            right /= np.linalg.norm(right)
            rot = np.stack((right, down, fwd))
            w2c = np.eye(4, dtype=np.float32)
            w2c[:3, :3] = rot
            w2c[:3, 3] = -rot @ pos
            extrinsics.append(w2c)
        depth = np.full((2, size, size), 2.5, dtype=np.float32)
        masks = np.ones((2, size, size), dtype=bool)
        mesh = fuse_depths_to_printable_mesh(
            depth,
            np.repeat(k[None], 2, axis=0),
            np.stack(extrinsics),
            np.ones_like(depth),
            masks,
            confidence_percentile=0,
            voxel_resolution=64,
        )
        self.assertTrue(mesh.is_watertight)
        self.assertAlmostEqual(float(mesh.bounds[0, 1]), 0.0, places=4)
        self.assertGreater(float(mesh.bounds[1, 1]), 0.5)


if __name__ == "__main__":
    unittest.main()
