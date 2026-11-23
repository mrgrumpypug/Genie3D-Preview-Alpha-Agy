"""CPU behavior gates; no API calls, model loading or downloads."""
from collections import Counter
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import sys
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
import psutil
import trimesh

from genie3d_api.materials import run_material_intelligence_pipeline
from genie3d_api.materials.material_seg3d_provider import MaterialSeg3DProvider
from genie3d_api.materials.supra_tex_provider import SupraTexMaterialProvider, bake_observation_pbr_to_uv
from genie3d_api.materials.uv_worker import parameterize


def reference_regularize(mesh, labels, iterations=2, crease_angle_deg=32):
    """Pre-optimization behavior, including first encountered neighbor ties."""
    labels = labels.copy()
    edges = mesh.face_adjacency[mesh.face_adjacency_angles <= np.deg2rad(crease_angle_deg)]
    neighbors = [[] for _ in labels]
    for a, b in edges:
        neighbors[a].append(b)
        neighbors[b].append(a)
    for _ in range(iterations):
        result = labels.copy()
        for face, adjacent in enumerate(neighbors):
            values = [int(labels[index]) for index in adjacent]
            if len(values) >= 2 and labels[face] not in values:
                result[face] = Counter(values).most_common(1)[0][0]
        labels = result
    return labels


class Cancelled(RuntimeError):
    pass


