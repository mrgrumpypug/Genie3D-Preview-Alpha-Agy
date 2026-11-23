"""Unit tests for Stage5k independent real-object quality harness and policy invariants."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from genie3d_api.materials.observations import look_at_camera, render_buffers
from scripts.diagnostics import surface_v3_real_quality_verify as rq
from scripts.diagnostics.surface_v2_relief_verify import depth


def _make_grid_mesh(n: int = 9) -> trimesh.Trimesh:
    xs = np.linspace(0.0, 1.0, n)
    ys = np.linspace(0.0, 1.0, n)
    gx, gy = np.meshgrid(xs, ys, indexing='ij')
    gz = 0.08 * np.sin(np.pi * gx) * np.sin(np.pi * gy)
    verts = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=1)
    faces = []
    for i in range(n - 1):
        for j in range(n - 1):
            a = i * n + j
            b = a + 1
            c = (i + 1) * n + j
            d = c + 1
            faces.append([a, c, b])
            faces.append([b, c, d])
    return trimesh.Trimesh(verts, np.asarray(faces, dtype=np.int64), process=False)


class SurfaceRealQualityTests(unittest.TestCase):
    def test_profile_and_provenance_bindings(self) -> None:
        profile = json.loads(rq.PROFILE_PATH.read_text(encoding='utf-8'))
        rq.validate_stage5k_profile(profile)
        checkpoint = json.loads(rq.DECLARATION_CHECKPOINT_PATH.read_text(encoding='utf-8'))
        self.assertEqual(profile['host_ram_reserve_bytes'], 0)
        self.assertEqual(checkpoint['host_ram_reserve_bytes'], 0)
        fields = {f['name']: f for f in profile['outcome_classification']['fields']}
        self.assertEqual(len(fields), 7)
        self.assertEqual(fields['user_approval_state']['default'], 'pending_user_review')
        self.assertIn('review_required_no_independent_3d_truth', fields['declared_real_quality_criteria']['allowed_values'])

        owned = checkpoint['owned_declaration_files']
        for rel in (
            'docs/agent/SURFACE_V3_STAGE5K_PROFILE.json',
            'docs/antigravity/geometry-autocorrect/10_STAGE5K_REFERENCE_PROVENANCE.md',
        ):
            spec = owned[rel]
            p = ROOT / rel
            self.assertTrue(p.exists(), f'Missing provenance artifact: {rel}')
            actual_sha = hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(actual_sha, spec['sha256'], f'SHA mismatch for {rel}')

        # Verify primary object cohorts preserve exact Stage5k full denominators.
        panda_c = profile['cohorts']['primary']['panda-body']['counts']
        car_c = profile['cohorts']['primary']['car-hood']['counts']
        self.assertEqual(panda_c['core_vertices'] + panda_c['collar_vertices'], panda_c['eligible_vertices'])
        self.assertEqual((panda_c['core_vertices'], panda_c['collar_vertices'], panda_c['eligible_vertices']), (6418, 1927, 8345))
        self.assertEqual(car_c['core_vertices'] + car_c['collar_vertices'], car_c['eligible_vertices'])
        self.assertEqual((car_c['core_vertices'], car_c['collar_vertices'], car_c['eligible_vertices']), (1719, 588, 2307))

    def test_full_cohort_denominator_retains_zero_displacement_vertices(self) -> None:
        src = _make_grid_mesh(9)
        cand = trimesh.Trimesh(src.vertices.copy(), src.faces.copy(), process=False)
        # Perturb only one interior vertex; zero-disp (contact-frozen/uncovered) vertices stay in denominator.
        mid = 4 * 9 + 4
        cand.vertices[mid, 2] += 0.02
        core = np.array([mid, mid - 1, mid + 1, mid - 9], dtype=np.int64)
        collar = np.array([0, 1, 8, 9], dtype=np.int64)
        cohorts = {'core': core, 'collar': collar, 'eligible': np.concatenate([core, collar])}

        disp = rq.compute_displacement_distribution(src, cand, cohorts)
        self.assertEqual(disp['core']['vertices'], 4)
        self.assertEqual(disp['core']['moved_vertices'], 1)
        # RMS over all 4 vertices must be 0.02 / sqrt(4) == 0.01, NOT 0.02 (moved-only denominator).
        self.assertAlmostEqual(disp['core']['rms'], 0.01, places=12)
        self.assertEqual(disp['collar']['vertices'], 4)
        self.assertEqual(disp['collar']['moved_vertices'], 0)
        self.assertEqual(disp['eligible']['vertices'], 8)
        self.assertAlmostEqual(disp['eligible']['rms'], 0.02 / np.sqrt(8.0), places=12)

        coh = rq.compute_mesh_coherence(cand, cohorts)
        self.assertEqual(coh['core']['vertex_count'], 4)
        self.assertEqual(coh['collar']['vertex_count'], 4)
        self.assertEqual(coh['eligible']['vertex_count'], 8)

    def test_coherence_and_dihedral_are_rigid_transform_invariant(self) -> None:
        src = _make_grid_mesh(9)
        rng = np.random.default_rng(12345)
        src.vertices[:, :2] += rng.uniform(-0.015, 0.015, size=(len(src.vertices), 2))
        cand = trimesh.Trimesh(src.vertices.copy(), src.faces.copy(), process=False)
        cand.vertices[4 * 9 + 4, 2] += 0.015
        cohorts = {
            'core': np.array([30, 31, 39, 40, 41, 49], dtype=np.int64),
            'collar': np.array([10, 11, 20, 22], dtype=np.int64),
            'eligible': np.array([10, 11, 20, 22, 30, 31, 39, 40, 41, 49], dtype=np.int64),
        }
        coh_0 = rq.compute_mesh_coherence(cand, cohorts)
        dih_0 = rq.compute_dihedral_stability(src, cand, cohorts)

        angle = 0.73
        rot = np.array(
            [
                [np.cos(angle), -np.sin(angle), 0.0],
                [np.sin(angle), np.cos(angle), 0.0],
                [0.0, 0.0, 1.0],
            ],
            dtype=np.float64,
        )
        shift = np.array([0.42, -0.31, 0.19], dtype=np.float64)
        src_t = trimesh.Trimesh(src.vertices @ rot.T + shift, src.faces.copy(), process=False)
        cand_t = trimesh.Trimesh(cand.vertices @ rot.T + shift, cand.faces.copy(), process=False)

        coh_1 = rq.compute_mesh_coherence(cand_t, cohorts)
        dih_1 = rq.compute_dihedral_stability(src_t, cand_t, cohorts)
        for cohort in ('core', 'collar', 'eligible'):
            for metric in (
                'normal_residual_rms',
                'uniform_laplacian_roughness',
                'cotangent_laplacian_roughness',
                'quadratic_plane_fit_residual_rms',
            ):
                self.assertAlmostEqual(coh_0[cohort][metric], coh_1[cohort][metric], places=10)
            for stat in ('p50', 'p95', 'max', 'rms'):
                self.assertAlmostEqual(dih_0[cohort][stat], dih_1[cohort][stat], places=10)

    def test_rest_parent_tolerance_evaluator_rejects_regression_and_spike(self) -> None:
        profile = json.loads(rq.PROFILE_PATH.read_text(encoding='utf-8'))
        f32 = 1.0e-7
        before = {
            c: {
                'normal_residual_rms': 1.0e-4,
                'quadratic_plane_fit_residual_rms': 5.0e-5,
                'uniform_laplacian_roughness': 2.0e-4,
                'cotangent_laplacian_roughness': 1.0,
            }
            for c in ('core', 'collar', 'eligible')
        }
        good_after = {
            'core': {
                'normal_residual_rms': 8.0e-5,
                'quadratic_plane_fit_residual_rms': 4.0e-5,
                'uniform_laplacian_roughness': 1.8e-4,
                'cotangent_laplacian_roughness': 0.9,
            },
            'collar': {
                'normal_residual_rms': 9.9e-5,
                'quadratic_plane_fit_residual_rms': 4.9e-5,
                'uniform_laplacian_roughness': 1.95e-4,
                'cotangent_laplacian_roughness': 0.98,
            },
            'eligible': {
                'normal_residual_rms': 8.5e-5,
                'quadratic_plane_fit_residual_rms': 4.2e-5,
                'uniform_laplacian_roughness': 1.85e-4,
                'cotangent_laplacian_roughness': 0.92,
            },
        }
        good_dihedral = {
            'core': {'edges': 100, 'p50': 0.1, 'p95': 0.5, 'max': 1.2, 'rms': 0.3},
            'collar': {'edges': 40, 'p50': 0.05, 'p95': 0.3, 'max': 0.8, 'rms': 0.2},
            'eligible': {'edges': 140, 'p50': 0.08, 'p95': 0.45, 'max': 1.2, 'rms': 0.27},
        }
        res_ok = rq.evaluate_rest_parent_tolerances(before, good_after, good_dihedral, f32, profile)
        self.assertTrue(res_ok['passed'])

        bad_after = json.loads(json.dumps(good_after))
        bad_after['core']['cotangent_laplacian_roughness'] = 1.5
        bad_dihedral = json.loads(json.dumps(good_dihedral))
        bad_dihedral['core']['max'] = 12.5
        res_bad = rq.evaluate_rest_parent_tolerances(before, bad_after, bad_dihedral, f32, profile)
        self.assertFalse(res_bad['passed'])
        self.assertFalse(res_bad['cotangent_laplacian_passed'])
        self.assertFalse(res_bad['dihedral_stability_passed'])

    def test_broad_laplacian_negative_control_rejects_on_protected_rois(self) -> None:
        profile = json.loads(rq.PROFILE_PATH.read_text(encoding='utf-8'))
        # Build a curved icosphere spanning [-0.5, 0.5]^3 so panda front depth ROIs hit faces.
        src = trimesh.creation.icosphere(subdivisions=3, radius=0.45)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig_glb = root / 'original.glb'
            src.export(orig_glb)
            src_loaded = rq.load_mesh(orig_glb.read_bytes())
            src32 = trimesh.Trimesh(src_loaded.vertices.astype(np.float32).astype(np.float64), src_loaded.faces, process=False)

            ref_cam = look_at_camera(
                np.array([0.0, 0.0, 2.5], dtype=np.float64),
                np.array([0.0, 0.0, 0.0], dtype=np.float64),
                64,
                64,
                fov=35.0,
                source_id='test-front',
            )
            _, ref_alpha, _ = render_buffers(src32, ref_cam)

            roi_cfg = profile['protected_rois_and_silhouette']['panda']
            roi_size = int(roi_cfg['roi_grid_size'])
            depths = {
                name: depth(src32, src_loaded, box, size=roi_size)
                for name, box in roi_cfg['front_depth_rois'].items()
            }
            depths_path = root / 'depths.npz'
            np.savez(depths_path, **depths)

            report = rq.run_broad_laplacian_negative_control(
                src_loaded,
                src32,
                orig_glb,
                ref_cam,
                ref_alpha,
                depths_path,
                profile,
                root / 'neg',
                box_min=(0.20, 0.20, 0.50),
                box_max=(0.80, 0.90, 1.00),
                iterations=12,
                factor=0.5,
            )
            self.assertTrue(report['passed'])
            self.assertEqual(report['choice'], 'preserve-source')
            self.assertGreater(report['smoothed_vertices'], 0)
            for req in ('left_eye', 'right_eye', 'nose_mouth'):
                self.assertIn(req, report['violated_rois'])
            self.assertTrue(report['delivered_original_bytes_exact'])
            self.assertEqual((root / 'neg/delivered.glb').read_bytes(), orig_glb.read_bytes())

    def test_outcome_classification_7_fields(self) -> None:
        # Case 1: missing 3D truth + gates 1-4 & local coherence pass -> review_required_no_independent_3d_truth
        review = rq.classify_outcome(
            source_valid=True,
            proposal_reproducible=True,
            structural_and_path_gates_pass=True,
            protected_geometry_and_reference_checks_pass=True,
            local_coherence_and_dihedral_pass=True,
            fresh_session_persistence_and_export_pass=True,
            independent_3d_clean_truth_available=False,
            user_approval_state='pending_user_review',
            delivered_original_bytes_exact=True,
        )
        self.assertEqual(review['declared_real_quality_criteria'], 'review_required_no_independent_3d_truth')
        self.assertEqual(review['user_approval_state'], 'pending_user_review')
        self.assertFalse(review['product_approved'])
        self.assertFalse(review['real_delivery_activated'])
        self.assertTrue(review['delivered_original_bytes_exact'])

        # Case 2: failing structural gate -> fail even without 3D truth
        bad_struct = rq.classify_outcome(
            source_valid=True,
            proposal_reproducible=True,
            structural_and_path_gates_pass=False,
            protected_geometry_and_reference_checks_pass=True,
            local_coherence_and_dihedral_pass=True,
            fresh_session_persistence_and_export_pass=True,
            independent_3d_clean_truth_available=False,
        )
        self.assertEqual(bad_struct['declared_real_quality_criteria'], 'fail')
        self.assertFalse(bad_struct['product_approved'])
        self.assertFalse(bad_struct['real_delivery_activated'])

        # Case 3: failing local coherence / dihedral -> fail
        bad_coh = rq.classify_outcome(
            source_valid=True,
            proposal_reproducible=True,
            structural_and_path_gates_pass=True,
            protected_geometry_and_reference_checks_pass=True,
            local_coherence_and_dihedral_pass=False,
            fresh_session_persistence_and_export_pass=True,
            independent_3d_clean_truth_available=False,
        )
        self.assertEqual(bad_coh['declared_real_quality_criteria'], 'fail')
        self.assertFalse(bad_coh['product_approved'])

        # Case 4: unapproved delivery must remain byte-exact to original.glb
        with self.assertRaises(ValueError):
            rq.classify_outcome(
                source_valid=True,
                proposal_reproducible=True,
                structural_and_path_gates_pass=True,
                protected_geometry_and_reference_checks_pass=True,
                local_coherence_and_dihedral_pass=True,
                fresh_session_persistence_and_export_pass=True,
                delivered_original_bytes_exact=False,
            )

        # Case 5: explicit approval + truth pass + session pass unlocks activation
        approved = rq.classify_outcome(
            source_valid=True,
            proposal_reproducible=True,
            structural_and_path_gates_pass=True,
            protected_geometry_and_reference_checks_pass=True,
            local_coherence_and_dihedral_pass=True,
            fresh_session_persistence_and_export_pass=True,
            independent_3d_clean_truth_available=True,
            independent_3d_truth_passes=True,
            user_approval_state='approved',
            delivered_original_bytes_exact=False,
        )
        self.assertEqual(approved['declared_real_quality_criteria'], 'pass')
        self.assertTrue(approved['product_approved'])
        self.assertTrue(approved['real_delivery_activated'])

    def test_host_ram_reserve_zero_and_memory_error_propagation(self) -> None:
        profile = json.loads(rq.PROFILE_PATH.read_text(encoding='utf-8'))
        bad_profile = json.loads(json.dumps(profile))
        bad_profile['host_ram_reserve_bytes'] = 1024
        with self.assertRaises(ValueError):
            rq.validate_stage5k_profile(bad_profile)

        # Even if psutil reports 0 available RAM, Stage5k profile validation & classification must proceed without RAM guards.
        fake_vmem = type('VMem', (), {'available': 0, 'total': 0})()
        with patch('psutil.virtual_memory', return_value=fake_vmem):
            rq.validate_stage5k_profile(profile)
            res = rq.classify_outcome(
                source_valid=True,
                proposal_reproducible=True,
                structural_and_path_gates_pass=True,
                protected_geometry_and_reference_checks_pass=True,
                local_coherence_and_dihedral_pass=True,
                fresh_session_persistence_and_export_pass=True,
            )
            self.assertEqual(res['declared_real_quality_criteria'], 'review_required_no_independent_3d_truth')

        # Real MemoryError propagates cleanly instead of being swallowed into a soft pass.
        src = _make_grid_mesh(5)
        with patch.object(rq, 'audit_mesh', side_effect=MemoryError('oom')):
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(MemoryError):
                    rq._audit_mesh_pair(src, src, Path(tmp))

    def test_load_fixture_rejects_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fix = Path(tmp)
            profile = json.loads(rq.PROFILE_PATH.read_text(encoding='utf-8'))
            rq.atomic_write_json(fix / 'profile.json', profile)
            asset_bytes = b'hello-stage5k'
            rq.atomic_write_bytes(fix / 'sample.bin', asset_bytes)
            manifest = {
                'schema': 'genie.stage5k.real-quality-fixture',
                'version': 1,
                'host_ram_reserve_bytes': 0,
                'profile_sha256': rq.sha(fix / 'profile.json'),
                'code_sha256': rq._code_snapshot(),
                'native_sha256': rq.sha(rq.edit.NATIVE),
                'assets_sha256': {'sample.bin': hashlib.sha256(asset_bytes).hexdigest()},
            }
            rq.atomic_write_json(fix / 'fixture.json', manifest)
            loaded = rq.load_fixture(fix)
            self.assertEqual(loaded['host_ram_reserve_bytes'], 0)

            rq.atomic_write_bytes(fix / 'sample.bin', b'tampered')
            with self.assertRaises(ValueError):
                rq.load_fixture(fix)

            rq.atomic_write_bytes(fix / 'sample.bin', asset_bytes)
            bad_manifest = dict(manifest)
            bad_manifest['host_ram_reserve_bytes'] = 512
            rq.atomic_write_json(fix / 'fixture.json', bad_manifest)
            with self.assertRaises(ValueError):
                rq.load_fixture(fix)


if __name__ == '__main__':
    unittest.main()
