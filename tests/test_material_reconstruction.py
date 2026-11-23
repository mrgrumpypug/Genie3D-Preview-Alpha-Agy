"""Behavioral material reconstruction gates; fixtures never load learned weights."""
import unittest
import numpy as np
import trimesh
import io
from PIL import Image

from genie3d_api.materials.observations import MaterialCamera, look_at_camera, render_buffers
from genie3d_api.materials.reconstruction_bake import SurfaceObservation, bake
from genie3d_api.materials.supermat_runtime import resource_plan


class ReconstructionTests(unittest.TestCase):
    def test_material_camera_corrects_local_pose_without_changing_surface_or_source(self):
        from genie3d_api.materials.camera_refinement import refine_material_camera
        from genie3d_api.materials.reconstruction import surface_hash
        body = trimesh.creation.box([1., .8, 1.8])
        cabin = trimesh.creation.box([.65, .45, .85]); cabin.apply_translation([.1, .5, -.25])
        mesh = trimesh.util.concatenate([body, cabin])
        source = look_at_camera([1.8, 1.1, 3.5], [0, .15, 0], 112, 112)
        target = MaterialCamera.from_dict(source.to_dict())
        target.world_to_camera[0, 3] += .09
        target.world_to_camera[1, 3] -= .06
        alpha = (render_buffers(mesh, target)[0] > 0).astype(np.uint8)*255
        original_camera, original_surface = source.to_dict(), surface_hash(mesh)
        fitted, report = refine_material_camera(mesh, source, alpha)
        self.assertTrue(report['accepted'], report)
        self.assertGreater(report['native_after_iou'], report['native_before_iou']+.04)
        self.assertGreater(report['native_after_iou'], .9)
        self.assertEqual(source.to_dict(), original_camera)
        self.assertEqual(surface_hash(mesh), original_surface)
        # Interior reprojection is checked independently of the silhouette score.
        expected, _ = target.project(mesh.vertices)
        actual, _ = fitted.project(mesh.vertices)
        self.assertLess(float(np.median(np.linalg.norm(expected-actual, axis=1))), 2.)
        import json
        json.dumps(report)

    def test_material_camera_keeps_aligned_source_and_checks_cancellation(self):
        from genie3d_api.materials.camera_refinement import refine_material_camera
        mesh = trimesh.creation.box()
        camera = look_at_camera([1., .7, 3.], [0, 0, 0], 112, 112)
        alpha = (render_buffers(mesh, camera)[0] > 0).astype(np.uint8)*255
        fitted, report = refine_material_camera(mesh, camera, alpha)
        self.assertFalse(report['accepted'])
        self.assertEqual(report['evaluations'], 1)
        self.assertEqual(fitted.to_dict(), camera.to_dict())
        def cancel(): raise RuntimeError('cancelled')
        with self.assertRaisesRegex(RuntimeError, 'cancelled'):
            refine_material_camera(mesh, camera, alpha, check_cancel=cancel)

    def test_material_camera_does_not_accept_an_unrelated_silhouette(self):
        from genie3d_api.materials.camera_refinement import refine_material_camera
        mesh = trimesh.creation.box([.4, .4, 2.])
        camera = look_at_camera([0., .2, 4.], [0, 0, 0], 112, 112)
        alpha = np.zeros((112, 112), np.uint8); alpha[8:16, 8:104] = 255
        fitted, report = refine_material_camera(mesh, camera, alpha)
        self.assertFalse(report['accepted'], report)
        self.assertEqual(fitted.to_dict(), camera.to_dict())

    def test_duplicate_photo_camera_fit_keeps_independent_source_identity(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from genie3d_api.materials.camera_refinement import refine_fusion_sources
        mesh = trimesh.creation.box()
        camera = look_at_camera([0, 0, 3], [0, 0, 0], 32, 32)
        camera.source_id = 'first'
        second = MaterialCamera.from_dict(camera.to_dict()); second.source_id = 'second'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'photo.png'
            Image.fromarray(np.full((32, 32, 4), 255, np.uint8)).save(path)
            sources = [{'image': str(path), 'camera': value.to_dict()} for value in (camera, second)]
            log = []
            evidence = {'before_iou': .8, 'after_iou': .94, 'accepted': True}
            with patch('genie3d_api.materials.camera_refinement.refine_material_camera',
                       return_value=(camera, evidence)) as fit:
                result, reports = refine_fusion_sources(mesh, sources, log=log.append)
            fit.assert_called_once()
            self.assertEqual(result[0]['camera']['source_id'], 'first')
            self.assertEqual(result[1]['camera']['source_id'], 'second')
            self.assertTrue(reports[1]['reused_fit'])
            self.assertIsNot(result[0], sources[0])
            '\n'.join(log).encode('cp1250')

    def test_material_admission_ignores_host_ram_and_keeps_requested_atlas(self):
        from unittest.mock import patch
        from genie3d_api.materials.supermat_runtime import wait_for_resources
        low = {'ram_free_mb': 2500, 'devices': [{'free_mb': 7000}]}
        ready = {'ram_free_mb': 7000, 'devices': [{'free_mb': 7000}]}
        notices = []
        with patch('genie3d_api.hardware_arbiter.memory_snapshot', side_effect=[low, ready]), \
             patch('genie3d_api.materials.supermat_runtime.time.sleep') as sleep:
            size, plan = wait_for_resources(atlas_size=4096, log=notices.append)
        self.assertEqual(size, 4096)
        self.assertEqual(plan['atlas_size'], 4096)
        sleep.assert_not_called()
        self.assertEqual(notices, [])

    def test_material_admission_timeout_and_cancel_do_not_lower_budgets(self):
        from unittest.mock import patch
        from genie3d_api.materials.supermat_runtime import wait_for_resources
        low = {'ram_free_mb': 0, 'devices': [{'free_mb': 1000}]}
        with patch('genie3d_api.hardware_arbiter.memory_snapshot', return_value=low), \
             patch('genie3d_api.materials.supermat_runtime.time.sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError, 'Geometry is saved; retry materials'):
                wait_for_resources(timeout_s=0)
            sleep.assert_not_called()
            calls = iter([None, RuntimeError('cancelled')])
            def cancel():
                result = next(calls)
                if result: raise result
            with self.assertRaisesRegex(RuntimeError, 'cancelled'):
                wait_for_resources(check_cancel=cancel)

    def test_saved_fusion_retry_rejects_changed_surface_before_reserving_gpu(self):
        import tempfile, json, uuid
        from pathlib import Path
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from genie3d_api.server import app
        from genie3d_api.materials.fusion_observations import fusion_source_state
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source = str(uuid.uuid4())
            saved = root / f'{source}.reconstruction'; saved.mkdir()
            mesh = trimesh.creation.box()
            mesh.export(saved/'result.glb')
            (saved/'state.json').write_text(json.dumps({'status': 'complete'}))
            self.assertEqual(fusion_source_state(mesh, root, source), saved/'state.json')
            changed = mesh.copy(); changed.vertices[0] += .01
            with patch('genie3d_api.materials.routes.output_root', return_value=root), \
                 patch('genie3d_api.materials.supermat_runtime.inspect_installation', return_value={}), \
                 patch('genie3d_api.materials.jobs.submit') as submit:
                client = TestClient(app)
                rejected = client.post('/materials/reconstruct', data={'source_job': source, 'use_fusion_sources': 'true'},
                    files={'mesh': ('changed.glb', changed.export(file_type='glb'), 'model/gltf-binary')})
                self.assertEqual(rejected.status_code, 422, rejected.text)
                submit.assert_not_called()
                response = client.post('/materials/reconstruct', data={'source_job': source, 'use_fusion_sources': 'true'},
                    files={'mesh': ('mesh.glb', mesh.export(file_type='glb'), 'model/gltf-binary')})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertTrue(submit.call_args.args[3]['use_fusion_sources'])
                self.assertFalse((root / (response.json()['job_id']+'-materials') / 'reference.png').exists())

    def test_fusion_material_evidence_failure_is_visible_and_preserves_geometry(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from genie3d_api import gen_runner
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            identity = 'fusion-material-failure-fixture'
            original = trimesh.creation.box().export(file_type='glb')
            (root / f'{identity}.glb').write_bytes(original)
            job = gen_runner.GenerationJob(identity, photo_paths=['absent-fixture-photo.png'], semantic_materials=True)
            with patch.object(gen_runner, 'OUTPUT_DIR', str(root)), \
                 patch.object(gen_runner, 'setup_logger'), \
                 patch.object(gen_runner, 'start_resource_monitor'), \
                 patch.object(gen_runner, 'release_generation_models'), \
                 patch.object(gen_runner, 'release_hardware_lock'), \
                 patch.object(job, '_log'), \
                 patch('tqdm.tqdm.__init__'), \
                 patch('genie3d_api.isolated_worker.run_isolated', return_value={'camera_count': 2}), \
                 patch('genie3d_api.materials.fusion_observations.prepare_fusion_observations',
                       side_effect=ValueError('Saved camera correspondence is incomplete')), \
                 patch('genie3d_api.materials.run_material_intelligence_pipeline') as materials:
                job.run()
            self.assertIsNone(job.error)
            self.assertTrue(job.done.is_set())
            self.assertFalse(job.material_report['semantic_materials']['applied'])
            self.assertIn('camera correspondence', job.material_report['semantic_materials']['error'])
            materials.assert_not_called()
            self.assertEqual((root / f'{identity}.glb').read_bytes(), original)

    def test_camera_fits_elongated_offcenter_rolled_subject(self):
        from genie3d_api.materials.observations import fit_reference_camera
        body = trimesh.creation.box([1., .8, 2.8])
        cabin = trimesh.creation.box([.85, .5, 1.5])
        cabin.apply_translation([0, .65, -.3])
        mesh = trimesh.util.concatenate([body, cabin])
        camera = look_at_camera([.12, .28, 4.5], [0, .15, 0], 160, 100)
        angle = np.deg2rad(7)
        rotation = np.array([[np.cos(angle), -np.sin(angle), 0],
                             [np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
        camera.world_to_camera[:3] = rotation @ camera.world_to_camera[:3]
        camera.intrinsics[:2, 2] += [18, -4]
        rgba = np.zeros((100, 160, 4), np.uint8)
        rgba[..., 3] = (render_buffers(mesh, camera)[0] > 0)*255
        fitted, report = fit_reference_camera(mesh, rgba)
        self.assertTrue(report['accepted'], report)
        self.assertGreaterEqual(report['silhouette_iou'], .9)
        fitted.validate()

    def test_camera_round_trip_and_resize_preserve_pixel_centers(self):
        camera = look_at_camera([1, 1, 3], [0, 0, 0], 128, 96)
        restored = MaterialCamera.from_dict(camera.to_dict())
        points = np.array([[0, 0, 0], [.2, .3, .1]])
        a, z = restored.project(points)
        b, zz = restored.resized(256, 192).project(points)
        np.testing.assert_allclose(b, a*2+.5)
        np.testing.assert_allclose(z, zz)
        np.testing.assert_allclose(camera.center, [1, 1, 3])

    def test_camera_rejects_nonrigid_transform(self):
        camera = look_at_camera([0, 0, 3], [0, 0, 0], 32, 32)
        data = camera.to_dict()
        data['world_to_camera'][0][0] = 2
        with self.assertRaises(ValueError):
            MaterialCamera.from_dict(data)

    def test_back_surface_does_not_receive_front_observation(self):
        vertices = np.array([[-.6, -.6, 0], [.6, -.6, 0], [0, .6, 0],
                             [-.6, -.6, -.4], [.6, -.6, -.4], [0, .6, -.4]])
        mesh = trimesh.Trimesh(vertices, [[0, 1, 2], [3, 4, 5]], process=False)
        camera = look_at_camera([0, 0, 3], [0, 0, 0], 64, 64)
        uv = np.array([[.05, .05], [.45, .05], [.25, .9], [.55, .05], [.95, .05], [.75, .9]])
        depth, _, _ = render_buffers(mesh, camera)
        alpha = (depth > 0).astype(np.uint8)*255
        color = np.full((64, 64, 3), [220, 40, 20], np.uint8)
        orm = np.full_like(color, [255, 160, 0])
        result, _, coverage, occupied, report = bake(mesh, uv,
            [SurfaceObservation(camera, color, orm, alpha)], 128, chunk_size=127)
        self.assertTrue((coverage[:, :64] == 2).any())
        self.assertFalse((coverage[:, 70:] == 2).any())
        np.testing.assert_allclose(result[coverage == 2].mean(0), [220, 40, 20], atol=1)
        self.assertGreater(report['uncovered_fraction'], .3)

    def test_generated_proposal_cannot_overwrite_source(self):
        mesh = trimesh.Trimesh([[-.6, -.6, 0], [.6, -.6, 0], [0, .6, 0]], [[0, 1, 2]], process=False)
        camera = look_at_camera([0, 0, 3], [0, 0, 0], 64, 64)
        uv = np.array([[.05, .05], [.95, .05], [.5, .95]])
        alpha = (render_buffers(mesh, camera)[0] > 0).astype(np.uint8)*255
        red = np.full((64, 64, 3), [230, 10, 10], np.uint8)
        blue = np.full_like(red, [10, 10, 230])
        orm = np.full_like(red, [255, 160, 0])
        output, _, coverage, _, _ = bake(mesh, uv,
            [SurfaceObservation(camera, blue, orm, alpha, False),
             SurfaceObservation(camera, red, orm, alpha)], 64)
        self.assertTrue((coverage == 2).any())
        self.assertTrue((output[coverage == 2, 0] > 220).all())

    def test_scheduling_uses_free_resources_not_device_name(self):
        snapshot = {'ram_free_mb': 5000, 'devices': [{'free_mb': 7000, 'name': 'arbitrary'}]}
        plan = resource_plan(snapshot, atlas_size=4096)
        self.assertEqual(plan['mode'], 'staged')
        self.assertEqual(plan['estimator_mode'], 'resident')
        self.assertEqual(plan['atlas_size'], 4096)
        snapshot['devices'][0]['name'] = 'different GPU'
        self.assertEqual(plan, resource_plan(snapshot, atlas_size=4096))
        snapshot['devices'][0]['free_mb'] = 5000
        self.assertEqual(resource_plan(snapshot)['estimator_mode'], 'staged')
        snapshot['devices'][0]['free_mb'], snapshot['ram_free_mb'] = 20000, 12000
        self.assertEqual(resource_plan(snapshot)['mode'], 'resident')
        snapshot['ram_free_mb'] = 500
        self.assertEqual(resource_plan(snapshot)['mode'], 'resident')

    def test_same_substance_can_have_separate_black_and_white_regions(self):
        from genie3d_api.materials.reconstruction import appearance_regions
        image = np.full((32, 32, 3), 230, np.uint8)
        image[5:12, 5:12] = 10
        image[5:12, 20:27] = 10
        labels, regions = appearance_regions(image, np.full((32, 32), 255, np.uint8))
        self.assertNotEqual(labels[7, 7], labels[7, 22])
        self.assertNotEqual(labels[7, 7], labels[20, 20])
        self.assertGreaterEqual(len(regions), 3)

    def test_portable_region_revision_survives_glb_and_does_not_compound(self):
        from genie3d_api.materials.reconstruction import METADATA_KEY, png_data, revise, load_surface, surface_hash
        mesh = trimesh.Trimesh([[-.6, -.6, 0], [.6, -.6, 0], [0, .6, 0]], [[0, 1, 2]], process=False)
        albedo = np.full((16, 16, 3), 100, np.uint8)
        orm = np.full_like(albedo, [255, 160, 0])
        mesh.visual = trimesh.visual.TextureVisuals(uv=[[0, 0], [1, 0], [.5, 1]],
            material=trimesh.visual.material.PBRMaterial(baseColorTexture=Image.fromarray(albedo)))
        mesh.metadata[METADATA_KEY] = {'version': 1, 'surface_sha256': surface_hash(mesh), 'revision': 0,
            'regions': [{'id': 1, 'base_color': [100, 100, 100], 'overrides': {}}],
            'images': {'base_albedo': png_data(albedo), 'base_orm': png_data(orm),
                       'region_atlas': png_data(np.ones((16, 16), np.uint16))}}
        reopened = load_surface(trimesh.load(io.BytesIO(mesh.export(file_type='glb')), file_type='glb', process=False))
        change = [{'id': 1, 'overrides': {'base_color': [200, 100, 50], 'roughness': .5}}]
        first, _ = revise(reopened, change)
        second, metadata = revise(first, change)
        np.testing.assert_array_equal(first.visual.material.baseColorTexture, second.visual.material.baseColorTexture)
        self.assertEqual(surface_hash(first), surface_hash(mesh))
        self.assertEqual(metadata['revision'], 2)
        with self.assertRaises(ValueError):
            revise(second, [{'id': 1, 'overrides': {'metallic': float('nan')}}])

    def test_surface_brush_does_not_cross_disconnected_nearby_surface(self):
        from genie3d_api.materials.reconstruction import paint_surface_regions
        vertices = np.array([[-1, -1, 0], [1, -1, 0], [0, 1, 0],
                             [-1, -1, -.01], [1, -1, -.01], [0, 1, -.01]])
        mesh = trimesh.Trimesh(vertices, [[0, 1, 2], [3, 4, 5]], process=False)
        mesh.visual = trimesh.visual.TextureVisuals(uv=[[.05, .05], [.45, .05], [.25, .9],
                                                      [.55, .05], [.95, .05], [.75, .9]])
        atlas = np.zeros((128, 128), np.uint16)
        result = paint_surface_regions(mesh, atlas,
            [{'face': 0, 'position': [0, 0, 0], 'radius': .4, 'region': 8}])
        self.assertTrue((result[:, :64] == 8).any())
        self.assertFalse((result[:, 64:] == 8).any())

    def test_reassigned_region_retains_appearance_after_saved_revision(self):
        from unittest.mock import patch
        from genie3d_api.materials.reconstruction import METADATA_KEY, png_data, revise, load_surface, surface_hash
        mesh = trimesh.creation.box()
        mesh.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(mesh.vertices), 2)))
        albedo = np.zeros((8, 8, 3), np.uint8)
        original = np.ones((8, 8), np.uint16)
        painted = original.copy(); painted[:, :4] = 2
        mesh.metadata[METADATA_KEY] = {'version': 1, 'revision': 0, 'surface_sha256': surface_hash(mesh),
            'regions': [{'id': 1, 'base_color': [0, 0, 0], 'overrides': {}},
                        {'id': 2, 'base_color': [220, 210, 190], 'roughness': .6, 'metallic': 0., 'overrides': {}}],
            'images': {'base_albedo': png_data(albedo), 'base_orm': png_data(np.full_like(albedo, [255, 10, 255])),
                       'region_atlas': png_data(original)}}
        with patch('genie3d_api.materials.reconstruction.paint_surface_regions', return_value=painted):
            first, _ = revise(mesh, [], surface_strokes=[{'region': 2}])
        reopened = load_surface(trimesh.load(io.BytesIO(first.export(file_type='glb')), file_type='glb', process=False))
        second, _ = revise(reopened, [{'id': 2, 'overrides': {'roughness': .8}}])
        np.testing.assert_array_equal(np.asarray(second.visual.material.baseColorTexture)[:, :4],
                                      np.broadcast_to([220, 210, 190], (8, 4, 3)))
        self.assertTrue((np.asarray(second.visual.material.metallicRoughnessTexture)[:, :4, 1] == 204).all())
        recolored, _ = revise(mesh, [{'id': 1, 'overrides': {'base_color': [255, 0, 0]}}])
        self.assertGreater(np.asarray(recolored.visual.material.baseColorTexture)[0, 0, 0], 250)

    def test_checkpoint_normals_require_identical_triangles(self):
        import tempfile
        from pathlib import Path
        from genie3d_api.materials.reconstruction import recover_checkpoint_normals
        source = trimesh.creation.icosphere(subdivisions=1)
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory)/'original.glb'
            source.export(checkpoint)
            # Legacy material splitting reorders triangles and duplicates corners.
            order = np.arange(len(source.faces))[::-1]
            split = trimesh.Trimesh(source.triangles[order].reshape(-1, 3),
                                    np.arange(len(source.faces)*3).reshape(-1, 3), process=False)
            self.assertTrue(recover_checkpoint_normals(split, checkpoint))
            np.testing.assert_allclose(split.vertex_normals,
                source.vertex_normals[source.faces[order]].reshape(-1, 3), atol=1e-6)
            edited = split.copy(include_cache=True); edited.vertices[0] += .01
            self.assertFalse(recover_checkpoint_normals(edited, checkpoint))
            wrong = split.copy(include_cache=True); wrong.faces[0] = wrong.faces[1]
            self.assertFalse(recover_checkpoint_normals(wrong, checkpoint))

    def test_reconstruction_and_legacy_flags_share_one_pbr_stage(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from genie3d_api.materials import require_trained_backends
        provider = SimpleNamespace(provider_id='reference_material_reconstruction',
            get_capability=lambda: SimpleNamespace(learned_backend_ready=True))
        with patch('genie3d_api.materials.get_material_seg3d_provider', return_value=provider), \
             patch('genie3d_api.materials.get_supra_tex_provider') as supra:
            require_trained_backends(advanced_pbr=True, semantic_materials=True)
            supra.assert_not_called()

    def test_failed_shared_reconstruction_cannot_report_pbr_applied(self):
        from types import SimpleNamespace
        from unittest.mock import patch, Mock
        from genie3d_api.materials import run_material_intelligence_pipeline
        provider = SimpleNamespace(provider_id='reference_material_reconstruction',
            process=Mock(side_effect=RuntimeError('fixture material failure')))
        source = trimesh.creation.box()
        with patch('genie3d_api.materials.get_material_seg3d_provider', return_value=provider), \
             patch('genie3d_api.segmentation.purge_all_segmentation_vram'):
            result, report = run_material_intelligence_pipeline(source, 'unused.png', advanced_pbr=True, semantic_materials=True)
        self.assertIs(result, source)
        self.assertFalse(report['semantic_materials']['applied'])
        self.assertFalse(report['advanced_pbr']['applied'])

    def test_upload_routes_reject_bad_assets_without_starting_workers(self):
        from fastapi.testclient import TestClient
        from unittest.mock import patch
        from genie3d_api.server import app
        client = TestClient(app)
        with patch('genie3d_api.materials.jobs.submit') as submit:
            for endpoint in ('inspect', 'revise'):
                response = client.post('/materials/'+endpoint, files={'mesh': ('bad.glb', b'bad', 'model/gltf-binary')})
                self.assertEqual(response.status_code, 422)
            response = client.post('/materials/reconstruct', data={'atlas_size': '17'}, files={
                'mesh': ('bad.glb', b'bad'), 'reference': ('bad.png', b'bad')})
            self.assertEqual(response.status_code, 422)
            submit.assert_not_called()

    def test_compiled_proposal_continuation_matches_native_traversal(self):
        import importlib.util
        from pathlib import Path
        from genie3d_api.materials.proposal_inpaint import continue_vertices
        path = Path(__file__).resolve().parents[1] / 'Hunyuan3D/hy3dgen/texgen/differentiable_renderer/mesh_processor.py'
        if not path.is_file():
            self.skipTest('Native paint source is not installed')
        spec = importlib.util.spec_from_file_location('native_proposal_inpaint_reference', path)
        native = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(native)
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]], np.float32)
        faces = np.array([[0, 1, 2], [2, 1, 3]], np.int32)
        uv = vertices[:, :2].copy()
        texture = np.full((8, 8, 3), .2, np.float32)
        texture[7, 0], texture[0, 7] = [.8, .3, .1], [.1, .2, .9]
        mask = np.zeros((8, 8), np.uint8)
        mask[7, 0], mask[0, 7] = 255, 255
        expected = native.meshVerticeInpaint_smooth(texture, mask, vertices, uv, faces, faces)
        actual = continue_vertices(texture, mask, vertices, uv, faces, faces)
        np.testing.assert_allclose(actual[0], expected[0], atol=1e-6)
        np.testing.assert_array_equal(actual[1], expected[1])

    def test_saved_fusion_camera_applies_crop_and_canonical_frame_once(self):
        import tempfile
        import json
        from pathlib import Path
        from genie3d_api.materials.fusion_observations import prepare_fusion_observations
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rgba = np.full((64, 64, 4), [230, 0, 0, 255], np.uint8)
            rgba[:, 32:, :3] = [0, 0, 230]
            Image.fromarray(rgba).save(root/'source.png')
            camera = look_at_camera([0, 0, 3], [0, 0, 0], 64, 64)
            transform = np.eye(4); transform[0, 3] = 1
            pixel = np.array([[.5, 0, -8], [0, .5, -8], [0, 0, 1]])
            np.savez(root/'evidence.npz', extrinsics=np.array([camera.world_to_camera[:3]]),
                intrinsics=np.array([pixel@camera.intrinsics]), pixel_transforms=np.array([pixel]),
                masks=np.ones((1, 16, 16), bool), depth=np.full((1, 16, 16), 3.))
            (root/'state.json').write_text(json.dumps({'canonical_transform': transform.tolist(),
                'sources': [{'id': 'source', 'image': 'source.png'}]}))
            result = prepare_fusion_observations(root/'state.json', root/'prepared')
            calibrated = MaterialCamera.from_dict(result[0]['camera'])
            actual, z = calibrated.project(np.array([[1., 0, 0]]))
            expected, _ = camera.project(np.array([[0., 0, 0]]))
            expected = (pixel @ np.r_[expected[0], 1])[:2]
            np.testing.assert_allclose(actual[0], expected)
            self.assertAlmostEqual(z[0], 3)
            prepared = np.asarray(Image.open(result[0]['image']))
            np.testing.assert_array_equal(prepared[5, 4], [230, 0, 0, 255])
            np.testing.assert_array_equal(prepared[5, 12], [0, 0, 230, 255])

    def test_native_checkpoint_streaming_retains_original_cast_values(self):
        import tempfile
        from pathlib import Path
        import torch
        from genie3d_api.materials.native_paint_loader import torch_checkpoint_index
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'native.bin'
            state = {'a': torch.linspace(-3, 3, 100).reshape(10, 10), 'b': torch.randn(2, 7)}
            torch.save(state, path)
            index = torch_checkpoint_index(path)
            self.assertEqual(index.keys(), state.keys())
            for name, value in state.items():
                actual = index[name].load('cpu', torch.float16, chunk_bytes=16)
                self.assertTrue(torch.equal(actual, value.half()))

    def test_material_copy_preserves_custom_shading_normals(self):
        from genie3d_api.materials.reconstruction import load_surface
        mesh = trimesh.creation.icosphere(subdivisions=1)
        supplied = np.tile([0., 0., 1.], (len(mesh.vertices), 1))
        mesh.vertex_normals = supplied
        actual = load_surface(mesh)
        np.testing.assert_array_equal(actual.vertex_normals, supplied)
        scene = trimesh.load(io.BytesIO(mesh.export(file_type='glb')), file_type='glb', process=False)
        np.testing.assert_array_equal(load_surface(scene).vertex_normals, supplied)
        transform = np.diag([2., 1., .5, 1.])
        transform[:3, 3] = [1., 2., 3.]
        scene.graph.update(frame_to=scene.graph.nodes_geometry[0], matrix=transform)
        np.testing.assert_array_equal(load_surface(scene).vertex_normals, supplied)

    def test_real_revision_job_status_download_and_project_roundtrip(self):
        import json
        import tempfile
        import zipfile
        from pathlib import Path
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from genie3d_api.server import app
        from genie3d_api import gen_runner
        from genie3d_api.materials.reconstruction import METADATA_KEY, png_data, surface_hash, load_surface, revise
        from genie3d_api.project_service import ProjectService
        mesh = trimesh.Trimesh([[-.6, -.6, 0], [.6, -.6, 0], [0, .6, 0]], [[0, 1, 2]], process=False)
        color = np.full((16, 16, 3), 100, np.uint8)
        labels = np.ones((16, 16), np.uint16)
        mesh.visual = trimesh.visual.TextureVisuals(uv=[[0, 0], [1, 0], [.5, 1]])
        mesh.metadata[METADATA_KEY] = {'version': 1, 'surface_sha256': surface_hash(mesh), 'revision': 0,
            'quality': 'proposal_needs_review', 'atlas_size': 16,
            'camera': look_at_camera([0, 0, 3], [0, 0, 0], 16, 16).to_dict(),
            'regions': [{'id': 1, 'name': 'Paint', 'origin': 'reference', 'base_color': [100]*3, 'overrides': {}}],
            'images': {'base_albedo': png_data(color), 'base_orm': png_data(np.full_like(color, [255, 160, 0])),
                'reference': png_data(np.full((16, 16, 4), 255, np.uint8)), 'reference_regions': png_data(labels),
                'region_atlas': png_data(labels), 'coverage': png_data(np.full((16, 16), 2, np.uint8))}}
        client = TestClient(app)
        asset = mesh.export(file_type='glb')
        with tempfile.TemporaryDirectory() as directory, patch.object(gen_runner, 'OUTPUT_DIR', directory):
            response = client.post('/materials/inspect', files={'mesh': ('mesh.glb', asset)})
            self.assertEqual(response.status_code, 200, response.text)
            edit = [{'id': 1, 'overrides': {'roughness': .25, 'metallic': 0}}]
            response = client.post('/materials/revise', files={'mesh': ('mesh.glb', asset)}, data={'changes': json.dumps(edit)})
            self.assertEqual(response.status_code, 200, response.text)
            identity = response.json()['job_id']
            job = gen_runner.get_job(identity)
            self.assertTrue(job.done.wait(20))
            self.assertIsNone(job.error)
            self.assertFalse(gen_runner.is_busy())
            self.assertIn('"done": true', client.get('/status/'+identity).text)
            downloaded = client.get('/download/'+identity)
            self.assertEqual(downloaded.status_code, 200)
            reopened = load_surface(trimesh.load(io.BytesIO(downloaded.content), file_type='glb', process=False))
            self.assertEqual(reopened.metadata[METADATA_KEY]['revision'], 1)
            path = str(Path(directory)/'fixture.genie3d')
            ProjectService.save_project(path, {'name': 'Materials', 'active_mesh_id': 'mesh_01'}, mesh_glb_bytes=downloaded.content)
            with zipfile.ZipFile(path) as archive:
                document = json.loads(archive.read('project.json'))
                restored = archive.read(document['meshes'][0]['path'])
            self.assertEqual(restored, downloaded.content)
            restored_mesh = load_surface(trimesh.load(io.BytesIO(restored), file_type='glb', process=False))
            _, metadata = revise(restored_mesh, edit)
            self.assertEqual(metadata['revision'], 2)
            gen_runner.cleanup_job(identity)

    def test_auto_atlas_respects_live_budget_without_changing_explicit_quality(self):
        from genie3d_api.materials.supermat_runtime import automatic_atlas
        snapshot = {'ram_free_mb': 9000, 'devices': [{'free_mb': 7800}]}
        self.assertEqual(automatic_atlas(snapshot, 694352), 2048)
        self.assertEqual(automatic_atlas(snapshot, 3_000_000), 4096)
        snapshot['ram_free_mb'] = 3200
        self.assertEqual(automatic_atlas(snapshot, 3_000_000), 4096)
        snapshot['ram_free_mb'] = 100
        self.assertEqual(automatic_atlas(snapshot, 3_000_000), 4096)
        snapshot['devices'][0]['free_mb'] = 100
        with self.assertRaises(RuntimeError):
            automatic_atlas(snapshot, 3_000_000)

    def test_opaque_reference_is_prepared_without_changing_pixel_frame(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from genie3d_api.materials.reconstruction import prepare_reference
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = np.full((32, 48, 4), 255, np.uint8)
            Image.fromarray(source).save(root/'input.png')
            def worker(_target, kwargs, **_options):
                rgba = source.copy(); rgba[:, :10, 3] = 0
                Image.fromarray(rgba).save(kwargs['output_path'])
                return {'backend': 'fixture_foreground'}
            with patch('genie3d_api.isolated_worker.run_isolated', side_effect=worker):
                _, actual, report = prepare_reference(root/'input.png', root/'prepared')
            self.assertEqual(actual.shape, source.shape)
            np.testing.assert_array_equal(actual[..., :3], source[..., :3])
            self.assertEqual(report['backend'], 'fixture_foreground')

    def test_completed_material_asset_download_survives_registry_loss(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from genie3d_api import server
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'OUTPUT_DIR', directory):
            name = '01234567'
            asset = trimesh.creation.box().export(file_type='glb')
            (Path(directory)/(name+'.glb')).write_bytes(asset)
            response = TestClient(server.app).get('/download/'+name)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, asset)

    def test_material_job_cancellation_releases_reservation(self):
        import tempfile
        import time
        import threading
        from pathlib import Path
        from unittest.mock import patch
        from genie3d_api import gen_runner
        from genie3d_api.materials.jobs import submit
        entered = threading.Event()
        def wait(*_args, check_cancel, **_kwargs):
            entered.set()
            while True:
                check_cancel()
                time.sleep(.01)
        with tempfile.TemporaryDirectory() as directory, \
             patch('genie3d_api.materials.supermat_runtime.inspect_installation', return_value={}), \
             patch('genie3d_api.materials.reconstruction.reconstruct', side_effect=wait), \
             patch('genie3d_api.gen_runner.release_generation_models'), \
             patch('genie3d_api.segmentation.purge_all_segmentation_vram'):
            root = Path(directory)
            trimesh.creation.box().export(root/'input.glb')
            job = submit('cancel-material-fixture', root, 'reconstruct', {})
            self.assertTrue(entered.wait(5))
            job.request_cancel()
            self.assertTrue(job.done.wait(5))
            self.assertEqual(job.status, 'CANCELLED')
            self.assertFalse(gen_runner.is_busy())
            gen_runner.cleanup_job(job.job_id)

    def test_semantic_catalog_resolution_and_clean_color_extraction(self):
        from genie3d_api.materials.topology_rebuilder import (
            SEMANTIC_MATERIAL_CATALOG,
            extract_clean_reference_color,
            parse_semantic_material_class,
            resolve_semantic_material_class,
        )
        expected_keys = {'fur', 'metal', 'painted_metal', 'plastic', 'glass', 'rubber', 'wood', 'fabric', 'skin'}
        self.assertEqual(set(SEMANTIC_MATERIAL_CATALOG.keys()), expected_keys)
        self.assertAlmostEqual(SEMANTIC_MATERIAL_CATALOG['fur']['roughness'], 0.86)
        self.assertAlmostEqual(SEMANTIC_MATERIAL_CATALOG['fur']['default_relief'], 0.65)
        self.assertAlmostEqual(SEMANTIC_MATERIAL_CATALOG['glass']['opacity'], 0.38)
        self.assertEqual(resolve_semantic_material_class('unclassified'), 'plastic')
        self.assertEqual(resolve_semantic_material_class('Painted Metal'), 'painted_metal')
        self.assertEqual(resolve_semantic_material_class('Hair'), 'fur')
        self.assertEqual(resolve_semantic_material_class('unknown-xyz'), 'plastic')
        with self.assertRaises(ValueError):
            parse_semantic_material_class('unobtainium')

        # 70% clean target RGB, 20% dark shadow flecks, 10% bright specular highlights
        clean = np.tile([180, 120, 60], (70, 1))
        shadows = np.tile([15, 10, 8], (20, 1))
        highlights = np.tile([255, 250, 245], (10, 1))
        samples = np.vstack([shadows, clean, highlights]).astype(np.uint8)
        extracted = extract_clean_reference_color(samples)
        np.testing.assert_allclose(extracted, [180, 120, 60], atol=2)

    def test_classify_region_material_and_appearance_regions(self):
        from genie3d_api.materials.reconstruction import appearance_regions
        from genie3d_api.materials.topology_rebuilder import classify_region_material

        h, w = 64, 64
        mask = np.ones((h, w), dtype=bool)
        yy, xx = np.meshgrid(np.arange(h), np.arange(w), indexing='ij')

        # 1. Fur: golden-brown high-frequency strand pattern + high roughness
        strands = np.sin(xx * 0.75 + yy * 0.35) * 30.0 + np.cos(yy * 0.95 - xx * 0.4) * 24.0
        fur_rgb = np.stack([
            np.clip(182 + strands, 40, 240),
            np.clip(132 + strands * 0.75, 30, 210),
            np.clip(72 + strands * 0.45, 20, 160),
        ], axis=-1).astype(np.uint8)
        fur_orm = np.full((h, w, 3), [255, round(0.86 * 255), 0], dtype=np.uint8)
        self.assertEqual(classify_region_material(fur_rgb, mask, orm=fur_orm)['material_class'], 'fur')

        # 2. Metal: neutral silver + high metallic
        metal_rgb = np.full((h, w, 3), [196, 202, 210], dtype=np.uint8)
        metal_orm = np.full((h, w, 3), [255, round(0.20 * 255), round(0.90 * 255)], dtype=np.uint8)
        self.assertEqual(classify_region_material(metal_rgb, mask, orm=metal_orm)['material_class'], 'metal')

        # 3. Painted metal: vivid red + metallic clearcoat
        pm_rgb = np.full((h, w, 3), [215, 28, 38], dtype=np.uint8)
        pm_orm = np.full((h, w, 3), [255, round(0.20 * 255), round(0.80 * 255)], dtype=np.uint8)
        self.assertEqual(classify_region_material(pm_rgb, mask, orm=pm_orm)['material_class'], 'painted_metal')

        # 4. Plastic: smooth medium-saturated dielectric
        plastic_rgb = np.full((h, w, 3), [75, 135, 195], dtype=np.uint8)
        plastic_orm = np.full((h, w, 3), [255, round(0.42 * 255), 0], dtype=np.uint8)
        self.assertEqual(classify_region_material(plastic_rgb, mask, orm=plastic_orm)['material_class'], 'plastic')

        # 5. Glass: cool blue-grey + near-zero roughness
        glass_rgb = np.full((h, w, 3), [125, 165, 195], dtype=np.uint8)
        glass_orm = np.full((h, w, 3), [255, round(0.04 * 255), 0], dtype=np.uint8)
        glass_cls = classify_region_material(glass_rgb, mask, orm=glass_orm)
        self.assertEqual(glass_cls['material_class'], 'glass')
        self.assertLess(glass_cls['opacity'], 0.5)

        # 6. Rubber: dark charcoal + high roughness
        rubber_rgb = np.full((h, w, 3), [32, 34, 38], dtype=np.uint8)
        rubber_orm = np.full((h, w, 3), [255, round(0.90 * 255), 0], dtype=np.uint8)
        self.assertEqual(classify_region_material(rubber_rgb, mask, orm=rubber_orm)['material_class'], 'rubber')

        # Composite check via appearance_regions(..., orm=...)
        comp_rgb = np.zeros((128, 128, 3), dtype=np.uint8)
        comp_orm = np.zeros((128, 128, 3), dtype=np.uint8)
        comp_rgb[:64, :64], comp_orm[:64, :64] = fur_rgb, fur_orm
        comp_rgb[:64, 64:], comp_orm[:64, 64:] = pm_rgb, pm_orm
        comp_rgb[64:, :64], comp_orm[64:, :64] = glass_rgb, glass_orm
        comp_rgb[64:, 64:], comp_orm[64:, 64:] = rubber_rgb, rubber_orm
        _, regions = appearance_regions(comp_rgb, np.full((128, 128), 255, np.uint8), orm=comp_orm)
        classes = {r['material_class'] for r in regions}
        self.assertNotIn('unclassified', classes)
        self.assertTrue({'fur', 'painted_metal', 'glass', 'rubber'}.issubset(classes))
        self.assertTrue(all('clean_color' in r and 'material_label' in r for r in regions))

    def test_synthesize_region_clean_appearance_removes_flecks_and_sets_pbr(self):
        from genie3d_api.materials.topology_rebuilder import synthesize_region_clean_appearance

        rng = np.random.default_rng(7)
        albedo = np.full((64, 64, 3), [180, 120, 60], dtype=np.uint8)
        # Inject harsh multiview flecks
        flecks = rng.random((64, 64)) < 0.18
        albedo[flecks] = rng.choice([10, 250], size=(int(flecks.sum()), 3)).astype(np.uint8)
        orm = np.full((64, 64, 3), [255, 128, 128], dtype=np.uint8)
        normals = np.full((64, 64, 3), [128, 128, 255], dtype=np.uint8)
        mask = np.zeros((64, 64), dtype=bool)
        mask[8:56, 8:56] = True

        synthesize_region_clean_appearance(albedo, orm, mask, 'fur', [180, 120, 60], normal_map=normals)
        patch = albedo[mask].astype(np.float32)
        # No harsh white or black flecks remain
        self.assertLess(float(np.max(np.abs(patch - np.array([180.0, 120.0, 60.0])))), 35.0)
        np.testing.assert_allclose(np.median(patch, axis=0), [180, 120, 60], atol=6)
        self.assertAlmostEqual(float(np.median(orm[mask, 1])) / 255.0, 0.86, delta=0.04)
        self.assertEqual(int(np.median(orm[mask, 2])), 0)
        self.assertGreater(float(np.std(normals[mask, 0])), 1.0)

        synthesize_region_clean_appearance(albedo, orm, mask, 'metal', [200, 205, 210], normal_map=normals)
        self.assertAlmostEqual(float(np.median(orm[mask, 1])) / 255.0, 0.20, delta=0.04)
        self.assertEqual(int(np.median(orm[mask, 2])), round(0.90 * 255))

    def test_propagate_and_rebuild_mesh_topology_by_materials(self):
        from genie3d_api.materials.topology_rebuilder import (
            propagate_reference_regions_across_topology,
            rebuild_mesh_topology_by_materials,
        )

        sphere = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
        verts = np.asarray(sphere.vertices).copy()
        # Map x<0 to left half of UV [0.05..0.45], x>=0 to right half [0.55..0.95]
        u = np.where(verts[:, 0] < 0, 0.25 + 0.18 * verts[:, 2], 0.75 + 0.18 * verts[:, 2])
        v = 0.5 + 0.4 * verts[:, 1]
        uv = np.clip(np.column_stack([u, v]), 0.02, 0.98)
        sphere.visual = trimesh.visual.TextureVisuals(uv=uv)

        # Add radial noise to the metal side (x < 0) to verify Taubin smoothing
        rng = np.random.default_rng(99)
        left_mask = verts[:, 0] < -0.15
        noisy_verts = verts.copy()
        noisy_verts[left_mask] += sphere.vertex_normals[left_mask] * rng.normal(0.0, 0.035, size=(int(left_mask.sum()), 1))
        noisy_sphere = trimesh.Trimesh(vertices=noisy_verts, faces=sphere.faces.copy(), visual=sphere.visual, process=False)

        from genie3d_api.materials.observations import _raster
        atlas = np.zeros((128, 128), dtype=np.uint16)
        projected_uv = np.column_stack([uv[:, 0] * 127.0, (1.0 - uv[:, 1]) * 127.0])
        _, face_ids, _ = _raster(projected_uv, np.ones(len(uv)), np.asarray(noisy_sphere.faces), 128, 128)
        occupied = face_ids >= 0
        atlas[occupied & (np.arange(128)[None, :] < 64)] = 1
        atlas[occupied & (np.arange(128)[None, :] >= 64)] = 2
        cov = np.zeros((128, 128), dtype=np.uint8)
        cov[occupied & (np.arange(128)[None, :] < 64)] = 2
        cov[occupied & (np.arange(128)[None, :] >= 64)] = 1  # simulate unobserved backside
        regions = [
            {'id': 1, 'name': 'Surface 1', 'material_class': 'metal', 'origin': 'reference', 'pixel_count': int((atlas == 1).sum()), 'overrides': {}},
            {'id': 2, 'name': 'Generated surfaces', 'material_class': 'unclassified', 'origin': 'inferred', 'pixel_count': int((atlas == 2).sum()), 'overrides': {}},
        ]
        propagated = propagate_reference_regions_across_topology(noisy_sphere, uv, atlas, cov, regions)
        # Connected backside inferred region is absorbed into region 1
        self.assertTrue((propagated[:, 64:] == 1).any())
        self.assertEqual([r['id'] for r in regions], [1])

        # Now rebuild topology with left=metal (region 1) and right=fur (region 2)
        atlas[:, :64] = 1
        atlas[:, 64:] = 2
        regions2 = [
            {'id': 1, 'name': 'Metal', 'material_class': 'metal', 'origin': 'reference', 'overrides': {}},
            {'id': 2, 'name': 'Fur', 'material_class': 'fur', 'origin': 'reference', 'overrides': {}},
        ]
        rebuilt = rebuild_mesh_topology_by_materials(noisy_sphere, uv, atlas, regions2)
        self.assertEqual(len(rebuilt.faces), len(noisy_sphere.faces))
        self.assertEqual(len(rebuilt.vertices), len(noisy_sphere.vertices))

        r_before_metal = np.linalg.norm(noisy_sphere.vertices[left_mask], axis=1)
        r_after_metal = np.linalg.norm(rebuilt.vertices[left_mask], axis=1)
        self.assertLess(float(np.std(r_after_metal)), float(np.std(r_before_metal)) * 0.75)

        right_interior = verts[:, 0] > 0.35
        r_before_fur = np.linalg.norm(noisy_sphere.vertices[right_interior], axis=1)
        r_after_fur = np.linalg.norm(rebuilt.vertices[right_interior], axis=1)
        self.assertGreater(float(np.max(np.abs(r_after_fur - r_before_fur))), 0.005)

    def test_revise_semantic_material_rebuild_and_http_roundtrip(self):
        import json
        import tempfile
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        import pygltflib
        from genie3d_api import gen_runner
        from genie3d_api.server import app
        from genie3d_api.materials.reconstruction import METADATA_KEY, png_data, surface_hash, load_surface, revise, portable_metadata

        mesh = trimesh.creation.icosphere(subdivisions=2, radius=0.8)
        uv = np.column_stack([
            0.5 + 0.45 * np.asarray(mesh.vertices)[:, 0],
            0.5 + 0.45 * np.asarray(mesh.vertices)[:, 1],
        ])
        mesh.visual = trimesh.visual.TextureVisuals(uv=np.clip(uv, 0.02, 0.98))
        albedo = np.full((32, 32, 3), 120, dtype=np.uint8)
        orm = np.full((32, 32, 3), [255, 110, 0], dtype=np.uint8)
        labels = np.ones((32, 32), dtype=np.uint16)
        pre_hash = surface_hash(mesh)
        mesh.metadata[METADATA_KEY] = {
            'version': 1,
            'surface_sha256': pre_hash,
            'revision': 0,
            'quality': 'proposal_needs_review',
            'atlas_size': 32,
            'camera': look_at_camera([0, 0, 3], [0, 0, 0], 32, 32).to_dict(),
            'regions': [{
                'id': 1, 'name': 'Coat', 'origin': 'reference',
                'base_color': [120, 120, 120], 'clean_color': [120, 120, 120],
                'material_class': 'plastic', 'material_label': 'Plastic',
                'opacity': 1.0, 'relief': 0.0, 'overrides': {},
            }],
            'images': {
                'base_albedo': png_data(albedo),
                'base_orm': png_data(orm),
                'reference': png_data(np.full((32, 32, 4), 255, np.uint8)),
                'reference_regions': png_data(labels),
                'region_atlas': png_data(labels),
                'coverage': png_data(np.full((32, 32), 2, np.uint8)),
            },
        }

        fur_mesh, fur_meta = revise(
            mesh,
            [{'id': 1, 'overrides': {'material_class': 'fur', 'base_color': [180, 130, 75]}}],
            rebuild_topology=True,
        )
        self.assertTrue(fur_meta['topology_rebuilt'])
        self.assertNotEqual(fur_meta['surface_sha256'], pre_hash)
        self.assertEqual(fur_meta['surface_sha256'], surface_hash(fur_mesh))
        self.assertEqual(fur_meta['regions'][0]['material_class'], 'fur')
        self.assertEqual(portable_metadata(fur_mesh)['revision'], 1)
        self.assertGreater(float(np.max(np.abs(fur_mesh.vertices - mesh.vertices))), 0.003)

        glass_mesh, glass_meta = revise(
            fur_mesh,
            [{'id': 1, 'overrides': {'material_class': 'glass'}}],
            rebuild_topology=True,
        )
        self.assertEqual(glass_meta['regions'][0]['material_class'], 'glass')
        self.assertEqual(np.asarray(glass_mesh.visual.material.baseColorTexture).shape, (32, 32, 4))
        self.assertEqual(glass_mesh.visual.material.alphaMode, 'BLEND')
        glb_bytes = glass_mesh.export(file_type='glb')
        gltf = pygltflib.GLTF2.load_from_bytes(glb_bytes)
        self.assertEqual(gltf.materials[0].alphaMode, 'BLEND')

        client = TestClient(app)
        with tempfile.TemporaryDirectory() as directory, patch.object(gen_runner, 'OUTPUT_DIR', directory):
            inspected = client.post('/materials/inspect', files={'mesh': ('glass.glb', glb_bytes)})
            self.assertEqual(inspected.status_code, 200, inspected.text)
            self.assertEqual(inspected.json()['regions'][0]['material_class'], 'glass')

            # Reject invalid semantic override values before starting any job
            for bad_edit in (
                [{'id': 1, 'overrides': {'material_class': 'unobtainium'}}],
                [{'id': 1, 'overrides': {'opacity': 1.5}}],
                [{'id': 1, 'overrides': {'relief': float('nan')}}],
            ):
                bad = client.post('/materials/revise', files={'mesh': ('glass.glb', glb_bytes)},
                                  data={'changes': json.dumps(bad_edit)})
                self.assertEqual(bad.status_code, 422, bad.text)

            ok_edit = [{'id': 1, 'overrides': {'material_class': 'metal', 'base_color': [198, 202, 210]}}]
            resp = client.post('/materials/revise', files={'mesh': ('glass.glb', glb_bytes)},
                               data={'changes': json.dumps(ok_edit), 'rebuild_topology': 'true'})
            self.assertEqual(resp.status_code, 200, resp.text)
            jid = resp.json()['job_id']
            job = gen_runner.get_job(jid)
            self.assertTrue(job.done.wait(20))
            self.assertIsNone(job.error)
            dl = client.get('/download/' + jid)
            self.assertEqual(dl.status_code, 200)
            inspected_after = client.post('/materials/inspect', files={'mesh': ('metal.glb', dl.content)})
            self.assertEqual(inspected_after.status_code, 200, inspected_after.text)
            self.assertEqual(inspected_after.json()['regions'][0]['material_class'], 'metal')
            reopened_metal = load_surface(trimesh.load(io.BytesIO(dl.content), file_type='glb', process=False))
            self.assertEqual(np.asarray(reopened_metal.visual.material.baseColorTexture).shape, (32, 32, 3))
            gen_runner.cleanup_job(jid)

            # Verify /materials/reconstruct forwards rebuild_topology form flag
            with patch('genie3d_api.materials.supermat_runtime.inspect_installation', return_value={}), \
                 patch('genie3d_api.materials.jobs.submit') as submit:
                ref_buf = io.BytesIO()
                Image.new('RGBA', (16, 16), (120, 80, 60, 255)).save(ref_buf, format='PNG')
                r_rec = client.post(
                    '/materials/reconstruct',
                    data={'rebuild_topology': 'false'},
                    files={
                        'mesh': ('box.glb', trimesh.creation.box().export(file_type='glb')),
                        'reference': ('ref.png', ref_buf.getvalue(), 'image/png'),
                    },
                )
                self.assertEqual(r_rec.status_code, 200, r_rec.text)
                self.assertFalse(submit.call_args.args[3]['rebuild_topology'])

    def test_reconstruct_semantic_classification_clean_synthesis_and_topology_rebuild(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from genie3d_api.materials.reconstruction import METADATA_KEY, portable_metadata, reconstruct, surface_hash

        sphere = trimesh.creation.icosphere(subdivisions=2, radius=0.8)
        verts = np.asarray(sphere.vertices)
        u = np.clip(0.5 + 0.42 * verts[:, 0], 0.05, 0.95)
        v = np.clip(0.5 + 0.42 * verts[:, 1], 0.05, 0.95)
        # Disjoint front/back UV mapping so front is observed and back is inferred initially
        u = np.where(verts[:, 2] >= 0, u * 0.45, 0.52 + u * 0.45)
        uv = np.column_stack([u, v])
        noisy_tex = np.full((64, 64, 3), [182, 132, 72], dtype=np.uint8)
        rng = np.random.default_rng(123)
        flecks = rng.random((64, 64)) < 0.25
        noisy_tex[flecks] = rng.choice([15, 250], size=(int(flecks.sum()), 3)).astype(np.uint8)
        sphere.visual = trimesh.visual.TextureVisuals(
            uv=uv,
            material=trimesh.visual.material.PBRMaterial(baseColorTexture=Image.fromarray(noisy_tex)),
        )

        cam = look_at_camera([0, 0, 3.0], [0, 0, 0], 64, 64)
        depth, _, _ = render_buffers(sphere, cam)
        fg = depth > 0
        yy, xx = np.meshgrid(np.arange(64), np.arange(64), indexing='ij')
        strands = np.sin(xx * 0.8 + yy * 0.3) * 28.0 + np.cos(yy * 0.9 - xx * 0.4) * 22.0
        ref_rgba = np.zeros((64, 64, 4), dtype=np.uint8)
        ref_rgba[fg, 0] = np.clip(182 + strands[fg], 40, 240).astype(np.uint8)
        ref_rgba[fg, 1] = np.clip(132 + strands[fg] * 0.75, 30, 210).astype(np.uint8)
        ref_rgba[fg, 2] = np.clip(72 + strands[fg] * 0.45, 20, 160).astype(np.uint8)
        ref_rgba[fg, 3] = 255

        def fake_estimate(paths, out_dir, **_kwargs):
            out = Path(out_dir)
            for idx, p in enumerate(paths):
                d = out / str(idx)
                d.mkdir(parents=True, exist_ok=True)
                img = np.asarray(Image.open(p).convert('RGB'))
                Image.fromarray(img).save(d / 'albedo.png')
                orm = np.full((img.shape[0], img.shape[1], 3), [255, round(0.86 * 255), 0], dtype=np.uint8)
                Image.fromarray(orm).save(d / 'orm.png')
            return {'backend': 'fixture_supermat'}

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ref_path = root / 'ref.png'
            prop_path = root / 'proposal.glb'
            Image.fromarray(ref_rgba).save(ref_path)
            sphere.export(prop_path)
            pre_hash = surface_hash(sphere)

            with patch('genie3d_api.materials.supermat_runtime.wait_for_resources',
                       return_value=(64, {'device': None, 'sample_chunk': 4096})), \
                 patch('genie3d_api.materials.supermat_runtime.inspect_installation',
                       return_value={'python_absolute': 'python'}), \
                 patch('genie3d_api.materials.supermat_runtime.estimate', side_effect=fake_estimate), \
                 patch('genie3d_api.isolated_worker.run_isolated', side_effect=RuntimeError('sam unavailable')):
                result, report = reconstruct(
                    sphere, ref_path, root / 'work', camera=cam, atlas_size=64,
                    prepared_proposal=prop_path, clean_semantic_materials=True, rebuild_topology=True,
                )

        self.assertTrue(report['topology_rebuilt'])
        self.assertEqual(report['pre_rebuild_surface_sha256'], pre_hash)
        meta = portable_metadata(result)
        self.assertTrue(meta['topology_rebuilt'])
        self.assertNotEqual(meta['surface_sha256'], pre_hash)
        self.assertIsNotNone(result.visual.material.normalTexture)
        classes = {r['material_class'] for r in meta['regions']}
        self.assertIn('fur', classes)
        # Connected backside was absorbed via topology propagation (no leftover 'Generated surfaces')
        self.assertFalse(any(r['name'] == 'Generated surfaces' for r in meta['regions']))
        self.assertGreater(float(np.max(np.abs(result.vertices - sphere.vertices))), 0.003)




if __name__ == '__main__':
    unittest.main()
