"""Model-free contract, photo texture, and portable reconstruction checks."""
import json
import sys
import tempfile
import unittest
import uuid
from unittest.mock import patch
from pathlib import Path
import numpy as np
import trimesh
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from genie3d_api.fusion_evidence import EvidenceBundle, render_depth, render_depth_reference, compute_support
from genie3d_api.fusion_texture import bake_photos
from genie3d_api.project_service import ProjectService
from genie3d_api.gen_runner import validate_textured_glb


class FusionIntegrationTests(unittest.TestCase):
    def test_repeated_native_crash_preserves_completed_candidate_and_names_stage(self):
        from genie3d_api.fusion_engine import run_engine
        from genie3d_api.error_formatter import ReconstructionWorkerCrash, format_error
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shape = root/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
            shape.mkdir(parents=True)
            (shape/'model.safetensors').write_bytes(b'fixture')
            photos = []
            for index, color in enumerate(('red', 'blue')):
                photo = root/f'{index}.png'
                Image.new('RGBA', (16, 16), color).save(photo)
                photos.append(str(photo))
            attempts = []
            def stage(target, *, args, **unused):
                if 'extract_da3' in target:
                    return {}
                attempts.append(Path(args[1]).name)
                if args[1].endswith('prior-1.glb'):
                    raise ReconstructionWorkerCrash('native Windows access violation (0xC0000005)')
                Path(args[1]).write_bytes(b'completed immutable candidate')
                return {'path': args[1]}
            evidence = unittest.mock.Mock()
            evidence.masks = np.ones((2, 4, 4), dtype=bool)
            evidence.depth = np.ones((2, 4, 4))
            with patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(root)), \
                 patch('genie3d_api.fusion_engine._revision', return_value='fixture'), \
                 patch('genie3d_api.isolated_worker.run_isolated', side_effect=stage), \
                 patch('genie3d_api.fusion_engine.EvidenceBundle.load', return_value=evidence), \
                 patch('genie3d_api.fusion_engine.compute_support', return_value=evidence), \
                 patch('genie3d_api.fusion_engine.complementary_views', return_value=[0, 1]), \
                 patch('genie3d_api.fusion_photo_detail.photo_detail_evidence', return_value=(None, None, {})), \
                 patch('genie3d_api.fusion_engine.align_prior') as alignment:
                with self.assertRaises(ReconstructionWorkerCrash) as caught:
                    run_engine(photos, root/'result.glb', mask_paths=photos)
            self.assertEqual(attempts, ['prior-0.glb', 'prior-1.glb', 'prior-1.glb'])
            work = root/'result.reconstruction'
            self.assertEqual((work/'prior-0.glb').read_bytes(), b'completed immutable candidate')
            self.assertFalse((root/'result.glb').exists())
            state = json.loads((work/'state.json').read_text())
            self.assertEqual(len(state['priors']), 1)
            self.assertEqual(state['stages']['Hunyuan 2.1 candidate 1/2']['status'], 'complete')
            self.assertEqual(state['stages']['Hunyuan 2.1 candidate 2/2']['status'], 'failed')
            message = format_error(caught.exception, '')
            self.assertIn('candidate 2/2 failed after one fresh-worker retry', message)
            self.assertIn('1 completed shape candidates remain saved', message)
            self.assertIn('0xC0000005', message)
            alignment.assert_not_called()

    def test_candidates_finish_generation_before_any_mesh_alignment(self):
        from genie3d_api.fusion_engine import run_engine
        from genie3d_api.error_formatter import ReconstructionResourceError
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shape = root/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
            shape.mkdir(parents=True)
            (shape/'model.safetensors').write_bytes(b'fixture')
            photos = []
            for index, color in enumerate(('red', 'blue')):
                photo = root/f'{index}.png'
                Image.new('RGBA', (16, 16), color).save(photo)
                photos.append(str(photo))
            generated = []
            profiles = [dict(steps=25, guidance=5), dict(steps=60, guidance=7)]
            def stage(target, *, args, kwargs, **unused):
                saved = json.loads((root/'result.reconstruction/state.json').read_text())
                active = list(saved['stages'].values())[-1]
                self.assertEqual(active['status'], 'running')
                self.assertIn('system_available_bytes', active['memory_before'])
                if 'extract_da3' in target:
                    return {}
                from genie3d_api.fusion_evidence import file_identity
                expected = {file_identity(photo): profile for photo, profile in zip(photos, profiles)}
                self.assertEqual({key: kwargs[key] for key in ("steps", "guidance")}, expected[file_identity(args[0])])
                self.assertEqual(kwargs["octree_res"], 256)
                generated.append(args[1])
                trimesh.creation.box().export(args[1])
                return {}
            evidence = unittest.mock.Mock()
            evidence.masks = np.ones((2, 4, 4), dtype=bool)
            evidence.depth = np.ones((2, 4, 4))
            def align(*args):
                self.assertEqual(len(generated), 2)
                state = json.loads((root/'result.reconstruction/state.json').read_text())
                self.assertEqual(len(state['priors']), 2)
                for record in state['stages'].values():
                    self.assertEqual(record['status'], 'complete')
                    self.assertIn('memory_after', record)
                self.assertEqual(load_evidence.call_count, 2)
                raise ReconstructionResourceError('stop fixture after generation')
            with patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(root)), \
                 patch('genie3d_api.fusion_engine._revision', return_value='fixture'), \
                 patch('genie3d_api.isolated_worker.run_isolated', side_effect=stage), \
                 patch('genie3d_api.fusion_engine.EvidenceBundle.load', return_value=evidence) as load_evidence, \
                 patch('genie3d_api.fusion_engine.compute_support', return_value=evidence), \
                 patch('genie3d_api.fusion_engine.complementary_views', return_value=[0, 1]), \
                 patch('genie3d_api.fusion_photo_detail.photo_detail_evidence', return_value=(None, None, {})), \
                 patch('genie3d_api.fusion_engine.align_prior', side_effect=align):
                with self.assertRaisesRegex(ReconstructionResourceError, 'stop fixture'):
                    run_engine(photos, root/'result.glb', mask_paths=photos, image_settings=profiles)
            self.assertEqual(len(generated), 2, 'Resource failure must not generate fallback models')

    def test_rasterizer_matches_reference(self):
        mesh = trimesh.creation.icosphere(subdivisions=1, radius=.5)
        e = np.eye(4)
        e[2, 3] = 3
        k = np.array([[48., 0, 16], [0, 48., 16], [0, 0, 1]])
        np.testing.assert_allclose(render_depth(mesh, k, e, (32, 32)),
                                   render_depth_reference(mesh, k, e, (32, 32)), atol=1e-5)

    def test_photo_bake_has_real_uvs_and_preserves_photo_color(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mesh = trimesh.creation.box([1, 1, 1])
            e = np.eye(4)
            e[2, 3] = 3
            k = np.array([[48., 0, 16], [0, 48., 16], [0, 0, 1]])
            depth = render_depth(mesh, k, e, (32, 32))
            evidence = EvidenceBundle(np.stack([depth]*2), np.stack([k]*2), np.stack([e]*2),
                np.ones((2, 32, 32)), np.stack([depth > 0]*2), ['a', 'b'], np.stack([np.eye(3)]*2))
            compute_support(evidence)
            photo = root/'photo.png'
            Image.new('RGB', (32, 32), (220, 30, 40)).save(photo)
            textured, report = bake_photos(mesh, evidence, [str(photo)]*2, resolution=128)
            path = root/'textured.glb'
            textured.export(path)
            self.assertGreater(validate_textured_glb(path)['embedded_images'], 0)
            self.assertGreater(report['photo_texel_fraction'], .05)
            colors = np.asarray(textured.visual.material.baseColorTexture)
            selected = colors[report['support_mask']]
            np.testing.assert_allclose(selected.mean(0), [220, 30, 40], atol=1)

    def test_archive_preserves_reconstruction_and_old_projects(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            identity = str(uuid.uuid4())
            folder = root/f'{identity}.reconstruction'
            folder.mkdir()
            (folder/'state.json').write_text(json.dumps({'schema_version':1,'reconstruction_id':identity}))
            np.savez_compressed(folder/'evidence.npz', depth=np.ones((2, 4, 4)))
            path = root/'new.genie3d'
            ProjectService.save_project(str(path), {}, reconstruction_dirs=[str(folder)])
            loaded = ProjectService.load_project(str(path))
            self.assertEqual(loaded['project']['reconstruction']['schema_version'], 1)
            self.assertIn(f'reconstructions/{identity}/evidence.npz', loaded['file_entries'])
            old = root/'old.genie3d'
            ProjectService.save_project(str(old), {})
            self.assertNotIn('reconstruction', ProjectService.load_project(str(old))['project'])

    def test_degenerate_provider_returns_identified_prior_only_result(self):
        from genie3d_api.fusion_engine import run_engine
        from genie3d_api.error_formatter import ReconstructionQualityError
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shape = root/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
            shape.mkdir(parents=True)
            (shape/'model.safetensors').write_bytes(b'test weights identity')
            photos = []
            for index, color in enumerate(('red', 'blue')):
                path = root/f'input-{index}.png'
                Image.new('RGBA', (16, 16), color).save(path)
                photos.append(str(path))
            seeds = []
            def stage(target, *, args, kwargs, **unused):
                if 'extract_da3' in target:
                    raise ReconstructionQualityError('Invalid camera rotation')
                self.assertIn('generate_hunyuan_prior', target)
                seeds.append(kwargs['seed'])
                trimesh.creation.icosphere(subdivisions=1).export(args[1])
                return {'path': args[1]}
            with patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(root)), \
                 patch('genie3d_api.fusion_engine._revision', return_value='fixture'), \
                 patch('genie3d_api.isolated_worker.run_isolated', side_effect=stage):
                result = run_engine(photos, root/'result.glb', mask_paths=photos, seed=42)
            self.assertEqual(result['reconstruction_mode'], 'prior-only')
            self.assertEqual(result['quality']['coverage'], 0)
            self.assertIsNone(result['quality']['objective'])
            self.assertEqual(seeds, [42, 43])
            self.assertTrue((root/'result.glb').is_file())
            self.assertTrue((root/'result.reconstruction/printable.stl').is_file())


if __name__ == '__main__':
    unittest.main()
