"""Actual surface-transfer and immutable GLB tests, without model inference."""
import tempfile
import unittest
import json
from contextlib import ExitStack
from unittest.mock import patch
from pathlib import Path
import numpy as np
import trimesh

from genie3d_api.fusion_25 import (blend_candidates, estimate_views, select_views,
    geometry_hash, surface_hash, _correspondence, _photo_preference, _structure)
from genie3d_api.fusion_evidence import EvidenceBundle, render_depth, compute_support, file_identity, evaluate_mesh
from scripts.diagnostics.fusion_benchmark import camera


def fixture(count=4):
    base = trimesh.creation.icosphere(subdivisions=3)
    donor = base.copy()
    v = np.asarray(donor.vertices).copy()
    feature = .035*np.exp(-((v[:, 0]-.7)**2+v[:, 1]**2+(v[:, 2]-.7)**2)/.12)
    donor.vertices = v*(1+feature[:, None])
    intrinsic = np.array([[60., 0, 32], [0, 60., 32], [0, 0, 1.]])
    cameras = np.stack([camera(angle, 3.) for angle in np.linspace(0, 2*np.pi, count, endpoint=False)])
    depth = np.stack([render_depth(donor, intrinsic, e, (64, 64)) for e in cameras])
    evidence = compute_support(EvidenceBundle(depth, np.stack([intrinsic]*count), cameras,
        np.ones_like(depth), depth > 0, [f'photo-{i}' for i in range(count)]))
    return base, donor, evidence


