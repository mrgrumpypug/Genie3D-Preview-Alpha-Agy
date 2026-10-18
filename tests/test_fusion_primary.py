"""Normal routing, source selection and preservation without learned inference."""
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import numpy as np
import trimesh
from PIL import Image

from genie3d_api.fusion_engine import run_engine, PRIMARY_STRATEGY
from genie3d_api.fusion_evidence import EvidenceBundle, file_identity, render_depth


class PrimaryReconstructionTests(unittest.TestCase):
    def run_fixture(self, root, count=4, *, reverse=False, previous=None, geometry=None, winner=2):
        shape = root/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
        shape.mkdir(parents=True, exist_ok=True)
        (shape/'model.safetensors').write_bytes(b'fixture')
        photos = []
        for index in range(count):
            photo = root/f'photo-{index}.png'
            Image.new('RGBA', (16, 16), (index*11, 20, 200, 255)).save(photo)
            photos.append(str(photo))
        identities = sorted(file_identity(photo) for photo in photos)
        mesh = geometry if geometry is not None else trimesh.creation.icosphere(subdivisions=1)
        camera = np.eye(4)
        camera[2, 3] = 4
        intrinsic = np.array([[24., 0, 8], [0, 24., 8], [0, 0, 1]])
        depth = render_depth(mesh, intrinsic, camera, (16, 16))
        evidence = EvidenceBundle(np.stack([depth]*count), np.stack([intrinsic]*count),
            np.stack([camera]*count), np.ones((count, 16, 16)), np.stack([depth > 0]*count), identities)
        transforms = []
        generation = []
        def stage(target, *, args, kwargs, **unused):
            if 'generate_hunyuan' in target:
                generation.append(kwargs.copy())
                index = int(Path(args[1]).stem.split('-')[-1])
                result = mesh.copy()
                result.apply_scale(1 + .1*index)
                result.export(args[1])
            return {}
        def align(source, _):
            transform = trimesh.transformations.rotation_matrix(.2, [0, 1, 0])
            transform[:3, :3] *= 1.3
            transform[:3, 3] = [.1, .2, -.1]
            transforms.append(transform)
            source.apply_transform(transform)
            return source, transform, {'orientation_ambiguous': False}
        def score(source, *_args, **_kwargs):
            extent = np.linalg.norm(source.extents)
            reference = mesh.copy()
            reference.apply_scale(1 + .1*winner)
            reference.apply_transform(transforms[-1])
            target = np.linalg.norm(reference.extents)
            return dict(objective=float(abs(extent-target)), views=[], coverage=0.)
        output = root/('repeat.glb' if previous else 'result.glb')
        with ExitStack() as stack:
            stack.enter_context(patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(root)))
            stack.enter_context(patch('genie3d_api.fusion_engine._revision', return_value='fixture-code-model'))
            stack.enter_context(patch('genie3d_api.isolated_worker.run_isolated', side_effect=stage))
            stack.enter_context(patch('genie3d_api.fusion_engine.EvidenceBundle.load', side_effect=lambda _: evidence))
            stack.enter_context(patch('genie3d_api.fusion_engine.complementary_views', return_value=list(range(min(count, 4)))))
            stack.enter_context(patch('genie3d_api.fusion_engine.align_prior', side_effect=align))
            stack.enter_context(patch('genie3d_api.fusion_engine.evaluate_mesh', side_effect=score))
            assembly = stack.enter_context(patch('genie3d_api.fusion_engine.fuse_candidates', side_effect=AssertionError('Normal output must never assemble')))
            detail = stack.enter_context(patch('genie3d_api.fusion_photo_detail.photo_detail_evidence', side_effect=AssertionError('Normal output must not need optional assembly matching')))
            diagnostics = run_engine(photos[::-1] if reverse else photos, output, previous_state=previous)
            assembly.assert_not_called()
            detail.assert_not_called()
        work = output.with_suffix('.reconstruction')
        state = json.loads((work/'state.json').read_text())
        original = trimesh.load(work/state['primary_source']['path'], force='mesh', process=False)
        final = trimesh.load(output, force='mesh', process=False)
        original.apply_transform(np.asarray(state['primary_source']['transform']))
        original.apply_transform(np.asarray(state['canonical_transform']))
        np.testing.assert_array_equal(final.faces, original.faces)
        np.testing.assert_allclose(final.vertices, original.vertices, atol=2e-7)
        self.assertFalse((work/'regional-proposal.glb').exists())
        self.assertTrue((work/'evidence.npz').is_file())
        self.assertEqual(len(state['sources']), count)
        self.assertEqual(state['regional_fusion']['decision'], 'preserved')
        self.assertFalse(state['regional_fusion']['accepted'])
        self.assertEqual(state['result']['mode'], 'registered-source')
        self.assertEqual(diagnostics['fusion_strategy'], PRIMARY_STRATEGY)
        return state, final, generation, work

    def test_normal_path_keeps_generic_topologies_at_four_and_twenty_photos(self):
        shapes = [trimesh.creation.icosphere(subdivisions=1), trimesh.creation.torus(major_radius=.8, minor_radius=.2)]
        asymmetric = trimesh.creation.box([.5, .9, 1.4])
        asymmetric.vertices[0] += [.12, .02, -.07]
        shapes.append(asymmetric)
        shapes.append(trimesh.util.concatenate([trimesh.creation.box(), trimesh.creation.icosphere(subdivisions=0).apply_translation([3, 0, 0])]))
        for count in (4, 20):
            for geometry in shapes:
                with self.subTest(count=count, faces=len(geometry.faces)), tempfile.TemporaryDirectory() as folder:
                    state, _, generation, _ = self.run_fixture(Path(folder), count, geometry=geometry)
                    self.assertEqual(state['primary_source']['path'], 'prior-2.glb')
                    self.assertEqual(len(generation), 4)
                    self.assertTrue(all((g['steps'], g['guidance'], g['octree_res']) == (40, 6., 256) for g in generation))

    def test_selection_can_choose_each_source_instead_of_fixed_prior_two(self):
        for winner in range(4):
            with self.subTest(winner=winner), tempfile.TemporaryDirectory() as folder:
                state, _, _, _ = self.run_fixture(Path(folder), winner=winner)
                self.assertEqual(state['primary_source']['path'], f'prior-{winner}.glb')

    def test_reordering_and_cached_repeat_reuse_original_sources_and_seeds(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, mesh, generation, work = self.run_fixture(root)
            prior_bytes = [(work/p['path']).read_bytes() for p in first['priors']]
            second, repeated, new_generation, repeated_work = self.run_fixture(root, reverse=True, previous=str(work/'state.json'))
            self.assertEqual(new_generation, [])
            self.assertTrue(second['evidence_reused'])
            self.assertEqual(first['primary_source']['source_id'], second['primary_source']['source_id'])
            self.assertEqual([p['seed'] for p in first['priors']], [p['seed'] for p in second['priors']])
            self.assertEqual(prior_bytes, [(repeated_work/p['path']).read_bytes() for p in second['priors']])
            np.testing.assert_array_equal(mesh.faces, repeated.faces)
            np.testing.assert_array_equal(mesh.vertices, repeated.vertices)


if __name__ == '__main__':
    unittest.main()