class MaterialRuntimeTests(unittest.TestCase):
    def test_unavailable_material_request_rejected_before_geometry(self):
        from fastapi.testclient import TestClient
        from genie3d_api.server import app
        capability = SimpleNamespace(learned_backend_ready=False, name='Fixture PBR', summary='Runtime unavailable')
        with patch('genie3d_api.materials.get_supra_tex_provider', return_value=SimpleNamespace(get_capability=lambda: capability)), \
             patch('genie3d_api.gen_runner.submit_job') as submit:
            client = TestClient(app)
            for endpoint, files in (('/generate', None), ('/reconstruct', [('images', ('fixture.png', b'fixture', 'image/png'))])):
                response = client.post(endpoint, data={'advanced_pbr': 'true', 'prompt': 'fixture'}, files=files)
                self.assertEqual(response.status_code, 409, response.text)
                self.assertIn('Runtime unavailable', response.json()['detail'])
            submit.assert_not_called()

    def test_hunyuan_weight_override_does_not_hide_supra_artifacts(self):
        from genie3d_api.materials.supra_tex_provider import _weights_root
        from genie3d_api.runtime_paths import WEIGHTS
        with patch.dict(os.environ, {'HY3DGEN_MODELS': 'unrelated-hunyuan-weights'}, clear=True):
            self.assertEqual(_weights_root(), WEIGHTS / 'supratex-upstream')
        with patch.dict(os.environ, {'SUPRATEX_WEIGHTS_DIR': 'explicit-supra-root'}, clear=True):
            self.assertEqual(_weights_root(), Path('explicit-supra-root'))

    def test_qualification_is_bound_to_category_and_checkpoint(self):
        from genie3d_api.materials.learned_runtime import REVISION, inspect_runtime
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'source').mkdir()
            (root / 'source/SAM.py').write_text('# fixture')
            category = root / 'work_dir/furniture'
            category.mkdir(parents=True)
            entries = []
            for filename in ('ckpt.pth', '3D_texture_furniture.py'):
                path = category / filename
                path.write_bytes(b'fixture')
                entries.append({'file': path.relative_to(root).as_posix(), 'bytes': 7, 'sha256': 'expected'})
            (root / 'artifacts.json').write_text(json.dumps({'files': entries}))
            (root / 'runtime.json').write_text(json.dumps({'source_revision': REVISION,
                'python': sys.executable, 'default_category': 'furniture', 'categories': ['furniture']}))
            qualification = {'status': 'passed', 'source_revision': REVISION,
                             'category': 'furniture', 'checkpoint_sha256': 'expected'}
            for changes, expected in (({}, True), ({'category': 'car'}, False),
                                      ({'checkpoint_sha256': 'different'}, False), ({'status': 'failed'}, False)):
                (root / 'qualification.json').write_text(json.dumps({**qualification, **changes}))
                self.assertEqual(inspect_runtime(root) is not None, expected)

    def test_trained_output_mapping_rejects_invalid_schema(self):
        from genie3d_api.materials.learned_runtime import predict
        from genie3d_api.materials.mio_library import SEMANTIC_CLASS_ORDER
        def dispatch(*_args, kwargs, **_options):
            np.savez(kwargs['output_path'], labels=np.array([[10, 17, 6]], dtype=np.uint8),
                     confidence=np.array([[0.99, 0.99, 0.25]], dtype=np.float16))
            return {}
        with patch('genie3d_api.materials.learned_runtime.inspect_runtime', return_value={'categories': ['furniture'], 'python_absolute': sys.executable}), \
             patch('genie3d_api.isolated_worker.run_isolated', side_effect=dispatch):
            labels, _ = predict(Path('.'), 'fixture.png', 'furniture', log=lambda _: None, check_cancel=lambda: None)
            self.assertEqual(labels.tolist(), [[SEMANTIC_CLASS_ORDER.index('fabric'),
                                               SEMANTIC_CLASS_ORDER.index('unknown'),
                                               SEMANTIC_CLASS_ORDER.index('unknown')]])
        def invalid(*_args, kwargs, **_options):
            np.savez(kwargs['output_path'], labels=np.array([[20]], dtype=np.uint8), confidence=np.array([[np.nan]]))
            return {}
        with patch('genie3d_api.materials.learned_runtime.inspect_runtime', return_value={'categories': ['furniture'], 'python_absolute': sys.executable}), \
             patch('genie3d_api.isolated_worker.run_isolated', side_effect=invalid):
            with self.assertRaisesRegex(ValueError, 'schema'):
                predict(Path('.'), 'fixture.png', 'furniture', log=lambda _: None, check_cancel=lambda: None)

    def test_weight_file_does_not_claim_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'best_model_aachen.pth').write_bytes(b'not a model')
            cap = MaterialSeg3DProvider(weights_dir=directory).get_capability().to_dict()
            self.assertEqual(cap['mode'], 'mio_semantic_graph_3d')
            self.assertFalse(cap['learned_backend_ready'])
            self.assertEqual(cap['state'], 'experimental')
            self.assertTrue(cap['missing_requirements'])

    def test_supra_does_not_claim_learned_backend(self):
        cap = SupraTexMaterialProvider().get_capability().to_dict()
        self.assertFalse(cap['learned_backend_ready'])
        self.assertEqual(cap['mode'], 'supratex_setup_required')
        self.assertFalse(cap['available'])
        self.assertTrue(cap['limitations'])

    def test_normal_pbr_request_does_not_silently_run_heuristic(self):
        mesh = trimesh.creation.box()
        with patch('genie3d_api.materials.supra_tex_provider.bake_observation_pbr_to_uv') as bake:
            result = SupraTexMaterialProvider().process(mesh)
        self.assertFalse(result.applied)
        self.assertIs(result.mesh_or_scene, mesh)
        bake.assert_not_called()

    def test_regularizer_matches_previous_rules_and_ties(self):
        rng = np.random.default_rng(1923)
        for _ in range(30):
            # Shuffled high-valence adjacency exercises tie order and creases.
            edges = rng.integers(0, 100, (320, 2))
            edges = edges[edges[:, 0] != edges[:, 1]]
            mesh = SimpleNamespace(face_adjacency=edges,
                                   face_adjacency_angles=rng.uniform(0, 1, len(edges)))
            labels = rng.integers(0, 9, 100, dtype=np.int32)
            np.testing.assert_array_equal(
                MaterialSeg3DProvider.regularize_face_materials(mesh, labels),
                reference_regularize(mesh, labels))

    def test_real_uv_worker_preserves_geometry(self):
        mesh = trimesh.creation.icosphere(subdivisions=1)
        mapping, faces, uv = parameterize(mesh.vertices, mesh.faces, timeout_s=30)
        np.testing.assert_array_equal(mapping[faces], mesh.faces)
        self.assertEqual(uv.shape, (len(mapping), 2))
        self.assertTrue(np.isfinite(uv).all())

    def test_uv_timeout_reaps_only_owned_child(self):
        mesh = trimesh.creation.box()
        before = {p.pid for p in psutil.Process().children()}
        with self.assertRaisesRegex(RuntimeError, 'timed out'):
            parameterize(mesh.vertices, mesh.faces, timeout_s=0.01)
        after = {p.pid for p in psutil.Process().children()}
        self.assertEqual(after - before, set())

    def test_uv_cancel_reaps_only_owned_child(self):
        mesh = trimesh.creation.box()
        before = {p.pid for p in psutil.Process().children()}
        calls = 0

        def cancel():
            nonlocal calls
            calls += 1
            if calls >= 2:
                raise Cancelled('requested')

        with self.assertRaises(Cancelled):
            parameterize(mesh.vertices, mesh.faces, check_cancel=cancel)
        self.assertEqual({p.pid for p in psutil.Process().children()} - before, set())

    def test_cancel_during_atlas_bake(self):
        mesh = trimesh.creation.box()
        mesh.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(mesh.vertices), 2)))
        logs = []

        def cancel():
            if any('Baking atlas' in item for item in logs):
                raise Cancelled('requested')

        with self.assertRaises(Cancelled):
            bake_observation_pbr_to_uv(mesh, Image.new('RGBA', (32, 32), 'red'),
                                      (0, 0, 1, 1), atlas_size=32, log=logs.append, check_cancel=cancel)

    def test_local_pbr_preserves_existing_albedo_pixels_and_resolution(self):
        mesh = trimesh.creation.box()
        image = Image.fromarray(np.random.default_rng(11).integers(0, 256, (80, 96, 3), dtype=np.uint8))
        mesh.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(mesh.vertices), 2)),
            material=trimesh.visual.material.PBRMaterial(baseColorTexture=image))
        result, _ = bake_observation_pbr_to_uv(mesh, Image.new('RGBA', (32, 32), 'black'),
                                             (0, 0, 1, 1), atlas_size=32)
        np.testing.assert_array_equal(np.asarray(result.visual.material.baseColorTexture), np.asarray(image))

    def test_semantic_slots_do_not_multiply_albedo_by_region_color(self):
        mesh = trimesh.creation.box()
        image = Image.new('RGB', (32, 32), (24, 20, 18))
        mesh.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(mesh.vertices), 2)),
            material=trimesh.visual.material.PBRMaterial(baseColorTexture=image))
        scene, _ = MaterialSeg3DProvider().build_editable_material_scene(
            mesh, np.zeros(len(mesh.faces), dtype=np.int32),
            np.full((len(mesh.faces), 3), 24, dtype=np.uint8), {0: 'fabric'})
        for part in scene.geometry.values():
            np.testing.assert_array_equal(part.visual.material.baseColorFactor[:3], [255, 255, 255])
            np.testing.assert_array_equal(np.asarray(part.visual.material.baseColorTexture), np.asarray(image))

    def test_pipeline_does_not_swallow_cancellation(self):
        cancelled = False

        def cancel():
            if cancelled:
                raise Cancelled('requested')

        def fail(*_, **__):
            nonlocal cancelled
            cancelled = True
            raise Cancelled('requested')

        with patch('genie3d_api.materials.get_supra_tex_provider', return_value=SimpleNamespace(process=fail)):
            with self.assertRaises(Cancelled):
                run_material_intelligence_pipeline(trimesh.creation.box(), '', advanced_pbr=True, check_cancel=cancel)

    def test_failure_preserves_geometry_checkpoint_and_continues(self):
        mesh = trimesh.creation.box()
        with tempfile.TemporaryDirectory() as directory:
            provider = SimpleNamespace(process=lambda *a, **k: (_ for _ in ()).throw(RuntimeError('unwrap timeout')))
            with patch('genie3d_api.materials.get_supra_tex_provider', return_value=provider):
                result, report = run_material_intelligence_pipeline(mesh, '', advanced_pbr=True, work_dir=directory)
            self.assertIs(result, mesh)
            self.assertFalse(report['advanced_pbr']['applied'])
            checkpoint = trimesh.load(Path(directory, 'before-materials.glb'), force='mesh')
            np.testing.assert_allclose(checkpoint.bounds, mesh.bounds)
            self.assertEqual(len(checkpoint.faces), len(mesh.faces))


if __name__ == '__main__':
    unittest.main()