class Fusion25Tests(unittest.TestCase):
    def test_real_isolated_entry_point_reaches_input_validation(self):
        from genie3d_api.isolated_worker import run_isolated
        from genie3d_api.error_formatter import ReconstructionQualityError
        with tempfile.TemporaryDirectory() as directory:
            # Empty inputs must reach engine validation in the actual child;
            # they cannot load model weights or start generation.
            with self.assertRaisesRegex(ReconstructionQualityError, 'at least two'):
                run_isolated('genie3d_api.fusion_25:run_engine',
                    args=[[], str(Path(directory)/'result.glb')], work_dir=directory, timeout_s=60)

    def test_uv_reindexing_does_not_change_surface_identity_but_deformation_does(self):
        mesh = trimesh.creation.icosphere(subdivisions=1)
        split = trimesh.Trimesh(np.asarray(mesh.triangles).reshape(-1, 3),
            np.arange(len(mesh.faces)*3).reshape(-1, 3), process=False)
        self.assertEqual(surface_hash(mesh), surface_hash(split))
        self.assertNotEqual(geometry_hash(mesh), geometry_hash(split))
        moved = np.asarray(split.vertices).copy()
        moved[0] += [.01, 0, 0]
        split.vertices = moved
        self.assertNotEqual(surface_hash(mesh), surface_hash(split))

    def test_unchanged_preexisting_zero_edge_does_not_count_as_new_distortion(self):
        mesh = trimesh.creation.icosphere(subdivisions=1)
        mesh.vertices[mesh.faces[0, 0]] = mesh.vertices[mesh.faces[0, 1]]
        check = _structure(mesh, mesh.copy())
        self.assertTrue(check['passed'])
        self.assertGreater(check['preexisting_zero_length_edges'], 0)

    def test_real_local_transfer_preserves_topology_and_glb(self):
        base, donor, evidence = fixture()
        originals = [geometry_hash(m) for m in (base, donor)]
        with tempfile.TemporaryDirectory() as directory:
            result, report = blend_candidates([base, donor], [2, 0], evidence, directory)
            self.assertTrue(report['accepted'], report)
            self.assertGreater(report['modified_vertices'], 8)
            self.assertNotEqual(geometry_hash(result), originals[0])
            self.assertNotEqual(geometry_hash(result), originals[1])
            np.testing.assert_array_equal(result.faces, base.faces)
            delta = np.linalg.norm(result.vertices-base.vertices, axis=1)
            self.assertGreater(delta.max(), 1e-4)
            # Hidden opposite hemisphere keeps original geometry exactly.
            self.assertEqual(float(delta[np.asarray(base.vertices)[:, 2] < -.4].max()), 0.)
            self.assertTrue(result.is_watertight)
            self.assertEqual([geometry_hash(m) for m in (base, donor)], originals)
            path = Path(directory)/'check.glb'
            result.export(path)
            reopened = trimesh.load(path, force='mesh', process=False)
            self.assertEqual(geometry_hash(reopened), geometry_hash(result))
            self.assertTrue((Path(directory)/'fusion25-weights.npz').is_file())

    def test_identical_and_incompatible_candidates_never_claim_fusion(self):
        base, _, evidence = fixture()
        for donor in (base.copy(), base.copy().apply_translation([5, 0, 0])):
            with tempfile.TemporaryDirectory() as directory:
                result, report = blend_candidates([base, donor], [2, 0], evidence, directory)
                self.assertFalse(report['accepted'])
                self.assertEqual(report['status'], 'no_fusion')
                self.assertEqual(geometry_hash(base), geometry_hash(result))

    def test_nonconvex_and_disconnected_objects_keep_components_and_holes(self):
        ring = trimesh.creation.torus(major_radius=.75, minor_radius=.25,
            major_sections=48, minor_sections=24)
        pieces = [trimesh.creation.icosphere(subdivisions=3, radius=.4).apply_translation([x, 0, 0])
            for x in (-.55, .55)]
        separated = trimesh.util.concatenate(pieces)
        intrinsic = np.array([[60., 0, 32], [0, 60., 32], [0, 0, 1.]])
        cameras = np.stack([camera(angle, 3.) for angle in np.linspace(0, 2*np.pi, 4, endpoint=False)])
        for base in (ring, separated):
            with self.subTest(components=len(base.split())), tempfile.TemporaryDirectory() as directory:
                donor = base.copy()
                points = np.asarray(base.vertices)
                feature = .025*np.exp(-np.sum((points-[.55, 0, .25])**2, axis=1)/.15)
                donor.vertices = points + np.asarray(base.vertex_normals)*feature[:, None]
                depth = np.stack([render_depth(donor, intrinsic, e, (64, 64)) for e in cameras])
                evidence = compute_support(EvidenceBundle(depth, np.stack([intrinsic]*4), cameras,
                    np.ones_like(depth), depth > 0, [f'photo-{i}' for i in range(4)]))
                result, report = blend_candidates([base, donor], [2, 0], evidence, directory)
                self.assertTrue(report['accepted'], report)
                self.assertGreater(report['modified_vertices'], 8)
                np.testing.assert_array_equal(result.faces, base.faces)
                self.assertEqual(len(result.split()), len(base.split()))
                self.assertEqual(result.euler_number, base.euler_number)
                self.assertTrue(result.is_watertight)
                self.assertNotEqual(geometry_hash(result), geometry_hash(base))
                self.assertNotEqual(geometry_hash(result), geometry_hash(donor))

    def test_unknown_angles_reduce_influence_and_redundant_views_do_not_cost_four(self):
        base, donor, evidence = fixture(20)
        estimates = estimate_views(evidence)
        self.assertEqual(len(estimates['views']), 20)
        selected = select_views(evidence, estimates)
        self.assertLessEqual(len(selected), 4)
        self.assertGreaterEqual(len(selected), 2)
        evidence.extrinsics[:] = evidence.extrinsics[0]
        estimates = estimate_views(evidence)
        self.assertTrue(all(v['confidence'] < .01 for v in estimates['views']))
        self.assertEqual(len(select_views(evidence, estimates)), 2)
        with tempfile.TemporaryDirectory() as directory:
            result, report = blend_candidates([base, donor], [2, 0], evidence, directory)
            self.assertFalse(report['accepted'])
            self.assertEqual(geometry_hash(base), geometry_hash(result))

    def test_extra_photo_changes_local_evidence_preference(self):
        base, donor, evidence = fixture()
        points = np.asarray(base.vertices)
        normals = np.asarray(base.vertex_normals)
        offset, _, _ = _correspondence(base, donor, max(base.extents), lambda: None)
        proposed = points + normals*offset[:, None]
        visibility = [np.zeros(len(points)) for _ in range(4)]
        visibility[1][:] = 1  # Extra view, neither candidate's source.
        estimates = estimate_views(evidence)
        first = _photo_preference(points, proposed, visibility, evidence, estimates)
        evidence.depth[1] *= .7
        second = _photo_preference(points, proposed, visibility, evidence, estimates)
        self.assertGreater(float(np.max(np.abs(first-second))), 1e-4)

    def test_cancellation_propagates(self):
        base, donor, evidence = fixture()
        def cancel():
            raise InterruptedError('cancelled')
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(InterruptedError):
                blend_candidates([base, donor], [2, 0], evidence, directory, check_cancel=cancel)

    def test_complete_photo_engine_exports_actual_blend_and_cadfit_result(self):
        from PIL import Image
        from genie3d_api.fusion_25 import run_engine
        base, donor, evidence = fixture()
        for fit, textured, corrupt_texture in ((False, False, False), (True, False, False), (False, True, False), (False, True, True)):
            with self.subTest(cadfit=fit, textured=textured, corrupt=corrupt_texture), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                shape = root/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
                shape.mkdir(parents=True)
                (shape/'model.safetensors').write_bytes(b'fixture')
                photos = []
                for i in range(4):
                    path = root/f'photo-{i}.png'
                    Image.new('RGBA', (16, 16), (i*20, 80, 200, 255)).save(path)
                    photos.append(str(path))
                evidence.source_ids = sorted(file_identity(path) for path in photos)
                def stage(target, *, args, **unused):
                    if 'extract_da3' in target:
                        evidence.save(args[1])
                    elif 'generate_hunyuan' in target:
                        index = int(Path(args[1]).stem.split('-')[-1])
                        (base if index == 0 else donor).export(args[1])
                    else:
                        raise AssertionError(target)
                    return {}
                fitted_world = []
                def bake(mesh, *args, **kwargs):
                    # UV unwrapping may split vertices without changing triangles.
                    split = trimesh.Trimesh(np.asarray(mesh.triangles).reshape(-1, 3).copy(),
                        np.arange(len(mesh.faces)*3).reshape(-1, 3), process=False)
                    if corrupt_texture:
                        split.vertices = np.asarray(split.vertices)*1.1
                    split.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(split.vertices), 2)),
                        material=trimesh.visual.material.PBRMaterial(baseColorTexture=Image.new('RGB', (8, 8), 'red')))
                    return split, dict(support_mask=np.zeros((8, 8), dtype=np.uint8))
                def fitting(mesh, *args, **kwargs):
                    result = mesh.copy()
                    result.vertices = np.asarray(result.vertices)*1.0001
                    fitted_world.append(result.copy())
                    return result, dict(accepted=True, photographic_after=evaluate_mesh(result, evidence, resolution=128))
                with ExitStack() as stack:
                    stack.enter_context(patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(root)))
                    stack.enter_context(patch('genie3d_api.fusion_engine._revision', return_value='fixture'))
                    stack.enter_context(patch('genie3d_api.isolated_worker.run_isolated', side_effect=stage))
                    stack.enter_context(patch('genie3d_api.fusion_25.select_views', return_value=[2, 0, 1, 3]))
                    stack.enter_context(patch('genie3d_api.fusion_engine.align_prior', side_effect=lambda m, e: (m, np.eye(4), {'orientation_ambiguous': False})))
                    stack.enter_context(patch('genie3d_api.cadfit_finish.finish_mesh', side_effect=fitting))
                    stack.enter_context(patch('genie3d_api.fusion_texture.bake_photos', side_effect=bake))
                    stack.enter_context(patch('genie3d_api.fusion_capabilities.texture_model_root', return_value=root))
                    if corrupt_texture:
                        with self.assertRaisesRegex(RuntimeError, 'Texturing changed'):
                            run_engine(photos, root/'result.glb', generate_texture=True,
                                preferred_source_id=evidence.source_ids[2])
                        failure = json.loads((root/'result.reconstruction/fusion25-report.json').read_text())
                        self.assertFalse(failure['accepted'])
                        self.assertEqual(failure['run_status'], 'failed_or_cancelled')
                        self.assertFalse((root/'result.glb').exists())
                        continue
                    diagnostics = run_engine(photos, root/'result.glb', cadfit=fit, generate_texture=textured,
                        preferred_source_id=evidence.source_ids[2])
                work = root/'result.reconstruction'
                report = json.loads((work/'fusion25-report.json').read_text())
                state = json.loads((work/'state.json').read_text())
                exported = trimesh.load(root/'result.glb', force='mesh', process=False)
                self.assertTrue(report['accepted'], report.get('reason'))
                self.assertTrue(report['export_roundtrip_verified'])
                self.assertEqual(report['final_geometry_hash'], geometry_hash(exported))
                self.assertEqual((root/'result.glb').read_bytes(), (work/'result.glb').read_bytes())
                self.assertEqual(state['settings']['fusion_strategy'], diagnostics['fusion_strategy'])
                self.assertEqual(len(report['candidates']), 4)
                self.assertTrue(state['settings']['fusion25'])
                self.assertTrue(all(c['generator'] == 'Hunyuan3D-2.1' for c in report['candidates']))
                if fit:
                    self.assertTrue(report['cadfit']['geometry_changed'])
                    fitted_world[0].apply_transform(np.asarray(state['canonical_transform']))
                    self.assertEqual(geometry_hash(fitted_world[0]), geometry_hash(exported))


if __name__ == '__main__':
    unittest.main()
