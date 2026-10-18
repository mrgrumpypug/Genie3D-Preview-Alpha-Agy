"""Focused regional ownership regressions; no weights or GPU."""
from pathlib import Path
import sys
import unittest
import tempfile
import json
from unittest.mock import patch
import numpy as np
import trimesh
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from genie3d_api.fusion_evidence import EvidenceBundle, compute_support, render_depth
from genie3d_api.fusion_regions import complementary_views, coherent_labels, select_regions, stitch_regions


class RegionTests(unittest.TestCase):
    def test_engine_routes_all_candidates_to_regional_stage(self):
        from PIL import Image
        from genie3d_api.fusion_engine import run_engine
        from genie3d_api.fusion_evidence import file_identity
        mesh, fixture = self.fixture()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            weights = root/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
            weights.mkdir(parents=True)
            (weights/'model.safetensors').write_bytes(b'fixture')
            photos = []
            for i in range(4):
                path = root/f'photo-{i}.png'
                Image.new('RGBA', (64, 64), (i*60, 20, 40, 255)).save(path)
                photos.append(str(path))
            generated = []
            def worker(target, *, args, kwargs, **unused):
                if 'extract_da3' in target:
                    evidence = EvidenceBundle(np.repeat(fixture.depth[:1], 4, 0),
                        np.repeat(fixture.intrinsics[:1], 4, 0), np.repeat(fixture.extrinsics[:1], 4, 0),
                        np.ones((4, 64, 64)), np.repeat(fixture.masks[:1], 4, 0),
                        [file_identity(p) for p in args[0]])
                    evidence.save(args[1])
                else:
                    generated.append(kwargs['seed'])
                    mesh.export(args[1])
                return {}
            def regional(meshes, sources, evidence, directory, resolution, cancel):
                self.assertEqual(len(meshes), 4)
                self.assertEqual(len(set(sources)), 4)
                self.assertEqual(resolution, 256)
                self.assertEqual(evidence.source_ids[sources[0]], file_identity(photos[-1]))
                return meshes[0].copy(), {'candidate_count': len(meshes)}
            with patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(root)), \
                 patch('genie3d_api.fusion_engine._revision', return_value='fixture'), \
                 patch('genie3d_api.isolated_worker.run_isolated', side_effect=worker), \
                 patch('genie3d_api.fusion_engine.align_prior', side_effect=lambda m, e: (m, np.eye(4), {'orientation_ambiguous': False})), \
                 patch('genie3d_api.fusion_engine.fuse_candidates', side_effect=regional):
                result = run_engine(photos, root/'result.glb', mask_paths=photos,
                                    preferred_source_id=file_identity(photos[-1]))
            saved = json.loads((root/'result.reconstruction/state.json').read_text())
            self.assertEqual(len(generated), 4)
            self.assertEqual(len(saved['aligned_candidates']), 4)
            self.assertEqual(len(saved['regional_candidate_order']), 4)
            self.assertEqual(result['fusion_strategy'], 'coverage-cells-v1')
            self.assertTrue((root/'result.glb').is_file())
            self.assertEqual(saved['settings']['preferred_source_id'], file_identity(photos[-1]))

    def test_selective_retains_base_without_independent_support(self):
        from genie3d_api.fusion_selective import fuse_selective
        base, evidence = self.fixture()
        donor = base.copy()
        donor.apply_scale(.99)
        evidence.source_ids = ['same-photo', 'same-photo']
        compute_support(evidence)
        with tempfile.TemporaryDirectory() as temporary:
            result, report = fuse_selective([base, donor], evidence, temporary)
        np.testing.assert_array_equal(result.vertices, base.vertices)
        np.testing.assert_array_equal(result.faces, base.faces)
        self.assertFalse(report['accepted'])
        self.assertTrue(result.is_watertight)

    def test_selective_corrects_supported_surface_without_changing_topology(self):
        from genie3d_api.fusion_selective import fuse_selective
        donor, evidence = self.fixture()
        base = donor.copy()
        base.apply_scale(1.01)
        with tempfile.TemporaryDirectory() as temporary:
            result, report = fuse_selective([base, donor], evidence, temporary)
        self.assertTrue(report['accepted'])
        np.testing.assert_array_equal(result.faces, base.faces)
        self.assertTrue(result.is_watertight)
        self.assertLess(np.linalg.norm(result.vertices-donor.vertices, axis=1).mean(),
                        np.linalg.norm(base.vertices-donor.vertices, axis=1).mean())

    def fixture(self):
        mesh = trimesh.creation.icosphere(subdivisions=2, radius=.5)
        k = np.array([[55., 0, 32], [0, 55., 32], [0, 0, 1]])
        e = np.eye(4)
        e[2, 3] = 2
        depth = render_depth(mesh, k, e, (64, 64))
        evidence = EvidenceBundle(np.stack([depth]*2), np.stack([k]*2), np.stack([e]*2),
                                  np.ones((2, 64, 64)), np.stack([depth > 0]*2), ["a", "b"])
        return mesh, compute_support(evidence)

    def test_ownership_does_not_average_competing_surfaces(self):
        cost = np.zeros((2, 32, 32), np.float32)
        cost[0, :, 16:] = .1
        cost[1, :, :16] = .1
        labels = coherent_labels(cost, np.ones_like(cost, bool))
        self.assertTrue((labels[:, :12] == 0).all())
        self.assertTrue((labels[:, 20:] == 1).all())

    def test_duplicate_views_do_not_generate_extra_candidates_or_maps(self):
        mesh, evidence = self.fixture()
        evidence.source_ids = ["a", "a"]
        compute_support(evidence)
        self.assertEqual(complementary_views(evidence), [0])
        maps, _ = select_regions([mesh], [0], evidence)
        self.assertEqual(len(maps), 1)
        self.assertFalse((maps[0]["labels"] == 1).any())  # DA3 has no independent support

    def test_invisible_candidate_is_not_selected(self):
        mesh, evidence = self.fixture()
        invisible = mesh.copy()
        invisible.apply_translation([10, 0, 0])
        maps, _ = select_regions([mesh, invisible], [0, 1], evidence)
        self.assertFalse(any((m["labels"] == 1).any() for m in maps))

    def test_bounded_stitch_has_closed_finite_surface_and_cancellation(self):
        mesh, evidence = self.fixture()
        maps, _ = select_regions([mesh], [0], evidence)
        result, report = stitch_regions(mesh, evidence, maps, resolution=128)
        self.assertTrue(np.isfinite(result.vertices).all())
        self.assertTrue(result.is_watertight)
        self.assertGreater(sum(report["near_surface_voxels_by_owner"]), 0)
        def cancel():
            raise RuntimeError("cancelled")
        with self.assertRaisesRegex(RuntimeError, "cancelled"):
            stitch_regions(mesh, evidence, maps, 128, cancel)


if __name__ == "__main__":
    unittest.main()
